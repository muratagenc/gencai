# Copyright 2026 Murat A. Genc. Apache-2.0.
"""Executable-doc and decision-mandate gates (D-016, Murat 2026-12-02):
- No open/pending/needs-Murat markers in public docs.
- Every D-NNN has Decision, Why, Status: decided; mandated decisions have a Switch rule.
- Every ```gencai block in SPEC.md is paired with ```expect; >=10 0.1 examples; D-002 & D-033 sections present.
- SCORECARD.md has >=10 seeded records with all fields and §4b extended rows.
- FEATURES.md has every row (>=123) filled with a non-empty status.
- ROADMAP.md places all 14 VISION goals and has a dedicated concurrency track.
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DOCS = ["SPEC.md", "decisions.md", "SCORECARD.md", "README.md", "ROADMAP.md", "FEATURES.md", "INSTALL.md"]
# Status markers only; dissent text that mentions "OPEN" in prose is allowed.
MARKER = re.compile(
    r"\*\*OPEN\*\*|Status:[^\n]*(pending|needs Murat|proposed|open)|:\s*OPEN\s*$",
    re.IGNORECASE | re.MULTILINE,
)
MANDATE = {
    "D-002", "D-010", "D-015",
    *(f"D-{n:03d}" for n in range(17, 46)),
}


def blocks():
    text = (ROOT / "decisions.md").read_text(encoding="utf-8")
    for m in re.finditer(r"^## (D-\d{3})(.*?)(?=^## D-\d{3}|\Z)", text, re.S | re.M):
        yield m.group(1), m.group(2)


class DecisionGate(unittest.TestCase):
    def test_no_open_markers(self):
        hits = []
        for name in DOCS:
            p = ROOT / name
            if not p.exists():
                continue
            for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
                if MARKER.search(line):
                    hits.append(f"{name}:{i}: {line.strip()[:80]}")
        self.assertEqual(hits, [])

    def test_every_decision_decided(self):
        seen = set()
        for did, body in blocks():
            self.assertNotIn(did, seen, f"duplicate {did}")
            seen.add(did)
            self.assertRegex(body, r"(?m)^Decision", f"{did} needs a Decision line")
            self.assertRegex(body, r"(?m)^Why:", f"{did} needs a Why line")
            status = re.findall(r"^Status:.*$", body, re.M)
            self.assertEqual(len(status), 1, f"{did} needs exactly one Status line")
            self.assertTrue(status[0].startswith("Status: decided"), f"{did}: {status[0]}")
            if did in MANDATE:
                self.assertRegex(body, r"(?m)^Switch rule:", f"{did} needs a Switch rule")
        self.assertTrue(MANDATE <= seen, f"missing {sorted(MANDATE - seen)}")

    def test_spec_executable_doc_contract(self):
        spec = (ROOT / "SPEC.md").read_text(encoding="utf-8")
        # Ignore prose backtick mentions like ```` ```gencai ````
        exc_blocks = re.findall(r"(?m)^```gencai\n.*?^```$", spec, re.S)
        pairs = re.findall(r"(?m)^```gencai\n.*?^```\n^```expect\n(.*?)^```$", spec, re.S)
        self.assertEqual(
            len(exc_blocks),
            len(pairs),
            "every ```gencai block in SPEC.md must be directly followed by ```expect (D-016)",
        )
        since_01 = 0
        for exp in pairs:
            self.assertRegex(exp, r"^since: 0\.\d+\n(out:|error: E\d{3})")
            if exp.startswith("since: 0.1\n"):
                since_01 += 1
        self.assertGreaterEqual(since_01, 10, "SPEC.md needs >=10 examples for 0.1 (D-016)")

    def test_d002_examples_have_expectations(self):
        spec = (ROOT / "SPEC.md").read_text(encoding="utf-8")
        sec = spec.split("### D-002 golden examples", 1)
        self.assertEqual(len(sec), 2, "SPEC.md needs a '### D-002 golden examples' section")
        chunk = re.split(r"\n###? ", sec[1], maxsplit=1)[0]
        pairs = re.findall(r"(?m)^```gencai\n.*?^```\n^```expect\n(.*?)^```$", chunk, re.S)
        self.assertGreaterEqual(len(pairs), 3)
        for exp in pairs:
            self.assertRegex(exp, r"^since: 0\.\d+\n(out:|error: E\d{3})")

    def test_d033_examples_have_expectations(self):
        spec = (ROOT / "SPEC.md").read_text(encoding="utf-8")
        sec = spec.split("### D-033 value semantics golden examples", 1)
        self.assertEqual(len(sec), 2, "SPEC.md needs a '### D-033 value semantics golden examples' section")
        chunk = re.split(r"\n###? ", sec[1], maxsplit=1)[0]
        pairs = re.findall(r"(?m)^```gencai\n.*?^```\n^```expect\n(.*?)^```$", chunk, re.S)
        self.assertEqual(len(pairs), 3, "D-033 needs 3 value-semantics golden tests (P0-2)")
        for exp in pairs:
            self.assertRegex(exp, r"^since: 0\.1\nout:")

    def test_scorecard_seeded_and_extended_rows(self):
        sc = (ROOT / "SCORECARD.md").read_text(encoding="utf-8")
        m = re.search(r"(?m)^```seeded\n(.*?)^```$", sc, re.S)
        self.assertIsNotNone(m, "SCORECARD.md needs a ```seeded block")
        lines = [ln for ln in m.group(1).splitlines() if ln.strip()]
        self.assertGreaterEqual(len(lines), 10, "SCORECARD.md needs >=10 seeded errors (D-016)")
        for ln in lines:
            for field in ("id:", "source:", "expected_code:", "must_mention:", "fix_diff:"):
                self.assertIn(field, ln, f"seeded line missing {field}: {ln}")
        for row_id in ("C1", "C2", "D1", "D2", "D3", "Q1", "Q2", "Q3", "A1", "A2", "A3", "H1", "H2", "H3"):
            self.assertRegex(sc, rf"(?m)^\| {row_id} \|", f"SCORECARD.md missing extended row {row_id}")

    def test_features_catalog_all_rows_placed(self):
        text = (ROOT / "FEATURES.md").read_text(encoding="utf-8")
        rows = []
        for line in text.splitlines():
            if not re.match(r"^\|\s*\d+\s*\|", line):
                continue
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip()[1:-1])]
            self.assertEqual(len(cells), 4, f"expected 4 columns in FEATURES.md row: {line}")
            rows.append(cells)
        self.assertGreaterEqual(len(rows), 123, "FEATURES.md must keep all 123+ rows")
        nums = [int(r[0]) for r in rows]
        self.assertEqual(nums, list(range(1, len(rows) + 1)), "FEATURES.md row numbers must be 1..N")
        empty = [r[0] for r in rows if not r[3]]
        self.assertEqual(empty, [], f"FEATURES.md rows missing status: {empty}")

    def test_roadmap_places_all_14_vision_goals(self):
        rm = (ROOT / "ROADMAP.md").read_text(encoding="utf-8")
        self.assertIn("Concurrency & Parallelism", rm)
        sec = rm.split("## Placement of All 14 VISION Goals", 1)
        self.assertEqual(len(sec), 2, "ROADMAP.md needs '## Placement of All 14 VISION Goals'")
        chunk = sec[1].split("\n## ", 1)[0]
        goals = [int(n) for n in re.findall(r"(?m)^\| (\d+) \|", chunk)]
        self.assertEqual(goals, list(range(1, 15)), "ROADMAP.md must place every VISION goal 1..14")


if __name__ == "__main__":
    unittest.main()
