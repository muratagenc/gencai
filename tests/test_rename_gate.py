# Copyright 2026 Murat A. Genc. Apache-2.0.
"""D-048 rename gate: the old name may appear only in history files, the shim, and marked compat lines."""
from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OLD = re.compile(r"excession", re.IGNORECASE)

# Whole files/folders where the old name is allowed: history (left as written), the shim, and rename notes.
ALLOWED_PREFIXES = (
    "debates/", "logs/", "state/", "research_notes/", "reports/", ".proj/",
    "excession/",  # deprecated shim package (removed in 0.3.0)
)
ALLOWED_FILES = {
    "decisions.md", "RENAME.md",
    "tests/test_rename_gate.py", "tests/test_rename_compat.py",
    "tests/test_seeded_errors.py",  # untouched on purpose (rename-3 brief); imports via the shim
}
# Single lines: a `rename-compat` marker on the line or the line above, or the README history note.
MARKER = "rename-compat"
ALLOWED_LINE = re.compile(r"formerly called Excession")


def _repo_files() -> list[str]:
    try:
        out = subprocess.run(
            ["git", "ls-files", "-co", "--exclude-standard"],
            cwd=ROOT, capture_output=True, text=True, check=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError):
        raise unittest.SkipTest("git not available; rename gate needs the file list")
    return [f for f in out.splitlines() if f and (ROOT / f).is_file()]


def find_violations() -> list[str]:
    bad: list[str] = []
    for rel in _repo_files():
        if rel.startswith(ALLOWED_PREFIXES) or rel in ALLOWED_FILES:
            continue
        if OLD.search(rel):
            bad.append(f"{rel}: old name in file name")
        try:
            lines = (ROOT / rel).read_bytes().decode("utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        for i, line in enumerate(lines):
            if not OLD.search(line):
                continue
            prev = lines[i - 1] if i else ""
            if MARKER in line or MARKER in prev or ALLOWED_LINE.search(line):
                continue
            bad.append(f"{rel}:{i + 1}: {line.strip()[:100]}")
    return bad


class RenameGateTests(unittest.TestCase):
    def test_old_name_only_in_allowlist(self):
        bad = find_violations()
        self.assertEqual(bad, [], "old name outside the D-048 allowlist:\n" + "\n".join(bad))

    def test_gate_catches_a_stray_use(self):
        # The gate must not be a no-op: an unmarked line in a normal file is reported.
        probe = ROOT / "tests" / "_rename_probe.md"
        probe.write_text("This mentions Excession.\n", encoding="utf-8")
        try:
            self.assertTrue(any(v.startswith("tests/_rename_probe.md:1") for v in find_violations()))
        finally:
            probe.unlink()


if __name__ == "__main__":
    unittest.main()
