#!/usr/bin/env bash
# Measures one call to a Worker in front of D1 (design task T-02, first
# step; ADR-0006; OQ-046). Deploys the throwaway Worker of
# platform/store/measure with the development edit token, calls it, prints
# the median and the slowest time, and deletes it again.
#
# The secret the Worker checks is made here and never stored or printed.
# The script prints no key. It exits non-zero only when it could not
# measure at all; the figures themselves are findings, not pass or fail.
set -u

ACCOUNT="45269997070c24d696e17209fea4b432"
NAME="counts-dev-measure"
WRANGLER="wrangler@4.171.0"
CALLS=20
dir="$(cd "$(dirname "$0")/../store/measure" && pwd)"

for tool in curl jq npx openssl; do
  command -v "$tool" >/dev/null || { echo "measure: $tool is not installed" >&2; exit 2; }
done
[ -n "${CLOUDFLARE_EDIT_TOKEN:-}" ] || { echo "measure: CLOUDFLARE_EDIT_TOKEN is not set" >&2; exit 2; }

export CLOUDFLARE_API_TOKEN="$CLOUDFLARE_EDIT_TOKEN"
export CLOUDFLARE_ACCOUNT_ID="$ACCOUNT"
export WRANGLER_SEND_METRICS=false
api="https://api.cloudflare.com/client/v4/accounts/$ACCOUNT"

# The account's workers.dev subdomain. Choosing one is the owner's, so the
# script only reads it.
sub=$(curl -sS --max-time 20 "$api/workers/subdomain" -H "Authorization: Bearer $CLOUDFLARE_EDIT_TOKEN")
subdomain=$(echo "$sub" | jq -r '.result.subdomain // empty')
if [ -z "$subdomain" ]; then
  echo "measure: no workers.dev subdomain could be read. Cloudflare said:" >&2
  echo "$sub" | cut -c1-300 >&2
  echo "measure: either the token lacks a Workers permission, or the account has no workers.dev subdomain yet (the owner picks one in the dashboard, Workers & Pages)." >&2
  exit 3
fi
url="https://$NAME.$subdomain.workers.dev"
echo "measure: Worker address $url"

cleanup() {
  curl -sS --max-time 20 -X POST "$url/drop" -H "Authorization: Bearer $secret" >/dev/null 2>&1
  # wrangler's own exit status was non-zero on runs where the Worker was in
  # fact removed, so the result is read from the address: Cloudflare answers
  # 404 for a Worker that does not exist, and this Worker answers 401.
  (cd "$dir" && npx --yes "$WRANGLER" delete --name "$NAME" --force 2>&1 | tail -4)
  sleep 5
  code=$(curl -sS -o /dev/null -w '%{http_code}' --max-time 15 "$url/health" 2>/dev/null)
  if [ "$code" = 404 ]; then
    echo "measure: Worker deleted (its address answers 404)"
  else
    echo "measure: the Worker $NAME still answers $code; delete it by hand" >&2
  fi
}

secret=$(openssl rand -hex 32)
echo "::add-mask::$secret"

echo "measure: deploying"
if ! (set -o pipefail; cd "$dir" && npx --yes "$WRANGLER" deploy 2>&1 | tail -15); then
  echo "measure: deploy failed" >&2
  exit 4
fi
trap cleanup EXIT
if ! (set -o pipefail; cd "$dir" && printf '%s' "$secret" | npx --yes "$WRANGLER" secret put MEASURE_SECRET 2>&1 | tail -3); then
  echo "measure: could not set the secret" >&2
  exit 4
fi

# A new Worker and a new secret take a moment to be served everywhere.
ready=0
for _ in $(seq 1 30); do
  code=$(curl -sS -o /dev/null -w '%{http_code}' --max-time 10 "$url/health" -H "Authorization: Bearer $secret" 2>/dev/null)
  [ "$code" = 200 ] && { ready=1; break; }
  sleep 2
done
[ "$ready" = 1 ] || { echo "measure: the Worker did not answer 200 on /health within a minute (last status $code)" >&2; exit 5; }

echo "measure: without the secret: $(curl -sS -o /dev/null -w '%{http_code}' --max-time 10 "$url/health") (must be 401)"
echo "measure: setup: $(curl -sS --max-time 20 -X POST "$url/setup" -H "Authorization: Bearer $secret" | cut -c1-200)"

times() { # times METHOD PATH : prints one total time per line
  for _ in $(seq 1 "$CALLS"); do
    curl -sS -o /dev/null -w '%{time_total}\n' --max-time 20 -X "$1" "$url$2" -H "Authorization: Bearer $secret"
  done
}
report() { # report NAME : reads times on stdin
  sort -n | awk -v name="$1" '{a[NR]=$1} END {
    if (NR == 0) { print name ": no result"; exit }
    m = (NR % 2) ? a[(NR+1)/2] : (a[NR/2] + a[NR/2+1]) / 2
    printf "%s: %d calls, fastest %.3f s, median %.3f s, slowest %.3f s\n", name, NR, a[1], m, a[NR] }'
}

echo
times GET /health | report "health (no database)"
times POST /add | report "conditional add (one D1 statement)"
echo "measure: last add answered: $(curl -sS --max-time 20 -X POST "$url/add" -H "Authorization: Bearer $secret" | cut -c1-200)"
echo
echo "measure: for comparison, one D1 statement over the REST API took 0.25 to 0.49 s (OQ-046)."
echo "measure: the design calls a median below 0.15 s for the conditional add clearly faster."
