#!/bin/sh
# Copyright 2026 Murat A. Genc. Apache-2.0.
# gencai 0.1 installer for Linux and macOS (any CPU, Python 3.10+ stdlib only).
#
# Run from a clone:
#   ./install.sh
# Or directly over HTTPS:
#   curl -fsSL https://raw.githubusercontent.com/muratagenc/gencai/main/install.sh | sh
set -eu
# rename-compat (D-048): every GENCAI_* setting falls back to the pre-rename EXCESSION_* name.

REPO="${GENCAI_REPO:-muratagenc/gencai}"
REF="${GENCAI_REF:-main}"
DATA_DIR="${GENCAI_DATA_DIR:-${EXCESSION_DATA_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/gencai}}"  # rename-compat
BIN_DIR="${GENCAI_BIN_DIR:-${EXCESSION_BIN_DIR:-$HOME/.local/bin}}"  # rename-compat
FORCE="${GENCAI_FORCE:-${EXCESSION_FORCE:-0}}"  # rename-compat
TUNE_MODE="${GENCAI_TUNE:-}"

for arg in "$@"; do
    case "$arg" in
        --force|-f) FORCE=1 ;;
        --yes) TUNE_MODE=yes ;;
        --no) TUNE_MODE=no ;;
        -h|--help)
            printf 'Usage: %s [--force] [--yes|--no]\n' "$0"
            printf '  --force  Overwrite an existing %s/gencai not managed by install.sh\n' "$BIN_DIR"
            printf '  --yes    Apply every gencai tune suggestion without asking\n'
            printf '  --no     Show gencai tune suggestions but change nothing\n'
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

say() {
    printf '%s\n' "$*"
}

die() {
    printf 'error: %s\n' "$*" >&2
    exit 1
}

find_python() {
    for cand in "${GENCAI_PYTHON:-${EXCESSION_PYTHON:-}}" python3 python; do  # rename-compat
        [ -n "$cand" ] || continue
        if command -v "$cand" >/dev/null 2>&1; then
            py_path="$(command -v "$cand")"
            if "$py_path" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' >/dev/null 2>&1; then
                printf '%s' "$py_path"
                return 0
            fi
        fi
    done
    return 1
}

PY="$(find_python || true)"
if [ -z "$PY" ]; then
    die "Python 3.10 or newer is required. Install Python 3.10+ or download a standalone binary from https://github.com/${REPO}/releases"
fi

PY_VER="$("$PY" -c 'import platform; print(platform.python_version())')"
say "gencai installer — using Python ${PY_VER} (${PY})"

TMP_DIR=""
cleanup() {
    if [ -n "$TMP_DIR" ] && [ -d "$TMP_DIR" ]; then
        rm -rf "$TMP_DIR"
    fi
}
trap cleanup EXIT INT TERM

resolve_source_dir() {
    if [ -n "${GENCAI_SOURCE_DIR:-}" ] && [ -f "${GENCAI_SOURCE_DIR}/gencai/__main__.py" ]; then
        printf '%s' "$GENCAI_SOURCE_DIR"
        return 0
    fi
    if [ -f "$0" ]; then
        script_dir="$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)"
        if [ -f "${script_dir}/gencai/__main__.py" ]; then
            printf '%s' "$script_dir"
            return 0
        fi
    fi
    return 1
}

SRC_DIR="$(resolve_source_dir || true)"
if [ -z "$SRC_DIR" ]; then
    TMP_DIR="$(mktemp -d "${TMPDIR:-/tmp}/gencai-install.XXXXXX")"
    case "$REF" in
        v*) ARCHIVE_URL="https://github.com/${REPO}/archive/refs/tags/${REF}.tar.gz" ;;
        *)  ARCHIVE_URL="https://github.com/${REPO}/archive/refs/heads/${REF}.tar.gz" ;;
    esac
    ARCHIVE_FILE="${TMP_DIR}/gencai.tar.gz"
    say "Downloading gencai (${REF}) from ${ARCHIVE_URL} ..."
    if command -v curl >/dev/null 2>&1; then
        curl -fsSL "$ARCHIVE_URL" -o "$ARCHIVE_FILE"
    elif command -v wget >/dev/null 2>&1; then
        wget -qO "$ARCHIVE_FILE" "$ARCHIVE_URL"
    else
        die "curl or wget is required to download gencai (or clone the repo and run ./install.sh)"
    fi
    tar -xzf "$ARCHIVE_FILE" -C "$TMP_DIR"
    for cand in "${TMP_DIR}"/*; do
        if [ -f "${cand}/gencai/__main__.py" ]; then
            SRC_DIR="$cand"
            break
        fi
    done
    [ -n "$SRC_DIR" ] || die "Downloaded archive did not contain gencai/__main__.py"
fi

if [ -e "${BIN_DIR}/gencai" ] || [ -L "${BIN_DIR}/gencai" ]; then
    if ! is_managed_launcher "${BIN_DIR}/gencai" && [ "$FORCE" != "1" ]; then
        die "Refusing to overwrite existing ${BIN_DIR}/gencai (not managed by gencai install.sh; e.g. pipx or standalone binary). Remove it or re-run with --force."
    fi
fi

# Disk gate (D-049): the one check that stops the install, BEFORE anything is removed or copied.
# Need = 2 x the files we copy (room for Python's __pycache__) + 1 MiB for settings.
nearest_existing() {
    d="$1"
    while [ ! -d "$d" ] && [ "$d" != "/" ] && [ "$d" != "." ]; do d="$(dirname -- "$d")"; done
    printf '%s' "$d"
}
SRC_KB="$(du -sk "${SRC_DIR}/gencai" "${SRC_DIR}/examples" 2>/dev/null | awk '{s += $1} END {print s + 0}')"
NEED_KB="${GENCAI_MIN_FREE_KB:-$((SRC_KB * 2 + 1024))}"
FREE_KB="$(df -Pk "$(nearest_existing "$DATA_DIR")" 2>/dev/null | awk 'NR == 2 {print $4}')"
case "$FREE_KB" in
    ''|*[!0-9]*) say "warning: could not read free disk space for ${DATA_DIR}; continuing." ;;
    *)
        if [ "$FREE_KB" -lt "$NEED_KB" ]; then
            die "Not enough disk space for gencai: ${FREE_KB} KiB free at $(nearest_existing "$DATA_DIR"), ${NEED_KB} KiB needed. Nothing was changed. Free some space or set GENCAI_DATA_DIR to another disk."
        fi
        ;;
esac

mkdir -p "$DATA_DIR" "$BIN_DIR"
rm -rf "${DATA_DIR}/gencai" "${DATA_DIR}/examples"
cp -R "${SRC_DIR}/gencai" "${DATA_DIR}/gencai"
find "${DATA_DIR}/gencai" -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true
if [ -d "${SRC_DIR}/examples" ]; then
    cp -R "${SRC_DIR}/examples" "${DATA_DIR}/examples"
fi
for meta in LICENSE NOTICE AUTHORS.md; do
    if [ -f "${SRC_DIR}/${meta}" ]; then
        cp "${SRC_DIR}/${meta}" "${DATA_DIR}/${meta}"
    fi
done
if [ -f "${SRC_DIR}/uninstall.sh" ]; then
    cp "${SRC_DIR}/uninstall.sh" "${DATA_DIR}/uninstall.sh"
    chmod 755 "${DATA_DIR}/uninstall.sh"
fi

sh_quote() {
    printf "'%s'" "$(printf '%s' "$1" | sed "s/'/'\\\\''/g")"
}

Q_DATA_DIR="$(sh_quote "$DATA_DIR")"
Q_PY="$(sh_quote "$PY")"

rm -f "${BIN_DIR}/gencai"
cat > "${BIN_DIR}/gencai" <<EOF
#!/bin/sh
# Copyright 2026 Murat A. Genc. Apache-2.0.
# Managed by gencai install.sh
set -eu
EXC_DATA_DIR=${Q_DATA_DIR}
EXC_PY=${Q_PY}
if [ ! -x "\$EXC_PY" ]; then
    printf 'error: Python interpreter not found at %s (it may have moved or been updated). Re-run install.sh.\n' "\$EXC_PY" >&2
    exit 1
fi
export PYTHONPATH="\${EXC_DATA_DIR}\${PYTHONPATH:+:\$PYTHONPATH}"
exec "\$EXC_PY" -m gencai "\$@"
EOF
chmod 755 "${BIN_DIR}/gencai"

# Deprecated `exc` alias (D-048): replace an older managed launcher, never a foreign `exc`.
if { [ ! -e "${BIN_DIR}/exc" ] && [ ! -L "${BIN_DIR}/exc" ]; } || is_managed_launcher "${BIN_DIR}/exc"; then
    rm -f "${BIN_DIR:?}/exc"
    cat > "${BIN_DIR}/exc" <<EOF
#!/bin/sh
# Copyright 2026 Murat A. Genc. Apache-2.0.
# Managed by gencai install.sh (deprecated exc alias)
set -eu
EXC_DATA_DIR=${Q_DATA_DIR}
export PYTHONPATH="\${EXC_DATA_DIR}\${PYTHONPATH:+:\$PYTHONPATH}"
exec ${Q_PY} -c 'import sys; from gencai.__main__ import main_exc; sys.exit(main_exc())' "\$@"
EOF
    chmod 755 "${BIN_DIR}/exc"
fi

# Upgrade from the pre-rename install: its data folder is no longer used.
LEGACY_DATA_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/excession"  # rename-compat
if [ "$LEGACY_DATA_DIR" != "$DATA_DIR" ] && [ -f "${LEGACY_DATA_DIR}/excession/__main__.py" ]; then  # rename-compat
    rm -rf "${LEGACY_DATA_DIR:?}"
    say "Removed the old pre-rename install in ${LEGACY_DATA_DIR}"
fi

say "Installed gencai to ${DATA_DIR}"
say "Launcher created at ${BIN_DIR}/gencai"
say ""

# hw.json is created only if missing; an existing one is never changed (D-049).
"${BIN_DIR}/gencai" hw --no-overwrite || true

# gencai tune (D-049). Under `curl ... | sh` stdin IS this script, so tune may only ever read the
# terminal (/dev/tty); without one it reports and changes nothing. It never fails the install.
say ""
if [ -z "$TUNE_MODE" ] && [ -z "${CI:-}" ] && (exec </dev/tty) 2>/dev/null; then
    "${BIN_DIR}/gencai" tune </dev/tty || say "warning: gencai tune did not complete; run 'gencai tune' later."
else
    GENCAI_TUNE="$TUNE_MODE" "${BIN_DIR}/gencai" tune </dev/null || say "warning: gencai tune did not complete; run 'gencai tune' later."
fi

case ":${PATH:-}:" in
    *":${BIN_DIR}:"*)
        say ""
        say "Ready! Try:"
        say "  gencai run ${DATA_DIR}/examples/hello.gai"
        ;;
    *)
        say ""
        say "Add ${BIN_DIR} to your PATH to run 'gencai' from anywhere:"
        say "  bash/zsh: echo 'export PATH=\"${BIN_DIR}:\$PATH\"' >> ~/.profile"
        say "  zsh:      echo 'export PATH=\"${BIN_DIR}:\$PATH\"' >> ~/.zshrc"
        say "  fish:     fish_add_path ${BIN_DIR}"
        say ""
        say "Or run right now:"
        say "  ${BIN_DIR}/gencai run ${DATA_DIR}/examples/hello.gai"
        ;;
esac
