#!/usr/bin/env bash
# Prints, as a JSON array, the projects of a touched-projects array whose
# description names a release command (R-083, ADR-0010, decision 2). The
# gate's `changed` job gives it to the `release` matrix and to `gate`, which
# fails on a push to main when a project listed here was not released.
#
#   bash platform/scripts/release-projects.sh '["ask-boris","platform"]'
#
# It fails closed: when the input is not a JSON array of names, or any
# description cannot be asked (`platformctl run release --has-command`
# exits non-zero or answers anything but true or false), it prints nothing
# and exits 1. An empty list printed by mistake would let `gate` pass a
# version that was never released, so no step here is the left side of a
# pipeline and every failure ends the script.
set -euo pipefail

touched=${1:?usage: release-projects.sh JSON-ARRAY}
names=$(jq -r 'if type == "array" and all(.[]; type == "string") then .[] else error("not an array of names") end' <<<"$touched") || {
	echo "release-projects: the touched projects are not a JSON array of names" >&2
	exit 1
}
out=()
while IFS= read -r project; do
	[ -n "$project" ] || continue
	has=$(platformctl run release "$project" --has-command) || {
		echo "release-projects: cannot ask $project for a release command" >&2
		exit 1
	}
	case $has in
	true) out+=("$project") ;;
	false) ;;
	*)
		echo "release-projects: $project answered $has, not true or false" >&2
		exit 1
		;;
	esac
done <<<"$names"
jq -nc '$ARGS.positional' --args "${out[@]}"
