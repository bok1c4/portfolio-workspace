#!/bin/sh
# Installs gitleaks into the folder given as the first argument, from a pinned
# release, after checking the download against a SHA-256 checksum kept here.
# Used by gate.yml and scan.yml (R-040). Nothing is installed if the checksum
# does not match.
#
# To update: change both values together. The checksum is in the release's
# gitleaks_<version>_checksums.txt, and GitHub shows the same digest on the
# asset; compare the two before trusting either.
set -eu

version=8.30.1
sha256=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb

dest=${1:?usage: install-gitleaks.sh DEST_DIR}
file=gitleaks_${version}_linux_x64.tar.gz
url=https://github.com/gitleaks/gitleaks/releases/download/v${version}/${file}

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT INT TERM
curl --fail --silent --show-error --location --retry 3 --output "$tmp/$file" "$url"
echo "$sha256  $tmp/$file" | sha256sum --check --status || {
	echo "install-gitleaks: checksum mismatch for $file; not installing" >&2
	exit 1
}
tar -xzf "$tmp/$file" -C "$tmp" gitleaks
mkdir -p "$dest"
mv "$tmp/gitleaks" "$dest/gitleaks"
"$dest/gitleaks" version
