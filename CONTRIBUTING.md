# Contributing to gencai

gencai is created and owned by **Murat A. Genc** ([@muratagenc](https://github.com/muratagenc)) and licensed under **Apache-2.0** ([LICENSE](LICENSE), [NOTICE](NOTICE)).

## Current phase (`0.1` — pre-launch, D-029)

- **Bug reports, questions, and design feedback** are welcome in GitHub Issues and Discussions.
- **External code pull requests** are kept closed until the `0.4` public launch so the core compiler and spec can stabilize rapidly under one transparent process. If you spot a bug or want to propose a feature now, please open an issue or draft an EEP using [eep/0000-template.md](eep/0000-template.md).

## Running the toolchain and tests locally

gencai requires only **Python 3.10+** and its standard library — no `pip` install is needed (D-017):

```bash
bin/gencai run examples/hello.gai
bin/gencai run examples/trading_rule.gai
python3 -m unittest discover -s tests -t . -v
```

Strict stdlib-isolation check:

```bash
python3 -I -m unittest discover -s tests -t . -v
```

## Standards for changes

1. Every new source file starts with `# Copyright 2026 Murat A. Genc. Apache-2.0.`
2. Language changes follow the D-035 feature-admission rule (VISION item, evidence, `SPEC.md` golden pairs, error codes + fixes, Cognitive Dimensions note, "not in this release" update).
3. All `tests/` must pass, including `test_spec_golden.py`, `test_seeded_errors.py`, `test_docs.py`, `test_claims.py`, and `test_stdlib_only.py`.
4. Read [RULES.md](RULES.md) and [GOVERNANCE.md](GOVERNANCE.md) for the full process.
