# Brief: rename-3 — rename the language from "Excession" to "gencai" (Murat's order, 2026-12-07)

**Update:** Murat changed his mind mid-way: the name is **gencai** (not igenc). rename-2 (igenc) was stopped before any edits; ignore it.

## Step / Goal
Murat has DECIDED the new name: **gencai** (all lowercase). This overrides rename-1 (Brainzooka etc.).
Do NOT debate the name. Debate only HOW, then BUILD the rename in this repo, on git branch `rename-gencai`
(already checked out). Commit locally on that branch when tests pass. Do NOT push, do NOT rename the GitHub
repo, do NOT publish to any store, do NOT buy domains or create accounts — Claude Code + Murat do those after review.

## Decision mandate
Force a decision on every point; no OPEN/pending items.

## Facts checked 2026-12-07 (Claude Code)
- PyPI `gencai`: free (404). npm `gencai`: free. crates.io `gencai`: free.
- GitHub user `gencai` exists (someone else) — irrelevant, repo stays under muratagenc (later `muratagenc/gencai`).
- Domains: gencai.com TAKEN; gencai.dev, gencai.org, gencai.ai, gencai-lang.org free.
- `command -v gencai` → not found.

## Decide, then build
1. Command name: default `gencai`. Optional short alias only if it clashes with nothing (check `command -v`, Debian/Homebrew names).
2. File extension: pick one (proposal `.gai`; check it against /etc/mime.types, GitHub Linguist and common tools). Decide.
3. Python package `excession/` → `gencai/`; keep an `excession` shim (re-export + DeprecationWarning) for one minor release.
4. `pyproject.toml` name `gencai`, scripts `gencai` + deprecated `exc` alias. Launchers `exc`/`exc.cmd` → add `gencai`/`gencai.cmd`; `exc` prints a one-line stderr deprecation note. `EXCESSION_*` env vars still read as fallback for `GENCAI_*`.
5. Compiler/CLI accepts the new extension AND `.exc` (`.exc` gives a deprecation warning). Rename `examples/*.exc`; keep one `.exc` example as a compat test.
6. Docs: README, SPEC, SCORECARD, INSTALL, FEATURES, ROADMAP, VISION, TRADEMARKS, CONTRIBUTING, GOVERNANCE, RULES, TEAM, BOARD. Brief note in README that the language was formerly called Excession.
7. Packaging (`packaging/*`, `packaging/channels.json`, `tools/release.sh`, CI workflows, install/uninstall scripts): switch to gencai. Store IDs already published (e.g. `io.github.muratagenc.Excession`, `MuratAGenc.Excession`) → new IDs; list the old ones in a short `RENAME.md` as "to deprecate by hand".
8. Tests: add `tests/test_rename_gate.py` (the word Excession/excession may appear only in an allowlist: shim, RENAME.md, history files like debates/, logs/, decisions.md, CHANGELOG/history notes), plus compat tests (`exc` alias works, both extensions accepted). Update test_docs.py / test_claims.py.
9. Write decision D-0xx in decisions.md and a short `debates/rename-3-decision.md`.

## Must NOT change
- Credit: **Murat A. Genc (@muratagenc)** stays creator, owner and lead designer (README top, AUTHORS.md, NOTICE, `__author__`). AI members are tools, not authors.
- Old history files (debates/*, logs/*, past entries in decisions.md) — leave as written.
- The project folder path (~/swhouse/projects/excession) — Claude Code moves it later.

## Known pre-existing problem
`tests/test_seeded_errors.py` has an uncommitted change whose cases S-12/S-13 fail. It is NOT part of this rename.
Do not fix or delete it; do not commit it in the rename commit. Report test results with and without it.

## Shared library (Rule 2)
Nothing generic expected here; answer the question anyway.

## Acceptance checks
- `python3 -m unittest discover -s tests -t .` passes except the known S-12/S-13 cases.
- `./gencai examples/hello.<ext>` and `./exc examples/hello.exc` both run.
- `grep -rIl -i excession --exclude-dir={debates,logs,.git,build,excession.egg-info} .` lists only allowlisted files.
