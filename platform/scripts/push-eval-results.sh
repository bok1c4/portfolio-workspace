#!/usr/bin/env bash
# The push step of the gate's publish job (ADR-0007; evals ADR-0002). It
# runs git alone: no harness code, nothing of a project. It pushes HEAD of
# the checkout of `eval-results` to refs/heads/eval-results and to no other
# ref; on a rejected push it fetches, rebases and tries again, three times
# at most. Nothing to push is a success: `publish` made no commit.
#
#   TOKEN=<the workflow's token> bash platform/scripts/push-eval-results.sh <checkout>
#
# The token goes to git as an HTTP header for this command only, never into
# the checkout's configuration or onto a command line that is printed.
set -euo pipefail

checkout=${1:?usage: push-eval-results.sh <checkout of eval-results>}
: "${TOKEN:?TOKEN is not set}"
ref=refs/heads/eval-results

# The header is passed through the environment as git configuration
# (GIT_CONFIG_*), so it is on no command line and in no file.
basic=$(printf 'x-access-token:%s' "$TOKEN" | base64 | tr -d '\n')
export GIT_CONFIG_COUNT=1
export GIT_CONFIG_KEY_0="http.https://github.com/.extraheader"
export GIT_CONFIG_VALUE_0="AUTHORIZATION: basic $basic"

cd "$checkout"
ahead=$(git rev-list --count "origin/eval-results..HEAD")
if [ "$ahead" = 0 ]; then
	echo "push-eval-results: nothing to push"
	exit 0
fi
for attempt in 1 2 3; do
	if git push -q origin "HEAD:$ref"; then
		echo "push-eval-results: pushed $ahead commit(s) to eval-results (attempt $attempt)"
		exit 0
	fi
	echo "push-eval-results: push refused, fetching and rebasing (attempt $attempt)" >&2
	git fetch -q origin "$ref:refs/remotes/origin/eval-results"
	if ! git rebase -q origin/eval-results; then
		git rebase --abort || true
		echo "push-eval-results: the rebase conflicts; run the job again" >&2
		exit 1
	fi
done
echo "push-eval-results: still refused after 3 attempts" >&2
exit 1
