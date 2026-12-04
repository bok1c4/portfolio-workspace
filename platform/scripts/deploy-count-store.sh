#!/usr/bin/env bash
# Deploys the count store of one environment (platform design, "Deploy",
# "Count store Worker deploy"; ADR-0006; T-11, second part; R-006, R-025,
# R-056). Run only by the `cloudflare-dev` and `cloudflare-prod` jobs of
# .github/workflows/gate.yml, never by hand:
#
#   deploy-count-store.sh dev|prod    tables, Worker, secret, verification
#   deploy-count-store.sh paths       prints the paths whose change starts a
#                                     deploy (read by the `changed` job)
#
# Needs, in the environment: CLOUDFLARE_EDIT_TOKEN and COUNT_STORE_SECRET of
# the job's GitHub environment, and wrangler already installed from the lock
# file by `npm ci` in platform/store/worker.
#
# Steps, in the design's order:
#   0. this commit's count store is the one on main (a re-run of an older
#      run, or a run overtaken by a newer push, deploys nothing);
#   1. create any missing table from ../store/schema.sql, then read the
#      database's tables back and fail unless every one is there;
#   2. deploy the Worker (`wrangler deploy --env <env>`);
#   3. set the Worker secret COUNT_STORE_SECRET, read from standard input;
#   4. limits and gateway route: not built yet (T-16);
#   5. verify: `GET /v1/health` with the secret until 200, the answer naming
#      this environment and this commit's schema version; without the
#      secret and with a wrong one, 401.
#
# Rules this file keeps:
#   - No `set -x`. Neither key is ever printed, written to a file or placed
#     on a command line. Both are moved into shell variables and removed
#     from the environment at once, so no program started here inherits
#     them. The edit token is given to wrangler alone, in its environment;
#     the secret reaches wrangler and curl only on standard input.
#   - Every step's exit status is checked, and its result is also read back
#     by observation (the tables, the health answer), since wrangler's exit
#     status has been seen to be wrong (platform/scripts/measure-worker.sh).
#   - It prints statuses and the non-secret parts of answers only.
#
# Exit status: 0 deployed and verified, or nothing to do (superseded);
# 2 bad use or a missing key or tool; 3 tables; 4 deploy; 5 secret;
# 6 verification; 7 could not compare with main.
set -eu
set -o pipefail
export LC_ALL=C

# A change under one of these starts a deploy (design: "when
# platform/store/, platform/config/ or platform/gateway/ changed"; this
# script added, so a change to how the deploy is made is deployed too).
PATHS="platform/store platform/config platform/gateway platform/scripts/deploy-count-store.sh"

ACCOUNT="45269997070c24d696e17209fea4b432" # not a secret (design, "Public repository")
SUBDOMAIN="bok1c4"                         # the account's workers.dev subdomain
HEALTH_TRIES=40                            # about two minutes; seen: up to a minute
HEALTH_WAIT=3

say() { echo "count store: $*"; }
die() { # die STATUS MESSAGE
  echo "count store: FAILED: $2" >&2
  exit "$1"
}

case "${1:-}" in
paths)
  echo "$PATHS"
  exit 0
  ;;
dev | prod) env_name=$1 ;;
*) die 2 "usage: deploy-count-store.sh dev|prod|paths" ;;
esac
[ $# -eq 1 ] || die 2 "usage: deploy-count-store.sh dev|prod|paths"

# The keys: present, then out of the environment. The message names the
# variable, never a value.
[ -n "${CLOUDFLARE_EDIT_TOKEN:-}" ] || die 2 "CLOUDFLARE_EDIT_TOKEN is not set or empty (a secret of the job's GitHub environment)"
[ -n "${COUNT_STORE_SECRET:-}" ] || die 2 "COUNT_STORE_SECRET is not set or empty (a secret of the job's GitHub environment; see platform/docs/key-rotation.md)"
token=$CLOUDFLARE_EDIT_TOKEN
secret=$COUNT_STORE_SECRET
unset CLOUDFLARE_EDIT_TOKEN COUNT_STORE_SECRET CLOUDFLARE_API_TOKEN

# The secret is sent as "Authorization: Bearer <secret>", so it must be one
# line with no space. 32 characters is the floor; the handbook makes 64.
case "$secret" in
*[!!-~]*) die 2 "COUNT_STORE_SECRET contains a space, a line break or a non-ASCII character; make it again as platform/docs/key-rotation.md says" ;;
esac
[ "${#secret}" -ge 32 ] || die 2 "COUNT_STORE_SECRET is shorter than 32 characters; make it again as platform/docs/key-rotation.md says"

for tool in curl git jq; do
  command -v "$tool" >/dev/null 2>&1 || die 2 "$tool is not installed"
done

here=$(cd "$(dirname "$0")/.." && pwd) # platform/
store="$here/store"
worker="$store/worker"
schema="$store/schema.sql"
wrangler_bin="$worker/node_modules/.bin/wrangler"
[ -x "$wrangler_bin" ] || die 2 "wrangler is not installed; run 'npm ci' in platform/store/worker first"
[ -f "$schema" ] || die 2 "$schema is missing"

database="counts-$env_name"
url="https://counts-$env_name.$SUBDOMAIN.workers.dev"

# What this commit expects: the schema version and every table and index.
want_schema=$(sed -n 's/^-- schema_version: \([0-9][0-9]*\)$/\1/p' "$schema")
[ -n "$want_schema" ] || die 2 "no '-- schema_version: N' line in $schema"
want_objects=$(grep -oiE 'create (table|index) if not exists [a-z_][a-z0-9_]*' "$schema" | awk '{print $NF}' | sort -u)
[ -n "$want_objects" ] || die 2 "no table found in $schema"

# wrangler: the edit token in its environment only; the secret never.
wrangler() {
  (cd "$worker" &&
    CLOUDFLARE_API_TOKEN="$token" CLOUDFLARE_ACCOUNT_ID="$ACCOUNT" WRANGLER_SEND_METRICS=false CI=true \
      "$wrangler_bin" "$@")
}

# get_health [secret|wrong|none] BODYFILE: prints the HTTP status, or 000
# when no answer came. The header goes to curl on standard input.
get_health() {
  local code
  case "$1" in
  secret) code=$(printf 'Authorization: Bearer %s\n' "$secret" |
    curl -sS -o "$2" -w '%{http_code}' --max-time 10 -H @- "$url/v1/health" 2>/dev/null) || code=000 ;;
  wrong) code=$(printf 'Authorization: Bearer %s\n' "not-the-secret-$RANDOM$RANDOM" |
    curl -sS -o "$2" -w '%{http_code}' --max-time 10 -H @- "$url/v1/health" 2>/dev/null) || code=000 ;;
  none) code=$(curl -sS -o "$2" -w '%{http_code}' --max-time 10 "$url/v1/health" 2>/dev/null) || code=000 ;;
  esac
  echo "${code:-000}"
}

tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT

say "environment $env_name, database $database, Worker $url, schema version $want_schema"

# 0. Superseded? A re-run of an older run, or a run that waited while a
# newer push changed the count store, must not put an older Worker back.
head_sha=$(git -C "$here" rev-parse HEAD) || die 7 "cannot read this commit"
main_sha=$(git -C "$here" ls-remote --exit-code origin refs/heads/main | cut -f1) || die 7 "cannot read main's commit from origin"
[ -n "$main_sha" ] || die 7 "cannot read main's commit from origin"
if [ "$main_sha" != "$head_sha" ]; then
  git -C "$here" fetch --quiet --no-tags --depth=1 origin "$main_sha" || die 7 "cannot fetch main's commit $main_sha"
  rc=0
  # shellcheck disable=SC2086 # PATHS is a list of paths with no spaces
  git -C "$here/.." diff --quiet "$head_sha" "$main_sha" -- $PATHS || rc=$?
  case $rc in
  0) say "main is at $main_sha; its count store is the same as this commit's, so this commit is deployed" ;;
  1)
    echo "::warning::count store: main is at $main_sha and its count store differs from this commit's ($head_sha); nothing deployed, the run for main deploys it"
    say "superseded: nothing deployed; the previous version keeps serving"
    exit 0
    ;;
  *) die 7 "cannot compare this commit with main" ;;
  esac
fi

# 1. Tables. Every statement is `if not exists`, so this changes nothing
# when they exist. The database is unavailable for the moment the file is
# applied (wrangler's own warning for --file).
say "1. tables: applying schema.sql to $database"
wrangler d1 execute "$database" --env "$env_name" --remote --yes --file "$schema" >"$tmp/d1-apply.log" 2>&1 ||
  { tail -n 20 "$tmp/d1-apply.log" >&2; die 3 "wrangler d1 execute --file failed; the Worker was not touched"; }
tail -n 5 "$tmp/d1-apply.log"

wrangler d1 execute "$database" --env "$env_name" --remote --json \
  --command "select name from sqlite_master where type in ('table', 'index') order by name" \
  >"$tmp/objects.json" 2>"$tmp/d1-read.log" ||
  { tail -n 20 "$tmp/d1-read.log" >&2; die 3 "could not read the tables back from $database"; }
have_objects=$(jq -r '.[0].results[].name' "$tmp/objects.json" 2>/dev/null | sort -u) ||
  die 3 "the tables read back from $database are not the JSON expected"
missing=$(comm -23 <(echo "$want_objects") <(echo "$have_objects"))
[ -z "$missing" ] || die 3 "$database lacks: $(echo "$missing" | tr '\n' ' ')"
say "1. tables: all $(echo "$want_objects" | wc -l | tr -d ' ') tables and indexes of schema.sql are in $database"

# 2. Worker. If this fails, the previous version keeps serving (design;
# unconfirmed, T-02); the tables of step 1 only add what was missing.
say "2. Worker: deploying counts-$env_name"
wrangler deploy --env "$env_name" >"$tmp/deploy.log" 2>&1 ||
  { tail -n 25 "$tmp/deploy.log" >&2; die 4 "wrangler deploy failed"; }
tail -n 12 "$tmp/deploy.log"

# 3. Secret, on standard input. If this fails, the new version runs with
# the secret it had before; on a first deploy it has none and refuses every
# call with 401.
say "3. secret: setting COUNT_STORE_SECRET on counts-$env_name"
printf '%s' "$secret" | wrangler secret put COUNT_STORE_SECRET --env "$env_name" >"$tmp/secret.log" 2>&1 ||
  { tail -n 10 "$tmp/secret.log" >&2; die 5 "wrangler secret put failed; the Worker runs with its previous secret, or none"; }
tail -n 3 "$tmp/secret.log"

# 4. Limits and the gateway route: T-16 adds them here.
say "4. limits and gateway route: not built yet (T-16)"

# 5. Verify by observation. A new version and a new secret take a moment to
# be served (seen in T-02), so `health` is asked until it says 200 with
# this commit's schema version. An answer from the other environment is
# never transient and fails at once.
say "5. verify: GET /v1/health with the secret"
ok=0
code=000
got_env=
got_schema=
for i in $(seq 1 "$HEALTH_TRIES"); do
  code=$(get_health secret "$tmp/health.json")
  if [ "$code" = 200 ]; then
    got_env=$(jq -r '.env // "none"' "$tmp/health.json" 2>/dev/null) || got_env="not JSON"
    got_schema=$(jq -r '.schema // "none"' "$tmp/health.json" 2>/dev/null) || got_schema="not JSON"
    [ "$got_env" = "$env_name" ] || die 6 "health answered for env '$got_env', not '$env_name'"
    if [ "$got_schema" = "$want_schema" ]; then
      ok=1
      break
    fi
  fi
  [ "$i" = "$HEALTH_TRIES" ] || sleep "$HEALTH_WAIT"
done
if [ "$ok" != 1 ]; then
  if [ "$code" = 200 ]; then
    die 6 "health kept answering schema '$got_schema', not '$want_schema'"
  fi
  die 6 "health did not answer 200 within $((HEALTH_TRIES * HEALTH_WAIT)) seconds (last status $code; 401 means the Worker holds another secret, 404 that it is not served)"
fi
say "5. verify: health 200, env $got_env, schema $got_schema"

code=$(get_health none "$tmp/none.json")
[ "$code" = 401 ] || die 6 "health without the secret answered $code, not 401"
code=$(get_health wrong "$tmp/wrong.json")
[ "$code" = 401 ] || die 6 "health with a wrong secret answered $code, not 401"
say "5. verify: without the secret 401, with a wrong secret 401"

say "done: counts-$env_name deployed and verified"
