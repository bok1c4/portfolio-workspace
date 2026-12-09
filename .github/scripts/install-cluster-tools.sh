#!/bin/sh
# Installs kubectl and kubeconform into the folder given as the first
# argument, from pinned releases, after checking each download against a
# SHA-256 checksum kept here. Used by gate.yml for `platformctl cluster
# check` (R-065; platform/docs/design-stage-2.md, T-34), and by anyone who
# wants to run that check locally. Nothing is installed if a checksum does
# not match.
#
# To update: change a version and its checksum together. kubectl's is at
# https://dl.k8s.io/release/v<version>/bin/linux/amd64/kubectl.sha256 and
# should match the k3s version in platform/cluster/bootstrap/k3s.md;
# kubeconform's is in the release's CHECKSUMS file, and GitHub shows the
# same digest on the asset. Compare the two before trusting either.
set -eu

kubectl_version=1.37.3
kubectl_sha256=9a1b55af2795b25dd288dbef62387db9b5530087ab918d28c6ad067f2e3cb07c
kubeconform_version=0.8.0
kubeconform_sha256=9bc2bffbf71f261128533edaf912153948b7ff238f9a531ae6d34466ec287883

dest=${1:?usage: install-cluster-tools.sh DEST_DIR}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT INT TERM

fetch() { # url file sha256
	curl --fail --silent --show-error --location --retry 3 --output "$tmp/$2" "$1"
	echo "$3  $tmp/$2" | sha256sum --check --status || {
		echo "install-cluster-tools: checksum mismatch for $2; not installing" >&2
		exit 1
	}
}

fetch "https://dl.k8s.io/release/v${kubectl_version}/bin/linux/amd64/kubectl" kubectl "$kubectl_sha256"
fetch "https://github.com/yannh/kubeconform/releases/download/v${kubeconform_version}/kubeconform-linux-amd64.tar.gz" kubeconform.tar.gz "$kubeconform_sha256"
tar -xzf "$tmp/kubeconform.tar.gz" -C "$tmp" kubeconform

mkdir -p "$dest"
install -m 0755 "$tmp/kubectl" "$dest/kubectl"
install -m 0755 "$tmp/kubeconform" "$dest/kubeconform"
"$dest/kubectl" version --client
"$dest/kubeconform" -v
