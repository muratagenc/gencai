# Copyright 2026 Murat A. Genc. Apache-2.0.
"""D-017 gate: the toolchain imports only the Python 3.10 standard library."""
import ast
import sys
import unittest
from pathlib import Path

PKG = Path(__file__).resolve().parents[1] / "gencai"
# In sys.stdlib_module_names of newer Pythons but missing from 3.10.
NOT_IN_310 = {"tomllib", "_tomllib", "wsgiref.types"}


def imported_modules(path: Path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                yield node.lineno, a.name
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            yield node.lineno, node.module


class StdlibOnly(unittest.TestCase):
    def test_only_stdlib_imports(self):
        bad = []
        for f in sorted(PKG.rglob("*.py")):
            for line, mod in imported_modules(f):
                top = mod.split(".")[0]
                if top == "gencai" or top == "__future__":
                    continue
                if top not in sys.stdlib_module_names or top in NOT_IN_310 or mod in NOT_IN_310:
                    bad.append(f"{f.name}:{line} imports {mod}")
        self.assertEqual(bad, [], "non-stdlib or post-3.10 imports (D-017)")

    def test_gate_catches_sharedlib(self):
        tree_src = "from sharedlib.logs import Logger\nimport tomllib\n"
        mods = [n.module if isinstance(n, ast.ImportFrom) else n.names[0].name
                for n in ast.walk(ast.parse(tree_src)) if isinstance(n, (ast.Import, ast.ImportFrom))]
        flagged = [m for m in mods if m.split(".")[0] not in sys.stdlib_module_names
                   or m.split(".")[0] in NOT_IN_310]
        self.assertEqual(flagged, ["sharedlib.logs", "tomllib"])

    def test_public_docs_do_not_claim_sharedlib_imports(self):
        root = Path(__file__).resolve().parents[1]
        for name in ("README.md", "SPEC.md", "SCORECARD.md"):
            text = (root / name).read_text(encoding="utf-8")
            self.assertNotIn("Shared modules used:", text, f"stale sharedlib claim in {name}")
            self.assertNotIn("from sharedlib", text, f"sharedlib import in {name}")
            self.assertNotIn("import sharedlib", text, f"sharedlib import in {name}")
            self.assertNotIn("sharedlib/claude_cli", text, f"stale sharedlib/claude_cli in {name}")

    def test_python_310_syntax_compatibility(self):
        root = Path(__file__).resolve().parents[1]
        targets = [*sorted(PKG.rglob("*.py")), *sorted((root / "tests").rglob("*.py")), *sorted((root / "excession").rglob("*.py")), root / "bin" / "gencai", root / "exc"]  # rename-compat
        for path in targets:
            src = path.read_text(encoding="utf-8")
            ast.parse(src, filename=str(path), feature_version=(3, 10))


if __name__ == "__main__":
    unittest.main()
