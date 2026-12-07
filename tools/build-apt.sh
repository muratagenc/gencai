#!/usr/bin/env bash
# Copyright 2026 Murat A. Genc. Apache-2.0.
# Build and sign an apt-ftparchive repository from release .deb files. No network operation here.
set -euo pipefail
[ "$#" -eq 2 ] || { echo "usage: $0 DEB_DIRECTORY OUTPUT_SITE" >&2; exit 2; }
DEBS="$1"
SITE="$2"
command -v apt-ftparchive >/dev/null || { echo "Install apt-utils." >&2; exit 1; }
command -v gpg >/dev/null || { echo "Install gnupg." >&2; exit 1; }
GENCAI_APT_GPG_PRIVATE_KEY="${GENCAI_APT_GPG_PRIVATE_KEY:-${EXCESSION_APT_GPG_PRIVATE_KEY:-}}"  # rename-compat
[ -n "${GENCAI_APT_GPG_PRIVATE_KEY:-}" ] || { echo "APT signing secret absent; repository not built or published." >&2; exit 3; }
GNUPGHOME="$(mktemp -d)"
export GNUPGHOME
trap 'rm -rf "$GNUPGHOME"' EXIT INT TERM
chmod 700 "$GNUPGHOME"
printf '%s' "$GENCAI_APT_GPG_PRIVATE_KEY" | gpg --batch --quiet --import
mkdir -p "$SITE/apt/pool/main" "$SITE/apt/dists/stable/main/binary-amd64" "$SITE/apt/dists/stable/main/binary-arm64" "$SITE/apt/dists/stable/main/binary-all"
find "$DEBS" -maxdepth 1 -name '*.deb' -exec cp {} "$SITE/apt/pool/main/" \;
for arch in amd64 arm64 all; do
    # Native indices include Architecture: all, as Debian archives do; no package changes identity.
    (cd "$SITE/apt" && apt-ftparchive packages pool/main) | python3 -c 'import sys; arch=sys.argv[1]; blocks=sys.stdin.read().split("\n\n"); wanted={arch} if arch == "all" else {arch, "all"}; blocks=[b for b in blocks if any("Architecture: "+a in b for a in wanted) and "Package: " in b]; print("\n\n".join(blocks)+"\n")' "$arch" | gzip -9 > "$SITE/apt/dists/stable/main/binary-$arch/Packages.gz"
    (cd "$SITE/apt" && apt-ftparchive packages pool/main) | python3 -c 'import sys; arch=sys.argv[1]; blocks=sys.stdin.read().split("\n\n"); wanted={arch} if arch == "all" else {arch, "all"}; blocks=[b for b in blocks if any("Architecture: "+a in b for a in wanted) and "Package: " in b]; print("\n\n".join(blocks)+"\n")' "$arch" > "$SITE/apt/dists/stable/main/binary-$arch/Packages"
done
(cd "$SITE/apt" && apt-ftparchive \
    -o APT::FTPArchive::Release::Origin=gencai \
    -o APT::FTPArchive::Release::Label=gencai \
    -o APT::FTPArchive::Release::Suite=stable \
    -o APT::FTPArchive::Release::Codename=stable \
    -o APT::FTPArchive::Release::Architectures='amd64 arm64 all' \
    -o APT::FTPArchive::Release::Components=main \
    release dists/stable > dists/stable/Release)
(cd "$SITE/apt/dists/stable" && gpg --batch --yes --armor --detach-sign -o Release.gpg Release && gpg --batch --yes --clearsign -o InRelease Release)
cp packaging/apt/gencai-archive-public.asc "$SITE/apt/gencai-archive-public.asc"
cp packaging/apt/gencai.sources "$SITE/apt/gencai.sources"
printf 'Signed APT repository built at %s; publication happens only in the Pages deploy job.\n' "$SITE"
