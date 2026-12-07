# Copyright 2026 Murat A. Genc. Apache-2.0.
"""gencai 0.1 compiler pipeline: lex -> parse -> check -> Python AST -> execute."""
from __future__ import annotations

import io
from contextlib import redirect_stdout
from dataclasses import dataclass, field
from pathlib import Path

from gencai.checker import CheckResult, check
from gencai.codegen import generate_python_ast
from gencai.diagnostics import Diagnostic, GencaiError
from gencai.parser import parse
from gencai.runtime import make_runtime_env, map_python_exception


@dataclass
class RunResult:
    ok: bool
    stdout: str = ""
    diagnostics: list[Diagnostic] = field(default_factory=list)
    sources: dict[str, str] = field(default_factory=dict)

    def render_errors(self, fmt: str = "text") -> str:
        if fmt == "json":
            return "\n".join(d.to_json_line() for d in self.diagnostics)
        return "\n\n".join(d.render_text(self.sources) for d in self.diagnostics)


def check_source(source: str, file: str = "<input>") -> tuple[CheckResult | None, list[Diagnostic]]:
    """Lex, parse, and statically check `source`. Never executes code."""
    try:
        _stream, program = parse(source, file)
        checked = check(program, source)
        return checked, []
    except GencaiError as exc:
        return None, exc.diagnostics


def run_source(source: str, file: str = "<input>", *, capture_stdout: bool = False) -> RunResult:
    """Compile and execute gencai source. Never leaks Python tracebacks (D-013, D-041)."""
    sources = {file: source}
    checked, diags = check_source(source, file)
    if diags or checked is None:
        return RunResult(ok=False, diagnostics=diags, sources=sources)

    py_ast = generate_python_ast(checked)
    code_obj = compile(py_ast, filename=file, mode="exec")
    env = make_runtime_env()

    buf = io.StringIO() if capture_stdout else None
    try:
        if buf is not None:
            with redirect_stdout(buf):
                exec(code_obj, env, env)
        else:
            exec(code_obj, env, env)
    except GencaiError as exc:
        return RunResult(
            ok=False,
            stdout=buf.getvalue() if buf is not None else "",
            diagnostics=exc.diagnostics,
            sources=sources,
        )
    except Exception as exc:
        diag = map_python_exception(exc, file)
        return RunResult(
            ok=False,
            stdout=buf.getvalue() if buf is not None else "",
            diagnostics=[diag],
            sources=sources,
        )

    return RunResult(
        ok=True,
        stdout=buf.getvalue() if buf is not None else "",
        diagnostics=[],
        sources=sources,
    )


def read_source_file(path: str | Path) -> tuple[str, str] | Diagnostic:
    p = Path(path)
    if not p.exists():
        return Diagnostic(
            code="E006",
            message=f"Could not find file `{path}`.",
            spans=[],
            notes=["Check the file path and make sure it ends with `.gai` (or the older `.exc`)."],
        )
    return str(path), p.read_text(encoding="utf-8")


def check_file(path: str | Path) -> RunResult:
    loaded = read_source_file(path)
    if isinstance(loaded, Diagnostic):
        return RunResult(ok=False, diagnostics=[loaded])
    file, src = loaded
    _checked, diags = check_source(src, file)
    return RunResult(ok=(len(diags) == 0), diagnostics=diags, sources={file: src})


def run_file(path: str | Path, *, capture_stdout: bool = False) -> RunResult:
    loaded = read_source_file(path)
    if isinstance(loaded, Diagnostic):
        return RunResult(ok=False, diagnostics=[loaded])
    file, src = loaded
    return run_source(src, file, capture_stdout=capture_stdout)
