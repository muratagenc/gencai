# Copyright 2026 Murat A. Genc. Apache-2.0.
"""AST nodes with token-index spans for gencai 0.1 (D-024).

Every node records `start_tok` and `end_tok` (indices into `TokenStream.tokens`)
plus source `span` so both `gencai fmt` (0.2) and diagnostics/codegen (0.1) share one tree.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from gencai.diagnostics import Span


@dataclass(frozen=True)
class TypeRef:
    name: str
    args: list[TypeRef]
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class Param:
    name: str
    type_ref: TypeRef | None
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class FieldDecl:
    name: str
    type_ref: TypeRef
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class CallArg:
    name: str | None   # None for positional, field/param name for `x: expr`
    value: Expr
    span: Span
    start_tok: int
    end_tok: int


# ---------- Expressions ----------

class Expr:
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class IntLit(Expr):
    value: int
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class FloatLit(Expr):
    value: float
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class BoolLit(Expr):
    value: bool
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class MoneyLit(Expr):
    amount_str: str
    currency: str
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class UnitLit(Expr):
    amount: int | float
    is_float: bool
    unit: str
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class StrLit(Expr):
    parts: list[str | Expr]   # literal text fragments interleaved with interpolated Exprs
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class Ident(Expr):
    name: str
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class ListLit(Expr):
    items: list[Expr]
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class UnaryOp(Expr):
    op: str     # "-" | "not"
    operand: Expr
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class BinaryOp(Expr):
    op: str     # "+"|"-"|"*"|"/"|"div"|"mod"|"=="|"!="|"<"|"<="|">"|">="|"and"|"or"
    left: Expr
    right: Expr
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class RangeExpr(Expr):
    start: Expr
    end: Expr
    inclusive: bool
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class PercentOf(Expr):
    percent_str: str
    target: Expr
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class CallExpr(Expr):
    callee: Expr
    args: list[CallArg]
    is_command: bool
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class IndexExpr(Expr):
    target: Expr
    index: Expr
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class FieldExpr(Expr):
    target: Expr
    field: str
    span: Span
    start_tok: int
    end_tok: int


# ---------- Statements ----------

class Stmt:
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class LetStmt(Stmt):
    name: str
    mutable: bool    # False = let, True = var
    type_ref: TypeRef | None
    value: Expr
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class AssignStmt(Stmt):
    target: Expr     # Ident | FieldExpr | IndexExpr
    value: Expr
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class ReturnStmt(Stmt):
    value: Expr | None
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class UsePythonStmt(Stmt):
    module: str
    alias: str
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class ExprStmt(Stmt):
    expr: Expr
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class TrailingIfStmt(Stmt):
    body: Stmt
    condition: Expr
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class IfBranch:
    condition: Expr
    body: list[Stmt]
    span: Span


@dataclass(frozen=True)
class IfStmt(Stmt):
    branches: list[IfBranch]
    else_body: list[Stmt]
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class WhileStmt(Stmt):
    condition: Expr
    body: list[Stmt]
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class ForStmt(Stmt):
    var_name: str
    iterable: Expr
    body: list[Stmt]
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class FnDecl(Stmt):
    name: str
    params: list[Param]
    return_type: TypeRef | None
    body: list[Stmt]
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class RecordDecl(Stmt):
    name: str
    fields: list[FieldDecl]
    span: Span
    start_tok: int
    end_tok: int


@dataclass(frozen=True)
class Program:
    file: str
    stmts: list[Stmt] = field(default_factory=list)
    start_tok: int = 0
    end_tok: int = 0
