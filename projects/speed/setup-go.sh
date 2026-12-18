#!/usr/bin/env bash
# Installs Go inside the workshop's toolchain volume, never on the host. Run from the
# workshop: ./workshop.sh, then bash /work/speed/setup-go.sh (or with docker run, as RESULTS.md says).
# The version and its SHA-256 are pinned from https://go.dev/dl/?mode=json.
set -euo pipefail
version=go1.27.5
sha256=174b28eaedab04ef98bf14ee72d24122d14f66fcde618c76028b61d9f88fff91
dest=/toolchain/$version
if [ -x "$dest/go/bin/go" ]; then echo "already installed: $("$dest/go/bin/go" version)"; exit 0; fi
tmp=$(mktemp -d)
curl -fsSL -o "$tmp/go.tar.gz" "https://go.dev/dl/$version.linux-amd64.tar.gz"
echo "$sha256  $tmp/go.tar.gz" | sha256sum -c -
mkdir -p "$dest"
tar -C "$dest" -xzf "$tmp/go.tar.gz"
rm -rf "$tmp"
"$dest/go/bin/go" version
