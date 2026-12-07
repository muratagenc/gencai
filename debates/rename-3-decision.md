# rename-3 decision (D-048, 2026-12-07)

Language created by Murat A. Genc (@muratagenc): **Excession → gencai**. Murat chose the name; the team decided how.

| Point | Decision |
|---|---|
| Command | `gencai`; no short alias (`gai` is taken by other CLIs). `exc` = deprecated alias until 0.3.0 |
| Extension | `.gai`; `.exc` accepted with a stderr note until 0.3.0 |
| Repo launcher | `bin/gencai`, `bin\gencai.cmd` (root `./gencai` would collide with the `gencai/` package folder) |
| Package | `gencai/`; `excession/` shim aliases every submodule, `DeprecationWarning` |
| Config | `GENCAI_*` env first, then `EXCESSION_*`; legacy `~/.config/excession/hw.json` read until the new one exists |
| Installers | install.sh replaces only a managed old `exc`, writes a managed `exc` alias, removes the old data folder; uninstall removes both |
| Packages | `Replaces`/`Breaks` (deb), `Obsoletes`/`Provides` (rpm), `replaces`/`conflicts` (AUR); MSI UpgradeCode unchanged |
| URLs | `muratagenc/gencai`; repo must be renamed before this branch is pushed (RENAME.md step 1) |
| Gate | `tests/test_rename_gate.py` + `tests/test_rename_compat.py` (12 tests) |
| Rule 2 (sharedlib) | No: the shim, the gate and the installer migration are specific to this project's rename |

Manual follow-ups and old store IDs: `RENAME.md`.
