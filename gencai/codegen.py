# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Direct Python `ast.Module` code generator for gencai 0.1 (D-041).

Attaches original `.gai` line/column numbers to every emitted Python AST node
so compiled bytecode maps directly to `.gai` source locations without `.py` files.
Enforces D-033 value semantics (`_exc_copy` on bindings, calls, returns, loops).
"""
from __future__ import annotations

import ast
import keyword

from gencai.ast_nodes import (
    AssignStmt,
    BinaryOp,
    BoolLit,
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
    UnaryOp,
    UnitLit,
    UsePythonStmt,
    WhileStmt,
)
from gencai.checker import CheckResult, FnInfo, TY_BOOL, TY_UNKNOWN, Ty
from gencai.diagnostics import Span
from gencai.runtime import INT64_MAX, INT64_MIN

PY_RESERVED: frozenset[str] = frozenset(keyword.kwlist) | frozenset({
    "Money", "Quantity", "Decimal", "ExcRecord", "ExcList", "True", "False", "None",
})


def _mangle(name: str) -> str:
    if name in PY_RESERVED or name.startswith("_exc_") or name.startswith("_u_"):
        return f"_u_{name}"
    return name


def _loc(node: ast.AST, span: Span) -> ast.AST:
    node.lineno = max(1, span.line)  # type: ignore[attr-defined]
    node.col_offset = max(0, span.col - 1)  # type: ignore[attr-defined]
    node.end_lineno = max(1, span.end_line)  # type: ignore[attr-defined]
    node.end_col_offset = max(0, span.end_col - 1)  # type: ignore[attr-defined]
    return node


def _name(ident: str, span: Span, ctx: ast.expr_context | None = None) -> ast.Name:
    n = ast.Name(id=ident, ctx=ctx or ast.Load())
    _loc(n, span)
    return n


def _const(value: object, span: Span) -> ast.Constant:
    c = ast.Constant(value=value)
    _loc(c, span)
    return c


def _call_helper(helper: str, args: list[ast.expr], span: Span, keywords: list[ast.keyword] | None = None) -> ast.Call:
    call = ast.Call(
        func=_name(helper, span),
        args=args,
        keywords=keywords or [],
    )
    _loc(call, span)
    return call


class CodeGenerator:
    def __init__(self, checked: CheckResult) -> None:
        self.checked = checked
        self.program = checked.program
        self.file = checked.program.file
        self.expr_types = checked.expr_types
        self.stmt_types = checked.stmt_types
        self.records = checked.records
        self.functions = checked.functions
        self.current_fn: FnInfo | None = None
        self.top_vars: set[str] = {
            s.name for s in self.program.stmts if isinstance(s, LetStmt) and s.mutable
        }

    def _ty(self, expr: Expr) -> Ty:
        return self.expr_types.get(id(expr), TY_UNKNOWN)

    def _maybe_check_any(
        self,
        val_ast: ast.expr,
        actual_ty: Ty,
        expected_ty: Ty | None,
        span: Span,
    ) -> ast.expr:
        """Emit fail-closed D-009 transient check when `Any` crosses into a concrete gencai type."""
        if (
            actual_ty.kind == "Any"
            and expected_ty is not None
            and expected_ty.kind not in ("Any", "Unknown", "Void")
        ):
            return _call_helper(
                "_exc_check_any",
                [val_ast, _const(expected_ty.runtime_spec(), span), *self._span_args(span)],
                span,
            )
        return val_ast

    def _record_field_attr(self, target: Expr, field: str) -> str:
        return _mangle(field) if self._ty(target).kind == "Record" else field

    def _emit_place(self, expr: Expr) -> ast.expr:
        """Emit an expression as a live lvalue / mutation receiver without D-033 copying intermediate slots."""
        sp = expr.span
        if isinstance(expr, IndexExpr):
            expr_name = expr.target.name if isinstance(expr.target, Ident) else ""
            idx_sp = expr.index.span
            idx_span_tuple = ast.Tuple(
                elts=[_const(idx_sp.line, idx_sp), _const(idx_sp.col, idx_sp), _const(idx_sp.end_col, idx_sp)],
                ctx=ast.Load(),
            )
            _loc(idx_span_tuple, idx_sp)
            return _call_helper(
                "_exc_index_ref",
                [
                    self._emit_place(expr.target),
                    self._emit_expr(expr.index),
                    *self._span_args(sp),
                    _const(expr_name, sp),
                    idx_span_tuple,
                ],
                sp,
            )
        if isinstance(expr, FieldExpr):
            attr = ast.Attribute(
                value=self._emit_place(expr.target),
                attr=self._record_field_attr(expr.target, expr.field),
                ctx=ast.Load(),
            )
            _loc(attr, sp)
            return attr
        return self._emit_expr(expr)

    def _span_args(self, span: Span) -> list[ast.expr]:
        return [
            _const(self.file, span),
            _const(span.line, span),
            _const(span.col, span),
        ]

    def emit_module(self) -> ast.Module:
        body: list[ast.stmt] = []
        # Hoist records first, then functions (so forward calls work, D-040), then top-level statements.
        for st in self.program.stmts:
            if isinstance(st, RecordDecl):
                body.append(self._emit_record(st))
        for st in self.program.stmts:
            if isinstance(st, FnDecl):
                body.append(self._emit_fn(st))
        for st in self.program.stmts:
            if not isinstance(st, (RecordDecl, FnDecl)):
                body.extend(self._emit_stmt(st))

        mod = ast.Module(body=body, type_ignores=[])
        ast.fix_missing_locations(mod)
        return mod

    def _emit_record(self, decl: RecordDecl) -> ast.stmt:
        sp = decl.span
        fields_tuple = ast.Tuple(
            elts=[_const(f.name, f.span) for f in decl.fields],
            ctx=ast.Load(),
        )
        _loc(fields_tuple, sp)
        attrs_tuple = ast.Tuple(
            elts=[_const(_mangle(f.name), f.span) for f in decl.fields],
            ctx=ast.Load(),
        )
        _loc(attrs_tuple, sp)
        call = _call_helper(
            "_exc_make_record",
            [_const(decl.name, sp), fields_tuple, attrs_tuple],
            sp,
        )
        assign = ast.Assign(
            targets=[_name(_mangle(decl.name), sp, ast.Store())],
            value=call,
        )
        _loc(assign, sp)
        return assign

    def _collect_assigned_globals(self, stmts: list[Stmt], locals_set: set[str]) -> set[str]:
        out: set[str] = set()
        for st in stmts:
            if isinstance(st, LetStmt):
                locals_set.add(st.name)
            elif isinstance(st, AssignStmt) and isinstance(st.target, Ident):
                if st.target.name in self.top_vars and st.target.name not in locals_set:
                    out.add(st.target.name)
            elif isinstance(st, TrailingIfStmt):
                out |= self._collect_assigned_globals([st.body], set(locals_set))
            elif isinstance(st, IfStmt):
                for br in st.branches:
                    out |= self._collect_assigned_globals(br.body, set(locals_set))
                out |= self._collect_assigned_globals(st.else_body, set(locals_set))
            elif isinstance(st, WhileStmt):
                out |= self._collect_assigned_globals(st.body, set(locals_set))
            elif isinstance(st, ForStmt):
                sub = set(locals_set)
                sub.add(st.var_name)
                out |= self._collect_assigned_globals(st.body, sub)
        return out

    def _emit_fn(self, decl: FnDecl) -> ast.FunctionDef:
        sp = decl.span
        args = ast.arguments(
            posonlyargs=[],
            args=[_loc(ast.arg(arg=_mangle(p.name)), p.span) for p in decl.params],
            kwonlyargs=[],
            kw_defaults=[],
            defaults=[],
        )
        body: list[ast.stmt] = []
        param_names = {p.name for p in decl.params}
        assigned_globals = self._collect_assigned_globals(decl.body, set(param_names))
        if assigned_globals:
            g = ast.Global(names=[_mangle(n) for n in sorted(assigned_globals)])
            _loc(g, sp)
            body.append(g)
        saved_fn = self.current_fn
        self.current_fn = self.functions.get(decl.name)
        for st in decl.body:
            body.extend(self._emit_stmt(st))
        self.current_fn = saved_fn
        if not body:
            body.append(_loc(ast.Pass(), sp))
        fdef = ast.FunctionDef(
            name=_mangle(decl.name),
            args=args,
            body=body,
            decorator_list=[],
        )
        _loc(fdef, sp)
        return fdef

    def _emit_block(self, stmts: list[Stmt], fallback_span: Span) -> list[ast.stmt]:
        out: list[ast.stmt] = []
        for st in stmts:
            out.extend(self._emit_stmt(st))
        if not out:
            out.append(_loc(ast.Pass(), fallback_span))
        return out

    def _emit_stmt(self, stmt: Stmt) -> list[ast.stmt]:
        sp = stmt.span
        if isinstance(stmt, LetStmt):
            val = self._emit_expr(stmt.value)
            # D-009 transient `Any` check when binding a Python value into a typed variable.
            expected = self.stmt_types.get(id(stmt))
            val = self._maybe_check_any(val, self._ty(stmt.value), expected, sp)
            # D-033 value semantics: deep-copy gencai lists/records on every binding.
            copied = _call_helper("_exc_copy", [val], sp)
            assign = ast.Assign(
                targets=[_name(_mangle(stmt.name), sp, ast.Store())],
                value=copied,
            )
            _loc(assign, sp)
            return [assign]

        if isinstance(stmt, AssignStmt):
            raw_val = self._maybe_check_any(
                self._emit_expr(stmt.value),
                self._ty(stmt.value),
                self.stmt_types.get(id(stmt)),
                sp,
            )
            val = _call_helper("_exc_copy", [raw_val], sp)
            if isinstance(stmt.target, Ident):
                assign = ast.Assign(
                    targets=[_name(_mangle(stmt.target.name), stmt.target.span, ast.Store())],
                    value=val,
                )
                _loc(assign, sp)
                return [assign]
            if isinstance(stmt.target, FieldExpr):
                attr = ast.Attribute(
                    value=self._emit_place(stmt.target.target),
                    attr=self._record_field_attr(stmt.target.target, stmt.target.field),
                    ctx=ast.Store(),
                )
                _loc(attr, stmt.target.span)
                assign = ast.Assign(targets=[attr], value=val)
                _loc(assign, sp)
                return [assign]
            if isinstance(stmt.target, IndexExpr):
                expr_name = stmt.target.target.name if isinstance(stmt.target.target, Ident) else ""
                call = _call_helper(
                    "_exc_index_set",
                    [
                        self._emit_place(stmt.target.target),
                        self._emit_expr(stmt.target.index),
                        val,
                        *self._span_args(stmt.target.span),
                        _const(expr_name, stmt.target.span),
                    ],
                    sp,
                )
                return [_loc(ast.Expr(value=call), sp)]

        if isinstance(stmt, ReturnStmt):
            if stmt.value is None:
                ret = ast.Return(value=None)
            else:
                ret_expected = self.current_fn.return_type if self.current_fn is not None else None
                raw_ret = self._maybe_check_any(
                    self._emit_expr(stmt.value),
                    self._ty(stmt.value),
                    ret_expected,
                    sp,
                )
                ret = ast.Return(value=_call_helper("_exc_copy", [raw_ret], sp))
            _loc(ret, sp)
            return [ret]

        if isinstance(stmt, UsePythonStmt):
            call = _call_helper(
                "_exc_import_python",
                [_const(stmt.module, sp), *self._span_args(sp)],
                sp,
            )
            assign = ast.Assign(
                targets=[_name(_mangle(stmt.alias), sp, ast.Store())],
                value=call,
            )
            _loc(assign, sp)
            return [assign]

        if isinstance(stmt, ExprStmt):
            e = ast.Expr(value=self._emit_expr(stmt.expr))
            _loc(e, sp)
            return [e]

        if isinstance(stmt, TrailingIfStmt):
            cond = self._maybe_check_any(
                self._emit_expr(stmt.condition), self._ty(stmt.condition), TY_BOOL, stmt.condition.span
            )
            if_node = ast.If(
                test=cond,
                body=self._emit_stmt(stmt.body),
                orelse=[],
            )
            _loc(if_node, sp)
            return [if_node]

        if isinstance(stmt, IfStmt):
            orelse: list[ast.stmt] = self._emit_block(stmt.else_body, sp) if stmt.else_body else []
            for br in reversed(stmt.branches):
                cond = self._maybe_check_any(
                    self._emit_expr(br.condition), self._ty(br.condition), TY_BOOL, br.condition.span
                )
                if_node = ast.If(
                    test=cond,
                    body=self._emit_block(br.body, br.span),
                    orelse=orelse,
                )
                _loc(if_node, br.span)
                orelse = [if_node]
            return orelse

        if isinstance(stmt, WhileStmt):
            cond = self._maybe_check_any(
                self._emit_expr(stmt.condition), self._ty(stmt.condition), TY_BOOL, stmt.condition.span
            )
            w = ast.While(
                test=cond,
                body=self._emit_block(stmt.body, sp),
                orelse=[],
            )
            _loc(w, sp)
            return [w]

        if isinstance(stmt, ForStmt):
            # Copy loop element to uphold D-033 value semantics for lists of records/lists.
            raw_var = f"_exc_it_{stmt.var_name}"
            copy_bind = ast.Assign(
                targets=[_name(_mangle(stmt.var_name), sp, ast.Store())],
                value=_call_helper("_exc_copy", [_name(raw_var, sp)], sp),
            )
            _loc(copy_bind, sp)
            loop_body = [copy_bind, *self._emit_block(stmt.body, sp)]
            f = ast.For(
                target=_name(raw_var, sp, ast.Store()),
                iter=self._emit_expr(stmt.iterable),
                body=loop_body,
                orelse=[],
            )
            _loc(f, sp)
            return [f]

        return []

    def _emit_expr(self, expr: Expr) -> ast.expr:
        sp = expr.span

        if isinstance(expr, IntLit):
            # D-043: elide _exc_check_i64 for in-range literals; preserve runtime E030 timing if out of range.
            if INT64_MIN <= expr.value <= INT64_MAX:
                return _const(expr.value, sp)
            return _call_helper("_exc_check_i64", [_const(expr.value, sp), *self._span_args(sp)], sp)

        if isinstance(expr, FloatLit):
            return _const(expr.value, sp)

        if isinstance(expr, BoolLit):
            return _const(expr.value, sp)

        if isinstance(expr, MoneyLit):
            attr = ast.Attribute(value=_name("Money", sp), attr="from_str", ctx=ast.Load())
            _loc(attr, sp)
            call = ast.Call(func=attr, args=[_const(expr.amount_str, sp), _const(expr.currency, sp)], keywords=[])
            _loc(call, sp)
            return call

        if isinstance(expr, UnitLit):
            if expr.is_float or (INT64_MIN <= expr.amount <= INT64_MAX):
                amt: ast.expr = _const(expr.amount, sp)
            else:
                amt = _call_helper("_exc_check_i64", [_const(expr.amount, sp), *self._span_args(sp)], sp)
            return _call_helper("Quantity", [amt, _const(expr.unit, sp)], sp)

        if isinstance(expr, StrLit):
            if len(expr.parts) == 1 and isinstance(expr.parts[0], str):
                return _const(expr.parts[0], sp)
            values: list[ast.expr] = []
            for p in expr.parts:
                if isinstance(p, str):
                    values.append(_const(p, sp))
                else:
                    fmt = _call_helper("_exc_format", [self._emit_expr(p)], p.span)
                    fv = ast.FormattedValue(value=fmt, conversion=-1, format_spec=None)
                    _loc(fv, p.span)
                    values.append(fv)
            js = ast.JoinedStr(values=values)
            _loc(js, sp)
            return js

        if isinstance(expr, Ident):
            return _name(_mangle(expr.name), sp)

        if isinstance(expr, ListLit):
            lst = ast.List(
                elts=[_call_helper("_exc_copy", [self._emit_expr(it)], it.span) for it in expr.items],
                ctx=ast.Load(),
            )
            _loc(lst, sp)
            return _call_helper("ExcList", [lst], sp)

        if isinstance(expr, UnaryOp):
            if expr.op == "not":
                operand = self._maybe_check_any(
                    self._emit_expr(expr.operand), self._ty(expr.operand), TY_BOOL, expr.operand.span
                )
                u = ast.UnaryOp(op=ast.Not(), operand=operand)
                _loc(u, sp)
                return u
            if expr.op == "-":
                # Handle `-9223372036854775808` cleanly without overflowing intermediate positive int (D-043).
                if isinstance(expr.operand, IntLit):
                    neg_val = -expr.operand.value
                    if INT64_MIN <= neg_val <= INT64_MAX:
                        return _const(neg_val, sp)
                    return _call_helper("_exc_check_i64", [_const(neg_val, sp), *self._span_args(sp)], sp)
                return _call_helper("_exc_neg", [self._emit_expr(expr.operand), *self._span_args(sp)], sp)

        if isinstance(expr, PercentOf):
            return _call_helper(
                "_exc_percent_of",
                [_const(expr.percent_str, sp), self._emit_expr(expr.target), *self._span_args(sp)],
                sp,
            )

        if isinstance(expr, RangeExpr):
            return _call_helper(
                "_exc_range",
                [self._emit_expr(expr.start), self._emit_expr(expr.end), _const(expr.inclusive, sp)],
                sp,
            )

        if isinstance(expr, BinaryOp):
            op = expr.op
            if op == "and":
                left = self._maybe_check_any(self._emit_expr(expr.left), self._ty(expr.left), TY_BOOL, expr.left.span)
                right = self._maybe_check_any(self._emit_expr(expr.right), self._ty(expr.right), TY_BOOL, expr.right.span)
                b = ast.BoolOp(op=ast.And(), values=[left, right])
                _loc(b, sp)
                return b
            if op == "or":
                left = self._maybe_check_any(self._emit_expr(expr.left), self._ty(expr.left), TY_BOOL, expr.left.span)
                right = self._maybe_check_any(self._emit_expr(expr.right), self._ty(expr.right), TY_BOOL, expr.right.span)
                b = ast.BoolOp(op=ast.Or(), values=[left, right])
                _loc(b, sp)
                return b
            cmp_map: dict[str, ast.cmpop] = {
                "==": ast.Eq(),
                "!=": ast.NotEq(),
                "<": ast.Lt(),
                "<=": ast.LtE(),
                ">": ast.Gt(),
                ">=": ast.GtE(),
            }
            if op in cmp_map:
                c = ast.Compare(
                    left=self._emit_expr(expr.left),
                    ops=[cmp_map[op]],
                    comparators=[self._emit_expr(expr.right)],
                )
                _loc(c, sp)
                return c
            helper_map = {
                "+": "_exc_add",
                "-": "_exc_sub",
                "*": "_exc_mul",
                "/": "_exc_truediv",
                "div": "_exc_div",
                "mod": "_exc_mod",
            }
            return _call_helper(
                helper_map[op],
                [self._emit_expr(expr.left), self._emit_expr(expr.right), *self._span_args(sp)],
                sp,
            )

        if isinstance(expr, IndexExpr):
            expr_name = expr.target.name if isinstance(expr.target, Ident) else ""
            idx_sp = expr.index.span
            idx_span_tuple = ast.Tuple(
                elts=[_const(idx_sp.line, idx_sp), _const(idx_sp.col, idx_sp), _const(idx_sp.end_col, idx_sp)],
                ctx=ast.Load(),
            )
            _loc(idx_span_tuple, idx_sp)
            return _call_helper(
                "_exc_index_get",
                [
                    self._emit_expr(expr.target),
                    self._emit_expr(expr.index),
                    *self._span_args(sp),
                    _const(expr_name, sp),
                    idx_span_tuple,
                ],
                sp,
            )

        if isinstance(expr, FieldExpr):
            attr = ast.Attribute(
                value=self._emit_expr(expr.target),
                attr=self._record_field_attr(expr.target, expr.field),
                ctx=ast.Load(),
            )
            _loc(attr, sp)
            return attr

        if isinstance(expr, CallExpr):
            return self._emit_call(expr)

        return _const(None, sp)

    def _emit_call(self, expr: CallExpr) -> ast.expr:
        sp = expr.span

        # Method call: `obj.method(args)`
        if isinstance(expr.callee, FieldExpr):
            recv_ty = self._ty(expr.callee.target)
            if recv_ty.kind == "Any":
                # Direct Python attribute call on interop module/object.
                attr = ast.Attribute(
                    value=self._emit_expr(expr.callee.target),
                    attr=expr.callee.field,
                    ctx=ast.Load(),
                )
                _loc(attr, expr.callee.span)
                py_args: list[ast.expr] = []
                py_kws: list[ast.keyword] = []
                for a in expr.args:
                    v = self._emit_expr(a.value)
                    if a.name is not None:
                        py_kws.append(_loc(ast.keyword(arg=a.name, value=v), a.span))
                    else:
                        py_args.append(v)
                call = ast.Call(func=attr, args=py_args, keywords=py_kws)
                _loc(call, sp)
                return call
            is_mutating_list = recv_ty.kind == "List" and expr.callee.field in ("append", "pop")
            recv_ast = (
                self._emit_place(expr.callee.target)
                if is_mutating_list
                else self._emit_expr(expr.callee.target)
            )
            method_args: list[ast.expr] = []
            for a in expr.args:
                raw_a = self._emit_expr(a.value)
                if recv_ty.kind == "List" and expr.callee.field == "append":
                    raw_a = self._maybe_check_any(raw_a, self._ty(a.value), recv_ty.elem, a.span)
                method_args.append(_call_helper("_exc_copy", [raw_a], a.span))
            arg_list = ast.List(elts=method_args, ctx=ast.Load())
            _loc(arg_list, sp)
            return _call_helper(
                "_exc_method",
                [
                    recv_ast,
                    _const(expr.callee.field, expr.callee.span),
                    arg_list,
                    *self._span_args(sp),
                ],
                sp,
            )

        # Named call: builtin, record constructor, or user function
        if isinstance(expr.callee, Ident):
            name = expr.callee.name
            if name == "print":
                return _call_helper("_exc_print", [self._emit_expr(a.value) for a in expr.args], sp)
            if name == "abs":
                return _call_helper("_exc_abs", [self._emit_expr(expr.args[0].value), *self._span_args(sp)], sp)
            if name == "min":
                return _call_helper("_exc_min", [self._emit_expr(expr.args[0].value), self._emit_expr(expr.args[1].value)], sp)
            if name == "max":
                return _call_helper("_exc_max", [self._emit_expr(expr.args[0].value), self._emit_expr(expr.args[1].value)], sp)
            if name == "average":
                return _call_helper("_exc_average", [self._emit_expr(expr.args[0].value), *self._span_args(sp)], sp)

            if name in self.records:
                rec = self.records[name]
                kws: list[ast.keyword] = []
                if any(a.name is not None for a in expr.args):
                    for a in expr.args:
                        assert a.name is not None
                        raw_v = self._maybe_check_any(
                            self._emit_expr(a.value),
                            self._ty(a.value),
                            rec.fields.get(a.name),
                            a.span,
                        )
                        val = _call_helper("_exc_copy", [raw_v], a.span)
                        kws.append(_loc(ast.keyword(arg=_mangle(a.name), value=val), a.span))
                else:
                    for fname, a in zip(rec.field_order, expr.args):
                        raw_v = self._maybe_check_any(
                            self._emit_expr(a.value),
                            self._ty(a.value),
                            rec.fields.get(fname),
                            a.span,
                        )
                        val = _call_helper("_exc_copy", [raw_v], a.span)
                        kws.append(_loc(ast.keyword(arg=_mangle(fname), value=val), a.span))
                return _call_helper(_mangle(name), [], sp, keywords=kws)

            # User-defined function or Python Any callable: copy arguments per D-033 and check `Any` per D-009.
            fn_info = self.functions.get(name)
            is_user_fn = fn_info is not None
            param_ty_by_name = (
                {p.name: pt for p, pt in zip(fn_info.decl.params, fn_info.param_types)}
                if fn_info is not None
                else {}
            )
            copied_pos: list[ast.expr] = []
            copied_kws: list[ast.keyword] = []
            for idx, a in enumerate(expr.args):
                expected_p: Ty | None = None
                if fn_info is not None:
                    if a.name is not None:
                        expected_p = param_ty_by_name.get(a.name)
                    elif idx < len(fn_info.param_types):
                        expected_p = fn_info.param_types[idx]
                raw_v = self._maybe_check_any(self._emit_expr(a.value), self._ty(a.value), expected_p, a.span)
                val = _call_helper("_exc_copy", [raw_v], a.span)
                if a.name is not None:
                    kw_name = _mangle(a.name) if is_user_fn else a.name
                    copied_kws.append(_loc(ast.keyword(arg=kw_name, value=val), a.span))
                else:
                    copied_pos.append(val)
            return _call_helper(_mangle(name), copied_pos, sp, keywords=copied_kws)

        # General callable expression
        call = ast.Call(
            func=self._emit_expr(expr.callee),
            args=[_call_helper("_exc_copy", [self._emit_expr(a.value)], a.span) for a in expr.args],
            keywords=[],
        )
        _loc(call, sp)
        return call


def generate_python_ast(checked: CheckResult) -> ast.Module:
    """Emit a Python `ast.Module` with `.gai` line/col offsets attached (D-041)."""
    return CodeGenerator(checked).emit_module()
