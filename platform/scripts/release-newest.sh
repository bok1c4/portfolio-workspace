#!/usr/bin/env bash
# Refuses a release that a newer commit on main supersedes (ADR-0010,
# decision 9; R-083). Run with no secret, just before the release's keyed
# step, in the gate's `release` job and in release.yml:
#
#   bash platform/scripts/release-newest.sh <project>
#
# It fetches main with no credential (the repository is public) and exits:
#   0  this commit is main's head, or main moved on without touching the
#      project, so this release is the newest for it;
#   1  a newer commit on main touches the project, whose own release writes
#      what the newer version needs; or this commit is not in main's
#      history; or main cannot be fetched or compared. It never passes on
#      an error.
set -euo pipefail

project=${1:?usage: release-newest.sh <project>}
sha=${GITHUB_SHA:?release-newest: GITHUB_SHA is not set}

git fetch --quiet --no-tags origin +refs/heads/main:refs/remotes/origin/main || {
	echo "release-newest: cannot fetch main; the release is refused" >&2
	exit 1
}
head=$(git rev-parse --verify --quiet refs/remotes/origin/main) || {
	echo "release-newest: main cannot be read after the fetch; the release is refused" >&2
	exit 1
}
if [ "$head" = "$sha" ]; then
	echo "release-newest: $sha is main's head"
	exit 0
fi
if ! git merge-base --is-ancestor "$sha" "$head"; then
	echo "release-newest: $sha is not in main's history ($head); the release is refused" >&2
	exit 1
fi
touched=$(platformctl changed --base "$sha" --head "$head" --json) || {
	echo "release-newest: cannot compare $sha with main's head $head; the release is refused" >&2
	exit 1
}
newer=$(jq -r --arg p "$project" 'if type == "array" then (index($p) != null) else error("not an array") end' <<<"$touched") || {
	echo "release-newest: cannot read the projects changed after $sha; the release is refused" >&2
	exit 1
}
if [ "$newer" = true ]; then
	echo "release-newest: a newer commit on main ($head) touches $project; its release supersedes this one, and this version is not to be deployed" >&2
	exit 1
fi
echo "release-newest: main moved on to $head without touching $project; this release is the newest for it"
