#!/bin/sh
# Copyright 2026 Murat A. Genc. Apache-2.0.
# Murat/Claude Code runs this only after an explicit "release" instruction and review.
set -eu
DRY=0
VERSION=""
for arg in "$@"; do
    if [ "$arg" = "--dry-run" ]; then DRY=1
    elif [ -z "$VERSION" ]; then VERSION="$arg"
    else printf 'Usage: %s [--dry-run] X.Y.Z\n' "$0" >&2; exit 2
    fi
done
[ -n "$VERSION" ] || { printf 'Usage: %s [--dry-run] X.Y.Z\n' "$0" >&2; exit 2; }
if [ "$DRY" -eq 1 ]; then
    printf 'DRY RUN %s: no files, commands, tests, commits, tags, network calls or credentials.\n' "$VERSION"
    printf 'Would validate X.Y.Z and a clean tree, update __init__.py + pyproject.toml, run all tests,\n'
    printf 'show the version diff, commit, create annotated tag v%s, push the branch, then push only that tag.\n' "$VERSION"
    printf 'Any failure before the final push leaves no pushed tag. Push CI never publishes.\n'
    exit 0
fi
case "$VERSION" in
    *[!0-9.]*|*.*.*.*|.*|*.|*..*) printf 'Version must be numeric X.Y.Z.\n' >&2; exit 2 ;;
esac
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
python3 -c 'import re, sys; sys.exit(0 if re.fullmatch(r"(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)", sys.argv[1]) else 1)' "$VERSION" || {
    printf 'Version must be numeric X.Y.Z without a leading v.\n' >&2; exit 2;
}
git diff --quiet && git diff --cached --quiet || { printf 'Working tree is not clean; commit/review first.\n' >&2; exit 1; }
[ -z "$(git ls-files --others --exclude-standard)" ] || { printf 'Untracked files present; commit/review first.\n' >&2; exit 1; }
if git rev-parse "refs/tags/v$VERSION" >/dev/null 2>&1; then
    printf 'Tag v%s already exists.\n' "$VERSION" >&2; exit 1
fi
python3 -m gencai.packaging bump-version "$VERSION"
printf '%s\n' 'Version-source diff to be committed:'
git diff -- gencai/__init__.py pyproject.toml
python3 -m unittest discover -s tests -t .
git add gencai/__init__.py pyproject.toml
# The version may already be X.Y.Z (first release): then there is nothing to commit, tag HEAD as it is.
git diff --cached --quiet || git commit -m "Release gencai $VERSION"
git tag -a "v$VERSION" -m "gencai $VERSION"
# If this push fails no tag has been sent. If the tag push fails, rerun only the final command after review.
git push origin HEAD
git push origin "refs/tags/v$VERSION"
printf 'Release tag v%s pushed. CI now builds; each unconfigured channel is independently reported as skipped.\n' "$VERSION"
