# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Static checker and intra-file monomorphic inference for gencai 0.1 (D-036, D-040).

All level-0 diagnostic messages avoid level-1+ vocabulary (SPEC §7: no "type",
"annotation", "generic", "borrow", "lifetime", "effect", or "pointer").
"""
from __future__ import annotations

from dataclasses import dataclass, field

from gencai.ast_nodes import (
    AssignStmt,
    BinaryOp,
    BoolLit,
    CallArg,
    CallExpr,
    Expr,
    ExprStmt,
    FieldExpr,
    FloatLit,
    FnDecl,
    ForStmt,
    Ident,
    IfStmt,
    IndexExpr,
    IntLit,
    LetStmt,
    ListLit,
    MoneyLit,
    PercentOf,
    Program,
    RangeExpr,
    RecordDecl,
    ReturnStmt,
    Stmt,
    StrLit,
    TrailingIfStmt,
    TypeRef,
    UnaryOp,
    UnitLit,
    UsePythonStmt,
    WhileStmt,
)
from gencai.diagnostics import (
    Diagnostic,
    GencaiError,
    Fix,
    Span,
    TextEdit,
    suggest_similar,
)
from gencai.money import CURRENCY_NAME


# ---------- Internal type representation ----------

@dataclass(frozen=True)
class Ty:
    kind: str  # Int|Float|Bool|Str|Void|Any|Unknown|Money|Qty|List|Range|Record
    arg: str = ""
    elem: Ty | None = None

    def label(self) -> str:
        """Plain-English Level-0 name (never uses forbidden Level-1+ words)."""
        if self.kind == "Int":
            return "a whole number"
        if self.kind == "Float":
            return "a decimal number"
        if self.kind == "Bool":
            return "`true` or `false`"
        if self.kind == "Str":
            return "text"
        if self.kind == "Void":
            return "nothing"
        if self.kind == "Any":
            return "a Python value"
        if self.kind == "Money":
            return CURRENCY_NAME.get(self.arg, self.arg)
        if self.kind == "Qty":
            return self.arg
        if self.kind == "List":
            return "a list"
        if self.kind == "Range":
            return "a range"
        if self.kind == "Record":
            return f"`{self.arg}`"
        return "an unknown value"

    def spec_name(self) -> str:
        """gencai syntax name for fixes/annotations (e.g. Int, List[Str], Money[USD])."""
        if self.kind == "Money":
            return f"Money[{self.arg}]"
        if self.kind == "Qty":
            return f"Qty[{self.arg}]"
        if self.kind == "List":
            inner = self.elem.spec_name() if self.elem else "Int"
            return f"List[{inner}]"
        if self.kind == "Record":
            return self.arg
        return self.kind

    def runtime_spec(self) -> str:
        """Structured runtime descriptor for D-009 transient `Any` checks."""
        if self.kind == "Money":
            return f"Money[{self.arg}]"
        if self.kind == "Qty":
            return f"Qty[{self.arg}]"
        if self.kind == "List":
            inner = self.elem.runtime_spec() if self.elem else "Unknown"
            return f"List[{inner}]"
        if self.kind == "Record":
            return f"Record:{self.arg}"
        return self.kind


TY_INT = Ty("Int")
TY_FLOAT = Ty("Float")
TY_BOOL = Ty("Bool")
TY_STR = Ty("Str")
TY_VOID = Ty("Void")
TY_ANY = Ty("Any")
TY_UNKNOWN = Ty("Unknown")
TY_RANGE = Ty("Range")


def ty_money(currency: str = "USD") -> Ty:
    return Ty("Money", arg=currency)


def ty_qty(unit: str) -> Ty:
    return Ty("Qty", arg=unit)


def ty_list(elem: Ty) -> Ty:
    return Ty("List", elem=elem)


def ty_record(name: str) -> Ty:
    return Ty("Record", arg=name)


def types_compatible(expected: Ty, actual: Ty) -> bool:
    if expected.kind in ("Any", "Unknown") or actual.kind in ("Any", "Unknown"):
        return True
    if expected.kind != actual.kind:
        return False
    if expected.kind in ("Money", "Qty", "Record"):
        return expected.arg == actual.arg
    if expected.kind == "List":
        if expected.elem is None or actual.elem is None:
            return True
        return types_compatible(expected.elem, actual.elem)
    return True


def merge_types(a: Ty, b: Ty) -> Ty | None:
    """Unify two types if compatible, refining Unknown elements in Lists."""
    if a.kind == "Unknown":
        return b
    if b.kind == "Unknown":
        return a
    if a.kind == "Any" or b.kind == "Any":
        return b if a.kind == "Any" else a
    if a.kind != b.kind:
        return None
    if a.kind in ("Money", "Qty", "Record"):
        return a if a.arg == b.arg else None
    if a.kind == "List":
        if a.elem is None or a.elem.kind == "Unknown":
            return b
        if b.elem is None or b.elem.kind == "Unknown":
            return a
        merged = merge_types(a.elem, b.elem)
        return ty_list(merged) if merged is not None else None
    return a


@dataclass
class Binding:
    name: str
    ty: Ty
    mutable: bool
    decl_span: Span
    kw_span: Span | None = None  # exact span of `let` keyword for E011 fix


@dataclass
class RecordInfo:
    name: str
    fields: dict[str, Ty]
    field_order: list[str]
    decl_span: Span


@dataclass
class FnInfo:
    decl: FnDecl
    param_types: list[Ty | None]
    return_type: Ty | None
    body_checked: bool = False
    checking: bool = False


@dataclass
class CheckResult:
    program: Program
    expr_types: dict[int, Ty]      # id(expr) -> Ty
    records: dict[str, RecordInfo]
    functions: dict[str, FnInfo]
    stmt_types: dict[int, Ty] = field(default_factory=dict)  # id(LetStmt|AssignStmt) -> expected Ty


BUILTIN_FNS: frozenset[str] = frozenset({"print", "abs", "min", "max", "average"})

STR_METHODS: dict[str, tuple[list[Ty], Ty]] = {
    "length": ([], TY_INT),
    "is_empty": ([], TY_BOOL),
    "upper": ([], TY_STR),
    "lower": ([], TY_STR),
    "trim": ([], TY_STR),
    "contains": ([TY_STR], TY_BOOL),
    "split": ([TY_STR], ty_list(TY_STR)),
}

LIST_METHOD_NAMES: tuple[str, ...] = ("length", "is_empty", "append", "pop", "contains")


class Checker:
    def __init__(self, program: Program, source: str) -> None:
        self.program = program
        self.file = program.file
        self.source = source
        self.errors: list[Diagnostic] = []
        self.records: dict[str, RecordInfo] = {}
        self.functions: dict[str, FnInfo] = {}
        self.scopes: list[dict[str, Binding]] = [{}]
        self.expr_types: dict[int, Ty] = {}
        self.stmt_types: dict[int, Ty] = {}
        self.current_fn: FnInfo | None = None
        self.current_returns: list[tuple[Ty, Span]] = []
        self.fn_referenced_globals: set[str] = set()

    def _error(
        self,
        code: str,
        message: str,
        span: Span,
        notes: list[str] | None = None,
        fixes: list[Fix] | None = None,
    ) -> None:
        self.errors.append(Diagnostic(
            code=code,
            message=message,
            spans=[span],
            notes=notes or [],
            fixes=fixes or [],
        ))

    def _source_slice(self, span: Span) -> str:
        lines = self.source.splitlines(keepends=True)
        if not lines:
            return ""
        if span.line == span.end_line and 1 <= span.line <= len(lines):
            ln = lines[span.line - 1].rstrip("\r\n")
            return ln[max(0, span.col - 1):max(0, span.end_col - 1)]
        return ""

    def _lookup(self, name: str) -> Binding | None:
        for idx in range(len(self.scopes) - 1, -1, -1):
            scope = self.scopes[idx]
            if name in scope:
                if idx == 0 and self.current_fn is not None:
                    self.fn_referenced_globals.add(name)
                return scope[name]
        return None

    def _all_visible_names(self) -> list[str]:
        names: set[str] = set(BUILTIN_FNS) | set(self.functions.keys()) | set(self.records.keys())
        for scope in self.scopes:
            names.update(scope.keys())
        return sorted(names)

    def _define(self, binding: Binding, *, is_param: bool = False) -> None:
        cur = self.scopes[-1]
        base = 1 if self.current_fn is not None else 0
        # D-042: forbid nested block shadowing within a function or at top level so Python scope matches exactly.
        shadowed = any(binding.name in scope for scope in self.scopes[base:])
        if shadowed:
            self._error(
                code="E016",
                message=f"`{binding.name}` is already defined in this scope.",
                span=binding.decl_span,
                notes=["Use a different name, or update an existing `var` without `let`/`var`."],
                fixes=[Fix(
                    title=f"Rename `{binding.name}`",
                    applicability="HasPlaceholders",
                    display=f"{binding.name}_2",
                )],
            )
        elif (
            self.current_fn is not None
            and not is_param
            and binding.name in self.scopes[0]
            and (binding.name in self.fn_referenced_globals or len(self.scopes) > 2)
        ):
            self._error(
                code="E016",
                message=f"`{binding.name}` is already defined at the top level of this file; choose a different name here.",
                span=binding.decl_span,
                notes=["Reusing a top-level name inside a block or after reading it can be ambiguous."],
                fixes=[Fix(
                    title=f"Rename `{binding.name}`",
                    applicability="HasPlaceholders",
                    display=f"{binding.name}_local",
                )],
            )
        cur[binding.name] = binding

    def _resolve_type_ref(self, tref: TypeRef) -> Ty:
        nm = tref.name
        if nm == "Int":
            return TY_INT
        if nm == "Float":
            return TY_FLOAT
        if nm == "Bool":
            return TY_BOOL
        if nm == "Str":
            return TY_STR
        if nm == "Any":
            return TY_ANY
        if nm == "List":
            if len(tref.args) == 1:
                return ty_list(self._resolve_type_ref(tref.args[0]))
            return ty_list(TY_UNKNOWN)
        if nm == "Money":
            cur = tref.args[0].name if tref.args else "USD"
            return ty_money(cur)
        if nm == "Qty":
            unit = tref.args[0].name if tref.args else "shares"
            return ty_qty(unit)
        if nm == "Duration":
            unit = tref.args[0].name if tref.args else "days"
            return ty_qty(unit)
        if nm in self.records:
            return ty_record(nm)
        candidates = ["Int", "Float", "Bool", "Str", "List", "Money", "Qty", "Duration", *self.records.keys()]
        sug = suggest_similar(nm, candidates)
        msg = f"Unknown value kind `{nm}`."
        fixes: list[Fix] = []
        if sug:
            msg += f" Did you mean `{sug}`?"
            fixes.append(Fix(
                title=f"Replace `{nm}` with `{sug}`",
                applicability="MachineApplicable",
                edits=[TextEdit(self.file, tref.span.line, tref.span.col, tref.span.end_line, tref.span.end_col, sug)],
                display=sug,
            ))
        self._error("E010", msg, tref.span, fixes=fixes)
        return TY_UNKNOWN

    def check(self) -> CheckResult:
        # Pass 1a: collect record names so self-referencing/cross-referencing fields resolve cleanly.
        for stmt in self.program.stmts:
            if isinstance(stmt, RecordDecl):
                if stmt.name in self.records:
                    self._error("E016", f"Record `{stmt.name}` is already defined.", stmt.span)
                else:
                    self.records[stmt.name] = RecordInfo(
                        name=stmt.name,
                        fields={},
                        field_order=[],
                        decl_span=stmt.span,
                    )

        # Pass 1b: resolve record fields and register top-level functions (for forward calls, D-040).
        for stmt in self.program.stmts:
            if isinstance(stmt, RecordDecl):
                info = self.records[stmt.name]
                for f in stmt.fields:
                    if f.name in info.fields:
                        self._error("E016", f"Duplicate field `{f.name}` in record `{stmt.name}`.", f.span)
                    info.fields[f.name] = self._resolve_type_ref(f.type_ref)
                    info.field_order.append(f.name)
            elif isinstance(stmt, FnDecl):
                if stmt.name in self.functions:
                    self._error("E016", f"Function `{stmt.name}` is already defined.", stmt.span)
                    continue
                ptypes = [self._resolve_type_ref(p.type_ref) if p.type_ref else None for p in stmt.params]
                rtype = self._resolve_type_ref(stmt.return_type) if stmt.return_type else None
                self.functions[stmt.name] = FnInfo(decl=stmt, param_types=ptypes, return_type=rtype)

        # Pass 2: check top-level statements (skipping FnDecl and RecordDecl).
        for stmt in self.program.stmts:
            if isinstance(stmt, (FnDecl, RecordDecl)):
                continue
            self._check_stmt(stmt)

        # Pass 3: check all functions that weren't checked via a call site (D-040).
        for fn in self.functions.values():
            if not fn.body_checked:
                self._check_fn_body(fn, require_concrete_params=True)

        if self.errors:
            raise GencaiError(self.errors)

        return CheckResult(
            program=self.program,
            expr_types=self.expr_types,
            records=self.records,
            functions=self.functions,
            stmt_types=self.stmt_types,
        )

    @staticmethod
    def _block_definitely_returns(stmts: list[Stmt]) -> bool:
        for st in stmts:
            if isinstance(st, ReturnStmt):
                return True
            if isinstance(st, IfStmt) and st.else_body:
                if (
                    all(Checker._block_definitely_returns(br.body) for br in st.branches)
                    and Checker._block_definitely_returns(st.else_body)
                ):
                    return True
        return False

    def _check_fn_body(self, fn: FnInfo, *, require_concrete_params: bool) -> Ty:
        if fn.checking:
            return fn.return_type or TY_UNKNOWN
        fn.checking = True

        missing_params = [p for p, pt in zip(fn.decl.params, fn.param_types) if pt is None]
        if missing_params and require_concrete_params:
            names = ", ".join(f"`{p.name}`" for p in missing_params)
            sig_parts = []
            for p, pt in zip(fn.decl.params, fn.param_types):
                sig_parts.append(f"{p.name}: {pt.spec_name() if pt else 'Int'}")
            fixed_sig = f"fn {fn.decl.name}({', '.join(sig_parts)})"
            self._error(
                code="E022",
                message=f"Could not figure out what kind of value {names} in `{fn.decl.name}` holds because `{fn.decl.name}` is never called.",
                span=missing_params[0].span,
                notes=[f"Call `{fn.decl.name}` somewhere in this file, or write `: Int` / `: Float` / `: Str` next to the parameter."],
                fixes=[Fix(
                    title=f"Specify parameter kinds on `{fn.decl.name}`",
                    applicability="HasPlaceholders",
                    display=fixed_sig,
                )],
            )
            fn.body_checked = True
            fn.checking = False
            return fn.return_type or TY_UNKNOWN

        saved_fn = self.current_fn
        saved_returns = self.current_returns
        saved_ref_globals = self.fn_referenced_globals
        self.current_fn = fn
        self.current_returns = []
        self.fn_referenced_globals = set()

        # New lexical scope on top of module globals.
        saved_scopes = self.scopes
        self.scopes = [saved_scopes[0], {}]
        for p, pt in zip(fn.decl.params, fn.param_types):
            self._define(
                Binding(
                    name=p.name,
                    ty=pt if pt is not None else TY_UNKNOWN,
                    mutable=False,
                    decl_span=p.span,
                ),
                is_param=True,
            )

        for st in fn.decl.body:
            self._check_stmt(st)

        # Infer return type from return statements.
        inferred_ret: Ty = TY_VOID
        if self.current_returns:
            inferred_ret = self.current_returns[0][0]
            for rty, rspan in self.current_returns[1:]:
                merged = merge_types(inferred_ret, rty)
                if merged is None:
                    self._error(
                        code="E023",
                        message=f"`{fn.decl.name}` returns {rty.label()}, which does not match its earlier return of {inferred_ret.label()}.",
                        span=rspan,
                        fixes=[Fix(title="Return the same kind of value from every branch", applicability="HasPlaceholders", display="return ...")],
                    )
                else:
                    inferred_ret = merged

        if fn.return_type is None:
            fn.return_type = inferred_ret
        else:
            for rty, rspan in self.current_returns:
                if not types_compatible(fn.return_type, rty):
                    self._error(
                        code="E023",
                        message=f"`{fn.decl.name}` returns {rty.label()}, but its header expects {fn.return_type.label()}.",
                        span=rspan,
                        fixes=[Fix(
                            title=f"Return {fn.return_type.label()}",
                            applicability="HasPlaceholders",
                            display=f"return ({fn.return_type.spec_name()})",
                        )],
                    )

        # D-006 ("No null") / D-042: every value-returning function must return on all control-flow paths.
        final_ret = fn.return_type or TY_VOID
        if final_ret.kind not in ("Void", "Unknown") and not self._block_definitely_returns(fn.decl.body):
            self._error(
                code="E023",
                message=f"`{fn.decl.name}` may finish without returning {final_ret.label()}.",
                span=fn.decl.span,
                notes=["Every path through a function that returns a value must end with `return`."],
                fixes=[Fix(
                    title=f"Add a `return` at the end of `{fn.decl.name}`",
                    applicability="HasPlaceholders",
                    display="return ...",
                )],
            )

        self.scopes = saved_scopes
        self.current_fn = saved_fn
        self.current_returns = saved_returns
        self.fn_referenced_globals = saved_ref_globals
        fn.body_checked = True
        fn.checking = False
        return fn.return_type or TY_VOID

    def _check_block(self, stmts: list[Stmt]) -> None:
        self.scopes.append({})
        for st in stmts:
            self._check_stmt(st)
        self.scopes.pop()

    def _check_condition(self, cond: Expr) -> None:
        cty = self._check_expr(cond)
        if cty.kind in ("Bool", "Any", "Unknown"):
            return
        cond_src = self._source_slice(cond.span) or "value"
        if cty.kind == "List":
            fix_code = f"not {cond_src}.is_empty()"
            msg = f"An `if`/`while` condition must be `true` or `false`, not a list — write `{fix_code}`."
        elif cty.kind == "Str":
            fix_code = f"not {cond_src}.is_empty()"
            msg = f"An `if`/`while` condition must be `true` or `false`, not text — write `{fix_code}`."
        elif cty.kind == "Int":
            fix_code = f"{cond_src} != 0"
            msg = f"An `if`/`while` condition must be `true` or `false`, not a whole number — write `{fix_code}`."
        elif cty.kind == "Float":
            fix_code = f"{cond_src} != 0.0"
            msg = f"An `if`/`while` condition must be `true` or `false`, not a decimal number — write `{fix_code}`."
        else:
            fix_code = f"{cond_src} == ..."
            msg = f"An `if`/`while` condition must be `true` or `false`, not {cty.label()}."
        self._error(
            code="E020",
            message=msg,
            span=cond.span,
            notes=["gencai does not treat lists, numbers, or text as true/false automatically."],
            fixes=[Fix(
                title=f"Replace condition with `{fix_code}`",
                applicability="MachineApplicable" if cty.kind in ("List", "Str", "Int", "Float") else "HasPlaceholders",
                edits=[TextEdit(
                    self.file,
                    cond.span.line,
                    cond.span.col,
                    cond.span.end_line,
                    cond.span.end_col,
                    fix_code,
                )] if cty.kind in ("List", "Str", "Int", "Float") else [],
                display=fix_code,
            )],
        )

    def _check_stmt(self, stmt: Stmt) -> None:
        if isinstance(stmt, LetStmt):
            vty = self._check_expr(stmt.value)
            declared: Ty | None = self._resolve_type_ref(stmt.type_ref) if stmt.type_ref else None
            final_ty = vty
            if declared is not None:
                if not types_compatible(declared, vty):
                    self._error(
                        code="E023",
                        message=f"`{stmt.name}` expects {declared.label()}, but got {vty.label()}.",
                        span=stmt.value.span,
                        fixes=[Fix(
                            title=f"Provide {declared.label()}",
                            applicability="HasPlaceholders",
                            display=f"{'var' if stmt.mutable else 'let'} {stmt.name}: {declared.spec_name()} = ...",
                        )],
                    )
                final_ty = declared
                self.stmt_types[id(stmt)] = declared
            kw_len = 3  # len("let") == len("var") == 3
            kw_span = Span(
                self.file,
                stmt.span.line,
                stmt.span.col,
                stmt.span.line,
                stmt.span.col + kw_len,
            )
            self._define(Binding(
                name=stmt.name,
                ty=final_ty,
                mutable=stmt.mutable,
                decl_span=stmt.span,
                kw_span=kw_span,
            ))
            return

        if isinstance(stmt, AssignStmt):
            self._check_assign(stmt)
            return

        if isinstance(stmt, ReturnStmt):
            if self.current_fn is None:
                self._error(
                    code="E016",
                    message="`return` can only be used inside a function (`fn`).",
                    span=stmt.span,
                    fixes=[Fix(title="Move `return` inside a `fn` block", applicability="HasPlaceholders", display="fn f()\\n    return ...")],
                )
                if stmt.value is not None:
                    self._check_expr(stmt.value)
                return
            rty = self._check_expr(stmt.value) if stmt.value is not None else TY_VOID
            self.current_returns.append((rty, stmt.span))
            return

        if isinstance(stmt, UsePythonStmt):
            self._define(Binding(
                name=stmt.alias,
                ty=TY_ANY,
                mutable=False,
                decl_span=stmt.span,
            ))
            return

        if isinstance(stmt, ExprStmt):
            self._check_expr(stmt.expr)
            return

        if isinstance(stmt, TrailingIfStmt):
            self._check_condition(stmt.condition)
            self._check_stmt(stmt.body)
            return

        if isinstance(stmt, IfStmt):
            for br in stmt.branches:
                self._check_condition(br.condition)
                self._check_block(br.body)
            if stmt.else_body:
                self._check_block(stmt.else_body)
            return

        if isinstance(stmt, WhileStmt):
            self._check_condition(stmt.condition)
            self._check_block(stmt.body)
            return

        if isinstance(stmt, ForStmt):
            it_ty = self._check_expr(stmt.iterable)
            if it_ty.kind == "Range":
                elem_ty = TY_INT
            elif it_ty.kind == "List":
                elem_ty = it_ty.elem if it_ty.elem is not None else TY_UNKNOWN
            elif it_ty.kind in ("Any", "Unknown"):
                elem_ty = TY_ANY if it_ty.kind == "Any" else TY_UNKNOWN
            else:
                self._error(
                    code="E025",
                    message=f"Cannot loop over {it_ty.label()}; `for` expects a range like `1..10` or a list.",
                    span=stmt.iterable.span,
                    fixes=[Fix(title="Loop over a range or list", applicability="HasPlaceholders", display="for i in 1..10")],
                )
                elem_ty = TY_UNKNOWN
            self.scopes.append({})
            self._define(Binding(name=stmt.var_name, ty=elem_ty, mutable=False, decl_span=stmt.span))
            for st in stmt.body:
                self._check_stmt(st)
            self.scopes.pop()
            return

    def _root_binding(self, expr: Expr) -> Binding | None:
        cur = expr
        while isinstance(cur, (FieldExpr, IndexExpr)):
            cur = cur.target
        if isinstance(cur, Ident):
            return self._lookup(cur.name)
        return None

    def _check_assign(self, stmt: AssignStmt) -> None:
        if isinstance(stmt.target, Ident):
            name = stmt.target.name
            binding = self._lookup(name)
            if binding is None:
                # S-02 / E012: assignment to undeclared name.
                rhs_src = self._source_slice(stmt.value.span) or "..."
                self._check_expr(stmt.value)
                self._error(
                    code="E012",
                    message=f"`{name}` is used before it was made.",
                    span=stmt.target.span,
                    notes=["To make a new name, write `var` (it can change) or `let` (it stays fixed)."],
                    fixes=[Fix(
                        title=f"Create `{name}` with `var`",
                        applicability="MachineApplicable",
                        edits=[TextEdit(
                            self.file,
                            stmt.target.span.line,
                            stmt.target.span.col,
                            stmt.target.span.line,
                            stmt.target.span.col,
                            "var ",
                        )],
                        display=f"var {name} = {rhs_src}",
                    )],
                )
                return
            vty = self._check_expr(stmt.value)
            if not binding.mutable:
                edits: list[TextEdit] = []
                if binding.kw_span is not None:
                    edits.append(TextEdit(
                        self.file,
                        binding.kw_span.line,
                        binding.kw_span.col,
                        binding.kw_span.end_line,
                        binding.kw_span.end_col,
                        "var",
                    ))
                self._error(
                    code="E011",
                    message=f"Cannot change `{name}` because it was made with `let` (use `var` to allow changes).",
                    span=stmt.span,
                    notes=["`let` keeps a name fixed; `var` lets you update it later."],
                    fixes=[Fix(
                        title=f"Change `let {name}` to `var {name}`",
                        applicability="MachineApplicable" if edits else "HasPlaceholders",
                        edits=edits,
                        display=f"var {name} = ...",
                    )],
                )
                return
            merged = merge_types(binding.ty, vty)
            if merged is None:
                self._error(
                    code="E023",
                    message=f"Cannot store {vty.label()} in `{name}`, which holds {binding.ty.label()}.",
                    span=stmt.value.span,
                    fixes=[Fix(title=f"Assign {binding.ty.label()}", applicability="HasPlaceholders", display=f"{name} = ...")],
                )
            else:
                binding.ty = merged
            self.stmt_types[id(stmt)] = binding.ty
            return

        # Field or index assignment (`b.v = 9`, `xs[0] = 5`)
        target_ty = self._check_expr(stmt.target)
        vty = self._check_expr(stmt.value)
        root = self._root_binding(stmt.target)
        if root is not None and not root.mutable:
            edits = []
            if root.kw_span is not None:
                edits.append(TextEdit(
                    self.file,
                    root.kw_span.line,
                    root.kw_span.col,
                    root.kw_span.end_line,
                    root.kw_span.end_col,
                    "var",
                ))
            self._error(
                code="E011",
                message=f"Cannot change `{root.name}` because it was made with `let` (use `var` to allow changes).",
                span=stmt.span,
                notes=["In gencai, `let` protects lists and records from in-place changes too."],
                fixes=[Fix(
                    title=f"Change `let {root.name}` to `var {root.name}`",
                    applicability="MachineApplicable" if edits else "HasPlaceholders",
                    edits=edits,
                    display=f"var {root.name} = ...",
                )],
            )
            return
        if not types_compatible(target_ty, vty):
            self._error(
                code="E023",
                message=f"Cannot store {vty.label()} here; expected {target_ty.label()}.",
                span=stmt.value.span,
                fixes=[Fix(title=f"Use {target_ty.label()}", applicability="HasPlaceholders", display="...")],
            )
        self.stmt_types[id(stmt)] = target_ty

    def _check_expr(self, expr: Expr) -> Ty:
        ty = self._infer_expr(expr)
        self.expr_types[id(expr)] = ty
        return ty

    def _infer_expr(self, expr: Expr) -> Ty:
        if isinstance(expr, IntLit):
            return TY_INT
        if isinstance(expr, FloatLit):
            return TY_FLOAT
        if isinstance(expr, BoolLit):
            return TY_BOOL
        if isinstance(expr, MoneyLit):
            return ty_money(expr.currency)
        if isinstance(expr, UnitLit):
            return ty_qty(expr.unit)
        if isinstance(expr, StrLit):
            for part in expr.parts:
                if isinstance(part, Expr):
                    self._check_expr(part)
            return TY_STR

        if isinstance(expr, Ident):
            b = self._lookup(expr.name)
            if b is not None:
                return b.ty
            if expr.name in BUILTIN_FNS or expr.name in self.functions or expr.name in self.records:
                return TY_UNKNOWN
            sug = suggest_similar(expr.name, self._all_visible_names())
            if sug:
                self._error(
                    code="E010",
                    message=f"Unknown name `{expr.name}`. Did you mean `{sug}`?",
                    span=expr.span,
                    notes=[f"There is no `{expr.name}` in scope, but `{sug}` is defined."],
                    fixes=[Fix(
                        title=f"Replace `{expr.name}` with `{sug}`",
                        applicability="MachineApplicable",
                        edits=[TextEdit(
                            self.file,
                            expr.span.line,
                            expr.span.col,
                            expr.span.end_line,
                            expr.span.end_col,
                            sug,
                        )],
                        display=sug,
                    )],
                )
            else:
                self._error(
                    code="E010",
                    message=f"Unknown name `{expr.name}`.",
                    span=expr.span,
                    notes=[f"Define `{expr.name}` first with `let` (fixed) or `var` (changeable)."],
                    fixes=[Fix(
                        title=f"Define `{expr.name}` before using it",
                        applicability="HasPlaceholders",
                        display=f"let {expr.name} = ...",
                    )],
                )
            return TY_UNKNOWN

        if isinstance(expr, ListLit):
            elem_ty = TY_UNKNOWN
            for item in expr.items:
                ity = self._check_expr(item)
                merged = merge_types(elem_ty, ity)
                if merged is None:
                    self._error(
                        code="E023",
                        message=f"List item is {ity.label()}, which does not match earlier items ({elem_ty.label()}).",
                        span=item.span,
                        fixes=[Fix(title="Keep all list items the same kind", applicability="HasPlaceholders", display="...")],
                    )
                else:
                    elem_ty = merged
            return ty_list(elem_ty)

        if isinstance(expr, UnaryOp):
            oty = self._check_expr(expr.operand)
            if expr.op == "not":
                if oty.kind not in ("Bool", "Any", "Unknown"):
                    self._error(
                        code="E020",
                        message=f"`not` expects `true` or `false`, not {oty.label()}.",
                        span=expr.operand.span,
                        fixes=[Fix(title="Use a `true`/`false` check after `not`", applicability="HasPlaceholders", display="not (x == 0)")],
                    )
                return TY_BOOL
            if expr.op == "-":
                if oty.kind in ("Int", "Float", "Money", "Qty", "Any", "Unknown"):
                    return oty
                self._error(
                    code="E023",
                    message=f"Cannot negate {oty.label()}.",
                    span=expr.span,
                )
                return TY_UNKNOWN

        if isinstance(expr, PercentOf):
            tty = self._check_expr(expr.target)
            if tty.kind in ("Money", "Qty", "Any", "Unknown"):
                return tty
            if tty.kind in ("Int", "Float"):
                return TY_FLOAT
            self._error(
                code="E040",
                message=f"Cannot take a percentage of {tty.label()}; `% of` works on dollars, units, or numbers.",
                span=expr.span,
                fixes=[Fix(title="Apply `% of` to dollars or a number", applicability="HasPlaceholders", display="5% of $200")],
            )
            return TY_UNKNOWN

        if isinstance(expr, RangeExpr):
            sty = self._check_expr(expr.start)
            ety = self._check_expr(expr.end)
            if sty.kind not in ("Int", "Any", "Unknown") or ety.kind not in ("Int", "Any", "Unknown"):
                self._error(
                    code="E025",
                    message=f"Range endpoints must be whole numbers, not {sty.label()} and {ety.label()}.",
                    span=expr.span,
                    fixes=[Fix(title="Use whole numbers on both sides of `..`", applicability="HasPlaceholders", display="1..10")],
                )
            return TY_RANGE

        if isinstance(expr, BinaryOp):
            return self._check_binary(expr)

        if isinstance(expr, IndexExpr):
            tty = self._check_expr(expr.target)
            ity = self._check_expr(expr.index)
            if ity.kind not in ("Int", "Any", "Unknown"):
                self._error(
                    code="E023",
                    message=f"List index must be a whole number, not {ity.label()}.",
                    span=expr.index.span,
                    fixes=[Fix(title="Use a whole-number index", applicability="HasPlaceholders", display="items[0]")],
                )
            if tty.kind == "List":
                return tty.elem if tty.elem is not None else TY_UNKNOWN
            if tty.kind == "Str":
                return TY_STR
            if tty.kind in ("Any", "Unknown"):
                return TY_ANY if tty.kind == "Any" else TY_UNKNOWN
            self._error(
                code="E023",
                message=f"Cannot index into {tty.label()} with `[...]`.",
                span=expr.span,
            )
            return TY_UNKNOWN

        if isinstance(expr, FieldExpr):
            tty = self._check_expr(expr.target)
            if tty.kind in ("Any", "Unknown"):
                return TY_ANY if tty.kind == "Any" else TY_UNKNOWN
            if tty.kind == "Record":
                rec = self.records[tty.arg]
                if expr.field in rec.fields:
                    return rec.fields[expr.field]
                sug = suggest_similar(expr.field, rec.field_order)
                msg = f"Record `{rec.name}` has no field `{expr.field}`."
                fixes: list[Fix] = []
                if sug:
                    msg += f" Did you mean `{sug}`?"
                    fixes.append(Fix(
                        title=f"Replace `{expr.field}` with `{sug}`",
                        applicability="MachineApplicable",
                        edits=[TextEdit(
                            self.file,
                            expr.span.end_line,
                            expr.span.end_col - len(expr.field),
                            expr.span.end_line,
                            expr.span.end_col,
                            sug,
                        )],
                        display=sug,
                    ))
                self._error("E024", msg, expr.span, fixes=fixes)
                return TY_UNKNOWN
            self._error(
                code="E024",
                message=f"{tty.label().capitalize()} has no field `{expr.field}`.",
                span=expr.span,
            )
            return TY_UNKNOWN

        if isinstance(expr, CallExpr):
            return self._check_call(expr)

        return TY_UNKNOWN

    def _check_binary(self, expr: BinaryOp) -> Ty:
        op = expr.op
        lty = self._check_expr(expr.left)
        rty = self._check_expr(expr.right)

        if op in ("and", "or"):
            for side, sty in ((expr.left, lty), (expr.right, rty)):
                if sty.kind not in ("Bool", "Any", "Unknown"):
                    self._error(
                        code="E020",
                        message=f"`{op}` expects `true` or `false`, not {sty.label()}.",
                        span=side.span,
                        fixes=[Fix(title="Compare values explicitly", applicability="HasPlaceholders", display="x != 0")],
                    )
            return TY_BOOL

        if op in ("==", "!=", "<", "<=", ">", ">="):
            if lty.kind == "Money" and rty.kind == "Money" and lty.arg != rty.arg:
                self._error(
                    code="E041",
                    message=f"Cannot compare {lty.label()} ({lty.arg}) with {rty.label()} ({rty.arg}).",
                    span=expr.span,
                    fixes=[Fix(title="Compare amounts in the same currency", applicability="HasPlaceholders", display="$10 < $20")],
                )
                return TY_BOOL
            if (lty.kind in ("Money", "Qty") or rty.kind in ("Money", "Qty")) and not types_compatible(lty, rty):
                self._error(
                    code="E040",
                    message=f"Cannot compare {lty.label()} with {rty.label()}.",
                    span=expr.span,
                    fixes=[Fix(title="Compare matching units", applicability="HasPlaceholders", display="price < limit")],
                )
                return TY_BOOL
            if not types_compatible(lty, rty):
                self._error(
                    code="E023",
                    message=f"Cannot compare {lty.label()} with {rty.label()}.",
                    span=expr.span,
                )
            return TY_BOOL

        # Any/Unknown short-circuit
        if lty.kind == "Unknown" or rty.kind == "Unknown":
            return TY_UNKNOWN
        if lty.kind == "Any" or rty.kind == "Any":
            return TY_ANY

        # Addition and subtraction
        if op in ("+", "-"):
            if op == "+" and lty.kind == "Str" and rty.kind == "Str":
                return TY_STR
            if op == "+" and (lty.kind == "Str" or rty.kind == "Str"):
                other = rty if lty.kind == "Str" else lty
                fix_code = self._build_interp_fix(expr)
                self._error(
                    code="E021",
                    message=f"Cannot add text and {other.label()} with `+`; put the value inside `{{...}}` instead.",
                    span=expr.span,
                    notes=['Use string interpolation like `"a{3}"` or `"count: {n}"`.'],
                    fixes=[Fix(
                        title=f"Use string interpolation `{fix_code}`",
                        applicability="MachineApplicable",
                        edits=[TextEdit(
                            self.file,
                            expr.span.line,
                            expr.span.col,
                            expr.span.end_line,
                            expr.span.end_col,
                            fix_code,
                        )],
                        display=fix_code,
                    )],
                )
                return TY_STR
            if lty.kind == "Money" and rty.kind == "Money":
                if lty.arg != rty.arg:
                    self._error(
                        code="E041",
                        message=f"Cannot combine {lty.label()} ({lty.arg}) and {rty.label()} ({rty.arg}).",
                        span=expr.span,
                        fixes=[Fix(title="Use the same currency on both sides", applicability="HasPlaceholders", display="$10 + $5")],
                    )
                    return lty
                return lty
            if lty.kind == "Qty" and rty.kind == "Qty":
                if lty.arg != rty.arg:
                    self._error(
                        code="E040",
                        message=f"Cannot combine {lty.label()} and {rty.label()} with `{op}`.",
                        span=expr.span,
                        fixes=[Fix(title="Use matching units on both sides", applicability="HasPlaceholders", display=f"3 {lty.arg} + 2 {lty.arg}")],
                    )
                    return lty
                return lty
            if lty.kind in ("Money", "Qty") or rty.kind in ("Money", "Qty"):
                self._error(
                    code="E040",
                    message=f"Cannot combine {lty.label()} and {rty.label()} with `{op}`.",
                    span=expr.span,
                    notes=["Convert or multiply to matching units (such as dollars + dollars) before adding."],
                    fixes=[Fix(
                        title="Keep matching units on both sides of `+`",
                        applicability="HasPlaceholders",
                        display="cash + price * 3",
                    )],
                )
                return TY_UNKNOWN
            if lty.kind == "Int" and rty.kind == "Int":
                return TY_INT
            if lty.kind == "Float" and rty.kind == "Float":
                return TY_FLOAT
            self._error(
                code="E023",
                message=f"Cannot apply `{op}` to {lty.label()} and {rty.label()}.",
                span=expr.span,
                fixes=[Fix(title="Use matching numeric values on both sides", applicability="HasPlaceholders", display="1.0 + 2.0")],
            )
            return TY_UNKNOWN

        # Multiplication
        if op == "*":
            if lty.kind == "Money" and rty.kind in ("Int", "Float"):
                return lty
            if rty.kind == "Money" and lty.kind in ("Int", "Float"):
                return rty
            if lty.kind == "Qty" and rty.kind in ("Int", "Float"):
                return lty
            if rty.kind == "Qty" and lty.kind in ("Int", "Float"):
                return rty
            if lty.kind == "Int" and rty.kind == "Int":
                return TY_INT
            if lty.kind == "Float" and rty.kind == "Float":
                return TY_FLOAT
            if lty.kind in ("Money", "Qty") or rty.kind in ("Money", "Qty"):
                self._error(
                    code="E040",
                    message=f"Cannot multiply {lty.label()} by {rty.label()}.",
                    span=expr.span,
                    fixes=[Fix(title="Multiply money or units by a plain number", applicability="HasPlaceholders", display="price * 3")],
                )
                return TY_UNKNOWN
            self._error(
                code="E023",
                message=f"Cannot multiply {lty.label()} by {rty.label()}.",
                span=expr.span,
            )
            return TY_UNKNOWN

        # Division `/`
        if op == "/":
            if lty.kind == "Money" and rty.kind == "Int":
                self._error(
                    code="E042",
                    message="Cannot divide money directly by a whole number because cents can be lost.",
                    span=expr.span,
                    notes=["Use a percentage like `50% of $1.00`, or explicit `split` (0.2)."],
                    fixes=[Fix(title="Use a percentage instead", applicability="HasPlaceholders", display="50% of $1.00")],
                )
                return TY_UNKNOWN
            if (lty.kind == "Int" and rty.kind == "Int") or (lty.kind == "Float" and rty.kind == "Float"):
                if isinstance(expr.right, IntLit) and expr.right.value == 0:
                    self._check_zero_div(expr.right.span, "/")
                elif isinstance(expr.right, FloatLit) and expr.right.value == 0.0:
                    self._check_zero_div(expr.right.span, "/")
                return TY_FLOAT
            self._error(
                code="E023",
                message=f"Cannot divide {lty.label()} by {rty.label()}.",
                span=expr.span,
            )
            return TY_UNKNOWN

        # Integer floor division and modulo (`div`, `mod`)
        if op in ("div", "mod"):
            if lty.kind == "Int" and rty.kind == "Int":
                if isinstance(expr.right, IntLit) and expr.right.value == 0:
                    self._check_zero_div(expr.right.span, op)
                return TY_INT
            self._error(
                code="E023",
                message=f"`{op}` works on whole numbers only, not {lty.label()} and {rty.label()}.",
                span=expr.span,
                fixes=[Fix(title=f"Use whole numbers with `{op}`", applicability="HasPlaceholders", display=f"7 {op} 2")],
            )
            return TY_UNKNOWN

        return TY_UNKNOWN

    def _check_zero_div(self, span: Span, op: str) -> None:
        self._error(
            code="E031",
            message=f"Cannot perform `{op}` with zero as the divisor.",
            span=span,
            notes=["Dividing or taking a remainder by zero has no answer."],
            fixes=[Fix(
                title="Guard against zero or use a non-zero divisor",
                applicability="HasPlaceholders",
                display="if d != 0",
            )],
        )

    def _build_interp_fix(self, expr: BinaryOp) -> str:
        l_src = self._source_slice(expr.left.span)
        r_src = self._source_slice(expr.right.span)
        if isinstance(expr.left, StrLit) and l_src.startswith('"') and l_src.endswith('"'):
            return f'{l_src[:-1]}{{{r_src}}}"'
        if isinstance(expr.right, StrLit) and r_src.startswith('"') and r_src.endswith('"'):
            return f'"{{{l_src}}}{r_src[1:]}'
        return f'"{{{l_src}}}{{{r_src}}}"'

    def _check_call(self, expr: CallExpr) -> Ty:
        # Method call: `obj.method(args)`
        if isinstance(expr.callee, FieldExpr):
            return self._check_method_call(expr, expr.callee)

        # Direct named call: builtin, user function, or record constructor
        if isinstance(expr.callee, Ident):
            name = expr.callee.name

            if name == "print":
                for arg in expr.args:
                    self._check_expr(arg.value)
                return TY_VOID

            if name == "abs":
                self._check_arity(name, 1, expr)
                if not expr.args:
                    return TY_UNKNOWN
                aty = self._check_expr(expr.args[0].value)
                if aty.kind in ("Int", "Float", "Money", "Qty", "Any", "Unknown"):
                    return aty
                self._error("E023", f"`abs` expects a number, dollars, or a unit, not {aty.label()}.", expr.args[0].span)
                return TY_UNKNOWN

            if name in ("min", "max"):
                self._check_arity(name, 2, expr)
                if len(expr.args) < 2:
                    return TY_UNKNOWN
                t1 = self._check_expr(expr.args[0].value)
                t2 = self._check_expr(expr.args[1].value)
                merged = merge_types(t1, t2)
                if merged is None:
                    self._error("E023", f"`{name}` expects two matching values, not {t1.label()} and {t2.label()}.", expr.span)
                    return TY_UNKNOWN
                return merged

            if name == "average":
                self._check_arity(name, 1, expr)
                if not expr.args:
                    return TY_UNKNOWN
                lty = self._check_expr(expr.args[0].value)
                if lty.kind == "List" and lty.elem is not None:
                    if lty.elem.kind == "Money":
                        return lty.elem
                    if lty.elem.kind in ("Int", "Float", "Any", "Unknown"):
                        return TY_FLOAT
                if lty.kind == "Any":
                    return TY_ANY
                self._error("E023", f"`average` expects a list of numbers or dollars, not {lty.label()}.", expr.args[0].span)
                return TY_UNKNOWN

            # Record constructor: `Point(x: 3.0, y: 4.0)` or `Point(3.0, 4.0)`
            if name in self.records:
                return self._check_record_ctor(self.records[name], expr)

            # User-defined function
            if name in self.functions:
                return self._check_fn_call(self.functions[name], expr)

            # Unknown callable (might be a Python `Any` variable!)
            b = self._lookup(name)
            if b is not None and b.ty.kind == "Any":
                for arg in expr.args:
                    self._check_expr(arg.value)
                return TY_ANY

            # Unknown function name -> E010 with "did you mean"
            sug = suggest_similar(name, self._all_visible_names())
            msg = f"Unknown function `{name}`."
            fixes: list[Fix] = []
            if sug:
                msg += f" Did you mean `{sug}`?"
                fixes.append(Fix(
                    title=f"Replace `{name}` with `{sug}`",
                    applicability="MachineApplicable",
                    edits=[TextEdit(
                        self.file,
                        expr.callee.span.line,
                        expr.callee.span.col,
                        expr.callee.span.end_line,
                        expr.callee.span.end_col,
                        sug,
                    )],
                    display=sug,
                ))
            self._error("E010", msg, expr.callee.span, fixes=fixes)
            for arg in expr.args:
                self._check_expr(arg.value)
            return TY_UNKNOWN

        # Calling an arbitrary expression (e.g. Python interop `Any`)
        cty = self._check_expr(expr.callee)
        for arg in expr.args:
            self._check_expr(arg.value)
        if cty.kind in ("Any", "Unknown"):
            return TY_ANY if cty.kind == "Any" else TY_UNKNOWN
        self._error("E023", f"Cannot call {cty.label()} as a function.", expr.callee.span)
        return TY_UNKNOWN

    def _check_arity(self, name: str, expected: int, expr: CallExpr) -> bool:
        given = len(expr.args)
        if given == expected:
            return True
        noun = "argument" if expected == 1 else "arguments"
        fixes: list[Fix] = []
        if given > expected:
            # S-10: MachineApplicable edit dropping extra arguments.
            if expected == 0:
                start_sp = expr.args[0].span
                end_sp = expr.args[-1].span
                edits = [TextEdit(self.file, start_sp.line, start_sp.col, end_sp.end_line, end_sp.end_col, "")]
                display = f"{name}()"
            else:
                keep_end = expr.args[expected - 1].span
                drop_end = expr.args[-1].span
                edits = [TextEdit(self.file, keep_end.end_line, keep_end.end_col, drop_end.end_line, drop_end.end_col, "")]
                kept = ", ".join(self._source_slice(a.span) for a in expr.args[:expected])
                display = f"{name}({kept})"
            fixes.append(Fix(
                title=f"Drop the extra argument(s) so `{name}` receives {expected}",
                applicability="MachineApplicable",
                edits=edits,
                display=display,
            ))
        else:
            fixes.append(Fix(
                title=f"Pass {expected} {noun} to `{name}`",
                applicability="HasPlaceholders",
                display=f"{name}({', '.join(['...'] * expected)})",
            ))
        self._error(
            code="E015",
            message=f"`{name}` expects {expected} {noun}, but got {given}.",
            span=expr.span,
            fixes=fixes,
        )
        return False

    def _check_fn_call(self, fn: FnInfo, expr: CallExpr) -> Ty:
        param_names = [p.name for p in fn.decl.params]
        param_index = {nm: idx for idx, nm in enumerate(param_names)}
        has_named = any(a.name is not None for a in expr.args)

        if not has_named:
            ok_arity = self._check_arity(fn.decl.name, len(fn.decl.params), expr)
            arg_types = [self._check_expr(a.value) for a in expr.args]
            if not ok_arity:
                return fn.return_type or TY_UNKNOWN
            ordered_args: list[tuple[CallArg, Ty]] = list(zip(expr.args, arg_types))
        else:
            mapped: dict[int, tuple[CallArg, Ty]] = {}
            seen_named = False
            bad_call = False
            for idx, arg in enumerate(expr.args):
                aty = self._check_expr(arg.value)
                if arg.name is None:
                    if seen_named:
                        self._error(
                            code="E006",
                            message=f"Put unnamed arguments before named arguments when calling `{fn.decl.name}`.",
                            span=arg.span,
                            fixes=[Fix(title="Name this argument or move it first", applicability="HasPlaceholders", display="name: value")],
                        )
                        bad_call = True
                        continue
                    if idx >= len(param_names):
                        self._check_arity(fn.decl.name, len(param_names), expr)
                        bad_call = True
                        continue
                    mapped[idx] = (arg, aty)
                else:
                    seen_named = True
                    if arg.name not in param_index:
                        sug = suggest_similar(arg.name, param_names)
                        msg = f"`{fn.decl.name}` has no parameter named `{arg.name}`."
                        fixes: list[Fix] = []
                        if sug:
                            msg += f" Did you mean `{sug}`?"
                            fixes.append(Fix(
                                title=f"Replace `{arg.name}` with `{sug}`",
                                applicability="MachineApplicable",
                                edits=[TextEdit(
                                    self.file,
                                    arg.span.line,
                                    arg.span.col,
                                    arg.span.line,
                                    arg.span.col + len(arg.name),
                                    sug,
                                )],
                                display=f"{sug}: ...",
                            ))
                        self._error("E024", msg, arg.span, fixes=fixes)
                        bad_call = True
                        continue
                    pidx = param_index[arg.name]
                    if pidx in mapped:
                        self._error(
                            code="E015",
                            message=f"Parameter `{arg.name}` of `{fn.decl.name}` was passed more than once.",
                            span=arg.span,
                        )
                        bad_call = True
                        continue
                    mapped[pidx] = (arg, aty)

            for idx, pname in enumerate(param_names):
                if idx not in mapped:
                    self._error(
                        code="E015",
                        message=f"Missing argument `{pname}` when calling `{fn.decl.name}`.",
                        span=expr.span,
                        fixes=[Fix(title=f"Pass `{pname}: ...`", applicability="HasPlaceholders", display=f"{pname}: ...")],
                    )
                    bad_call = True
            if bad_call:
                return fn.return_type or TY_UNKNOWN
            ordered_args = [mapped[i] for i in range(len(param_names))]

        newly_bound = False
        for i, (param, (arg_node, aty)) in enumerate(zip(fn.decl.params, ordered_args)):
            existing = fn.param_types[i]
            if existing is None:
                if aty.kind != "Unknown":
                    fn.param_types[i] = aty
                    newly_bound = True
            else:
                merged = merge_types(existing, aty)
                if merged is None:
                    self._error(
                        code="E023",
                        message=(
                            f"`{fn.decl.name}` expects {existing.label()} for `{param.name}`, "
                            f"but got {aty.label()}."
                        ),
                        span=arg_node.span,
                        notes=[f"Earlier use of `{fn.decl.name}` fixed `{param.name}` to {existing.label()}."],
                        fixes=[Fix(
                            title=f"Pass {existing.label()} to `{fn.decl.name}`",
                            applicability="HasPlaceholders",
                            display=f"{fn.decl.name}(...)",
                        )],
                    )
                else:
                    fn.param_types[i] = merged

        if (newly_bound or not fn.body_checked) and all(pt is not None for pt in fn.param_types):
            return self._check_fn_body(fn, require_concrete_params=False)

        return fn.return_type or TY_UNKNOWN

    def _check_record_ctor(self, rec: RecordInfo, expr: CallExpr) -> Ty:
        provided: dict[str, tuple[CallArg, Ty]] = {}
        has_named = any(a.name is not None for a in expr.args)
        if has_named:
            for arg in expr.args:
                aty = self._check_expr(arg.value)
                if arg.name is None:
                    self._error("E006", f"Name every field when constructing `{rec.name}`, e.g. `{rec.field_order[0]}: ...`.", arg.span)
                    continue
                if arg.name not in rec.fields:
                    sug = suggest_similar(arg.name, rec.field_order)
                    msg = f"Record `{rec.name}` has no field `{arg.name}`."
                    fixes: list[Fix] = []
                    if sug:
                        msg += f" Did you mean `{sug}`?"
                        fixes.append(Fix(
                            title=f"Replace `{arg.name}` with `{sug}`",
                            applicability="MachineApplicable",
                            edits=[TextEdit(
                                self.file,
                                arg.span.line,
                                arg.span.col,
                                arg.span.line,
                                arg.span.col + len(arg.name),
                                sug,
                            )],
                            display=f"{sug}: ...",
                        ))
                    self._error("E024", msg, arg.span, fixes=fixes)
                    continue
                provided[arg.name] = (arg, aty)
        else:
            if not self._check_arity(rec.name, len(rec.field_order), expr):
                for a in expr.args:
                    self._check_expr(a.value)
                return ty_record(rec.name)
            for fname, arg in zip(rec.field_order, expr.args):
                provided[fname] = (arg, self._check_expr(arg.value))

        for fname in rec.field_order:
            if fname not in provided:
                self._error(
                    code="E015",
                    message=f"Missing field `{fname}` when creating `{rec.name}`.",
                    span=expr.span,
                    fixes=[Fix(title=f"Add `{fname}: ...`", applicability="HasPlaceholders", display=f"{fname}: ...")],
                )
            else:
                arg, aty = provided[fname]
                expected = rec.fields[fname]
                if not types_compatible(expected, aty):
                    self._error(
                        code="E023",
                        message=f"Field `{fname}` of `{rec.name}` expects {expected.label()}, but got {aty.label()}.",
                        span=arg.value.span,
                    )
        return ty_record(rec.name)

    def _check_method_call(self, expr: CallExpr, callee: FieldExpr) -> Ty:
        recv_ty = self._check_expr(callee.target)
        mname = callee.field

        if recv_ty.kind in ("Any", "Unknown"):
            for arg in expr.args:
                self._check_expr(arg.value)
            return TY_ANY if recv_ty.kind == "Any" else TY_UNKNOWN

        if recv_ty.kind == "Str":
            if mname not in STR_METHODS:
                self._unknown_method_error("text", mname, list(STR_METHODS.keys()), callee)
                for a in expr.args:
                    self._check_expr(a.value)
                return TY_UNKNOWN
            expected_args, ret_ty = STR_METHODS[mname]
            if self._check_arity(f".{mname}", len(expected_args), expr):
                for arg, ety in zip(expr.args, expected_args):
                    aty = self._check_expr(arg.value)
                    if not types_compatible(ety, aty):
                        self._error("E023", f"`.{mname}` expects {ety.label()}, not {aty.label()}.", arg.value.span)
            return ret_ty

        if recv_ty.kind == "List":
            if mname == "length":
                self._check_arity(".length", 0, expr)
                return TY_INT
            if mname == "is_empty":
                self._check_arity(".is_empty", 0, expr)
                return TY_BOOL
            if mname == "append":
                root = self._root_binding(callee.target)
                if root is not None and not root.mutable:
                    edits = []
                    if root.kw_span is not None:
                        edits.append(TextEdit(
                            self.file,
                            root.kw_span.line,
                            root.kw_span.col,
                            root.kw_span.end_line,
                            root.kw_span.end_col,
                            "var",
                        ))
                    self._error(
                        code="E011",
                        message=f"Cannot call `.append` on `{root.name}` because it was made with `let` (use `var` instead).",
                        span=expr.span,
                        fixes=[Fix(
                            title=f"Change `let {root.name}` to `var {root.name}`",
                            applicability="MachineApplicable" if edits else "HasPlaceholders",
                            edits=edits,
                            display=f"var {root.name} = ...",
                        )],
                    )
                if self._check_arity(".append", 1, expr):
                    aty = self._check_expr(expr.args[0].value)
                    if recv_ty.elem is None or recv_ty.elem.kind == "Unknown":
                        # Refine the binding's list element type if mutable root is an Ident.
                        if isinstance(callee.target, Ident):
                            b = self._lookup(callee.target.name)
                            if b is not None and b.ty.kind == "List":
                                b.ty = ty_list(aty)
                    elif not types_compatible(recv_ty.elem, aty):
                        self._error(
                            code="E023",
                            message=f"Cannot append {aty.label()} to a list of {recv_ty.elem.label()}.",
                            span=expr.args[0].span,
                        )
                return TY_VOID
            if mname == "pop":
                root = self._root_binding(callee.target)
                if root is not None and not root.mutable:
                    edits = []
                    if root.kw_span is not None:
                        edits.append(TextEdit(
                            self.file,
                            root.kw_span.line,
                            root.kw_span.col,
                            root.kw_span.end_line,
                            root.kw_span.end_col,
                            "var",
                        ))
                    self._error(
                        code="E011",
                        message=f"Cannot call `.pop` on `{root.name}` because it was made with `let` (use `var` instead).",
                        span=expr.span,
                        fixes=[Fix(
                            title=f"Change `let {root.name}` to `var {root.name}`",
                            applicability="MachineApplicable" if edits else "HasPlaceholders",
                            edits=edits,
                            display=f"var {root.name} = ...",
                        )],
                    )
                self._check_arity(".pop", 0, expr)
                return recv_ty.elem if recv_ty.elem is not None else TY_UNKNOWN
            if mname == "contains":
                if self._check_arity(".contains", 1, expr):
                    aty = self._check_expr(expr.args[0].value)
                    if recv_ty.elem is not None and not types_compatible(recv_ty.elem, aty):
                        self._error("E023", f"Cannot look for {aty.label()} in a list of {recv_ty.elem.label()}.", expr.args[0].span)
                return TY_BOOL

            self._unknown_method_error("a list", mname, list(LIST_METHOD_NAMES), callee)
            for a in expr.args:
                self._check_expr(a.value)
            return TY_UNKNOWN

        self._error("E024", f"{recv_ty.label().capitalize()} has no method `.{mname}`.", callee.span)
        for a in expr.args:
            self._check_expr(a.value)
        return TY_UNKNOWN

    def _unknown_method_error(self, kind_label: str, mname: str, valid: list[str], callee: FieldExpr) -> None:
        sug = suggest_similar(mname, valid)
        if sug is None and mname in ("len", "size", "count") and "length" in valid:
            sug = "length"
        elif sug is None and mname in ("push", "add") and "append" in valid:
            sug = "append"
        msg = f"{kind_label.capitalize()} has no method `.{mname}`."
        fixes: list[Fix] = []
        if sug:
            msg += f" Did you mean `.{sug}()`?"
            fixes.append(Fix(
                title=f"Replace `.{mname}` with `.{sug}`",
                applicability="MachineApplicable",
                edits=[TextEdit(
                    self.file,
                    callee.span.end_line,
                    callee.span.end_col - len(mname),
                    callee.span.end_line,
                    callee.span.end_col,
                    sug,
                )],
                display=f".{sug}",
            ))
        self._error("E024", msg, callee.span, fixes=fixes)


def check(program: Program, source: str) -> CheckResult:
    """Type- and safety-check a parsed Program. Raises GencaiError on errors."""
    return Checker(program, source).check()
