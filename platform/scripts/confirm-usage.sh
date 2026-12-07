#!/usr/bin/env bash
# How each provider's usage figure can be read by a program (design task
# T-04; SPEC R-030, R-036; design, "Where figures come from"). Fact-finding,
# not a test suite: each check sends one read-only request and prints what
# came back, for platform's OPEN_QUESTIONS.md. It exits 0 unless a key or a
# tool is missing.
#
# Asked here, because nothing has shown it yet:
#   Cloudflare  which datasets of its GraphQL analytics API the development
#               tokens may read: Workers AI's units ("neurons"), the count
#               store's D1 database, Workers, the AI gateway; and whether the
#               billing figures answer them at all.
#   GitHub      what Actions reports for this repository's workflow minutes.
# Known from earlier runs and not asked again: Railway's usage (the T-03
# run), Neon's month (OQ-070). Not readable from CI: OpenRouter's usage, whose
# key lives only in the gateway (R-043); Grafana's, which needs the
# production read token.
#
# The log is public, so keys reach curl through header files only this user
# can read, never a command line; no query selects a name, an email address
# or a payment detail; each answer is cut to 600 characters.
set -u

ACCOUNT="45269997070c24d696e17209fea4b432" # in the repository already (confirm.sh)
D1_DEV="124f9074-b723-4e12-b385-bb22c9abfa06"
GQL="https://api.cloudflare.com/client/v4/graphql"

for tool in curl jq; do
	command -v "$tool" >/dev/null || { echo "confirm-usage: $tool is not installed" >&2; exit 2; }
done
for name in CLOUDFLARE_EDIT_TOKEN CLOUDFLARE_D1_TOKEN GH_TOKEN GITHUB_REPOSITORY; do
	if [ -z "${!name:-}" ]; then
		echo "confirm-usage: $name is not set" >&2
		exit 2
	fi
done

umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
for name in CLOUDFLARE_EDIT_TOKEN CLOUDFLARE_D1_TOKEN; do
	printf 'Authorization: Bearer %s\n' "${!name}" >"$work/$name"
done
printf 'Authorization: Bearer %s\n' "$GH_TOKEN" >"$work/github"

since=$(date -u -d '7 days ago' +%Y-%m-%d)
today=$(date -u +%Y-%m-%d)

# ask NAME TOKEN QUERY: one GraphQL query; prints status and the cut answer.
ask() {
	local name=$1 token=$2 query=$3 out
	jq -n --arg q "$query" '{query: $q}' >"$work/request"
	out=$(curl -sS -o "$work/answer" -w '%{http_code}' --max-time 30 \
		-H @"$work/$token" -H 'Content-Type: application/json' \
		--data @"$work/request" "$GQL" 2>&1) || out="curl-failed"
	printf '\n== %s (%s)\n   status: %s\n   answer: ' "$name" "$token" "$out"
	tr -d '\n' <"$work/answer" | cut -c1-600
	printf '\n'
}

echo "# T-04: Cloudflare's GraphQL analytics"

# Which account datasets exist, by name only.
for token in CLOUDFLARE_EDIT_TOKEN CLOUDFLARE_D1_TOKEN; do
	ask "account datasets whose name speaks of AI, D1, Workers or the gateway" "$token" \
		'{ __type(name: "account") { fields { name } } }'
	jq -r '.data.__type.fields[]?.name' "$work/answer" 2>/dev/null |
		grep -iE 'ai|d1|worker|gateway' | tr '\n' ' ' | cut -c1-600
	echo
done

for token in CLOUDFLARE_EDIT_TOKEN CLOUDFLARE_D1_TOKEN; do
	ask "Workers AI: units by day" "$token" \
		"{ viewer { accounts(filter: {accountTag: \"$ACCOUNT\"}) { aiInferenceAdaptiveGroups(limit: 10, filter: {date_geq: \"$since\", date_leq: \"$today\"}) { sum { totalNeurons } dimensions { date } } } } }"
	ask "D1: rows read and written by day, development store" "$token" \
		"{ viewer { accounts(filter: {accountTag: \"$ACCOUNT\"}) { d1AnalyticsAdaptiveGroups(limit: 10, filter: {date_geq: \"$since\", date_leq: \"$today\", databaseId: \"$D1_DEV\"}) { sum { readQueries writeQueries rowsRead rowsWritten } dimensions { date } } } } }"
	ask "Workers: requests by day and script" "$token" \
		"{ viewer { accounts(filter: {accountTag: \"$ACCOUNT\"}) { workersInvocationsAdaptive(limit: 10, filter: {date_geq: \"$since\", date_leq: \"$today\"}) { sum { requests errors } dimensions { date scriptName } } } } }"
	ask "AI gateway: requests by day" "$token" \
		"{ viewer { accounts(filter: {accountTag: \"$ACCOUNT\"}) { aiGatewayRequestsAdaptiveGroups(limit: 10, filter: {date_geq: \"$since\", date_leq: \"$today\"}) { count dimensions { date gateway } } } } }"
done

echo
echo "# T-04: GitHub Actions"
gh_call() {
	local name=$1 path=$2 out
	out=$(curl -sS -o "$work/answer" -w '%{http_code}' --max-time 30 -H @"$work/github" \
		-H 'Accept: application/vnd.github+json' "https://api.github.com$path" 2>&1) || out="curl-failed"
	printf '\n== %s\n   status: %s\n   answer: ' "$name" "$out"
	tr -d '\n' <"$work/answer" | cut -c1-600
	printf '\n'
}
for wf in gate.yml daily.yml weekly.yml confirm.yml scan.yml; do
	gh_call "workflow $wf: billable time this month" "/repos/$GITHUB_REPOSITORY/actions/workflows/$wf/timing"
done
gh_call "the repository's visibility (public repositories' standard runners are not billed)" \
	"/repos/$GITHUB_REPOSITORY"
jq -r '"   visibility: \(.visibility)"' "$work/answer" 2>/dev/null

exit 0
