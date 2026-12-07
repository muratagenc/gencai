# rename-1 decision (2026-12-07) — Status: decided (Murat has final say)

## Chosen
- **Name:** Brainzooka
- **Command:** `bzk`  **Extension:** `.bzk`
- **Domain to buy:** brainzooka.com (also brainzooka.dev, brainzooka.ai — all free 2026-12-07)
- **Tagline:** "Brainzooka: point it at the problem."

## Backups (ranked)
1. **Savantron**: `svt` / `.svt` / savantron.com. Passes every check; it reads as "fancy" more than "funny".
2. **Brainapult**: `bpt` / `.bpt` / brainapult.com. Passes every check; same joke as Brainzooka, less punchy.

## Evidence (run by opus, 2026-12-07, from this machine)
Legend: 404 = not found (free). RDAP was checked against known-taken domains: google.com and python.org both returned 200.

| Name | PyPI | npm | crates | GitHub user/org | .com/.dev/.ai (RDAP) | cmd `command -v` | ext in /etc/mime.types | Trademark / near-clash (web) | Hear-once spelling | Result |
|---|---|---|---|---|---|---|---|---|---|---|
| Brainzooka | 404 | 404 | 404 | 404 | 404/404/404 | `bzk` free | none | Brandzooka (ad-tech SaaS, haiku); Brainzoola (memory app, claude-code-1/2); "BrainZooka" trivia game on MysliClub (gemini, **not verified by opus**) | regular (brain+bazooka) | **PASS, with a near-clash noted** |
| Savantron | 404 | 404 | 404 | 404 | 404/404/404 | `svt` free | none | Cyberpunk 2077 side-quest prop name (gemini, not verified) | regular | PASS |
| Brainapult | 404 | 404 | 404 | 404 | 404/404/404 | `bpt` free | none | none found (gemini) | regular | PASS |
| Smartillery | 404 | 404 | 404 | **200: org "Smartillery", created 2014-03-08, 3 public repos** | 404/404/404 | `smy` free | none | weapons wording ("smart artillery", SMArt 155) | "l" vs "ll" | **FAIL check 1** |
| Grizzbrain | 404 | 404 | 404 | 404 | 404/404/404 | n/a | n/a | none found | "griz"/"grizz" | backup-grade; weaker fit |
| Wrecklang | 404 | 404 | 404 | 404 | 404/404/404 | n/a | n/a | none found | silent W ("recklang") | out: "wreck" contradicts the clear-errors and money-safety pitch |
| Hulkode | not run | | | | | | | Marvel "Hulk" mark | | out: trademark |
| Phrena, Ratiola | not run | | | | .com taken (brief) | | | | | out: .com taken; weak "aggressive/funny" fit |

Commands used: `curl -s -o/dev/null -w %{http_code}` against `pypi.org/pypi/N/json`, `registry.npmjs.org/N`,
`crates.io/api/v1/crates/N`, `api.github.com/users/N`, `rdap.org/domain/N.{com,dev,ai}`; `command -v CMD`; `grep /etc/mime.types`.
**Not done (assigned, must happen before any purchase):** USPTO, EUIPO and TÜRKPATENT searches for "Brainzooka"
and "Brandzooka" in classes 9 and 42 (owner: Murat or counsel). GitHub repo-name search (the API rate-limited my
unauthenticated call; claude-code-1 reruns it with `gh search repos brainzooka`). Verify the MysliClub claim (gemini).
**Switch rule:** if a registered mark "Brandzooka" or "BrainZooka" covers software (class 9 or 42), switch to Savantron.

## Command note
Rejected `brz` (sonnet's pick): it is the command of **Breezy**, the Bazaar successor packaged in Debian/Ubuntu.
It is only "free" here because Breezy isn't installed. Also rejected `bz`/`.bz` (bzip2) and `zk` (zk notes CLI).

## Rename plan (NOT carried out)
Footprint: 147 files mention `Excession`, `exc` or `.exc` (`grep -rIl -iE 'excession|\bexc\b|\.exc\b'`).
1. Package `excession/` → `brainzooka/`. Keep an `excession/__init__.py` shim that re-exports it and emits a DeprecationWarning (one minor release).
2. `pyproject.toml`: project name, `[project.scripts]` `bzk` plus a deprecated `exc` alias, `__author__` unchanged (Murat A. Genc).
3. Launchers `exc`, `exc.cmd` and installers (`install.sh`, `install.ps1`, `uninstall.sh`): add `bzk`; keep `exc` printing a one-line stderr deprecation notice; `EXCESSION_*` env vars stay readable as fallbacks for `BRAINZOOKA_*`.
4. Compiler/CLI (`compiler.py`, `__main__.py`, `diagnostics.py` messages, `E006`): accept `.bzk` and `.exc`; `.exc` warns.
5. `examples/*.exc`: rename to `.bzk`, and keep one `.exc` example as a compatibility test.
6. Docs: README (top line still credits Murat A. Genc as creator, owner and lead designer), AUTHORS.md, NOTICE (Copyright 2026 Murat A. Genc), TRADEMARKS.md, SPEC, SCORECARD, INSTALL, FEATURES, ROADMAP, VISION.
7. `packaging/*` (14 channels): IDs like `io.github.muratagenc.Excession` and `MuratAGenc.Excession` can't be renamed after publishing. Publish new IDs and mark the old ones deprecated; `packaging/channels.json` secret names; `tools/release.sh`; CI workflows.
8. Stores: before announcing, register `brainzooka` plus typo variants (`brainzuka`, `brainzoka`) on PyPI and npm, and the GitHub org. The old `excession` PyPI name becomes a stub that depends on `brainzooka`.
9. Tests: add `tests/test_rename_gate.py` (the old name may appear only on an allowlist), an `exc examples/hello.exc` compatibility test, and a test that both extensions are accepted. Update `test_docs.py` and `test_claims.py`.

## Rule 2 (shared library)
A "check whether a name is free across registries and RDAP" script is generic, so the answer is **yes**: it goes in
`sharedlib` as `namecheck` with a test. Claude Code adds it outside this repo; this project does not import it.
