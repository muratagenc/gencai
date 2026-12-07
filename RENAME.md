# Renamed: Excession → gencai (D-048, 2026-12-07)

The language created by **Murat A. Genc** (@muratagenc) was called **Excession** until 2026-12-07 and is now
**gencai** (all lowercase). Command `gencai`, source files `*.gai`, Python package `gencai`.

## What still works for one minor release (removed in 0.3.0)

| Old | New | Behaviour of the old one |
|---|---|---|
| `exc` command (repo `./exc`, `exc.cmd`, pip script, install.sh launcher) | `gencai` (repo: `bin/gencai`, `bin\gencai.cmd`) | works, one-line `note:` on stderr |
| `*.exc` files | `*.gai` | accepted, one-line `note:` on stderr |
| `import excession`, `from excession.parser import …`, `python3 -m excession` | `gencai` | same module objects; `DeprecationWarning` |
| `ExcessionError` | `GencaiError` | alias (same class) |
| `EXCESSION_*` env vars (`_CONFIG_DIR`, `_DATA_DIR`, `_BIN_DIR`, `_PYTHON`, `_FORCE`, `_APT_GPG_PRIVATE_KEY`) | `GENCAI_*` | read as fallback |
| `~/.config/excession/hw.json` (`%APPDATA%\excession`) | `~/.config/gencai/hw.json` | read until the new file exists |
| `.deb`/`.rpm`/AUR packages `excession`, `python3-excession` | `gencai`, `python3-gencai` | new packages `Replaces`/`Breaks`/`Obsoletes` the old ones |

Notes are never printed with `--format=json` or `--json`, so machine output stays parseable.
The repo launcher lives in `bin/` because the repo root already holds the `gencai/` package folder.

## Manual steps (Claude Code + Murat, in this order; nothing here was done by the build)

1. **Rename the GitHub repo** `muratagenc/excession` → `muratagenc/gencai` **before** pushing/merging this branch.
   All URLs in the repo already point at `muratagenc/gencai`; GitHub redirects the old repo, raw and archive URLs.
2. **GitHub Pages / APT** is NOT redirected: `muratagenc.github.io/excession/apt` dies. Existing APT users must
   replace their sources file with `packaging/apt/gencai.sources`. Say so in the release notes.
3. Re-create CI secrets under the new names with `tools/setup-publishing.sh`: `GENCAI_APT_GPG_PRIVATE_KEY`,
   `GENCAI_APT_GPG_KEY_ID`, `GENCAI_PUBLISH_PAT`, `GENCAI_LAUNCHPAD_SSH_KEY`, `GENCAI_AUR_SSH_KEY`.
   Then delete the old `EXCESSION_*` secrets. (`tools/build-apt.sh` still reads the old key name as a fallback.)
4. Move the project folder `~/swhouse/projects/excession` → `~/swhouse/projects/gencai` (and `proj` registration).
5. Publish `gencai` to PyPI (name was free on 2026-12-07). First gencai release: **0.1.1** (no language change).

## Store IDs to deprecate by hand

| Store | Old ID | New ID |
|---|---|---|
| PyPI | `excession` | `gencai` |
| Flathub | `io.github.muratagenc.Excession` | `io.github.muratagenc.gencai` |
| winget | `MuratAGenc.Excession` | `MuratAGenc.gencai` |
| Scoop / Chocolatey / Homebrew / Snap / AUR / Alpine / Nix | `excession` | `gencai` |
| Debian/Ubuntu (APT, Launchpad PPA) | `excession`, `python3-excession` | `gencai`, `python3-gencai` |
| GHCR image | `ghcr.io/muratagenc/excession` | `ghcr.io/muratagenc/gencai` |

The Windows MSI keeps its `UpgradeCode` GUID, so a new MSI upgrades the old install in place.

## Known gap

Windows `install.ps1` reads the old env vars and old launcher marker, but it does not delete a previous
`%LOCALAPPDATA%\excession` install or its PATH entry. Users run the old `install.ps1 -Uninstall` first.
Switch rule: if any Windows user reports two installs, add the cleanup to `install.ps1` (Windows CI must test it).
