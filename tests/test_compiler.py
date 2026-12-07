# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Unit tests for codegen, runtime value semantics (D-033), money invariants, and source-mapped errors."""
from __future__ import annotations

import random
import unittest
from decimal import Decimal

from gencai.compiler import run_source
from gencai.money import Money, split_money


class CompilerAndRuntimeTests(unittest.TestCase):
    def test_value_semantics_nested_lists_and_records(self):
        src = """
record Account
    balance: Money[USD]
    tags: List[Str]

var a = Account(balance: $100.00, tags: ["main"])
let snap = a
a.balance = $250.00
a.tags.append("vip")
print snap.balance
print snap.tags.length()
print a.balance
print a.tags.length()
"""
        res = run_source(src, "val.gai", capture_stdout=True)
        self.assertTrue(res.ok, res.render_errors())
        self.assertEqual(res.stdout.splitlines(), ["$100.00", "1", "$250.00", "2"])

    def test_int64_min_boundary_and_overflow(self):
        ok_src = "let x = -9223372036854775808\nprint x\n"
        res = run_source(ok_src, "min.gai", capture_stdout=True)
        self.assertTrue(res.ok, res.render_errors())
        self.assertEqual(res.stdout.strip(), "-9223372036854775808")

        ovf_src = "var x = -9223372036854775808\nx = x - 1\n"
        res2 = run_source(ovf_src, "ovf.gai", capture_stdout=True)
        self.assertFalse(res2.ok)
        self.assertEqual(res2.diagnostics[0].code, "E030")
        rendered = res2.render_errors()
        self.assertIn("ovf.gai:2:", rendered)
        self.assertNotIn("Traceback", rendered)
        self.assertNotIn(".py", rendered)

        # Negating INT64_MIN and INT64_MIN div -1 must both trigger E030 (D-007).
        for label, bad_src in (
            ("neg_min", "let x = -9223372036854775808\nprint(-x)\n"),
            ("div_min", "let x = -9223372036854775808\nprint x div -1\n"),
        ):
            r = run_source(bad_src, f"{label}.gai", capture_stdout=True)
            self.assertFalse(r.ok, f"{label} should overflow with E030")
            self.assertEqual(r.diagnostics[0].code, "E030", label)
            self.assertNotIn("Traceback", r.render_errors())

    def test_error_catalog_covers_all_spec_and_scorecard_codes(self):
        import re
        from pathlib import Path
        from gencai.diagnostics import ERROR_CATALOG, format_explain

        root = Path(__file__).resolve().parents[1]
        referenced: set[str] = set()
        for doc in ("SPEC.md", "SCORECARD.md"):
            text = (root / doc).read_text(encoding="utf-8")
            referenced.update(re.findall(r"\bE0[0-5]\d\b", text))
        # Exclude 0.2-only future phrase-label code E045 if not in 0.1 catalog.
        missing = sorted(c for c in referenced if c != "E045" and c not in ERROR_CATALOG)
        self.assertEqual(missing, [], f"codes missing from ERROR_CATALOG: {missing}")
        for code in sorted(ERROR_CATALOG):
            txt = format_explain(code)
            self.assertIsNotNone(txt)
            self.assertIn(f"{code}:", txt or "")

    def test_python_interop_runtime_error_is_source_mapped(self):
        src = 'use python "math"\nlet v = math.sqrt(-1.0)\nprint v\n'
        res = run_source(src, "interop_err.gai", capture_stdout=True)
        self.assertFalse(res.ok)
        self.assertEqual(res.diagnostics[0].code, "E051")
        rendered = res.render_errors()
        self.assertIn("interop_err.gai:2:", rendered)
        self.assertNotIn("Traceback", rendered)
        self.assertNotIn(".py", rendered)

    def test_transient_any_check_catches_mismatch_e052(self):
        src = 'use python "math"\nlet n: Int = math.sqrt(2.0)\nprint n\n'
        res = run_source(src, "any_err.gai", capture_stdout=True)
        self.assertFalse(res.ok)
        self.assertEqual(res.diagnostics[0].code, "E052")
        self.assertNotIn("Traceback", res.render_errors())

    def test_python_keyword_variable_name_is_safe(self):
        src = "let class = 42\nprint class\n"
        res = run_source(src, "kw.gai", capture_stdout=True)
        self.assertTrue(res.ok, res.render_errors())
        self.assertEqual(res.stdout.strip(), "42")

    def test_while_and_recursion(self):
        src = """
fn fact(n: Int) -> Int
    if n <= 1
        return 1
    return n * fact(n - 1)
var total = 0
var i = 1
while i <= 5
    total = total + i
    i = i + 1
print fact(5)
print total
"""
        res = run_source(src, "rec.gai", capture_stdout=True)
        self.assertTrue(res.ok, res.render_errors())
        self.assertEqual(res.stdout.splitlines(), ["120", "15"])

    def test_money_decimal_precision_and_split_invariants(self):
        # Exact decimal128: no binary float drift ($0.10 + $0.20 == $0.30).
        self.assertEqual(Money.from_str("0.10") + Money.from_str("0.20"), Money.from_str("0.30"))
        self.assertEqual(Money.from_str("0.125").settle("half_even").amount, Decimal("0.12"))
        self.assertEqual(Money.from_str("0.125").settle("half_up").amount, Decimal("0.13"))

        # SPEC §5 split examples including negative values.
        pos = split_money(Money.from_str("1.00"), 3)
        self.assertEqual([str(p) for p in pos], ["$0.34", "$0.33", "$0.33"])
        neg = split_money(Money.from_str("-1.00"), 3)
        self.assertEqual([str(p) for p in neg], ["-$0.34", "-$0.33", "-$0.33"])

        # Randomized invariant check: sum == x and max - min <= $0.01.
        rng = random.Random(20261202)
        for _ in range(1000):
            cents = rng.randint(-100_000_00, 100_000_00)
            n = rng.randint(1, 31)
            m = Money(Decimal(cents) / Decimal(100), "USD")
            parts = split_money(m, n)
            self.assertEqual(len(parts), n)
            total = sum((p.amount for p in parts), Decimal(0))
            self.assertEqual(total, m.amount)
            spread = max(p.amount for p in parts) - min(p.amount for p in parts)
            self.assertLessEqual(spread, Decimal("0.01"))

        # 34-digit IEEE decimal128 values must not fail under Python's 28-digit default Decimal context.
        big = Money.from_str("123456789012345678901234567890.00")
        self.assertTrue(big.is_settled())
        big_parts = split_money(big, 3)
        self.assertEqual(big_parts[0] + big_parts[1] + big_parts[2], big)

    def test_named_function_arguments_reorder_correctly(self):
        src = "fn sub(a, b)\n    return a - b\nprint sub(b: 3, a: 10)\n"
        res = run_source(src, "named.gai", capture_stdout=True)
        self.assertTrue(res.ok, res.render_errors())
        self.assertEqual(res.stdout.strip(), "7")

    def test_quantity_int64_overflow_emits_e030(self):
        src = "let big = 9223372036854775807 shares\nprint big + 1 shares\n"
        res = run_source(src, "qty_ovf.gai", capture_stdout=True)
        self.assertFalse(res.ok)
        self.assertEqual(res.diagnostics[0].code, "E030")
        self.assertNotIn("Traceback", res.render_errors())

    def test_string_index_out_of_range_says_text(self):
        src = 'let s = "abc"\nprint s[5]\n'
        res = run_source(src, "str_idx.gai", capture_stdout=True)
        self.assertFalse(res.ok)
        self.assertEqual(res.diagnostics[0].code, "E050")
        self.assertIn("text", res.diagnostics[0].message)
        self.assertNotIn("list", res.diagnostics[0].message)

    def test_nested_list_and_record_index_mutation_preserves_d033(self):
        # Kimi #7: indexed mutation receivers mutate the target container in place while snapshots stay isolated.
        src = """
record Box
    v: Int
    tags: List[Str]

var xs = [[1]]
let xs_snap = xs
xs[0].append(2)
xs[0][0] = 10
print xs[0].length()
print xs[0][0]
print xs_snap[0].length()
print xs_snap[0][0]

var row = xs[0]
row.append(99)
print xs[0].length()
print row.length()

var boxes = [Box(v: 1, tags: ["a"])]
let boxes_snap = boxes
boxes[0].v = 9
boxes[0].tags.append("b")
print boxes[0].v
print boxes[0].tags.length()
print boxes_snap[0].v
print boxes_snap[0].tags.length()
"""
        res = run_source(src, "nested_mut.gai", capture_stdout=True)
        self.assertTrue(res.ok, res.render_errors())
        self.assertEqual(
            res.stdout.splitlines(),
            ["2", "10", "1", "1", "2", "3", "9", "2", "1", "1"],
        )

    def test_transient_any_checks_fail_closed_across_all_boundaries(self):
        cases = [
            ("list_let", 'use python "math"\nlet xs: List[Int] = math.sqrt(2.0)\n'),
            ("qty_let", 'use python "math"\nlet q: Qty[shares] = math.sqrt(2.0)\n'),
            ("record_let", 'use python "math"\nrecord P\n    x: Int\nlet p: P = math.sqrt(2.0)\n'),
            ("assign_var", 'use python "math"\nvar n = 1\nn = math.sqrt(2.0)\n'),
            ("fn_arg", 'use python "math"\nfn inc(n: Int) -> Int\n    return n + 1\nprint inc(math.sqrt(2.0))\n'),
            ("fn_return", 'use python "math"\nfn bad() -> Int\n    return math.sqrt(2.0)\nprint bad()\n'),
            ("list_append", 'use python "math"\nvar xs = [1]\nxs.append(math.sqrt(2.0))\n'),
            ("list_elem_mismatch", 'use python "json"\nlet xs: List[Int] = json.loads("[\\"bad\\"]")\n'),
            ("if_cond", 'use python "math"\nif math.sqrt(4.0)\n    print "leaked"\n'),
            ("trailing_if_cond", 'use python "math"\nprint "leaked" if math.sqrt(4.0)\n'),
            ("while_cond", 'use python "math"\nwhile math.sqrt(4.0)\n    print "leaked"\n'),
            ("not_operand", 'use python "math"\nprint not math.sqrt(4.0)\n'),
            ("and_operand", 'use python "math"\nprint true and math.sqrt(4.0)\n'),
        ]
        for label, bad_src in cases:
            with self.subTest(boundary=label):
                res = run_source(bad_src, f"{label}.gai", capture_stdout=True)
                self.assertFalse(res.ok, f"{label} should fail with E052")
                self.assertEqual(res.diagnostics[0].code, "E052", res.render_errors())
                self.assertNotIn("Traceback", res.render_errors())

        # Valid Python list crossing into List[Int] succeeds and works as ExcList.
        ok_src = 'use python "json"\nlet xs: List[Int] = json.loads("[10, 20, 30]")\nprint xs.length()\nprint xs[1]\n'
        ok_res = run_source(ok_src, "json_ok.gai", capture_stdout=True)
        self.assertTrue(ok_res.ok, ok_res.render_errors())
        self.assertEqual(ok_res.stdout.splitlines(), ["3", "20"])

    def test_python_keyword_record_field_is_safe(self):
        src = """
record Rule
    class: Int
    def: Str

var r = Rule(class: 1, def: "ok")
r.class = 7
print r.class
print r.def
print r
"""
        res = run_source(src, "rec_kw.gai", capture_stdout=True)
        self.assertTrue(res.ok, res.render_errors())
        self.assertEqual(res.stdout.splitlines(), ["7", "ok", "Rule(class: 7, def: ok)"])

    def test_in_range_int_literal_elides_check_and_preserves_overflow_timing(self):
        import ast
        from gencai.checker import check
        from gencai.codegen import generate_python_ast
        from gencai.parser import parse

        in_range_src = "let a = 42\nlet b = -9223372036854775808\nlet c = 3 shares\nprint a\nprint b\nprint c\n"
        _stream, program = parse(in_range_src, "lit.gai")
        mod = generate_python_ast(check(program, in_range_src))
        dumped = ast.dump(mod)
        self.assertNotIn("_exc_check_i64", dumped)

        ok = run_source(in_range_src, "lit.gai", capture_stdout=True)
        self.assertTrue(ok.ok, ok.render_errors())
        self.assertEqual(ok.stdout.splitlines(), ["42", "-9223372036854775808", "3 shares"])

        # D-043: out-of-range literal retains runtime E030 timing so earlier side effects are not suppressed.
        ovf_src = 'print "before"\nlet x = 9223372036854775808\nprint x\n'
        ovf = run_source(ovf_src, "lit_ovf.gai", capture_stdout=True)
        self.assertFalse(ovf.ok)
        self.assertEqual(ovf.diagnostics[0].code, "E030")
        self.assertEqual(ovf.stdout.splitlines(), ["before"])

    def test_percent_of_int_promotes_to_float(self):
        src = "let n = 200\nprint 5% of n\nprint 5% of 3\n"
        res = run_source(src, "pct_int.gai", capture_stdout=True)
        self.assertTrue(res.ok, res.render_errors())
        self.assertEqual(res.stdout.splitlines(), ["10.0", "0.15"])


if __name__ == "__main__":
    unittest.main()
