# Copyright 2026 Murat A. Genc. Apache-2.0.
"""gencai 0.1 runtime helpers: checked Int64, D-033 value copying, bounds checks, display, source-mapped errors."""
from __future__ import annotations

import importlib
import sys
import traceback
from decimal import Decimal, localcontext
from typing import Any

from gencai.diagnostics import Diagnostic, GencaiError, Fix, Span, TextEdit
from gencai.money import Money, Quantity, _d128

INT64_MIN = -(1 << 63)
INT64_MAX = (1 << 63) - 1


def _span(file: str, line: int, col: int, width: int = 1) -> Span:
    return Span(file=file, line=line, col=col, end_line=line, end_col=col + max(1, width))


def check_i64(value: int, file: str, line: int, col: int) -> int:
    """Enforce 64-bit signed integer bounds (D-007, E030)."""
    if value < INT64_MIN or value > INT64_MAX:
        direction = "too big" if value > INT64_MAX else "too small"
        raise GencaiError([
            Diagnostic(
                code="E030",
                message=f"Whole number is {direction} to fit in 64 bits (limit is {INT64_MIN}..{INT64_MAX}).",
                spans=[_span(file, line, col)],
                notes=["gencai stops on whole-number overflow instead of wrapping around silently."],
                fixes=[Fix(
                    title="Use a decimal number (Float) if you need a larger range",
                    applicability="MaybeIncorrect",
                    display="use a decimal number like 9223372036854775807.0",
                )],
            )
        ])
    return value


def exc_add(a: Any, b: Any, file: str, line: int, col: int) -> Any:
    if isinstance(a, int) and not isinstance(a, bool) and isinstance(b, int) and not isinstance(b, bool):
        return check_i64(a + b, file, line, col)
    res = a + b
    if isinstance(res, Quantity) and isinstance(res.amount, int) and not isinstance(res.amount, bool):
        check_i64(res.amount, file, line, col)
    return res


def exc_sub(a: Any, b: Any, file: str, line: int, col: int) -> Any:
    if isinstance(a, int) and not isinstance(a, bool) and isinstance(b, int) and not isinstance(b, bool):
        return check_i64(a - b, file, line, col)
    res = a - b
    if isinstance(res, Quantity) and isinstance(res.amount, int) and not isinstance(res.amount, bool):
        check_i64(res.amount, file, line, col)
    return res


def exc_mul(a: Any, b: Any, file: str, line: int, col: int) -> Any:
    if isinstance(a, int) and not isinstance(a, bool) and isinstance(b, int) and not isinstance(b, bool):
        return check_i64(a * b, file, line, col)
    if isinstance(a, Money) and isinstance(b, (int, float, Decimal)) and not isinstance(b, bool):
        return a.mul_scalar(b)
    if isinstance(b, Money) and isinstance(a, (int, float, Decimal)) and not isinstance(a, bool):
        return b.mul_scalar(a)
    if isinstance(a, Quantity) and isinstance(b, (int, float)) and not isinstance(b, bool):
        res = a.mul_scalar(b)
        if isinstance(res.amount, int) and not isinstance(res.amount, bool):
            check_i64(res.amount, file, line, col)
        return res
    if isinstance(b, Quantity) and isinstance(a, (int, float)) and not isinstance(a, bool):
        res = b.mul_scalar(a)
        if isinstance(res.amount, int) and not isinstance(res.amount, bool):
            check_i64(res.amount, file, line, col)
        return res
    return a * b


def exc_neg(a: Any, file: str, line: int, col: int) -> Any:
    if isinstance(a, int) and not isinstance(a, bool):
        return check_i64(-a, file, line, col)
    res = -a
    if isinstance(res, Quantity) and isinstance(res.amount, int) and not isinstance(res.amount, bool):
        check_i64(res.amount, file, line, col)
    return res


def _zero_div_error(file: str, line: int, col: int, op: str) -> GencaiError:
    return GencaiError([
        Diagnostic(
            code="E031",
            message=f"Cannot perform `{op}` with zero as the divisor.",
            spans=[_span(file, line, col)],
            notes=["Dividing or taking a remainder by zero has no answer."],
            fixes=[Fix(
                title="Guard against zero before dividing",
                applicability="HasPlaceholders",
                display="if d != 0",
            )],
        )
    ])


def exc_truediv(a: Any, b: Any, file: str, line: int, col: int) -> Any:
    if isinstance(b, (int, float, Decimal)) and not isinstance(b, bool) and b == 0:
        raise _zero_div_error(file, line, col, "/")
    if isinstance(a, (int, float)) and not isinstance(a, bool) and isinstance(b, (int, float)) and not isinstance(b, bool):
        return float(a) / float(b)
    return a / b


def exc_div(a: Any, b: Any, file: str, line: int, col: int) -> int:
    """Floor division on Int64 (D-007): -7 div 2 == -4, INT64_MIN div -1 -> E030."""
    if b == 0:
        raise _zero_div_error(file, line, col, "div")
    return check_i64(a // b, file, line, col)


def exc_mod(a: Any, b: Any, file: str, line: int, col: int) -> int:
    """Remainder with sign of divisor (D-007): -7 mod 2 == 1."""
    if b == 0:
        raise _zero_div_error(file, line, col, "mod")
    return check_i64(a % b, file, line, col)


def exc_percent_of(pct_str: str, value: Any, file: str, line: int, col: int) -> Any:
    pct = Decimal(pct_str)
    if isinstance(value, Money):
        return value.percent_of(pct)
    if isinstance(value, Quantity):
        with localcontext(_d128()):
            return Quantity(float(Decimal(str(value.amount)) * pct / Decimal(100)), value.unit)
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        with localcontext(_d128()):
            return float(Decimal(str(value)) * pct / Decimal(100))
    raise GencaiError([
        Diagnostic(
            code="E040",
            message="Cannot take a percentage of this value.",
            spans=[_span(file, line, col)],
        )
    ])


def exc_range(start: int, end: int, inclusive: bool) -> range:
    """Range semantics (D-039): inclusive `..` or exclusive `..<`, ascending +1, empty if reversed."""
    if inclusive:
        return range(start, end + 1) if start <= end else range(0)
    return range(start, end) if start < end else range(0)


class ExcRecord:
    """Base class for gencai records supporting value-semantic copying and clean display."""

    _exc_record_name: str = "Record"
    _exc_fields: tuple[str, ...] = ()
    _exc_attrs: tuple[str, ...] = ()

    def __init__(self, **kwargs: Any) -> None:
        attrs = self._exc_attrs or self._exc_fields
        for attr in attrs:
            setattr(self, attr, exc_copy(kwargs[attr]))

    def _exc_clone(self) -> ExcRecord:
        cls = type(self)
        obj = cls.__new__(cls)
        attrs = self._exc_attrs or self._exc_fields
        for attr in attrs:
            setattr(obj, attr, exc_copy(getattr(self, attr)))
        return obj

    def __eq__(self, other: object) -> bool:
        if type(self) is not type(other):
            return False
        attrs = self._exc_attrs or self._exc_fields
        return all(getattr(self, attr) == getattr(other, attr) for attr in attrs)

    def __repr__(self) -> str:
        attrs = self._exc_attrs or self._exc_fields
        inner = ", ".join(
            f"{fname}: {exc_format(getattr(self, attr))}"
            for fname, attr in zip(self._exc_fields, attrs)
        )
        return f"{self._exc_record_name}({inner})"


class ExcList(list):
    """gencai List with checked methods and value-semantic copy."""

    def length(self) -> int:
        return len(self)

    def is_empty(self) -> bool:
        return len(self) == 0

    def contains(self, item: Any) -> bool:
        return item in self

    def append(self, item: Any) -> None:  # type: ignore[override]
        super().append(exc_copy(item))


def exc_copy(val: Any) -> Any:
    """D-033 value-semantics deep copy for gencai lists and records ONLY.

    Immutable scalars, strings, Money, Quantity, range, and opaque Python `Any` objects
    (modules, file handles, etc.) are returned unchanged without calling copy.deepcopy.
    """
    if isinstance(val, ExcList):
        return ExcList(exc_copy(x) for x in val)
    if isinstance(val, ExcRecord):
        return val._exc_clone()
    return val


def exc_index_ref(
    seq: Any,
    idx: int,
    file: str,
    line: int,
    col: int,
    expr_name: str = "",
    idx_span: tuple[int, int, int] | None = None,
) -> Any:
    """Bounds-checked index returning the live element reference (for mutation receivers)."""
    if isinstance(seq, (ExcList, list, str)):
        n = len(seq)
        if idx < 0 or idx >= n:
            is_text = isinstance(seq, str)
            kind_noun = "text" if is_text else "list"
            unit_noun = "characters" if is_text else "items"
            edits: list[TextEdit] = []
            applicability = "MaybeIncorrect"
            if n == 0:
                msg = f"Index {idx} is out of range because the {kind_noun} is empty (0 {unit_noun})."
                fix_display = f"check `not {expr_name or 'items'}.is_empty()` first"
            else:
                msg = f"Index {idx} is out of range for a {kind_noun} with {n} {unit_noun} (valid positions are 0..{n - 1})."
                target = expr_name or ("text" if is_text else "items")
                fix_display = f"{target}[{n - 1}]"
                if idx_span is not None:
                    iline, icol, iend_col = idx_span
                    edits = [TextEdit(file, iline, icol, iline, iend_col, str(n - 1))]
                    applicability = "MachineApplicable"
            raise GencaiError([
                Diagnostic(
                    code="E050",
                    message=msg,
                    spans=[_span(file, line, col)],
                    notes=[f"{kind_noun.capitalize()} positions start at 0."],
                    fixes=[Fix(
                        title=f"Use a position within the {kind_noun} bounds",
                        applicability=applicability,
                        edits=edits,
                        display=fix_display,
                    )],
                )
            ])
        return seq[idx]
    return seq[idx]


def exc_index_get(
    seq: Any,
    idx: int,
    file: str,
    line: int,
    col: int,
    expr_name: str = "",
    idx_span: tuple[int, int, int] | None = None,
) -> Any:
    """Bounds-checked index returning a D-033 value copy."""
    return exc_copy(exc_index_ref(seq, idx, file, line, col, expr_name, idx_span))


def exc_index_set(seq: Any, idx: int, val: Any, file: str, line: int, col: int, expr_name: str = "") -> None:
    if isinstance(seq, (ExcList, list)):
        n = len(seq)
        if idx < 0 or idx >= n:
            msg = (
                f"Index {idx} is out of range for a list with {n} items (valid positions are 0..{n - 1})."
                if n > 0 else f"Index {idx} is out of range because the list is empty (0 items)."
            )
            raise GencaiError([
                Diagnostic(
                    code="E050",
                    message=msg,
                    spans=[_span(file, line, col)],
                    notes=["List positions start at 0."],
                    fixes=[Fix(
                        title="Use a position within the list bounds",
                        applicability="MaybeIncorrect",
                        display=f"{expr_name or 'items'}[{max(0, n - 1)}]",
                    )],
                )
            ])
        seq[idx] = exc_copy(val)
        return
    seq[idx] = val


def exc_method(obj: Any, name: str, args: list[Any], file: str, line: int, col: int) -> Any:
    """Dispatch built-in gencai string/list methods or fall back to Python `Any` attributes."""
    if isinstance(obj, str):
        if name == "length":
            return len(obj)
        if name == "is_empty":
            return len(obj) == 0
        if name == "upper":
            return obj.upper()
        if name == "lower":
            return obj.lower()
        if name == "trim":
            return obj.strip()
        if name == "contains":
            return args[0] in obj
        if name == "split":
            return ExcList(obj.split(args[0]))
    if isinstance(obj, ExcList):
        if name == "length":
            return len(obj)
        if name == "is_empty":
            return len(obj) == 0
        if name == "append":
            obj.append(args[0])
            return None
        if name == "pop":
            if len(obj) == 0:
                raise GencaiError([
                    Diagnostic(
                        code="E050",
                        message="Cannot pop from an empty list (0 items).",
                        spans=[_span(file, line, col)],
                    )
                ])
            return obj.pop()
        if name == "contains":
            return args[0] in obj
    # Python interop (`Any`) method call.
    fn = getattr(obj, name)
    return fn(*args)


def _any_mismatch_error(val: Any, file: str, line: int, col: int) -> GencaiError:
    return GencaiError([
        Diagnostic(
            code="E052",
            message=f"Python returned `{val!r}`, which does not match the expected value here.",
            spans=[_span(file, line, col)],
            notes=["Values from Python are checked when first used in gencai."],
            fixes=[Fix(
                title="Match the value returned by Python",
                applicability="MaybeIncorrect",
                display="check the Python function's return value",
            )],
        )
    ])


def exc_check_any(val: Any, expected: str, file: str, line: int, col: int) -> Any:
    """Fail-closed transient check when a Python `Any` crosses into a concrete gencai kind (D-009)."""
    if expected in ("Any", "Unknown"):
        return val
    if expected == "Int":
        if isinstance(val, int) and not isinstance(val, bool):
            return check_i64(val, file, line, col)
        raise _any_mismatch_error(val, file, line, col)
    if expected == "Float":
        if isinstance(val, float):
            return val
        raise _any_mismatch_error(val, file, line, col)
    if expected == "Bool":
        if isinstance(val, bool):
            return val
        raise _any_mismatch_error(val, file, line, col)
    if expected == "Str":
        if isinstance(val, str):
            return val
        raise _any_mismatch_error(val, file, line, col)
    if expected.startswith("Money[") and expected.endswith("]"):
        cur = expected[6:-1]
        if isinstance(val, Money) and val.currency == cur:
            return val
        raise _any_mismatch_error(val, file, line, col)
    if expected.startswith("Qty[") and expected.endswith("]"):
        unit = expected[4:-1]
        if isinstance(val, Quantity) and val.unit == unit:
            if isinstance(val.amount, int) and not isinstance(val.amount, bool):
                check_i64(val.amount, file, line, col)
            return val
        raise _any_mismatch_error(val, file, line, col)
    if expected.startswith("Record:"):
        rec_name = expected[7:]
        if isinstance(val, ExcRecord) and val._exc_record_name == rec_name:
            return val
        raise _any_mismatch_error(val, file, line, col)
    if expected.startswith("List[") and expected.endswith("]"):
        if not isinstance(val, (ExcList, list)):
            raise _any_mismatch_error(val, file, line, col)
        inner = expected[5:-1]
        checked_items = [exc_check_any(item, inner, file, line, col) for item in val]
        return ExcList(checked_items)
    # Fail closed on any unrecognized expected spec.
    raise _any_mismatch_error(val, file, line, col)


def exc_import_python(mod_name: str, file: str, line: int, col: int) -> Any:
    try:
        return importlib.import_module(mod_name)
    except Exception as exc:
        raise GencaiError([
            Diagnostic(
                code="E051",
                message=f'Could not load Python module "{mod_name}": {exc}',
                spans=[_span(file, line, col)],
                fixes=[Fix(
                    title="Check that the Python module name is spelled correctly and installed",
                    applicability="MaybeIncorrect",
                    display=f'use python "{mod_name}"',
                )],
            )
        ]) from None


def exc_format(val: Any) -> str:
    """Format any gencai value for `print` or `{expr}` interpolation."""
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, Money):
        return val.format_display()
    if isinstance(val, Quantity):
        return str(val)
    if isinstance(val, (ExcList, list)):
        return "[" + ", ".join(exc_format(x) for x in val) + "]"
    if isinstance(val, ExcRecord):
        return repr(val)
    return str(val)


def exc_print(*args: Any) -> None:
    print(" ".join(exc_format(a) for a in args))


def exc_abs(val: Any, file: str, line: int, col: int) -> Any:
    if isinstance(val, int) and not isinstance(val, bool):
        return check_i64(abs(val), file, line, col)
    if isinstance(val, Money):
        return Money(abs(val.amount), val.currency)
    if isinstance(val, Quantity):
        return Quantity(abs(val.amount), val.unit)
    return abs(val)


def exc_min(a: Any, b: Any) -> Any:
    return a if a <= b else b


def exc_max(a: Any, b: Any) -> Any:
    return a if a >= b else b


def exc_average(items: Any, file: str, line: int, col: int) -> Any:
    if len(items) == 0:
        raise GencaiError([
            Diagnostic(
                code="E031",
                message="Cannot compute the average of an empty list (division by zero).",
                spans=[_span(file, line, col)],
                fixes=[Fix(
                    title="Check that the list is not empty before calling average",
                    applicability="HasPlaceholders",
                    display="if not items.is_empty()",
                )],
            )
        ])
    first = items[0]
    if isinstance(first, Money):
        total = first
        for x in items[1:]:
            total = total + x
        with localcontext(_d128()):
            return Money(total.amount / Decimal(len(items)), first.currency)
    return sum(items) / len(items)


def map_python_exception(exc: BaseException, exc_file: str) -> Diagnostic:
    """Convert any unexpected Python runtime exception into a source-mapped gencai Diagnostic.

    Never exposes `.py` filenames or raw Python tracebacks (SPEC §6, D-013).
    """
    tb = exc.__traceback__
    exc_line = 1
    frames = traceback.extract_tb(tb)
    for fr in reversed(frames):
        if fr.filename == exc_file:
            exc_line = fr.lineno or 1
            break
    if isinstance(exc, ZeroDivisionError):
        return Diagnostic(
            code="E031",
            message="Cannot divide by zero.",
            spans=[_span(exc_file, exc_line, 1)],
            fixes=[Fix(title="Guard against zero", applicability="HasPlaceholders", display="if d != 0")],
        )
    if isinstance(exc, IndexError):
        return Diagnostic(
            code="E050",
            message="List index is out of range.",
            spans=[_span(exc_file, exc_line, 1)],
            fixes=[Fix(title="Check list length before indexing", applicability="HasPlaceholders", display="if i < items.length()")],
        )
    if isinstance(exc, RecursionError):
        return Diagnostic(
            code="E051",
            message="Function called itself too many times without stopping.",
            spans=[_span(exc_file, exc_line, 1)],
            fixes=[Fix(title="Check the stopping condition of the recursive function", applicability="MaybeIncorrect", display="add a base case")],
        )
    if isinstance(exc, (NameError, UnboundLocalError)):
        return Diagnostic(
            code="E051",
            message=f"Internal runtime error: missing name ({exc}).",
            spans=[_span(exc_file, exc_line, 1)],
            notes=["This indicates a bug in the gencai compiler rather than in a Python library."],
            fixes=[Fix(
                title="Report this issue with the `.gai` snippet that triggered it",
                applicability="MaybeIncorrect",
                display="report compiler bug",
            )],
        )
    return Diagnostic(
        code="E051",
        message=f"Python error during run: {exc}",
        spans=[_span(exc_file, exc_line, 1)],
        notes=["This error happened while running code from a Python library."],
        fixes=[Fix(
            title="Check the arguments passed to the Python call",
            applicability="MaybeIncorrect",
            display="verify the inputs on this line",
        )],
    )


def exc_make_record(
    name: str,
    fields: tuple[str, ...],
    attr_names: tuple[str, ...] | None = None,
) -> type[ExcRecord]:
    """Create a concrete ExcRecord subclass without exposing Python __build_class__."""
    return type(
        name,
        (ExcRecord,),
        {
            "_exc_record_name": name,
            "_exc_fields": fields,
            "_exc_attrs": attr_names if attr_names is not None else fields,
        },
    )


def make_runtime_env() -> dict[str, Any]:
    """Return the runtime namespace injected into compiled gencai modules."""
    return {
        "__builtins__": {},
        "Money": Money,
        "Quantity": Quantity,
        "Decimal": Decimal,
        "ExcRecord": ExcRecord,
        "ExcList": ExcList,
        "_exc_make_record": exc_make_record,
        "_exc_check_i64": check_i64,
        "_exc_add": exc_add,
        "_exc_sub": exc_sub,
        "_exc_mul": exc_mul,
        "_exc_neg": exc_neg,
        "_exc_truediv": exc_truediv,
        "_exc_div": exc_div,
        "_exc_mod": exc_mod,
        "_exc_percent_of": exc_percent_of,
        "_exc_range": exc_range,
        "_exc_copy": exc_copy,
        "_exc_index_ref": exc_index_ref,
        "_exc_index_get": exc_index_get,
        "_exc_index_set": exc_index_set,
        "_exc_method": exc_method,
        "_exc_check_any": exc_check_any,
        "_exc_import_python": exc_import_python,
        "_exc_format": exc_format,
        "_exc_print": exc_print,
        "_exc_abs": exc_abs,
        "_exc_min": exc_min,
        "_exc_max": exc_max,
        "_exc_average": exc_average,
        "True": True,
        "False": False,
        "None": None,
    }
