# EEP-0000: <Short Title>

- **Status:** Draft | Accepted | Rejected | Superseded
- **Owner:** <Name / handle>
- **Target release:** `0.N`
- **Decision link:** `D-NNN` in [decisions.md](../decisions.md)

---

## 1. VISION item served (D-035)
State which numbered goal(s) in [VISION.md](../VISION.md) this proposal advances.

## 2. Evidence or measured need (D-035)
Cite concrete user bugs, scorecard measurements (`SCORECARD.md`), or peer-reviewed/engineering evidence. Do not rely on adjectives.

## 3. Specification and golden tests (D-016, D-035)
Provide the exact grammar/semantics changes and at least two ```` ```gencai ```` + ```` ```expect ```` golden pairs to add to [SPEC.md](../SPEC.md).

## 4. Error codes and fixes (D-012, D-035)
List every misuse error code (`ENNN`), plain-English level-0 message (must pass `vocab_ok`), and concrete code fix.

## 5. Cognitive Dimensions note (D-035)
Briefly assess impact on viscosity, closeness of mapping, error-proneness, progressive evaluation, and hidden dependencies (Green & Petre 1996).

## 6. Out of scope / "not in this release" update (D-035)
Explicitly list what this proposal defers so [SPEC.md](../SPEC.md) §8 stays honest.

## 7. Shared library check (Rule 2, D-018)
Answer explicitly: **Should any algorithm in this proposal be copied into `~/swhouse/libs/sharedlib`?** (Yes + module name / No + why.)
