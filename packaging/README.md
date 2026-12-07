# Packaging sources

gencai is created and owned by **Murat A. Genc**. Copyright 2026 Murat A. Genc; Apache-2.0.

These files are **build definitions, not published packages**. `python3 -m gencai.packaging render DIR`
renders every versioned manifest from `gencai/__init__.py` (D-046). Hashes in test renders are deliberately
all zero; CI replaces them with release-asset SHA-256 values before publication. Never publish a zero-hash
manifest.

- `debian/`: shared man page, completions, machine-readable copyright, and Python-package layout.
- `launchpad/debian/`: source-package input for a Launchpad PPA; it is not the official Debian package.
- `apt/`: apt-ftparchive repository layout and public-key destination. The public key is an explicit exception to
  `*.asc` in `.gitignore`; private keys are never stored here.
- `homebrew/`, `scoop/`, `winget/`, `chocolatey/`, `windows/`: macOS and Windows package definitions.
- `rpm/`, `aur/`, `alpine/`, `snap/`, `flatpak/`, `docker/`, `nix/`: Linux and universal definitions.

Status and exact one-time setup are in [../PACKAGING.md](../PACKAGING.md). Generic algorithms: **no sharedlib copy**
is needed for package templates; the stdlib ar/deb inspector is gencai-specific test infrastructure (D-018).
