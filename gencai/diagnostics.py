# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Structured diagnostics, plain-English rendering, NDJSON output, and error catalog (D-012, D-025).

One data model drives CLI text output, `gencai check --format=json` (one JSON object per line),
and `gencai explain CODE`. Level-0 messages avoid level-1+ jargon (SPEC §7).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Iterable

# Forbidden words in Level-0 diagnostic messages and notes (SPEC §7, Marceau et al. 2011).
LEVEL0_FORBIDDEN_RE = re.compile(
    r"\b(types?|annotations?|generics?|borrow(?:s|ed|ing)?|lifetimes?|effects?|pointers?)\b",
    re.IGNORECASE,
)

VALID_APPLICABILITIES = ("MachineApplicable", "HasPlaceholders", "MaybeIncorrect")


def check_vocab_ok(text: str) -> list[str]:
    """Return any level-1+ forbidden words found in a level-0 diagnostic string."""
    return [m.group(0) for m in LEVEL0_FORBIDDEN_RE.finditer(text)]


@dataclass(frozen=True)
class Span:
    file: str
    line: int          # 1-based
    col: int           # 1-based
    end_line: int      # 1-based
    end_col: int       # 1-based, exclusive
    label: str = ""
    is_primary: bool = True

    def to_dict(self) -> dict:
        return {
            "file": self.file,
            "line": self.line,
            "col": self.col,
            "end_line": self.end_line,
            "end_col": self.end_col,
            "label": self.label,
            "is_primary": self.is_primary,
        }


@dataclass(frozen=True)
class TextEdit:
    file: str
    line: int          # 1-based
    col: int           # 1-based
    end_line: int      # 1-based
    end_col: int       # 1-based, exclusive
    replacement: str

    def to_dict(self) -> dict:
        return {
            "file": self.file,
            "line": self.line,
            "col": self.col,
            "end_line": self.end_line,
            "end_col": self.end_col,
            "replacement": self.replacement,
        }


@dataclass(frozen=True)
class Fix:
    title: str
    applicability: str  # MachineApplicable | HasPlaceholders | MaybeIncorrect
    edits: list[TextEdit] = field(default_factory=list)
    display: str = ""

    def __post_init__(self) -> None:
        if self.applicability not in VALID_APPLICABILITIES:
            raise ValueError(f"invalid applicability: {self.applicability!r}")

    def to_dict(self) -> dict:
        return {
            "title": self.title,
            "applicability": self.applicability,
            "display": self.display,
            "edits": [e.to_dict() for e in self.edits],
        }


@dataclass(frozen=True)
class Diagnostic:
    code: str
    message: str
    spans: list[Span]
    notes: list[str] = field(default_factory=list)
    fixes: list[Fix] = field(default_factory=list)
    severity: str = "error"

    @property
    def primary_span(self) -> Span | None:
        for s in self.spans:
            if s.is_primary:
                return s
        return self.spans[0] if self.spans else None

    def to_dict(self) -> dict:
        return {
            "code": self.code,
            "severity": self.severity,
            "message": self.message,
            "spans": [s.to_dict() for s in self.spans],
            "notes": list(self.notes),
            "fixes": [f.to_dict() for f in self.fixes],
        }

    def to_json_line(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False)

    def render_text(self, sources: dict[str, str] | None = None) -> str:
        """Render the diagnostic in plain-English SPEC §7 layout."""
        sources = sources or {}
        primary = self.primary_span
        out: list[str] = []
        if primary is not None:
            loc = f"({primary.file}:{primary.line}:{primary.col})"
            out.append(f"{self.severity} {self.code}: {self.message}  {loc}")
        else:
            out.append(f"{self.severity} {self.code}: {self.message}")

        for sp in self.spans:
            src = sources.get(sp.file)
            if src is None:
                continue
            lines = src.splitlines()
            if 1 <= sp.line <= len(lines):
                line_text = lines[sp.line - 1]
                gutter = f"  {sp.line} | "
                out.append(f"{gutter}{line_text}")
                start_col = max(1, sp.col)
                if sp.end_line == sp.line and sp.end_col > start_col:
                    width = sp.end_col - start_col
                else:
                    width = 1
                caret = " " * (len(gutter) + start_col - 1) + "^" * max(1, width)
                if sp.label:
                    caret += f" {sp.label}"
                out.append(caret)

        for note in self.notes:
            out.append(f"  {note}")

        for fix in self.fixes:
            shown = fix.display or fix.title
            out.append(f"  fix:  {shown}")

        if self.code in ERROR_CATALOG:
            out.append(f"  help: run `gencai explain {self.code}` for details")
        return "\n".join(out)


def apply_edits(source: str, edits: Iterable[TextEdit]) -> str:
    """Apply non-overlapping 1-based line/col TextEdits to a source string."""
    lines = source.splitlines(keepends=True)
    # Build line-start offsets (1-based line index -> char offset).
    starts: list[int] = [0]
    for ln in lines:
        starts.append(starts[-1] + len(ln))
    # Allow editing at EOF line if file ends with newline.
    if not lines:
        starts = [0, 0]

    def to_offset(line: int, col: int) -> int:
        idx = max(1, min(line, len(starts))) - 1
        base = starts[idx]
        return min(len(source), base + max(0, col - 1))

    resolved = []
    for e in edits:
        s = to_offset(e.line, e.col)
        t = to_offset(e.end_line, e.end_col)
        resolved.append((s, t, e.replacement))
    # Apply from back to front so earlier offsets stay valid.
    resolved.sort(key=lambda item: (item[0], item[1]), reverse=True)
    result = source
    for s, t, rep in resolved:
        result = result[:s] + rep + result[t:]
    return result


def edit_distance(a: str, b: str) -> int:
    """Levenshtein edit distance between two short strings."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            cost = 0 if ca == cb else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def suggest_similar(name: str, candidates: Iterable[str], max_distance: int = 2) -> str | None:
    """Return the closest candidate name within edit distance <= max_distance."""
    best: tuple[int, str] | None = None
    lower = name.lower()
    for cand in sorted(set(candidates)):
        if cand == name:
            continue
        d = edit_distance(lower, cand.lower())
        limit = 1 if len(name) <= 3 else max_distance
        if d <= limit:
            if best is None or d < best[0]:
                best = (d, cand)
    return best[1] if best is not None else None


class GencaiError(Exception):
    """Compiler or runtime error carrying one or more structured Diagnostics."""

    def __init__(self, diagnostics: list[Diagnostic]):
        self.diagnostics = diagnostics
        super().__init__(diagnostics[0].message if diagnostics else "gencai error")


@dataclass(frozen=True)
class CatalogEntry:
    code: str
    title: str
    summary: str
    bad_example: str
    good_example: str
    explanation: str


ERROR_CATALOG: dict[str, CatalogEntry] = {
    "E001": CatalogEntry(
        code="E001",
        title="Reserved word",
        summary="This word is reserved for a future gencai feature.",
        bad_example="let match = 5",
        good_example="let found = 5",
        explanation=(
            "Words such as `uses`, `effect`, `owned`, `unsafe`, `ensures`, `requires`, "
            "`mode`, `match`, `type`, `quantum`, and phrase labels (`of`, `to`, `from`, `at`, "
            "`by`, `with`, `into`, `over`, `per`) are reserved in 0.1 so your code will "
            "keep working when those features arrive in later releases."
        ),
    ),
    "E002": CatalogEntry(
        code="E002",
        title="Tab character used for indentation",
        summary="gencai indents blocks with 4 spaces, not tab characters.",
        bad_example="if x > 0\n\tprint x",
        good_example="if x > 0\n    print x",
        explanation=(
            "Mixing tabs and spaces causes subtle nesting bugs across editors. "
            "Replace each leading tab with 4 spaces."
        ),
    ),
    "E003": CatalogEntry(
        code="E003",
        title="Unexpected colon at the end of a block header",
        summary="gencai blocks do not use a trailing `:` after `if`, `while`, `for`, `fn`, or `record`.",
        bad_example="if x > 3:\n    print x",
        good_example="if x > 3\n    print x",
        explanation=(
            "Indentation alone starts a block in gencai. Drop the `:` at the end of the header line."
        ),
    ),
    "E004": CatalogEntry(
        code="E004",
        title="Python module name needs quotes",
        summary="Put the Python module name in quotes after `use python`.",
        bad_example="use python math",
        good_example='use python "math"',
        explanation=(
            'gencai writes Python module names as quoted text (such as `use python "math"` or '
            '`use python "os.path"`) so dotted module paths work cleanly.'
        ),
    ),
    "E005": CatalogEntry(
        code="E005",
        title="`%` is only for percentages, not remainder",
        summary="Use `mod` for division remainder; `%` is reserved for percentages like `5% of $200`.",
        bad_example="let r = 10 % 3",
        good_example="let r = 10 mod 3",
        explanation=(
            "gencai reserves `%` for percentages so `5% of $200` is never ambiguous. "
            "Write `a mod b` for remainder and `a div b` for whole-number floor division."
        ),
    ),
    "E006": CatalogEntry(
        code="E006",
        title="Syntax problem",
        summary="gencai could not understand part of this line.",
        bad_example="let x = )",
        good_example="let x = 1",
        explanation="Check for missing parentheses, extra punctuation, or an incomplete expression on this line.",
    ),
    "E007": CatalogEntry(
        code="E007",
        title="Indentation problem",
        summary="An indented block was expected or a line's indentation does not match any outer block.",
        bad_example="if true\nprint \"hi\"",
        good_example="if true\n    print \"hi\"",
        explanation="Indent lines inside `if`, `else`, `while`, `for`, `fn`, and `record` by 4 spaces.",
    ),
    "E008": CatalogEntry(
        code="E008",
        title="Unterminated text or bad `{...}` placeholder",
        summary="A quoted text value was not closed or has an incomplete `{...}` placeholder.",
        bad_example='print "hello',
        good_example='print "hello"',
        explanation='Close every string with `"` on the same line, and close every `{expr}` placeholder with `}`.',
    ),
    "E009": CatalogEntry(
        code="E009",
        title="Invalid number or money value",
        summary="A number or `$` money literal is malformed.",
        bad_example="let price = $",
        good_example="let price = $19.99",
        explanation="Write digits right after `$`, such as `$5` or `$19.99`.",
    ),
    "E010": CatalogEntry(
        code="E010",
        title="Unknown name",
        summary="A name was used before it was defined.",
        bad_example='let message = "hi"\nprint mesage',
        good_example='let message = "hi"\nprint message',
        explanation=(
            "Check the spelling of the name, or define it first with `let` (fixed) or `var` (changeable)."
        ),
    ),
    "E011": CatalogEntry(
        code="E011",
        title="Cannot change a `let` binding",
        summary="Names made with `let` stay fixed; use `var` if the value needs to change.",
        bad_example="let x = 1\nx = 2",
        good_example="var x = 1\nx = 2",
        explanation=(
            "`let` protects values from accidental changes, including list `.append()` and field edits. "
            "Change `let` to `var` where the name is created."
        ),
    ),
    "E012": CatalogEntry(
        code="E012",
        title="Name assigned before it was made",
        summary="Create a new name with `var` or `let` before assigning to it.",
        bad_example="total = 5",
        good_example="var total = 5",
        explanation=(
            "In gencai, bare `name = value` only updates an existing `var`. "
            "This stops typos from silently creating a brand-new variable. "
            "Write `var total = 5` if it will change, or `let total = 5` if it stays fixed."
        ),
    ),
    "E013": CatalogEntry(
        code="E013",
        title="Ambiguous operator after command call",
        summary="Put parentheses around the argument when it starts with `-` or another operator.",
        bad_example="let x = 4\nprint -x",
        good_example="let x = 4\nprint(-x)",
        explanation=(
            "Without parentheses, `print -x` looks like subtracting `x` from `print`. "
            "Write `print(-x)` so the negative sign clearly belongs to `x`."
        ),
    ),
    "E014": CatalogEntry(
        code="E014",
        title="Chained comparison is not allowed",
        summary="Combine two comparisons explicitly with `and`.",
        bad_example="if 0 < x < 10\n    print x",
        good_example="if 0 < x and x < 10\n    print x",
        explanation="Write each comparison separately and join them with `and`.",
    ),
    "E015": CatalogEntry(
        code="E015",
        title="Wrong number of arguments",
        summary="The function was called with a different number of arguments than it expects.",
        bad_example="fn f(a)\n    return a\nprint f(1, 2)",
        good_example="fn f(a)\n    return a\nprint f(1)",
        explanation="Check the function's parameter list and pass the exact number of arguments.",
    ),
    "E016": CatalogEntry(
        code="E016",
        title="Duplicate name or misplaced `return`",
        summary="A name was defined twice in the same scope, or `return` appeared outside a function.",
        bad_example="return 5",
        good_example="fn five()\n    return 5",
        explanation="Use each name once in the same block, and only write `return` inside a `fn`.",
    ),
    "E020": CatalogEntry(
        code="E020",
        title="Condition must be `true` or `false`",
        summary="gencai does not treat lists, numbers, or text as `true`/`false` automatically.",
        bad_example='let items = []\nif items\n    print "has items"',
        good_example='let items = []\nif not items.is_empty()\n    print "has items"',
        explanation=(
            "Write an explicit check such as `not items.is_empty()`, `count != 0`, or `name != \"\"`. "
            "This catches empty-list and zero bugs early."
        ),
    ),
    "E021": CatalogEntry(
        code="E021",
        title="Cannot add text and a number with `+`",
        summary="Put the value inside `{...}` in the text instead of using `+`.",
        bad_example='print "a" + 3',
        good_example='print "a{3}"',
        explanation=(
            'gencai does not guess whether `"a" + 3` means text or math. '
            'Use string interpolation like `"a{3}"` or `"count: {n}"`.'
        ),
    ),
    "E022": CatalogEntry(
        code="E022",
        title="Could not figure out what kind of value a parameter holds",
        summary="This function's parameter is never given enough context to know whether it is a number, text, or money.",
        bad_example="fn unused(a, b)\n    return a * b",
        good_example="fn unused(a: Int, b: Int)\n    return a * b",
        explanation=(
            "Call the function somewhere in the file, or write `: Int` / `: Float` / `: Str` next to the parameter."
        ),
    ),
    "E023": CatalogEntry(
        code="E023",
        title="Incompatible values",
        summary="Two values do not match what this operation, variable, or function expects.",
        bad_example='fn bump(x)\n    return x + 1\nprint bump("hi")',
        good_example="fn bump(x)\n    return x + 1\nprint bump(1)",
        explanation=(
            "A variable, list, or function parameter holds one kind of value (such as whole numbers or text). "
            "Pass a matching value or use a separate function."
        ),
    ),
    "E024": CatalogEntry(
        code="E024",
        title="Unknown field or method",
        summary="This value does not have the field or method you asked for.",
        bad_example='let s = "hi"\nprint s.len()',
        good_example='let s = "hi"\nprint s.length()',
        explanation="Check the field or method spelling. Strings and lists use `.length()` and `.is_empty()`.",
    ),
    "E025": CatalogEntry(
        code="E025",
        title="Invalid loop target or range",
        summary="`for` loops iterate over ranges like `1..10` or lists, and ranges need whole numbers.",
        bad_example="for i in 1.5..3.5\n    print i",
        good_example="for i in 1..3\n    print i",
        explanation="Use whole numbers on both sides of `..` or `..<`, or loop over a list.",
    ),
    "E030": CatalogEntry(
        code="E030",
        title="Whole number overflow",
        summary="A whole number became too big or too small for 64-bit integers.",
        bad_example="var x = 9223372036854775807\nx = x + 1",
        good_example="var x = 9223372036854775807.0\nx = x + 1.0",
        explanation=(
            "gencai whole numbers stay within -9223372036854775808..9223372036854775807 so Python and C "
            "produce identical answers. Instead of wrapping around silently, gencai stops with E030."
        ),
    ),
    "E031": CatalogEntry(
        code="E031",
        title="Division or remainder by zero",
        summary="You cannot divide by zero or take a remainder modulo zero.",
        bad_example="let d = 0\nprint 10 / d",
        good_example="let d = 0\nif d != 0\n    print 10 / d",
        explanation="Check that the divisor is not zero with `if d != 0` before dividing.",
    ),
    "E040": CatalogEntry(
        code="E040",
        title="Cannot mix money and incompatible units or plain numbers",
        summary="Dollars cannot be added to shares, days, or plain numbers.",
        bad_example="let cash = $500\nlet held = 3 shares\nprint cash + held",
        good_example="let cash = $500\nlet price = $100\nprint cash + price * 3",
        explanation=(
            "gencai checks money and unit combinations before running your program. "
            "Convert or multiply to matching units (such as dollars + dollars) before adding."
        ),
    ),
    "E041": CatalogEntry(
        code="E041",
        title="Currency mismatch",
        summary="You cannot directly add or subtract two different currencies.",
        bad_example="print $10 + €5",
        good_example="print $10 + $5",
        explanation="Keep amounts in the same currency, or convert with an explicit dated exchange rate (0.2).",
    ),
    "E042": CatalogEntry(
        code="E042",
        title="Dividing money by a plain whole number",
        summary="Splitting money evenly can lose cents unless rounding or remainder distribution is explicit.",
        bad_example="print $1.00 / 3",
        good_example="print 50% of $1.00",
        explanation=(
            "Dividing `$1.00` by `3` does not come out even. Use explicit splitting (`split`, 0.2) "
            "or a percentage (`p% of $x`) so no cent disappears."
        ),
    ),
    "E043": CatalogEntry(
        code="E043",
        title="Unknown unit name",
        summary="That unit word is not recognized in gencai 0.1.",
        bad_example="let qty = 3 share",
        good_example="let qty = 3 shares",
        explanation="In 0.1, built-in unit literals are `shares` and `days` (e.g. `3 shares`, `200 days`).",
    ),
    "E044": CatalogEntry(
        code="E044",
        title="Invalid or chained trailing `if`",
        summary="A statement may have at most one trailing `if` guard.",
        bad_example="var x = 0\nx = 1 if true if false",
        good_example="var x = 0\nx = 1 if true and false",
        explanation=(
            "Trailing `if` works on one action statement (`print`, assignment, `return`, or a call) "
            "with one condition — never on `let`, `var`, or `use`. "
            "Combine two conditions with `and`, or use a regular `if` block."
        ),
    ),
    "E050": CatalogEntry(
        code="E050",
        title="List index out of range",
        summary="The list index was negative or past the end of the list.",
        bad_example='let names = ["Ada", "Linus", "Grace"]\nprint names[3]',
        good_example='let names = ["Ada", "Linus", "Grace"]\nprint names[2]',
        explanation=(
            "List positions start at 0, so a 3-item list has valid positions 0..2. "
            "Check `i >= 0 and i < names.length()` when indexing dynamically."
        ),
    ),
    "E051": CatalogEntry(
        code="E051",
        title="Python interop error",
        summary="A Python module could not be loaded or raised an error when called.",
        bad_example='use python "math"\nprint math.sqrt(-1.0)',
        good_example='use python "math"\nprint math.sqrt(2.0)',
        explanation=(
            "gencai catches errors from Python libraries and reports the `.gai` line that made the call."
        ),
    ),
    "E052": CatalogEntry(
        code="E052",
        title="Unexpected value returned from Python",
        summary="A value coming from Python did not match the kind expected by gencai.",
        bad_example='use python "math"\nlet n: Int = math.sqrt(2.0)',
        good_example='use python "math"\nlet n: Float = math.sqrt(2.0)',
        explanation="Values imported from Python are checked when first used as a concrete gencai value.",
    ),
}


def format_explain(code: str) -> str | None:
    """Format long help for `gencai explain CODE`."""
    entry = ERROR_CATALOG.get(code.upper())
    if entry is None:
        return None
    return (
        f"{entry.code}: {entry.title}\n"
        f"{'=' * (len(entry.code) + len(entry.title) + 2)}\n\n"
        f"{entry.summary}\n\n"
        f"Problem:\n"
        + "\n".join(f"  {ln}" for ln in entry.bad_example.splitlines())
        + "\n\nFix:\n"
        + "\n".join(f"  {ln}" for ln in entry.good_example.splitlines())
        + f"\n\nWhy:\n  {entry.explanation}\n"
    )
