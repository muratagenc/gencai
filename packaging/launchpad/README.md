# Launchpad PPA source package

Created by Murat A. Genc; Apache-2.0.

Render `debian/changelog` and `debian/control` with the release version, then copy this
`debian/` directory into the release source root. The remaining files here are static.
From that root:

```sh
sudo apt install debhelper devscripts dput
lintian --pedantic gencai_*.changes   # local binary/source review
debuild -S -sa                            # sign only with Murat's enrolled Launchpad key
dput ppa:muratagenc/gencai ../gencai_*_source.changes
```

A successful `dput` means **submitted**, not published or accepted. Launchpad must still
build the package. Creating the PPA, accepting Launchpad terms, and enrolling SSH/GPG keys
are human account steps.
