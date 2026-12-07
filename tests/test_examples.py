# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Runs every example in examples/ via the CLI and verifies exact match with *.expected.txt."""
from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


class ExamplesTests(unittest.TestCase):
    def test_every_example_matches_expected_output(self):
        exc_files = sorted(EXAMPLES.glob("*.gai"))
        self.assertGreaterEqual(len(exc_files), 6)
        for exc_file in exc_files:
            exp_file = exc_file.with_suffix(".expected.txt")
            self.assertTrue(exp_file.exists(), f"missing expected file: {exp_file.name}")
            raw = exp_file.read_text(encoding="utf-8")
            first, _, body = raw.partition("\n")
            self.assertTrue(first.startswith("exit:"), f"{exp_file.name} must start with 'exit: N'")
            expected_exit = int(first.split(":", 1)[1].strip())
            rel = exc_file.relative_to(ROOT).as_posix()
            with self.subTest(example=exc_file.name):
                proc = subprocess.run(
                    [sys.executable, "-m", "gencai", "run", rel],
                    cwd=str(ROOT),
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                )
                self.assertEqual(proc.returncode, expected_exit, f"{rel}: stdout={proc.stdout!r} stderr={proc.stderr!r}")
                actual = proc.stdout if expected_exit == 0 else proc.stderr
                self.assertEqual(actual, body, f"{rel} output mismatch")
                self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()
