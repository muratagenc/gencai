#!/usr/bin/env bash
# Copyright 2026 Murat A. Genc. Apache-2.0.
# One-time, idempotent publishing setup. Dry-run performs no external or filesystem side effects.
set -euo pipefail
umask 077
REPO="muratagenc/gencai"
TAP="muratagenc/homebrew-gencai"
BUCKET="muratagenc/scoop-gencai"
KEY_UID="gencai APT Signing Key (Murat A. Genc) <11024858+muratagenc@users.noreply.github.com>"
CONFIG_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/gencai"
MODE="setup"
DRY=0
for arg in "$@"; do
    case "$arg" in
        --dry-run) DRY=1 ;;
        --status) MODE="status" ;;
        -h|--help) printf 'Usage: %s [--dry-run|--status]\n' "$0"; exit 0 ;;
        *) printf 'Unknown option: %s\n' "$arg" >&2; exit 2 ;;
    esac
done
if [ "$DRY" -eq 1 ]; then
    cat <<'EOF'
DRY RUN: no files, keys, repositories, tags, browser windows, secrets or network calls.
Would check gh authentication and GPG; create the non-expiring Ed25519 APT key if absent;
export only packaging/apt/gencai-archive-public.asc; send the private key over stdin to
GitHub Actions; create an AES-256 encrypted backup outside this repository; create the
Homebrew tap and Scoop bucket; enable Pages; then configure each channel independently.
PyPI uses OIDC. AUR/Launchpad use SSH+GPG. Flathub/winget/Debian require human review.
EOF
    exit 0
fi

command -v gh >/dev/null 2>&1 || {
    printf 'Install GitHub CLI first (Debian/Ubuntu: sudo apt install gh), then run: gh auth login\n' >&2
    exit 1
}
if [ "$MODE" = "status" ]; then
    python3 -m gencai.packaging status
    if ! gh auth status >/dev/null 2>&1; then
        printf 'gh: not authenticated; run gh auth login\n'
        exit 0
    fi
    SECRETS="$(gh secret list --repo "$REPO" --json name --jq '.[].name' 2>/dev/null || true)"
    for name in GENCAI_APT_GPG_PRIVATE_KEY GENCAI_PUBLISH_PAT GENCAI_LAUNCHPAD_SSH_KEY GENCAI_AUR_SSH_KEY COPR_TOKEN SNAPCRAFT_STORE_CREDENTIALS CHOCOLATEY_API_KEY WINGET_GITHUB_TOKEN; do
        if printf '%s\n' "$SECRETS" | grep -Fxq "$name"; then
            printf '%s: configured\n' "$name"
        else
            printf '%s: missing; dependent channels will be skipped, others continue\n' "$name"
        fi
    done
    printf 'PyPI trusted publishing and human-review queues are not inferable from secrets; see PACKAGING.md.\n'
    exit 0
fi

gh auth status >/dev/null 2>&1 || { printf 'Run: gh auth login\n' >&2; exit 1; }
command -v gpg >/dev/null 2>&1 || { printf 'Install GnuPG (Debian/Ubuntu: sudo apt install gnupg).\n' >&2; exit 1; }
command -v git >/dev/null 2>&1 || { printf 'Install git first.\n' >&2; exit 1; }
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"

ensure_repo() {
    if ! gh repo view "$1" >/dev/null 2>&1; then
        gh repo create "$1" --public --description "$2"
    else
        printf 'Repository already exists: %s\n' "$1"
    fi
}
ensure_repo "$TAP" "gencai Homebrew tap"
ensure_repo "$BUCKET" "gencai Scoop bucket"

if ! gh api "repos/$REPO/pages" >/dev/null 2>&1; then
    gh api --method POST "repos/$REPO/pages" -f 'source[branch]=gh-pages' -f 'source[path]=/' >/dev/null
fi

FPR="$(gpg --list-secret-keys --with-colons "$KEY_UID" 2>/dev/null | awk -F: '$1 == "fpr" {print $10; exit}' || true)"
if [ -z "$FPR" ]; then
    # Non-expiring signing-only key: an expiring archive key would break every apt client together.
    gpg --batch --pinentry-mode loopback --passphrase '' --quick-generate-key "$KEY_UID" ed25519 sign never
    FPR="$(gpg --list-secret-keys --with-colons "$KEY_UID" | awk -F: '$1 == "fpr" {print $10; exit}')"
fi
[ -n "$FPR" ] || { printf 'Could not determine signing-key fingerprint.\n' >&2; exit 1; }
gpg --armor --export "$FPR" > packaging/apt/gencai-archive-public.asc
printf 'Public APT key exported (fingerprint %s).\n' "$FPR"
# Stdin, never an argv value or repository file. gh reads the secret body from stdin.
gpg --armor --export-secret-keys "$FPR" | gh secret set GENCAI_APT_GPG_PRIVATE_KEY --repo "$REPO"
printf '%s' "$FPR" | gh secret set GENCAI_APT_GPG_KEY_ID --repo "$REPO"
mkdir -p "$CONFIG_DIR"
chmod 700 "$CONFIG_DIR"
if [ ! -f "$CONFIG_DIR/signing-key.asc.gpg" ]; then
    printf 'GPG will now ask for a new passphrase for the encrypted backup (input is hidden by pinentry).\n'
    gpg --armor --export-secret-keys "$FPR" | gpg --yes --symmetric --cipher-algo AES256 --output "$CONFIG_DIR/signing-key.asc.gpg"
fi
chmod 600 "$CONFIG_DIR/signing-key.asc.gpg"

open_page() {
    printf '\n%s\n' "$1"
    if command -v xdg-open >/dev/null 2>&1; then xdg-open "$1" >/dev/null 2>&1 || true
    elif command -v open >/dev/null 2>&1; then open "$1" >/dev/null 2>&1 || true
    else printf 'Open this URL manually: %s\n' "$1"
    fi
}
save_token() {
    local name="$1" url="$2" value tmp
    open_page "$url"
    printf 'Paste the token for %s (hidden; empty Enter skips this channel only): ' "$name"
    read -r -s value
    printf '\n'
    [ -n "$value" ] || return 0
    printf '%s' "$value" | gh secret set "$name" --repo "$REPO"
    mkdir -p "$CONFIG_DIR"
    touch "$CONFIG_DIR/keys.txt"
    chmod 600 "$CONFIG_DIR/keys.txt"
    tmp="$(mktemp "$CONFIG_DIR/keys.txt.XXXXXX")"
    grep -v "^${name}=" "$CONFIG_DIR/keys.txt" > "$tmp" || true
    printf '%s=%s\n' "$name" "$value" >> "$tmp"
    chmod 600 "$tmp"
    mv "$tmp" "$CONFIG_DIR/keys.txt"
    value=''
}
# Only token APIs are prompted for tokens. SSH and review channels are intentionally different adapters.
save_token COPR_TOKEN 'https://copr.fedorainfracloud.org/api/'
save_token SNAPCRAFT_STORE_CREDENTIALS 'https://snapcraft.io/account'
save_token CHOCOLATEY_API_KEY 'https://community.chocolatey.org/account'
save_token WINGET_GITHUB_TOKEN 'https://github.com/settings/tokens'
open_page 'https://pypi.org/manage/account/publishing/'
printf 'Configure a PyPI trusted publisher for %s, workflow publish.yml, environment pypi. No token is pasted.\n' "$REPO"
open_page 'https://launchpad.net/~muratagenc'
printf 'Create ppa:muratagenc/gencai and enroll Launchpad SSH + source-signing GPG keys; dput uses SSH, not a token.\n'
open_page 'https://aur.archlinux.org/account/'
printf 'Enroll an AUR SSH public key. Import its private key as GENCAI_AUR_SSH_KEY with: gh secret set GENCAI_AUR_SSH_KEY --repo %s < PRIVATE_KEY_FILE\n' "$REPO"
open_page 'https://github.com/flathub/flathub/fork'
printf 'Flathub submission is a reviewed PR; CI may build but must not call it accepted.\n'
printf '\nSetup complete. Re-run safely at any time. Inspect independent channel readiness with:\n  %s --status\n' "$0"
