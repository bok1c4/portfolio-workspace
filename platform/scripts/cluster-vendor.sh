#!/bin/sh
# Downloads the two upstream manifests the cluster applies, Argo CD's
# install.yaml and Sealed Secrets' controller.yaml, into the folders of
# platform/cluster/ that use them, after checking each against a SHA-256
# kept here, and writes platform/cluster/vendor.sha256, which `platformctl
# cluster check` compares the files with (R-065; design-stage-2.md,
# "Pinning"). They are kept in the repository so that neither the gate nor
# Argo CD fetches code by a tag that could be moved.
#
# To update: change a version and its checksum together, run this script,
# and review the diff of the manifest before merging. The checksum is
# computed by downloading the file at the new tag from two places (the raw
# file and the release asset where there is one) and comparing them.
set -eu

argocd_version=v3.6.4
argocd_sha256=e26d1a14dac27b38af2929a6936954da00f00d4b9721acae37d2fd1c59b2f88d
sealed_version=v0.41.2
sealed_sha256=5973b18ef77ae91e464bac62542a12c48844a08da69d80e45a8fc7f0d67fe205

here=$(cd "$(dirname "$0")/.." && pwd)
cluster="$here/cluster"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT INT TERM

fetch() { # url sha256 destination
	curl --fail --silent --show-error --location --retry 3 --output "$tmp/f" "$1"
	echo "$2  $tmp/f" | sha256sum --check --status || {
		echo "cluster-vendor: checksum mismatch for $1; nothing written" >&2
		exit 1
	}
	mkdir -p "$(dirname "$3")"
	mv "$tmp/f" "$3"
}

fetch "https://raw.githubusercontent.com/argoproj/argo-cd/${argocd_version}/manifests/install.yaml" \
	"$argocd_sha256" "$cluster/bootstrap/argocd/upstream/install.yaml"
fetch "https://github.com/bitnami-labs/sealed-secrets/releases/download/${sealed_version}/controller.yaml" \
	"$sealed_sha256" "$cluster/apps/sealed-secrets/upstream/controller.yaml"

cd "$cluster"
sha256sum bootstrap/argocd/upstream/install.yaml apps/sealed-secrets/upstream/controller.yaml > vendor.sha256
cat vendor.sha256
