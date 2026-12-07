# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Executable-doc golden tests (D-016): runs every `since: 0.1` ```gencai + ```expect pair in SPEC.md."""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from gencai.compiler import run_source
from gencai.diagnostics import check_vocab_ok

ROOT = Path(__file__).resolve().parents[1]
PAIR_RE = re.compile(
    r"(?m)^```gencai\n(.*?)^```\n^```expect\n(.*?)^```$",
    re.S,
)


def load_spec_pairs() -> list[tuple[int, str, str]]:
    text = (ROOT / "SPEC.md").read_text(encoding="utf-8")
    return [(i + 1, m.group(1), m.group(2)) for i, m in enumerate(PAIR_RE.finditer(text))]


class SpecGoldenTests(unittest.TestCase):
    def test_all_01_spec_examples_execute_to_expectation(self):
        pairs = load_spec_pairs()
        ran = 0
        for idx, code, expect in pairs:
            lines = [ln.strip() for ln in expect.splitlines() if ln.strip()]
            self.assertTrue(lines and lines[0].startswith("since:"), f"SPEC pair #{idx} missing since:")
            since = lines[0].split(":", 1)[1].strip()
            if since != "0.1":
                continue
            ran += 1
            with self.subTest(spec_pair=idx, first_line=code.splitlines()[0] if code else ""):
                res = run_source(code, f"spec_{idx}.gai", capture_stdout=True)
                rest = lines[1:]
                if rest[0].startswith("out:"):
                    expected_out = "\n".join(ln[len("out:"):].lstrip(" ") for ln in rest if ln.startswith("out:"))
                    self.assertTrue(res.ok, f"SPEC pair #{idx} failed:\n{res.render_errors()}")
                    actual_out = res.stdout.rstrip("\n")
                    self.assertEqual(actual_out, expected_out, f"SPEC pair #{idx} stdout mismatch")
                elif rest[0].startswith("error:"):
                    expected_code = rest[0].split(":", 1)[1].strip()
                    mentions = [ln.split(":", 1)[1].strip() for ln in rest[1:] if ln.startswith("mention:")]
                    self.assertFalse(res.ok, f"SPEC pair #{idx} should have failed with {expected_code}")
                    rendered = res.render_errors()
                    self.assertNotIn("Traceback", rendered)
                    self.assertNotIn(".py", rendered)
                    codes = [d.code for d in res.diagnostics]
                    self.assertIn(expected_code, codes, f"SPEC pair #{idx}: expected {expected_code}, got {codes}\n{rendered}")
                    for diag in res.diagnostics:
                        self.assertEqual(check_vocab_ok(diag.message), [], f"SPEC pair #{idx} vocab: {diag.message}")
                        for note in diag.notes:
                            self.assertEqual(check_vocab_ok(note), [], f"SPEC pair #{idx} note vocab: {note}")
                    low = rendered.lower()
                    for word in mentions:
                        self.assertIn(word.lower(), low, f"SPEC pair #{idx}: missing mention `{word}` in:\n{rendered}")
                else:
                    self.fail(f"SPEC pair #{idx} unexpected expect body: {expect!r}")

        self.assertGreaterEqual(ran, 15, "expected at least 15 `since: 0.1` SPEC golden tests")


if __name__ == "__main__":
    unittest.main()
