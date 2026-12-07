# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Recursive-descent parser for gencai 0.1 over the lossless token stream (D-024, SPEC §8)."""
from __future__ import annotations

from gencai.ast_nodes import (
    AssignStmt,
    BinaryOp,
    BoolLit,
    CallArg,
    CallExpr,
    Expr,
    ExprStmt,
    FieldDecl,
    FieldExpr,
    FloatLit,
    FnDecl,
    Ident,
    IfBranch,
    IfStmt,
    IndexExpr,
    IntLit,
    LetStmt,
    ListLit,
    MoneyLit,
    Param,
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
    ForStmt,
)
from gencai.diagnostics import Diagnostic, GencaiError, Fix, Span, TextEdit, suggest_similar
from gencai.lexer import CURRENCY_CHARS, Token, TokenStream, lex

# Built-in statement-level command names (SPEC §2, D-003).
BUILTIN_COMMANDS: frozenset[str] = frozenset({"print"})

# Built-in 0.1 unit literals (SPEC §8, D-002/D-008).
BUILTIN_UNITS: frozenset[str] = frozenset({"shares", "days"})

# Tokens that can start arg0 of a statement-level command call (SPEC §2).
CMD_ARG_STARTERS: frozenset[str] = frozenset({
    "INT", "FLOAT", "MONEY", "STRING", "KW_TRUE", "KW_FALSE",
    "IDENT", "LBRACKET", "KW_NOT", "LPAREN",
})

CMP_OPS: dict[str, str] = {
    "EQEQ": "==",
    "BANGEQ": "!=",
    "LT": "<",
    "LTEQ": "<=",
    "GT": ">",
    "GTEQ": ">=",
}


def _span_between(file: str, start: Span, end: Span) -> Span:
    return Span(
        file=file,
        line=start.line,
        col=start.col,
        end_line=end.end_line,
        end_col=end.end_col,
    )


class Parser:
    def __init__(self, stream: TokenStream) -> None:
        self.stream = stream
        self.file = stream.file
        self.source = stream.source
        self.tokens = stream.significant
        self.pos = 0
        self.errors: list[Diagnostic] = []

    def cur(self) -> Token:
        return self.tokens[min(self.pos, len(self.tokens) - 1)]

    def peek(self, offset: int = 1) -> Token:
        idx = self.pos + offset
        if idx < 0:
            return self.tokens[0]
        if idx >= len(self.tokens):
            return self.tokens[-1]
        return self.tokens[idx]

    def advance(self) -> Token:
        tok = self.cur()
        if self.pos < len(self.tokens) - 1:
            self.pos += 1
        return tok

    def match(self, *kinds: str) -> Token | None:
        if self.cur().kind in kinds:
            return self.advance()
        return None

    def expect(self, kind: str, what: str) -> Token:
        tok = self.cur()
        if tok.kind == kind:
            return self.advance()
        if tok.kind in ("RESERVED", "RESERVED_LABEL"):
            self._reserved_error(tok)
            return self.advance()
        self._error(
            code="E006",
            message=f"Expected {what}, but found `{tok.text or tok.kind}`.",
            span=tok.span(self.file),
            fixes=[Fix(
                title=f"Write {what} here",
                applicability="HasPlaceholders",
                display=what,
            )],
        )
        return tok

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

    def _reserved_error(self, tok: Token) -> None:
        self._error(
            code="E001",
            message=f"`{tok.text}` is a reserved word for a future gencai feature.",
            span=tok.span(self.file),
            notes=["Choose a different name so your code keeps working in later gencai releases."],
            fixes=[Fix(
                title=f"Rename `{tok.text}` to `{tok.text}_val`",
                applicability="MaybeIncorrect",
                edits=[TextEdit(
                    file=self.file,
                    line=tok.line,
                    col=tok.col,
                    end_line=tok.end_line,
                    end_col=tok.end_col,
                    replacement=f"{tok.text}_val",
                )],
                display=f"{tok.text}_val",
            )],
        )

    def _source_slice(self, start: Span, end: Span) -> str:
        """Extract exact source text between two single-line or multi-line spans."""
        lines = self.source.splitlines(keepends=True)
        if not lines:
            return ""
        if start.line == end.line and 1 <= start.line <= len(lines):
            ln = lines[start.line - 1].rstrip("\r\n")
            return ln[max(0, start.col - 1):max(0, end.end_col - 1)]
        parts: list[str] = []
        for lno in range(start.line, min(end.end_line, len(lines)) + 1):
            ln = lines[lno - 1]
            if lno == start.line:
                parts.append(ln[max(0, start.col - 1):])
            elif lno == end.end_line:
                parts.append(ln[:max(0, end.end_col - 1)])
            else:
                parts.append(ln)
        return "".join(parts)

    def _has_space_between(self, a: Token, b: Token) -> bool:
        return a.end_line != b.line or a.end_col < b.col

    def _skip_newlines(self) -> None:
        while self.cur().kind == "NEWLINE":
            self.advance()

    def _sync_to_newline(self) -> None:
        while self.cur().kind not in ("NEWLINE", "DEDENT", "EOF"):
            self.advance()
        if self.cur().kind == "NEWLINE":
            self.advance()

    def parse_program(self) -> Program:
        stmts: list[Stmt] = []
        self._skip_newlines()
        while self.cur().kind != "EOF":
            if self.cur().kind == "DEDENT":
                self.advance()
                continue
            if self.cur().kind == "INDENT":
                tok = self.advance()
                self._error(
                    code="E007",
                    message="Unexpected indentation at the top level.",
                    span=tok.span(self.file),
                    fixes=[Fix(title="Remove the extra leading spaces", applicability="MaybeIncorrect", display="remove leading spaces")],
                )
                continue
            before = self.pos
            stmt = self.parse_stmt()
            if stmt is not None:
                stmts.append(stmt)
            if self.pos == before:
                self._sync_to_newline()
            self._skip_newlines()

        if self.errors:
            raise GencaiError(self.errors)

        end_idx = len(self.stream.tokens) - 1 if self.stream.tokens else 0
        return Program(file=self.file, stmts=stmts, start_tok=0, end_tok=end_idx)

    def _check_trailing_colon(self, keyword: str) -> None:
        if self.cur().kind == "COLON":
            col_tok = self.advance()
            self._error(
                code="E003",
                message=f"Remove the trailing `:` colon after `{keyword}` — gencai opens blocks with indentation alone.",
                span=col_tok.span(self.file),
                notes=["Unlike Python, gencai headers (`if`, `while`, `for`, `fn`, `record`) do not end with a colon."],
                fixes=[Fix(
                    title="Drop the trailing `:` colon",
                    applicability="MachineApplicable",
                    edits=[TextEdit(
                        file=self.file,
                        line=col_tok.line,
                        col=col_tok.col,
                        end_line=col_tok.end_line,
                        end_col=col_tok.end_col,
                        replacement="",
                    )],
                    display="drop `:`",
                )],
            )

    def parse_block(self, header_kw: str, header_tok: Token) -> list[Stmt]:
        self._check_trailing_colon(header_kw)
        if self.cur().kind == "NEWLINE":
            self.advance()
        self._skip_newlines()
        if self.cur().kind != "INDENT":
            tok = self.cur()
            self._error(
                code="E007",
                message=f"Expected an indented block (4 spaces) after `{header_kw}`.",
                span=tok.span(self.file) if tok.kind != "EOF" else header_tok.span(self.file),
                notes=["Indent the lines inside this block by 4 spaces."],
                fixes=[Fix(
                    title="Indent the body by 4 spaces",
                    applicability="HasPlaceholders",
                    display="    ...",
                )],
            )
            return []
        self.advance()  # INDENT
        body: list[Stmt] = []
        self._skip_newlines()
        while self.cur().kind not in ("DEDENT", "EOF"):
            before = self.pos
            st = self.parse_stmt()
            if st is not None:
                body.append(st)
            if self.pos == before:
                self._sync_to_newline()
            self._skip_newlines()
        if self.cur().kind == "DEDENT":
            self.advance()
        return body

    def parse_stmt(self) -> Stmt | None:
        tok = self.cur()
        if tok.kind in ("RESERVED", "RESERVED_LABEL"):
            self._reserved_error(tok)
            self._sync_to_newline()
            return None
        if tok.kind == "KW_FN":
            return self.parse_fn()
        if tok.kind == "KW_RECORD":
            return self.parse_record()
        if tok.kind == "KW_IF":
            return self.parse_if()
        if tok.kind == "KW_WHILE":
            return self.parse_while()
        if tok.kind == "KW_FOR":
            return self.parse_for()
        return self.parse_simple_stmt()

    def parse_simple_stmt(self) -> Stmt | None:
        tok = self.cur()
        if tok.kind in ("KW_LET", "KW_VAR"):
            stmt: Stmt = self.parse_let_var()
        elif tok.kind == "KW_RETURN":
            stmt = self.parse_return()
        elif tok.kind == "KW_USE":
            stmt = self.parse_use()
        else:
            stmt = self.parse_assign_or_cmd_or_expr()

        # Optional single trailing `if COND` on action statements (SPEC §2, §8; E044 on let/var/use or chained `if`).
        if self.cur().kind == "KW_IF":
            if_tok = self.advance()  # first trailing `if`
            cond = self.parse_expr()
            if isinstance(stmt, (LetStmt, UsePythonStmt)):
                stmt_src = self._source_slice(stmt.span, stmt.span)
                cond_src = self._source_slice(cond.span, cond.span)
                self._error(
                    code="E044",
                    message="A trailing `if` cannot be used on `let`, `var`, or `use`; use a regular `if` block instead.",
                    span=if_tok.span(self.file),
                    notes=["A name made only when a trailing `if` is true would be missing when the condition is false."],
                    fixes=[Fix(
                        title="Rewrite as a regular `if` block",
                        applicability="HasPlaceholders",
                        display=f"if {cond_src}\n    {stmt_src}",
                    )],
                )
                while self.cur().kind in ("KW_IF", "KW_ELSE"):
                    self.advance()
                    if self.cur().kind not in ("NEWLINE", "DEDENT", "EOF"):
                        self.parse_expr()
            else:
                if self.cur().kind == "KW_IF":
                    bad_if = self.advance()
                    cond2 = self.parse_expr()
                    c1_src = self._source_slice(cond.span, cond.span)
                    c2_src = self._source_slice(cond2.span, cond2.span)
                    self._error(
                        code="E044",
                        message="Only one trailing `if` guard is allowed on a statement.",
                        span=bad_if.span(self.file),
                        notes=["Combine two conditions with `and`, or use a regular `if` block."],
                        fixes=[Fix(
                            title="Combine the two trailing `if` conditions with `and`",
                            applicability="MachineApplicable",
                            edits=[TextEdit(
                                file=self.file,
                                line=bad_if.line,
                                col=bad_if.col,
                                end_line=bad_if.end_line,
                                end_col=bad_if.end_col,
                                replacement="and",
                            )],
                            display=f"... if {c1_src} and {c2_src}",
                        )],
                    )
                elif self.cur().kind == "KW_ELSE":
                    bad_else = self.advance()
                    self._error(
                        code="E044",
                        message="A trailing `if` cannot have an `else` clause; use a block `if` instead.",
                        span=bad_else.span(self.file),
                        fixes=[Fix(
                            title="Rewrite as a block `if` / `else`",
                            applicability="HasPlaceholders",
                            display="if cond\\n    ...\\nelse\\n    ...",
                        )],
                    )
                stmt = TrailingIfStmt(
                    body=stmt,
                    condition=cond,
                    span=_span_between(self.file, stmt.span, cond.span),
                    start_tok=stmt.start_tok,
                    end_tok=cond.end_tok,
                )

        if self.cur().kind == "NEWLINE":
            self.advance()
        elif self.cur().kind not in ("DEDENT", "EOF"):
            bad = self.cur()
            self._error(
                code="E006",
                message=f"Unexpected `{bad.text or bad.kind}` at end of line.",
                span=bad.span(self.file),
                fixes=[Fix(title="Put each statement on its own line", applicability="HasPlaceholders", display="put on a new line")],
            )
            self._sync_to_newline()
        return stmt

    def parse_let_var(self) -> LetStmt:
        kw = self.advance()
        mutable = kw.kind == "KW_VAR"
        name_tok = self.expect("IDENT", "a variable name")
        tref: TypeRef | None = None
        if self.match("COLON"):
            tref = self.parse_type_ref()
        self.expect("EQ", "`=`")
        val = self.parse_expr()
        return LetStmt(
            name=name_tok.text,
            mutable=mutable,
            type_ref=tref,
            value=val,
            span=_span_between(self.file, kw.span(self.file), val.span),
            start_tok=kw.index,
            end_tok=val.end_tok,
        )

    def parse_return(self) -> ReturnStmt:
        kw = self.advance()
        if self.cur().kind in ("NEWLINE", "DEDENT", "EOF", "KW_IF"):
            return ReturnStmt(
                value=None,
                span=kw.span(self.file),
                start_tok=kw.index,
                end_tok=kw.index,
            )
        val = self.parse_expr()
        return ReturnStmt(
            value=val,
            span=_span_between(self.file, kw.span(self.file), val.span),
            start_tok=kw.index,
            end_tok=val.end_tok,
        )

    def parse_use(self) -> UsePythonStmt:
        kw = self.advance()
        lang = self.cur()
        if lang.kind == "IDENT" and lang.text == "python":
            self.advance()
        else:
            self._error(
                code="E006",
                message='Only `use python "module"` is supported in gencai 0.1.',
                span=lang.span(self.file),
                fixes=[Fix(title='Write `use python "module"`', applicability="HasPlaceholders", display='use python "math"')],
            )
        mod_tok = self.cur()
        mod_name = ""
        end_tok = mod_tok
        if mod_tok.kind == "STRING":
            self.advance()
            mod_name = self._unquote_plain(mod_tok)
        elif mod_tok.kind == "IDENT":
            # Tolerant habit fix (D-041): `use python math` -> E004 with fix `use python "math"`.
            first = self.advance()
            parts = [first.text]
            end_tok = first
            while self.cur().kind == "DOT" and self.peek().kind == "IDENT":
                self.advance()
                nxt = self.advance()
                parts.append(nxt.text)
                end_tok = nxt
            mod_name = ".".join(parts)
            sp = _span_between(self.file, first.span(self.file), end_tok.span(self.file))
            self._error(
                code="E004",
                message=f'Put quotes around the Python module name: `use python "{mod_name}"`.',
                span=sp,
                notes=['gencai writes Python module names in quotes so dotted paths like `"os.path"` work cleanly.'],
                fixes=[Fix(
                    title=f'Wrap `{mod_name}` in quotes',
                    applicability="MachineApplicable",
                    edits=[TextEdit(
                        file=self.file,
                        line=sp.line,
                        col=sp.col,
                        end_line=sp.end_line,
                        end_col=sp.end_col,
                        replacement=f'"{mod_name}"',
                    )],
                    display=f'use python "{mod_name}"',
                )],
            )
        else:
            self._error(
                code="E004",
                message='Expected a quoted Python module name after `use python`, such as `"math"`.',
                span=mod_tok.span(self.file),
                fixes=[Fix(title='Add a quoted module name', applicability="HasPlaceholders", display='use python "math"')],
            )

        alias = mod_name.split(".")[-1] if mod_name else ""
        if self.match("KW_AS"):
            alias_tok = self.expect("IDENT", "an alias name")
            alias = alias_tok.text
            end_tok = alias_tok

        return UsePythonStmt(
            module=mod_name,
            alias=alias,
            span=_span_between(self.file, kw.span(self.file), end_tok.span(self.file)),
            start_tok=kw.index,
            end_tok=end_tok.index,
        )

    def parse_assign_or_cmd_or_expr(self) -> Stmt:
        tok = self.cur()
        nxt = self.peek()

        # Check D-003 statement-level command call.
        if tok.kind == "IDENT":
            # Built-in command followed by operator (`print -x` -> E013, `print -7 div 2` allowed for negative literal).
            if tok.text in BUILTIN_COMMANDS and nxt.kind in ("MINUS", "PLUS"):
                after_op = self.peek(2)
                is_neg_literal = (
                    nxt.kind == "MINUS"
                    and not self._has_space_between(nxt, after_op)
                    and after_op.kind in ("INT", "FLOAT", "MONEY")
                )
                if not is_neg_literal:
                    cmd_tok = self.advance()
                    arg = self.parse_expr()
                    arg_src = self._source_slice(arg.span, arg.span)
                    sp = _span_between(self.file, cmd_tok.span(self.file), arg.span)
                    self._error(
                        code="E013",
                        message=f"Put parentheses around `{arg_src}`: write `{cmd_tok.text}({arg_src})`.",
                        span=sp,
                        notes=[f"Without parentheses, `{cmd_tok.text} {arg_src}` looks like subtraction or addition."],
                        fixes=[Fix(
                            title=f"Write `{cmd_tok.text}({arg_src})`",
                            applicability="MachineApplicable",
                            edits=[TextEdit(
                                file=self.file,
                                line=cmd_tok.line,
                                col=cmd_tok.col,
                                end_line=arg.span.end_line,
                                end_col=arg.span.end_col,
                                replacement=f"{cmd_tok.text}({arg_src})",
                            )],
                            display=f"{cmd_tok.text}({arg_src})",
                        )],
                    )
                    callee = Ident(cmd_tok.text, cmd_tok.span(self.file), cmd_tok.index, cmd_tok.index)
                    call = CallExpr(
                        callee=callee,
                        args=[CallArg(None, arg, arg.span, arg.start_tok, arg.end_tok)],
                        is_command=True,
                        span=sp,
                        start_tok=cmd_tok.index,
                        end_tok=arg.end_tok,
                    )
                    return ExprStmt(call, sp, cmd_tok.index, arg.end_tok)

                # Negative number literal right after built-in command (`print -7 div 2`).
                return self._parse_cmd_call()

            if nxt.kind in CMD_ARG_STARTERS:
                # `foo(a, b)` and `xs[0]` with no space before `(`/ `[` are postfix expressions (can be chained/assigned).
                # `print (a + b)` or `print [1, 2]` with space before `(`/`[` or any other starter is a command call.
                if nxt.kind not in ("LPAREN", "LBRACKET") or self._has_space_between(tok, nxt):
                    return self._parse_cmd_call()

        expr = self.parse_expr()
        if self.match("EQ"):
            val = self.parse_expr()
            if not isinstance(expr, (Ident, FieldExpr, IndexExpr)):
                self._error(
                    code="E006",
                    message="You can only assign to a variable, record field, or list slot.",
                    span=expr.span,
                    fixes=[Fix(title="Assign to a `var` name on the left of `=`", applicability="HasPlaceholders", display="var x = ...")],
                )
            return AssignStmt(
                target=expr,
                value=val,
                span=_span_between(self.file, expr.span, val.span),
                start_tok=expr.start_tok,
                end_tok=val.end_tok,
            )
        return ExprStmt(expr=expr, span=expr.span, start_tok=expr.start_tok, end_tok=expr.end_tok)

    def _parse_cmd_call(self) -> ExprStmt:
        cmd_tok = self.advance()
        callee = Ident(cmd_tok.text, cmd_tok.span(self.file), cmd_tok.index, cmd_tok.index)
        args: list[CallArg] = []
        first = self.parse_expr()
        args.append(CallArg(None, first, first.span, first.start_tok, first.end_tok))
        while self.match("COMMA"):
            nxt_arg = self.parse_expr()
            args.append(CallArg(None, nxt_arg, nxt_arg.span, nxt_arg.start_tok, nxt_arg.end_tok))
        last = args[-1]
        sp = _span_between(self.file, cmd_tok.span(self.file), last.span)
        call = CallExpr(
            callee=callee,
            args=args,
            is_command=True,
            span=sp,
            start_tok=cmd_tok.index,
            end_tok=last.end_tok,
        )
        return ExprStmt(expr=call, span=sp, start_tok=cmd_tok.index, end_tok=last.end_tok)

    def parse_if(self) -> IfStmt:
        if_tok = self.advance()
        cond = self.parse_expr()
        body = self.parse_block("if", if_tok)
        branches = [IfBranch(condition=cond, body=body, span=_span_between(self.file, if_tok.span(self.file), cond.span))]
        else_body: list[Stmt] = []
        end_tok = body[-1].end_tok if body else cond.end_tok
        end_span = body[-1].span if body else cond.span

        self._skip_newlines()
        while self.cur().kind == "KW_ELSE":
            else_tok = self.advance()
            if self.cur().kind == "KW_IF":
                elif_tok = self.advance()
                econd = self.parse_expr()
                ebody = self.parse_block("else if", elif_tok)
                branches.append(IfBranch(condition=econd, body=ebody, span=_span_between(self.file, else_tok.span(self.file), econd.span)))
                if ebody:
                    end_tok = ebody[-1].end_tok
                    end_span = ebody[-1].span
                self._skip_newlines()
            else:
                else_body = self.parse_block("else", else_tok)
                if else_body:
                    end_tok = else_body[-1].end_tok
                    end_span = else_body[-1].span
                break

        return IfStmt(
            branches=branches,
            else_body=else_body,
            span=_span_between(self.file, if_tok.span(self.file), end_span),
            start_tok=if_tok.index,
            end_tok=end_tok,
        )

    def parse_while(self) -> WhileStmt:
        kw = self.advance()
        cond = self.parse_expr()
        body = self.parse_block("while", kw)
        end_span = body[-1].span if body else cond.span
        end_tok = body[-1].end_tok if body else cond.end_tok
        return WhileStmt(
            condition=cond,
            body=body,
            span=_span_between(self.file, kw.span(self.file), end_span),
            start_tok=kw.index,
            end_tok=end_tok,
        )

    def parse_for(self) -> ForStmt:
        kw = self.advance()
        var_tok = self.expect("IDENT", "a loop variable name")
        self.expect("KW_IN", "`in`")
        it = self.parse_expr()
        body = self.parse_block("for", kw)
        end_span = body[-1].span if body else it.span
        end_tok = body[-1].end_tok if body else it.end_tok
        return ForStmt(
            var_name=var_tok.text,
            iterable=it,
            body=body,
            span=_span_between(self.file, kw.span(self.file), end_span),
            start_tok=kw.index,
            end_tok=end_tok,
        )

    def parse_fn(self) -> FnDecl:
        kw = self.advance()
        name_tok = self.expect("IDENT", "a function name")
        self.expect("LPAREN", "`(`")
        params: list[Param] = []
        if self.cur().kind != "RPAREN":
            while True:
                p_tok = self.expect("IDENT", "a parameter name")
                tref: TypeRef | None = None
                end_sp = p_tok.span(self.file)
                end_i = p_tok.index
                if self.match("COLON"):
                    tref = self.parse_type_ref()
                    end_sp = tref.span
                    end_i = tref.end_tok
                params.append(Param(
                    name=p_tok.text,
                    type_ref=tref,
                    span=_span_between(self.file, p_tok.span(self.file), end_sp),
                    start_tok=p_tok.index,
                    end_tok=end_i,
                ))
                if not self.match("COMMA"):
                    break
        rp = self.expect("RPAREN", "`)`")
        ret_type: TypeRef | None = None
        if self.match("ARROW"):
            ret_type = self.parse_type_ref()
        body = self.parse_block("fn", kw)
        end_span = body[-1].span if body else (ret_type.span if ret_type else rp.span(self.file))
        end_tok = body[-1].end_tok if body else (ret_type.end_tok if ret_type else rp.index)
        return FnDecl(
            name=name_tok.text,
            params=params,
            return_type=ret_type,
            body=body,
            span=_span_between(self.file, kw.span(self.file), end_span),
            start_tok=kw.index,
            end_tok=end_tok,
        )

    def parse_record(self) -> RecordDecl:
        kw = self.advance()
        name_tok = self.expect("IDENT", "a record name")
        self._check_trailing_colon("record")
        if self.cur().kind == "NEWLINE":
            self.advance()
        self._skip_newlines()
        fields: list[FieldDecl] = []
        if self.cur().kind != "INDENT":
            self._error(
                code="E007",
                message=f"Expected indented fields after `record {name_tok.text}`.",
                span=kw.span(self.file),
                fixes=[Fix(title="Indent record fields by 4 spaces", applicability="HasPlaceholders", display="    x: Float")],
            )
            return RecordDecl(name_tok.text, fields, kw.span(self.file), kw.index, name_tok.index)
        self.advance()  # INDENT
        self._skip_newlines()
        while self.cur().kind not in ("DEDENT", "EOF"):
            f_tok = self.expect("IDENT", "a field name")
            self.expect("COLON", "`:`")
            tref = self.parse_type_ref()
            fields.append(FieldDecl(
                name=f_tok.text,
                type_ref=tref,
                span=_span_between(self.file, f_tok.span(self.file), tref.span),
                start_tok=f_tok.index,
                end_tok=tref.end_tok,
            ))
            if self.cur().kind == "NEWLINE":
                self.advance()
            self._skip_newlines()
        if self.cur().kind == "DEDENT":
            self.advance()
        end_span = fields[-1].span if fields else name_tok.span(self.file)
        end_tok = fields[-1].end_tok if fields else name_tok.index
        return RecordDecl(
            name=name_tok.text,
            fields=fields,
            span=_span_between(self.file, kw.span(self.file), end_span),
            start_tok=kw.index,
            end_tok=end_tok,
        )

    def parse_type_ref(self) -> TypeRef:
        name_tok = self.expect("IDENT", "a kind name (such as Int, Float, Str, Bool, List[Int], Money[USD])")
        args: list[TypeRef] = []
        end_sp = name_tok.span(self.file)
        end_i = name_tok.index
        if self.match("LBRACKET"):
            while True:
                args.append(self.parse_type_ref())
                if not self.match("COMMA"):
                    break
            rb = self.expect("RBRACKET", "`]`")
            end_sp = rb.span(self.file)
            end_i = rb.index
        return TypeRef(
            name=name_tok.text,
            args=args,
            span=_span_between(self.file, name_tok.span(self.file), end_sp),
            start_tok=name_tok.index,
            end_tok=end_i,
        )

    # ---------- Expressions ----------

    def parse_expr(self) -> Expr:
        return self.parse_or()

    def parse_or(self) -> Expr:
        left = self.parse_and()
        while self.match("KW_OR"):
            right = self.parse_and()
            left = BinaryOp("or", left, right, _span_between(self.file, left.span, right.span), left.start_tok, right.end_tok)
        return left

    def parse_and(self) -> Expr:
        left = self.parse_not()
        while self.match("KW_AND"):
            right = self.parse_not()
            left = BinaryOp("and", left, right, _span_between(self.file, left.span, right.span), left.start_tok, right.end_tok)
        return left

    def parse_not(self) -> Expr:
        if self.cur().kind == "KW_NOT":
            kw = self.advance()
            op = self.parse_not()
            return UnaryOp("not", op, _span_between(self.file, kw.span(self.file), op.span), kw.index, op.end_tok)
        return self.parse_cmp()

    def parse_cmp(self) -> Expr:
        left = self.parse_range()
        if self.cur().kind in CMP_OPS:
            op_tok = self.advance()
            op_str = CMP_OPS[op_tok.kind]
            mid = self.parse_range()
            expr: Expr = BinaryOp(op_str, left, mid, _span_between(self.file, left.span, mid.span), left.start_tok, mid.end_tok)
            if self.cur().kind in CMP_OPS:
                op2_tok = self.advance()
                op2_str = CMP_OPS[op2_tok.kind]
                right = self.parse_range()
                mid_src = self._source_slice(mid.span, mid.span)
                sp = _span_between(self.file, left.span, right.span)
                left_src = self._source_slice(left.span, left.span)
                right_src = self._source_slice(right.span, right.span)
                fixed = f"{left_src} {op_str} {mid_src} and {mid_src} {op2_str} {right_src}"
                self._error(
                    code="E014",
                    message="Chained comparisons are not allowed; join the two checks with `and`.",
                    span=sp,
                    fixes=[Fix(
                        title=f"Write `{fixed}`",
                        applicability="MachineApplicable",
                        edits=[TextEdit(
                            file=self.file,
                            line=sp.line,
                            col=sp.col,
                            end_line=sp.end_line,
                            end_col=sp.end_col,
                            replacement=fixed,
                        )],
                        display=fixed,
                    )],
                )
            return expr
        return left

    def parse_range(self) -> Expr:
        left = self.parse_sum()
        if self.cur().kind in ("DOTDOT", "DOTDOTLT"):
            op = self.advance()
            right = self.parse_sum()
            return RangeExpr(
                start=left,
                end=right,
                inclusive=(op.kind == "DOTDOT"),
                span=_span_between(self.file, left.span, right.span),
                start_tok=left.start_tok,
                end_tok=right.end_tok,
            )
        return left

    def parse_sum(self) -> Expr:
        left = self.parse_term()
        while self.cur().kind in ("PLUS", "MINUS"):
            op = self.advance()
            right = self.parse_term()
            left = BinaryOp(op.text, left, right, _span_between(self.file, left.span, right.span), left.start_tok, right.end_tok)
        return left

    def parse_term(self) -> Expr:
        left = self.parse_unary()
        while self.cur().kind in ("STAR", "SLASH", "KW_DIV", "KW_MOD", "PERCENT", "SLASHSLASH"):
            op = self.advance()
            if op.kind == "PERCENT":
                # Tolerant habit fix (D-041): binary `%` -> E005 with fix `mod`.
                right = self.parse_unary()
                self._error(
                    code="E005",
                    message="Use `mod` for remainder; `%` is reserved for percentages like `5% of $200`.",
                    span=op.span(self.file),
                    notes=["Write `a mod b` for remainder and `a div b` for whole-number floor division."],
                    fixes=[Fix(
                        title="Replace `%` with `mod`",
                        applicability="MachineApplicable",
                        edits=[TextEdit(
                            file=self.file,
                            line=op.line,
                            col=op.col,
                            end_line=op.end_line,
                            end_col=op.end_col,
                            replacement="mod",
                        )],
                        display="replace `%` with `mod`",
                    )],
                )
                left = BinaryOp("mod", left, right, _span_between(self.file, left.span, right.span), left.start_tok, right.end_tok)
                continue
            if op.kind == "SLASHSLASH":
                right = self.parse_unary()
                self._error(
                    code="E006",
                    message="Use `div` instead of `//` for whole-number floor division.",
                    span=op.span(self.file),
                    fixes=[Fix(
                        title="Replace `//` with `div`",
                        applicability="MachineApplicable",
                        edits=[TextEdit(
                            file=self.file,
                            line=op.line,
                            col=op.col,
                            end_line=op.end_line,
                            end_col=op.end_col,
                            replacement="div",
                        )],
                        display="replace `//` with `div`",
                    )],
                )
                left = BinaryOp("div", left, right, _span_between(self.file, left.span, right.span), left.start_tok, right.end_tok)
                continue
            right = self.parse_unary()
            left = BinaryOp(op.text, left, right, _span_between(self.file, left.span, right.span), left.start_tok, right.end_tok)
        return left

    def parse_unary(self) -> Expr:
        if self.cur().kind == "MINUS":
            op = self.advance()
            operand = self.parse_unary()
            return UnaryOp("-", operand, _span_between(self.file, op.span(self.file), operand.span), op.index, operand.end_tok)
        return self.parse_percent()

    def parse_percent(self) -> Expr:
        expr = self.parse_postfix()
        if self.cur().kind == "PERCENT" and self.peek().kind == "RESERVED_LABEL" and self.peek().text == "of":
            pct_tok = self.advance()
            self.advance()  # `of`
            target = self.parse_unary()
            if isinstance(expr, IntLit):
                pct_str = str(expr.value)
            elif isinstance(expr, FloatLit):
                pct_str = str(expr.value)
            else:
                pct_str = "0"
                self._error(
                    code="E006",
                    message="Write a number directly before `% of`, such as `5% of $200`.",
                    span=expr.span,
                    fixes=[Fix(title="Put a number before `% of`", applicability="HasPlaceholders", display="5% of $200")],
                )
            return PercentOf(
                percent_str=pct_str,
                target=target,
                span=_span_between(self.file, expr.span, target.span),
                start_tok=expr.start_tok,
                end_tok=target.end_tok,
            )
        return expr

    def parse_postfix(self) -> Expr:
        expr = self.parse_atom()
        while True:
            if self.cur().kind == "LPAREN":
                self.advance()
                args: list[CallArg] = []
                if self.cur().kind != "RPAREN":
                    while True:
                        if self.cur().kind == "IDENT" and self.peek().kind == "COLON":
                            nm = self.advance()
                            self.advance()  # `:`
                            val = self.parse_expr()
                            args.append(CallArg(
                                name=nm.text,
                                value=val,
                                span=_span_between(self.file, nm.span(self.file), val.span),
                                start_tok=nm.index,
                                end_tok=val.end_tok,
                            ))
                        else:
                            val = self.parse_expr()
                            args.append(CallArg(None, val, val.span, val.start_tok, val.end_tok))
                        if not self.match("COMMA"):
                            break
                rp = self.expect("RPAREN", "`)`")
                expr = CallExpr(
                    callee=expr,
                    args=args,
                    is_command=False,
                    span=_span_between(self.file, expr.span, rp.span(self.file)),
                    start_tok=expr.start_tok,
                    end_tok=rp.index,
                )
            elif self.cur().kind == "LBRACKET":
                self.advance()
                idx = self.parse_expr()
                rb = self.expect("RBRACKET", "`]`")
                expr = IndexExpr(
                    target=expr,
                    index=idx,
                    span=_span_between(self.file, expr.span, rb.span(self.file)),
                    start_tok=expr.start_tok,
                    end_tok=rb.index,
                )
            elif self.cur().kind == "DOT":
                self.advance()
                fld = self.expect("IDENT", "a field or method name")
                expr = FieldExpr(
                    target=expr,
                    field=fld.text,
                    span=_span_between(self.file, expr.span, fld.span(self.file)),
                    start_tok=expr.start_tok,
                    end_tok=fld.index,
                )
            else:
                break
        return expr

    def parse_atom(self) -> Expr:
        tok = self.cur()
        if tok.kind in ("RESERVED", "RESERVED_LABEL"):
            self._reserved_error(tok)
            self.advance()
            return Ident(tok.text, tok.span(self.file), tok.index, tok.index)

        if tok.kind in ("INT", "FLOAT"):
            self.advance()
            is_float = tok.kind == "FLOAT"
            val: int | float = float(tok.text) if is_float else int(tok.text)
            # Check for built-in or misspelled unit literal on the SAME line (`3 shares`, `200 days`, `3 share`).
            nxt = self.cur()
            if nxt.kind == "IDENT" and nxt.line == tok.line and nxt.text != "of":
                if nxt.text in BUILTIN_UNITS:
                    u_tok = self.advance()
                    return UnitLit(
                        amount=val,
                        is_float=is_float,
                        unit=u_tok.text,
                        span=_span_between(self.file, tok.span(self.file), u_tok.span(self.file)),
                        start_tok=tok.index,
                        end_tok=u_tok.index,
                    )
                suggestion = suggest_similar(nxt.text, BUILTIN_UNITS, max_distance=2)
                if suggestion is not None:
                    u_tok = self.advance()
                    self._error(
                        code="E043",
                        message=f"Unknown unit `{u_tok.text}`; did you mean `{suggestion}`?",
                        span=u_tok.span(self.file),
                        notes=["Built-in unit literals in 0.1 are `shares` and `days`."],
                        fixes=[Fix(
                            title=f"Change `{u_tok.text}` to `{suggestion}`",
                            applicability="MachineApplicable",
                            edits=[TextEdit(
                                file=self.file,
                                line=u_tok.line,
                                col=u_tok.col,
                                end_line=u_tok.end_line,
                                end_col=u_tok.end_col,
                                replacement=suggestion,
                            )],
                            display=f"{tok.text} {suggestion}",
                        )],
                    )
                    return UnitLit(
                        amount=val,
                        is_float=is_float,
                        unit=suggestion,
                        span=_span_between(self.file, tok.span(self.file), u_tok.span(self.file)),
                        start_tok=tok.index,
                        end_tok=u_tok.index,
                    )
            if is_float:
                return FloatLit(float(val), tok.span(self.file), tok.index, tok.index)
            return IntLit(int(val), tok.span(self.file), tok.index, tok.index)

        if tok.kind == "MONEY":
            self.advance()
            currency = CURRENCY_CHARS.get(tok.text[0], "USD")
            amount_str = tok.text[1:]
            return MoneyLit(amount_str, currency, tok.span(self.file), tok.index, tok.index)

        if tok.kind == "STRING":
            self.advance()
            parts = self._parse_string_parts(tok)
            return StrLit(parts, tok.span(self.file), tok.index, tok.index)

        if tok.kind == "KW_TRUE":
            self.advance()
            return BoolLit(True, tok.span(self.file), tok.index, tok.index)

        if tok.kind == "KW_FALSE":
            self.advance()
            return BoolLit(False, tok.span(self.file), tok.index, tok.index)

        if tok.kind == "IDENT":
            self.advance()
            return Ident(tok.text, tok.span(self.file), tok.index, tok.index)

        if tok.kind == "LBRACKET":
            lb = self.advance()
            items: list[Expr] = []
            if self.cur().kind != "RBRACKET":
                while True:
                    items.append(self.parse_expr())
                    if not self.match("COMMA"):
                        break
                    if self.cur().kind == "RBRACKET":
                        break
            rb = self.expect("RBRACKET", "`]`")
            return ListLit(items, _span_between(self.file, lb.span(self.file), rb.span(self.file)), lb.index, rb.index)

        if tok.kind == "LPAREN":
            self.advance()
            inner = self.parse_expr()
            self.expect("RPAREN", "`)`")
            return inner

        self._error(
            code="E006",
            message=f"Expected a value or expression, but found `{tok.text or tok.kind}`.",
            span=tok.span(self.file),
            fixes=[Fix(title="Write a valid expression here", applicability="HasPlaceholders", display="1")],
        )
        if tok.kind not in ("NEWLINE", "DEDENT", "EOF"):
            self.advance()
        return IntLit(0, tok.span(self.file), tok.index, tok.index)

    def _unquote_plain(self, tok: Token) -> str:
        raw = tok.text
        inner = raw[1:-1] if len(raw) >= 2 and raw.startswith('"') and raw.endswith('"') else raw.lstrip('"')
        return self._unescape(inner)

    def _unescape(self, text: str) -> str:
        out: list[str] = []
        i = 0
        n = len(text)
        escapes = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\", "{": "{", "}": "}"}
        while i < n:
            if text[i] == "\\" and i + 1 < n and text[i + 1] in escapes:
                out.append(escapes[text[i + 1]])
                i += 2
            else:
                out.append(text[i])
                i += 1
        return "".join(out)

    def _parse_string_parts(self, tok: Token) -> list[str | Expr]:
        raw = tok.text
        inner = raw[1:-1] if len(raw) >= 2 and raw.startswith('"') and raw.endswith('"') else raw.lstrip('"')
        parts: list[str | Expr] = []
        buf: list[str] = []
        i = 0
        n = len(inner)
        base_col = tok.col + 1  # right after opening `"`
        escapes = {"n": "\n", "t": "\t", "r": "\r", '"': '"', "\\": "\\", "{": "{", "}": "}"}

        while i < n:
            ch = inner[i]
            if ch == "\\" and i + 1 < n and inner[i + 1] in escapes:
                buf.append(escapes[inner[i + 1]])
                i += 2
                continue
            if ch == "{":
                if buf:
                    parts.append("".join(buf))
                    buf.clear()
                expr_start = i + 1
                depth = 1
                j = expr_start
                in_quote = False
                while j < n and depth > 0:
                    c = inner[j]
                    if c == "\\" and j + 1 < n:
                        j += 2
                        continue
                    if c == '"':
                        in_quote = not in_quote
                    elif not in_quote:
                        if c == "{":
                            depth += 1
                        elif c == "}":
                            depth -= 1
                            if depth == 0:
                                break
                    j += 1
                if depth != 0:
                    self._error(
                        code="E008",
                        message="Unclosed `{` inside text interpolation.",
                        span=Span(self.file, tok.line, base_col + i, tok.line, base_col + n),
                        fixes=[Fix(title="Close `{...}` with `}`", applicability="HasPlaceholders", display="{name}")],
                    )
                    break
                expr_src = inner[expr_start:j]
                if not expr_src.strip():
                    self._error(
                        code="E008",
                        message="Empty `{}` placeholder in text; put an expression inside or write `\\{`.",
                        span=Span(self.file, tok.line, base_col + i, tok.line, base_col + j + 1),
                        fixes=[Fix(title="Put a variable or expression inside `{...}`", applicability="HasPlaceholders", display="{x}")],
                    )
                else:
                    try:
                        sub_stream = lex(
                            expr_src,
                            self.file,
                            start_line=tok.line,
                            start_col=base_col + expr_start,
                            track_indent=False,
                        )
                        sub_parser = Parser(sub_stream)
                        sub_expr = sub_parser.parse_expr()
                        if sub_parser.cur().kind != "EOF":
                            bad = sub_parser.cur()
                            sub_parser._error(
                                code="E008",
                                message=f"Unexpected `{bad.text}` inside `{{...}}` text placeholder.",
                                span=bad.span(self.file),
                            )
                        self.errors.extend(sub_parser.errors)
                        parts.append(sub_expr)
                    except GencaiError as exc:
                        self.errors.extend(exc.diagnostics)
                i = j + 1
                continue
            if ch == "}":
                self._error(
                    code="E008",
                    message="Unmatched `}` inside text; write `\\}` for a literal brace.",
                    span=Span(self.file, tok.line, base_col + i, tok.line, base_col + i + 1),
                    fixes=[Fix(title="Escape `}` as `\\}`", applicability="MachineApplicable", edits=[
                        TextEdit(self.file, tok.line, base_col + i, tok.line, base_col + i + 1, "\\}")
                    ], display="\\}")],
                )
                i += 1
                continue
            buf.append(ch)
            i += 1

        if buf or not parts:
            parts.append("".join(buf))
        return parts


def parse(source: str, file: str = "<input>") -> tuple[TokenStream, Program]:
    """Lex and parse `source` into `(TokenStream, Program)`. Raises GencaiError on errors."""
    stream = lex(source, file)
    prog = Parser(stream).parse_program()
    return stream, prog
