# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Unit tests for the gencai 0.1 recursive-descent parser (SPEC §8, D-002, D-003, D-041)."""
from __future__ import annotations

import unittest

from gencai.ast_nodes import CallExpr, ExprStmt, PercentOf, TrailingIfStmt, UnitLit
from gencai.diagnostics import GencaiError, apply_edits
from gencai.parser import parse


class ParserTests(unittest.TestCase):
    def test_command_call_and_negative_literal(self):
        _stream, prog = parse("print -7 div 2\n")
        self.assertEqual(len(prog.stmts), 1)
        self.assertIsInstance(prog.stmts[0], ExprStmt)
        self.assertIsInstance(prog.stmts[0].expr, CallExpr)
        # `print [1, 2]` (space before `[`) is a command call; `xs[0] = 5` (no space) is index assignment.
        _s2, p2 = parse("print [1, 2]\nvar xs = [1]\nxs[0] = 5\n")
        self.assertIsInstance(p2.stmts[0], ExprStmt)
        self.assertIsInstance(p2.stmts[0].expr, CallExpr)

    def test_print_neg_ident_emits_e013_with_fix(self):
        src = "let x = 4\nprint -x\n"
        with self.assertRaises(GencaiError) as ctx:
            parse(src, "t.gai")
        d = ctx.exception.diagnostics[0]
        self.assertEqual(d.code, "E013")
        self.assertIn("print(-x)", d.message)
        fixed = apply_edits(src, d.fixes[0].edits)
        self.assertEqual(fixed, "let x = 4\nprint(-x)\n")
        parse(fixed, "t.gai")

    def test_trailing_colon_emits_e003_with_fix(self):
        src = "if true:\n    print 1\n"
        with self.assertRaises(GencaiError) as ctx:
            parse(src, "t.gai")
        d = ctx.exception.diagnostics[0]
        self.assertEqual(d.code, "E003")
        self.assertIn("colon", d.message.lower())
        fixed = apply_edits(src, d.fixes[0].edits)
        self.assertEqual(fixed, "if true\n    print 1\n")
        parse(fixed, "t.gai")

    def test_unquoted_use_python_emits_e004_with_fix(self):
        src = "use python math\n"
        with self.assertRaises(GencaiError) as ctx:
            parse(src, "t.gai")
        d = ctx.exception.diagnostics[0]
        self.assertEqual(d.code, "E004")
        fixed = apply_edits(src, d.fixes[0].edits)
        self.assertEqual(fixed, 'use python "math"\n')
        parse(fixed, "t.gai")

    def test_binary_percent_emits_e005_with_fix(self):
        src = "let r = 10 % 3\n"
        with self.assertRaises(GencaiError) as ctx:
            parse(src, "t.gai")
        d = ctx.exception.diagnostics[0]
        self.assertEqual(d.code, "E005")
        fixed = apply_edits(src, d.fixes[0].edits)
        self.assertEqual(fixed, "let r = 10 mod 3\n")
        parse(fixed, "t.gai")

    def test_percent_of_and_unit_literals_and_trailing_if(self):
        _stream, prog = parse('let x = 5% of $200\nlet q = 3 shares\nprint q if true\n')
        self.assertIsInstance(prog.stmts[0].value, PercentOf)  # type: ignore[attr-defined]
        self.assertIsInstance(prog.stmts[1].value, UnitLit)  # type: ignore[attr-defined]
        self.assertIsInstance(prog.stmts[2], TrailingIfStmt)

    def test_double_trailing_if_emits_e044_with_fix(self):
        src = "var x = 0\nx = 1 if true if false\n"
        with self.assertRaises(GencaiError) as ctx:
            parse(src, "t.gai")
        d = ctx.exception.diagnostics[0]
        self.assertEqual(d.code, "E044")
        self.assertIn("trailing", d.message.lower())
        fixed = apply_edits(src, d.fixes[0].edits)
        self.assertEqual(fixed, "var x = 0\nx = 1 if true and false\n")
        parse(fixed, "t.gai")

    def test_chained_comparison_emits_e014_with_fix(self):
        src = "let x = 5\nif 0 < x < 10\n    print x\n"
        with self.assertRaises(GencaiError) as ctx:
            parse(src, "t.gai")
        d = ctx.exception.diagnostics[0]
        self.assertEqual(d.code, "E014")
        fixed = apply_edits(src, d.fixes[0].edits)
        self.assertEqual(fixed, "let x = 5\nif 0 < x and x < 10\n    print x\n")
        parse(fixed, "t.gai")

    def test_reserved_word_emits_e001(self):
        with self.assertRaises(GencaiError) as ctx:
            parse("let quantum = 1\n", "t.gai")
        self.assertEqual(ctx.exception.diagnostics[0].code, "E001")

    def test_reserved_label_words_emit_e001_except_percent_of(self):
        for word in ("of", "to", "from", "at", "by", "with", "into", "over", "per"):
            with self.subTest(label=word):
                with self.assertRaises(GencaiError) as ctx:
                    parse(f"let {word} = 1\n", "t.gai")
                self.assertEqual(ctx.exception.diagnostics[0].code, "E001")
        # `% of` stays valid in 0.1.
        _stream, prog = parse("let cut = 5% of $200\n", "t.gai")
        self.assertIsInstance(prog.stmts[0].value, PercentOf)  # type: ignore[attr-defined]

    def test_trailing_if_on_declarations_emits_e044(self):
        for bad_src in (
            "let x = 1 if false\n",
            "var x = 1 if false\n",
            'use python "math" if false\n',
        ):
            with self.subTest(src=bad_src):
                with self.assertRaises(GencaiError) as ctx:
                    parse(bad_src, "t.gai")
                self.assertEqual(ctx.exception.diagnostics[0].code, "E044")

    def test_misspelled_unit_emits_e043(self):
        src = "let q = 3 share\n"
        with self.assertRaises(GencaiError) as ctx:
            parse(src, "t.gai")
        d = ctx.exception.diagnostics[0]
        self.assertEqual(d.code, "E043")
        self.assertIn("shares", d.message)
        fixed = apply_edits(src, d.fixes[0].edits)
        self.assertEqual(fixed, "let q = 3 shares\n")


if __name__ == "__main__":
    unittest.main()
