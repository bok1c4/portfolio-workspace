#!/usr/bin/env bash
# Deploys the reachability Worker (design-stage-2.md, "Addition:
# reachability from a Cloudflare Worker"; R-075; task T-57). Run only by the
# `cloudflare-reachability` job of .github/workflows/gate.yml, never by hand:
#
#   deploy-reachability.sh deploy    tables, Worker, verification
#   deploy-reachability.sh paths     the paths whose change starts a deploy
#
# Needs, in the environment: CLOUDFLARE_EDIT_TOKEN of the development GitHub
# environment (R-081), and wrangler installed by `npm ci` in
# platform/reachability.
#
#   0. while wrangler.toml still has the database placeholder (before
#      T-58), deploy nothing and say so;
#   1. create any missing table from ../reachability/schema.sql, then read
#      the tables back and fail unless both are there;
#   2. deploy the Worker with its cron trigger (`wrangler deploy`);
#   3. verify: GET /month for this month answers 200 with its JSON, asked
#      again while a new Worker answers 404 or not at all.
#
# The token is never printed, written to a file or put on a command line:
# it is moved into a shell variable, removed from the environment, and given
# to wrangler alone in its environment. The owner's address (ALERT_TO) is
# set by the owner, not here.
#
# Exit status: 0 deployed and verified, or nothing to do yet; 2 bad use or
# a missing key or tool; 3 tables; 4 deploy; 6 verification.
set -eu
set -o pipefail
export LC_ALL=C

PATHS="platform/reachability platform/scripts/deploy-reachability.sh"
ACCOUNT="45269997070c24d696e17209fea4b432" # not a secret (design, "Public repository")
SUBDOMAIN="bok1c4"
TRIES=40
WAIT=3

say() { echo "reachability: $*"; }
die() {
  echo "reachability: FAILED: $2" >&2
  exit "$1"
}

case "${1:-}" in
paths)
  echo "$PATHS"
  exit 0
  ;;
deploy) ;;
*) die 2 "usage: deploy-reachability.sh deploy|paths" ;;
esac

here=$(cd "$(dirname "$0")/.." && pwd) # platform/
dir="$here/reachability"
schema="$dir/schema.sql"
wrangler_bin="$dir/node_modules/.bin/wrangler"

if grep -q '^database_id = "set-at-T-58"$' "$dir/wrangler.toml"; then
  say "the database id is still the placeholder (task T-58); nothing deployed"
  exit 0
fi

[ -n "${CLOUDFLARE_EDIT_TOKEN:-}" ] || die 2 "CLOUDFLARE_EDIT_TOKEN is not set or empty (a secret of the development GitHub environment)"
token=$CLOUDFLARE_EDIT_TOKEN
unset CLOUDFLARE_EDIT_TOKEN CLOUDFLARE_API_TOKEN
for tool in curl jq; do
  command -v "$tool" >/dev/null 2>&1 || die 2 "$tool is not installed"
done
[ -x "$wrangler_bin" ] || die 2 "wrangler is not installed; run 'npm ci' in platform/reachability first"

wrangler() {
  (cd "$dir" &&
    CLOUDFLARE_API_TOKEN="$token" CLOUDFLARE_ACCOUNT_ID="$ACCOUNT" WRANGLER_SEND_METRICS=false CI=true \
      "$wrangler_bin" "$@")
}

say "1. tables"
wrangler d1 execute reachability --remote --file "$schema" >/dev/null || die 3 "creating the tables failed"
have=$(wrangler d1 execute reachability --remote --json \
  --command "SELECT name FROM sqlite_master WHERE type = 'table' ORDER BY name" | jq -r '.[0].results[].name') ||
  die 3 "reading the tables back failed"
for t in checks state; do
  echo "$have" | grep -qx "$t" || die 3 "table $t is missing after creation"
done

say "2. deploy"
wrangler deploy >/dev/null || die 4 "wrangler deploy failed"

say "3. verify"
month=$(date -u +%Y-%m)
url="https://reachability.$SUBDOMAIN.workers.dev/month?m=$month"
for _ in $(seq 1 "$TRIES"); do
  body=$(curl -sS --max-time 10 -w '\n%{http_code}' "$url" 2>/dev/null) || body=$'\n000'
  code=${body##*$'\n'}
  if [ "$code" = 200 ] && echo "${body%$'\n'*}" | jq -e --arg m "$month" '.month == $m and (.checks | type == "number")' >/dev/null; then
    say "done: /month answers for $month"
    exit 0
  fi
  sleep "$WAIT"
done
die 6 "GET /month did not answer 200 with its JSON (last status $code)"
