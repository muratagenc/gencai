# gencai 0.x language spec (Step 0, 2026-12-02)

Status: **design document (0.1 in progress).** Each rule names the release that implements it and its status (`shipped` / `in progress` / `planned`).
Decision numbers (D-NNN) point to `decisions.md`. Every design question has a decided default with a switch rule (Murat's Decision mandate).

Executable-doc contract (D-016): every example is a ```` ```gencai ```` block followed directly by an
```` ```expect ```` block. The first line of the expect block is `since: 0.N`. After that come either `out:` lines
(the exact stdout) or one `error: CODE` line followed by `mention:` lines (words the message must contain).
From 0.1 on, these pairs are golden tests. `tests/test_docs.py` already checks their shape.

---

Name and files (D-048, shipped): the language is **gencai** (formerly called Excession). Source files end in `.gai`;
the command is `gencai` (`gencai FILE.gai` is short for `gencai run FILE.gai`). Until 0.3.0 the old `exc` command and
`.exc` files still work and print one `note:` line on stderr (never in JSON mode). See `RENAME.md`.

## 1. Design principles

1. **One canonical form per construct.** No synonyms. `gencai fmt` rewrites code into the canonical form (D-002).
2. **The spec owns the semantics, not the backend.** Python (0.1) and C (0.3) must give the same results on every
   golden test (D-007).
3. **Errors only use words the learner has already met at their dial level** (Marceau et al. 2011). Every error
   has a code, a location and at least one concrete fix (D-012).
4. **Friendliness and speed are hypotheses** until SCORECARD.md has a number for them (D-001, D-014).

## 2. Where gencai deliberately does NOT copy Python (D-003..D-006)

| Python | gencai | Why |
|---|---|---|
| `x = 1` creates a name | `let x = 1` (fixed) / `var x = 1` (can change); a bare `x = 1` requires an existing `var` | A typo can no longer silently create a new variable |
| truthiness (`if items:`) | conditions must be `Bool` (`if items.is_empty()`) | Empty-list, 0 and "" bugs become errors |
| `:` at the end of a block header | no colon; indentation alone opens the block; tabs are an error | Removes one syntax error class (hypothesis: should be measured with seeded error S-01) |
| `%` = modulo, `//` = floor division | `mod`, `div`; `%` is only the percent suffix (`5%`) | `5% of $x` and `a % b` cannot both exist without ambiguity |
| big ints with no limit | `Int` = 64-bit, overflow is error E030 | The 0.3 C backend must not change results |
| `round()` = banker's rounding, silent | money rounding is always explicit and named | Hidden rounding loses money |
| `None` | no null. In 0.1 a failed lookup stops with an error; `Option` + `match` arrive in 0.2 | VISION safety goal |
| `print("x")` | `print "x"` is allowed as a *statement-level command call* (rule below) | VISION learnability goal, with a narrow rule so the grammar stays unambiguous |

**Command-call rule (D-003).** A statement of the form `IDENT expr {, expr}` is a call only when the token after
`IDENT` cannot continue a binary expression. That token must be a literal, identifier, `[`, `$`, `not` or `(`.
Built-in commands form a closed set (`print` in 0.1): if a statement starts with a known command name followed by
an operator such as `-` or `+`, the parser emits E013 ("write `print(-x)`") rather than parsing subtraction.
Command calls only exist at the start of a statement. Inside expressions, parentheses are required (with optional
named/label arguments, e.g. `split($1.00, into: 3)`).

**VISION's example line in gencai (D-002).** Free English word order is rejected (the AppleScript/COBOL trap),
but VISION item 2 IS delivered through a **closed, unambiguous phrase grammar**:
1. A fixed set of reserved label words (`of to from at by with into over per`) may label parameters in function
   signatures (`fn buy(qty: Qty[shares], of sym: Symbol)`), enabling statement-level phrase calls (`buy 3 shares of SPY`, 0.2).
2. Quantities (`3 shares`, `200 days`) are first-class typed values (`Qty`/`Duration`), never magic syntax.
3. A single simple statement may take one trailing `if` guard (`STMT if COND`, no `else`, no chained trailing `if`).
4. `%` followed by `of` is lexically the percent operator (`5% of $200`); elsewhere `of` is a label.

With those rules, VISION's sentence parses unambiguously in 0.2:

```
buy 3 shares of SPY if price < average(closes, over: 200 days)
```

In 0.1's narrow vertical slice (`$`, `% of`, `shares`/`days`, trailing `if`), the same rule runs with standard call syntax:

```
buy(3 shares, "SPY") if price < average(closes, 200 days)
```

## 3. Types, the dial, and memory

| Level | Name | What the programmer sees | Release |
|---|---|---|---|
| 0 | plain | No annotations. Types are **inferred statically** (bidirectional local inference per function, D-036). There is no dynamic duck-typing level. | 0.1 |
| 1 | typed | `mode typed` at the top of a file. Public functions need annotations. Generics. | 0.2 |
| 2 | owned | `mode owned`. Deterministic memory, no GC pauses (value semantics + Perceus RC, D-010) | 0.3 (checks 0.2) |
| 3 | unsafe | `unsafe` blocks: raw pointers, C ABI | 0.3+ |

- Values that come from Python interop have type `Any`. An `Any` is checked when first used as a concrete type
  (first-order "transient" check). The check costs time and is measured on its own (scorecard task L2). This
  sidesteps the deep-wrapper slowdowns reported for sound gradual typing (Takikawa et al. 2016), but that paper is
  evidence about Typed Racket, not a theorem (D-009).
- **Memory model for level 2 (`owned`, D-010 & D-033):** value semantics for lists and records everywhere. In 0.1
  (Python back end), mutable aggregates are deep-copied on every binding, argument pass, and return so Python and C
  back ends match exactly (D-007). In 0.3 (C back end): non-atomic RC with Perceus-style drop/reuse, copy-on-write
  collections, `inout` parameters, inferred moves, `Arena[T]` for graphs, and scope-borrowed or atomic RC when
  crossing thread boundaries (Lean 4 approach). `mode certified` (0.7, D-021): no heap after initialization.
  Pause-time guarantees apply only to the C back end and are checked by scorecard task L4.
- Base types: `Int` (i64, checked), `Float` (IEEE-754 binary64), `Bool`, `Str` (UTF-8, immutable), `List[T]`,
  records, plus 0.1's narrow money/unit slice (`Money[USD]`, `Qty[shares]`, `Duration[days]`). In 0.2: multi-currency
  `Money[CUR]`, general `Qty[unit]`, `Ratio`, `Date`, `Option[T]`, `Result[T, E]`, variants.
- Numbers: `7 / 2` → `3.5` (Float). `7 div 2` → `3`, `-7 div 2` → `-4` (floor division, D-007). `7 mod 2` → `1`,
  `-7 mod 2` → `1` (sign of the divisor). No implicit Int↔Float conversion except `Int / Int`.
- Ranges (D-039): `a..b` is inclusive `[a, b]` and `a..<b` is exclusive `[a, b)`, `Int` endpoints only, step `+1`.
  Reversed ranges (`3..1`, `1..<1`) are empty.

## 4. Effects (0.2; keywords reserved in 0.1, D-011)

```
fn price_of(sym: Str) -> Money[USD] uses Network
```
Effects: Core `0.2` defines `Network, Disk, Broker, AI, Random, Clock, Unknown`; independent profile tracks add `Measure` (Track Q `0.6`, D-020) and `Egress` requiring `Consent` (Track C `0.7`, D-021). At level 0 they are inferred; at level 1 public
functions must list them. Every Python interop call has effect `Unknown`. The Python backend cannot enforce
effects at run time, so the guarantee is purely static and holds only for code that does not use `Unknown`.
Reserved in 0.1 (use is error E001): `uses effect owned unsafe ensures requires mode match type quantum`. Label words reserved in 0.1 for 0.2 phrase calls: `of to from at by with into over per` (`of` is active after `%` in 0.1).

## 5. Money and units (0.1 narrow slice; full algebra in 0.2, D-008)

- `Money[CUR]` = exact decimal amount + currency. The literal `$19.99` is `Money[USD]`. Arithmetic uses a 34-digit
  decimal context (IEEE decimal128). Values may carry more digits than the currency's scale until they are
  **settled**.
- `settle(x, half_even | half_up | down)` rounds to the currency scale (USD: 2). `print` and string conversion
  show a half-even settled value but do not change the stored value. Equality is exact on the stored value.

| Expression | Result |
|---|---|
| `Money[A] ± Money[A]` | `Money[A]` |
| `Money[A] ± Money[B]` | error E041 (fix: `convert x to B at rate`) |
| `Money * Int/Float/Ratio` | `Money` (unsettled) |
| `Money / Money[same]` | `Ratio` |
| `Money / Qty[u]` | `Money per u` (a price) |
| `(Money per u) * Qty[u]` | `Money` |
| `Money / Int` | error E042 (fixes: `split x into n`, or `settle(x / n as ratio, half_even)`) |
| `Money ± Qty`, `Money ± Int` | error E040 (0.1) |
| Unknown unit word (`3 share`) | error E043 ("did you mean `shares`", 0.2) |
| Invalid / double trailing `if` | error E044 ("one trailing `if`, on statements only", 0.1) |
| `p% of x` | `x * p/100`: `Money`/`Qty` keep their outer type (`Money` exact decimal128); `Int`/`Float` promote to `Float` (D-043) |
| `convert x to EUR at r` | `r` must be a `Rate[USD→EUR]` with a date; there is never an implicit FX rate |

**`split x into n`** (largest remainder; requires `n: Int > 0`; `x` must be settled). Algorithm: split `|x|` by
largest remainder so the remainder units go to the *first* parts in order, then reapply the sign of `x`, which makes
the output deterministic across back ends (D-007). Invariants: `sum == x`, and `max - min ≤ one minor unit`.
Checked 2026-12-02 by a Python prototype: 0 violations in 100 000 random cases (n 1..97, |x| ≤ $100 000).

Verified Python facts behind this design (run 2026-12-02, CPython 3.12): `0.1 + 0.2 == 0.3` → `False`;
`Decimal(1)/Decimal(3)*3` → `0.9999999999999999999999999999`; `round(2.5)` → `2`;
`Decimal('0.125')` rounded to cents is `0.13` with half_up and `0.12` with half_even.

## 6. Interop (D-013)

- 0.1: `use python "math"` makes Python module names available. Results are `Any`, with effect `Unknown`.
- 0.3: `use c "m.h"` inside `unsafe`, or through a typed `extern fn` declaration.
- **Source maps are required in 0.1.** Every runtime error shows `.gai` lines, never generated Python.

## 7. Error-message style (D-012)

```
error E012: `total` is used before it was made        (sum.gai, line 2)
  2 | total = total + 5
      ^^^^^
  To make a new name, write `var` (it can change) or `let` (it stays fixed).
  fix:  var total = 5
```
Rules: a stable code (`gencai explain E012`), file:line and a caret, one sentence saying what went wrong, then a
fix written as code. The fix can be applied mechanically, and the result must compile (scorecard check
`fix_compiles`). Level-0 messages may not use the words on the level-1+ vocabulary list (`type`, `annotation`,
`generic`, `borrow`, `lifetime`, `effect`, `pointer`). An AI-suggested fix (opt-in external provider via stdlib
`urllib`, D-017/D-032) is always shown as a diff, labelled as AI, logged, and **never applied silently**.
Diagnostics share one structured model rendered as text and as JSONL (`gencai check --format=json`, D-025).

## 8. Grammar of the 0.1 subset (EBNF sketch)

```
program     = { stmt NEWLINE } ;
stmt        = let | var | use | ( action_stmt [ "if" expr ] ) | fn | record | if | while | for ;
action_stmt = assign | return | cmdcall | expr ;   (* second trailing "if" or trailing "if" on let/var/use = E044 *)
let        = "let" IDENT [ ":" type ] "=" expr ;
var        = "var" IDENT [ ":" type ] "=" expr ;
assign     = place "=" expr ;                      (* place must be a var / var field / var[i] *)
fn         = "fn" IDENT "(" [ param { "," param } ] ")" [ "->" type ] block ;
param      = IDENT [ ":" type ] ;
if         = "if" expr block { "else" "if" expr block } [ "else" block ] ;
while      = "while" expr block ;
for        = "for" IDENT "in" expr block ;
return     = "return" [ expr ] ;
use        = "use" "python" STRING [ "as" IDENT ] ;
record     = "record" IDENT block_of_fields ;      (* fields: IDENT ":" type *)
cmdcall    = IDENT arg0 { "," expr } ;             (* arg0 starts with non-operator token; builtin cmd + op = E013 *)
block      = NEWLINE INDENT stmt { NEWLINE stmt } DEDENT ;   (* 4 spaces; tab = error E002 *)
expr       = or ;
or         = and { "or" and } ;     and = not { "and" not } ;     not = "not" not | cmp ;
cmp        = range [ ("=="|"!="|"<"|"<="|">"|">=") range ] ;     (* non-associative: a<b<c = E014 *)
range      = sum [ (".." | "..<") sum ] ;
sum        = term { ("+"|"-") term } ;
term       = unary { ("*"|"/"|"div"|"mod") unary } ;
unary      = "-" unary | percent ;
percent    = postfix [ "%" "of" unary ] ;
postfix    = atom { "(" [ arg { "," arg } ] ")" | "[" expr "]" | "." IDENT } ;
arg        = [ IDENT ":" ] expr ;
atom       = MONEY | UNIT_LIT | INT | FLOAT | STRING | "true" | "false" | IDENT
           | "[" [ expr { "," expr } ] "]" | "(" expr ")" ;
MONEY      = "$" DIGITS [ "." DIGITS ] ;
UNIT_LIT   = (INT | FLOAT) ("shares" | "days") ;   (* 0.1 built-in units; general unit table in 0.2 *)
type       = IDENT [ "[" type { "," type } "]" ] ;
STRING     = '"' { char | "{" expr "}" } '"' ;     (* interpolation *)
COMMENT    = "#" ... end of line ;
```
Not in 0.1: phrase parameter labels (`of..per`), `settle`/`split`, multi-currency FX (`convert`), user-declared
`unit` types, `match`, `Option`, `Result`, effects, contracts, `par` (0.1.1), levels ≥ 1, classes, exceptions,
operator overloading, macros, user-defined generics. In 0.1, nested blocks (`if`/`while`/`for`) may not shadow
an already visible binding in the same function or top-level scope (`E016`, D-042), and value-returning functions
must return on every path (`E023`, D-006/D-042).

## 9. Examples

```gencai
print "hello"
```
```expect
since: 0.1
out: hello
```

```gencai
var total = 0
for i in 1..10
    total = total + i
print total
```
```expect
since: 0.1
out: 55
```

```gencai
fn area(w, h)
    return w * h
print area(3, 4)
```
```expect
since: 0.1
out: 12
```

```gencai
let names = ["Ada", "Linus", "Grace"]
for n in names
    if n.length() > 4
        print "{n} has a long name"
```
```expect
since: 0.1
out: Linus has a long name
out: Grace has a long name
```

```gencai
record Point
    x: Float
    y: Float
let p = Point(x: 3.0, y: 4.0)
print (p.x * p.x + p.y * p.y)
```
```expect
since: 0.1
out: 25.0
```

```gencai
print 7 / 2
print 7 div 2
print 7 mod 2
print -7 div 2
print -7 mod 2
```
```expect
since: 0.1
out: 3.5
out: 3
out: 1
out: -4
out: 1
```

```gencai
use python "math"
print math.sqrt(2.0)
```
```expect
since: 0.1
out: 1.4142135623730951
```

```gencai
total = 5
```
```expect
since: 0.1
error: E012
mention: var
mention: let
```

```gencai
let items = []
if items
    print "has items"
```
```expect
since: 0.1
error: E020
mention: is_empty
```

```gencai
var x = 9223372036854775807
x = x + 1
```
```expect
since: 0.1
error: E030
mention: too big
```

```gencai
let x = 4
print -x
```
```expect
since: 0.1
error: E013
mention: print(-x)
```

```gencai
let price = $19.99
print price * 3
print 5% of $200
```
```expect
since: 0.1
out: $59.97
out: $10.00
```

```gencai
let cash = $500
let held = 3 shares
print cash + held
```
```expect
since: 0.1
error: E040
mention: dollars
mention: shares
```

```gencai
print split($1.00, into: 3)
print split(-$1.00, into: 3)
```
```expect
since: 0.2
out: [$0.34, $0.33, $0.33]
out: [-$0.34, -$0.33, -$0.33]
```

```gencai
let cost = $90.00
let n = 3 shares
let each = cost / n
print each
print each * 2 shares
```
```expect
since: 0.2
out: $30.00 per share
out: $60.00
```

### D-002 golden examples

```gencai
let price = $100.00
let avg = $120.00
print "buy" if price < avg
```
```expect
since: 0.1
out: buy
```

```gencai
fn buy(qty: Qty[shares], of sym: Str)
    print "{qty} of {sym}"
let price = $100.00
let avg = $120.00
buy 3 shares of "SPY" if price < avg
```
```expect
since: 0.2
out: 3 shares of SPY
```

```gencai
buy 3 share of "SPY"
```
```expect
since: 0.2
error: E043
mention: shares
```

```gencai
var x = 0
x = 1 if true if false
```
```expect
since: 0.1
error: E044
mention: trailing
```

### D-033 value semantics golden examples

```gencai
var a = [1, 2]
let b = a
a.append(3)
print b.length()
```
```expect
since: 0.1
out: 2
```

```gencai
record Box
    v: Int
var a = Box(v: 1)
var b = a
b.v = 9
print a.v
```
```expect
since: 0.1
out: 1
```

```gencai
fn mutate(xs)
    var local = xs
    local.append(99)
    return local.length()
let orig = [1, 2]
print mutate(orig)
print orig.length()
```
```expect
since: 0.1
out: 3
out: 2
```

### D-039 and D-040 golden examples (ranges and 0.1 function inference)

```gencai
var c1 = 0
for i in 1..1
    c1 = c1 + 1
var c2 = 0
for i in 1..<1
    c2 = c2 + 1
var c3 = 0
for i in 3..1
    c3 = c3 + 1
print c1
print c2
print c3
```
```expect
since: 0.1
out: 1
out: 0
out: 0
```

```gencai
print double(21)
fn double(n)
    return n * 2
```
```expect
since: 0.1
out: 42
```

```gencai
fn unused(a, b)
    return a * b
```
```expect
since: 0.1
error: E022
mention: unused
```

```gencai
fn bump(x)
    return x + 1
print bump(1)
print bump("hi")
```
```expect
since: 0.1
error: E023
mention: number
```

### D-042 and D-043 golden examples (`% of Int` promotion and `Any` boundary checks)

```gencai
let n = 200
print 5% of n
print 5% of 3
```
```expect
since: 0.1
out: 10.0
out: 0.15
```

```gencai
fn takes(n: Int)
    print n + 1
use python "math"
takes(math.sqrt(4.0))
```
```expect
since: 0.1
error: E052
mention: Python
```

## 10. Toolchain settings (D-049)

Read by `gencai/settings.py` (`load_settings`, read-only, never raises). Precedence: `GENCAI_WORKERS` /
`GENCAI_GPU` / `GENCAI_CACHE_DIR` > user `settings.json` > newest valid `tune-NNNN.json` (created only by
`gencai tune`, never edited) > defaults. Keys (schema_version 1): `workers` int 1..1024 or null (used by `par`
from 0.1.1), `gpu` `"auto"|"off"` (used from 0.5), `cache_dir` absolute path or null. Bad values warn once and
use the default. No setting changes the meaning of a program, only where/how it runs.
