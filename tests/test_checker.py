# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Unit tests for the gencai 0.1 static checker and type inference (D-036, D-040)."""
from __future__ import annotations

import unittest

from gencai.compiler import check_source
from gencai.diagnostics import apply_edits, check_vocab_ok


class CheckerTests(unittest.TestCase):
    def _expect_error(self, src: str, code: str):
        checked, diags = check_source(src, "test.gai")
        self.assertIsNone(checked)
        self.assertTrue(diags, f"expected {code}, got no errors")
        d = diags[0]
        self.assertEqual(d.code, code, f"got {d.code}: {d.message}")
        self.assertEqual(check_vocab_ok(d.message), [], f"level-0 vocab violated in message: {d.message}")
        for note in d.notes:
            self.assertEqual(check_vocab_ok(note), [], f"level-0 vocab violated in note: {note}")
        return d

    def test_money_plus_shares_rejected_at_check_time(self):
        d = self._expect_error("let cash = $500\nlet held = 3 shares\nprint cash + held\n", "E040")
        self.assertIn("dollars", d.message.lower())
        self.assertIn("shares", d.message.lower())

    def test_money_div_int_rejected_e042(self):
        self._expect_error("print $1.00 / 3\n", "E042")

    def test_currency_mismatch_e041(self):
        self._expect_error("print $10 + €5\n", "E041")

    def test_let_mutation_e011_and_fix_compiles(self):
        src = "let x = 1\nx = 2\n"
        d = self._expect_error(src, "E011")
        fixed = apply_edits(src, d.fixes[0].edits)
        self.assertEqual(fixed, "var x = 1\nx = 2\n")
        _res, diags = check_source(fixed, "test.gai")
        self.assertEqual(diags, [])

    def test_let_list_append_e011(self):
        src = "let xs = [1, 2]\nxs.append(3)\n"
        d = self._expect_error(src, "E011")
        fixed = apply_edits(src, d.fixes[0].edits)
        _res, diags = check_source(fixed, "test.gai")
        self.assertEqual(diags, [])

    def test_let_list_pop_e011_has_fix(self):
        src = "let xs = [1, 2]\nlet last = xs.pop()\n"
        d = self._expect_error(src, "E011")
        self.assertTrue(d.fixes and d.fixes[0].edits)
        fixed = apply_edits(src, d.fixes[0].edits)
        _res, diags = check_source(fixed, "test.gai")
        self.assertEqual(diags, [])

    def test_named_function_arguments_checked_and_typo_suggested(self):
        ok_src = "fn sub(a, b)\n    return a - b\nprint sub(b: 3, a: 10)\n"
        _res, diags = check_source(ok_src, "test.gai")
        self.assertEqual(diags, [])

        bad_src = "fn greet(name, times)\n    return name\nprint greet(nam: \"hi\", times: 2)\n"
        d = self._expect_error(bad_src, "E024")
        self.assertIn("name", d.message)
        fixed = apply_edits(bad_src, d.fixes[0].edits)
        _res2, diags2 = check_source(fixed, "test.gai")
        self.assertEqual(diags2, [])

    def test_typo_did_you_mean_and_fix(self):
        src = 'let message = "hi"\nprint mesage\n'
        d = self._expect_error(src, "E010")
        self.assertIn("message", d.message)
        fixed = apply_edits(src, d.fixes[0].edits)
        _res, diags = check_source(fixed, "test.gai")
        self.assertEqual(diags, [])

    def test_method_typo_did_you_mean_and_fix(self):
        src = 'let s = "hello"\nprint s.len()\n'
        d = self._expect_error(src, "E024")
        self.assertIn("length", d.message)
        fixed = apply_edits(src, d.fixes[0].edits)
        _res, diags = check_source(fixed, "test.gai")
        self.assertEqual(diags, [])

    def test_forward_call_inference_and_conflicts(self):
        _res, diags = check_source("print double(21)\nfn double(n)\n    return n * 2\n", "test.gai")
        self.assertEqual(diags, [])
        self._expect_error("fn unused(a, b)\n    return a * b\n", "E022")
        self._expect_error('fn bump(x)\n    return x + 1\nprint bump(1)\nprint bump("hi")\n', "E023")

    def test_non_int_range_rejected_e025(self):
        self._expect_error("for i in 1.5..3.5\n    print i\n", "E025")

    def test_nested_block_shadowing_rejected_e016(self):
        self._expect_error('let x = 1\nif true\n    let x = "hi"\nprint x\n', "E016")
        self._expect_error("fn f(x: Int)\n    if true\n        let x = 2\n", "E016")
        self._expect_error("for i in 1..3\n    for i in 1..2\n        print i\n", "E016")
        self._expect_error("let g = 1\nfn f()\n    if false\n        let g = 2\n    print g\nf()\n", "E016")
        self._expect_error("let g = 1\nfn f()\n    print g\n    let g = 2\nf()\n", "E016")
        # Function parameters may still reuse top-level names (like `examples/trading_rule.gai`).
        _res, diags = check_source("let price = $10\nfn show(price: Money[USD])\n    print price\nshow(price)\n", "test.gai")
        self.assertEqual(diags, [])

    def test_definite_return_required_for_value_functions_e023(self):
        self._expect_error("fn maybe(x: Int) -> Int\n    if x > 0\n        return 1\n", "E023")
        self._expect_error("fn empty_ret(x: Int) -> Int\n    print x\n", "E023")
        self._expect_error("fn inferred_partial(x)\n    if x > 0\n        return x\nprint inferred_partial(1)\n", "E023")
        # Both branches returning satisfies definite-return check.
        _res, diags = check_source(
            "fn ok(x: Int) -> Int\n    if x > 0\n        return 1\n    else\n        return 0\nprint ok(1)\n",
            "test.gai",
        )
        self.assertEqual(diags, [])

    def test_mixed_int_float_division_rejected_e023(self):
        self._expect_error("print 7 / 2.0\n", "E023")
        self._expect_error("print 7.0 / 2\n", "E023")
        _res, diags = check_source("print 7 / 2\nprint 7.0 / 2.0\n", "test.gai")
        self.assertEqual(diags, [])


if __name__ == "__main__":
    unittest.main()
