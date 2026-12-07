# gencai APT public-key destination

`gencai-archive-public.asc` is intentionally absent until Murat runs
`tools/setup-publishing.sh`. Setup exports only the public key here; `.gitignore`
explicitly un-ignores this one public file. The private key stays in Murat's GPG
keyring, its encrypted backup outside the repository, and the GitHub Actions secret.

CI generates `Packages`, `Release`, `Release.gpg`, and `InRelease` with
`apt-ftparchive` and GPG. It never substitutes an unsigned repository when the
signing secret is missing.
