#!/bin/sh
# Copyright 2026 Murat A. Genc. Apache-2.0.
# Usage: build-pkg.sh /path/to/standalone/gencai OUTPUT.pkg
set -eu
[ "$#" -eq 2 ] || { echo "usage: $0 EXC OUTPUT.pkg" >&2; exit 2; }
VERSION="$(python3 -c 'from gencai import __version__; print(__version__)')"
ROOT="$(mktemp -d "${TMPDIR:-/tmp}/exc-pkg.XXXXXX")"
trap 'rm -rf "$ROOT"' EXIT INT TERM
mkdir -p "$ROOT/usr/local/bin" "$ROOT/usr/local/share/doc/gencai"
cp "$1" "$ROOT/usr/local/bin/gencai"
chmod 755 "$ROOT/usr/local/bin/gencai"
cp LICENSE NOTICE AUTHORS.md "$ROOT/usr/local/share/doc/gencai/"
ARGS="--root $ROOT --identifier io.github.muratagenc.gencai --version $VERSION"
if [ -n "${GENCAI_MACOS_INSTALLER_IDENTITY:-}" ]; then
    # Signing hook: off unless Murat has installed and named a Developer ID Installer identity.
    pkgbuild $ARGS --sign "$GENCAI_MACOS_INSTALLER_IDENTITY" "$2"
else
    pkgbuild $ARGS "$2"
fi
# Deliberately no postinstall hardware probe; CI/user smoke check is `gencai --version && gencai hw`.
