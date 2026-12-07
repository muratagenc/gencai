#!/bin/sh
# Copyright 2026 Murat A. Genc. Apache-2.0.
# gencai uninstaller for Linux and macOS.
set -eu
# rename-compat (D-047): every GENCAI_* setting falls back to the pre-rename EXCESSION_* name.

DATA_DIR="${GENCAI_DATA_DIR:-${EXCESSION_DATA_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/gencai}}"  # rename-compat
BIN_DIR="${GENCAI_BIN_DIR:-${EXCESSION_BIN_DIR:-$HOME/.local/bin}}"  # rename-compat
CONFIG_DIR="${GENCAI_CONFIG_DIR:-${EXCESSION_CONFIG_DIR:-${XDG_CONFIG_HOME:-$HOME/.config}/gencai}}"  # rename-compat
PURGE=0

for arg in "$@"; do
    case "$arg" in
        --purge) PURGE=1 ;;
        -h|--help)
            printf 'Usage: %s [--purge]\n' "$0"
            printf '  --purge  Also remove saved hardware profile (%s)\n' "$CONFIG_DIR"
            exit 0
            ;;
        *)
            printf 'Unknown option: %s\n' "$arg" >&2
            exit 2
            ;;
    esac
done

is_managed_launcher() {
    [ -f "$1" ] && [ ! -L "$1" ] && (
        grep -qF '# Managed by gencai install.sh' "$1" 2>/dev/null ||
        grep -qF 'EXC_DATA_DIR=' "$1" 2>/dev/null
    )
}

for cmd in gencai exc; do
    if [ -e "${BIN_DIR}/${cmd}" ] || [ -L "${BIN_DIR}/${cmd}" ]; then
        if is_managed_launcher "${BIN_DIR}/${cmd}"; then
            rm -f "${BIN_DIR:?}/${cmd:?}"
            printf 'Removed %s/%s\n' "$BIN_DIR" "$cmd"
        else
            printf 'Kept %s/%s (not managed by gencai install.sh).\n' "$BIN_DIR" "$cmd"
        fi
    fi
done

LEGACY_DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/excession"  # rename-compat
LEGACY_CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/excession"  # rename-compat
if [ -f "${LEGACY_DATA_DIR}/excession/__main__.py" ]; then  # rename-compat
    rm -rf "${LEGACY_DATA_DIR:?}"
    printf 'Removed %s\n' "$LEGACY_DATA_DIR"
fi

if [ -d "$DATA_DIR" ]; then
    rm -rf "$DATA_DIR"
    printf 'Removed %s\n' "$DATA_DIR"
fi

if [ "$PURGE" -eq 1 ]; then
    if [ -d "$CONFIG_DIR" ]; then
        rm -rf "$CONFIG_DIR"
        printf 'Removed %s\n' "$CONFIG_DIR"
    fi
    if [ -f "${LEGACY_CONFIG_DIR}/hw.json" ]; then
        rm -rf "${LEGACY_CONFIG_DIR:?}"
        printf 'Removed %s\n' "$LEGACY_CONFIG_DIR"
    fi
elif [ -d "$CONFIG_DIR" ]; then
    printf 'Kept config/hardware profile in %s (re-run with --purge to remove).\n' "$CONFIG_DIR"
fi

printf 'gencai uninstalled.\n'
