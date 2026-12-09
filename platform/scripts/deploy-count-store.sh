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
# the job's GitHub environment, wrangler already installed from the lock
# file by `npm ci` in platform/store/worker, and platformctl on the PATH (or
# named by PLATFORMCTL).
#
# Steps, in the design's order:
#   0. this commit's count store is the one on main (a re-run of an older
#      run, or a run overtaken by a newer push, deploys nothing);
#   1. create any missing table from ../store/schema.sql, then read the
#      database's tables back and fail unless every one is there;
#   1b. migrations (T-25): for each ../store/migrations/NNNN-*.sql, in
#      order, read the columns of the table its "-- applies_when_missing:
#      <table>.<column>" line names; apply the file only if that column is
#      missing, then read the columns again and fail unless it is there.
#      Nothing records that a file ran (no bookkeeping table, R-056): the
#      database's own shape decides, so a second run applies nothing;
#   2. deploy the Worker (`wrangler deploy --env <env>`);
#   3. set the Worker secret COUNT_STORE_SECRET, read from standard input;
#   4. limits and gateway route (T-16), all rendered from
#      ../config/models.yaml by `platformctl gateway render` before step 1,
#      so a bad configuration stops the deploy before anything changes:
#      4a. read the gateway's settings back and fail unless they are what
#          the configuration requires (authentication on; on production,
#          log collection off: R-043, R-046);
#      4b. write the limits through the Worker's `limits` call, with the
#          secret on standard input (R-018);
#      4c. apply the dynamic route named in the configuration (`portfolio`)
#          to the environment's gateway: create it if absent; if the
#          elements in force differ, make a new version and deploy it;
#          read it back and fail unless the deployed version holds the
#          rendered elements. A second run with the same configuration
#          changes nothing. No other route (such as `by-label`) is ever
#          written (R-017, R-019, R-055);
#   5. verify: `GET /v1/health` with the secret until 200, the answer naming
#      this environment and this commit's schema version; without the
#      secret and with a wrong one, 401, asked again while a new Worker
#      answers 404 or not at all;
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
# 2 bad use or a missing key or tool; 3 tables or a migration; 4 deploy; 5 secret;
# 6 verification; 7 could not compare with main; 8 limits; 9 gateway
# settings or route.
set -eu
set -o pipefail
export LC_ALL=C

# A change under one of these starts a deploy (design: "when
# platform/store/, platform/config/ or platform/gateway/ changed"; this
# script added, so a change to how the deploy is made is deployed too; and,
# with T-16, the code that renders the route and the limits, so a change to
# what is rendered is applied too).
PATHS="platform/store platform/config platform/gateway platform/scripts/deploy-count-store.sh platform/internal/gatewayconfig platform/cmd/platformctl/gateway_render.go"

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
platformctl_bin=${PLATFORMCTL:-platformctl}
command -v "$platformctl_bin" >/dev/null 2>&1 || die 2 "platformctl is not installed (the job's setup-platformctl step builds it)"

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

# The migrations, checked before anything runs: each names exactly one
# column it adds, and none is for a version above this commit's schema.
migration_files=()
migration_targets=()
if [ -d "$store/migrations" ]; then
  for m in "$store/migrations"/[0-9][0-9][0-9][0-9]-*.sql; do
    [ -e "$m" ] || continue
    name=${m#"$store/"}
    target=$(sed -n 's/^-- applies_when_missing: \([a-z_][a-z0-9_]*\.[a-z_][a-z0-9_]*\)$/\1/p' "$m")
    [ -n "$target" ] && [ "$(printf '%s\n' "$target" | wc -l | tr -d ' ')" = 1 ] ||
      die 2 "$name needs exactly one line '-- applies_when_missing: <table>.<column>'"
    number=$(basename "$m" | cut -c1-4)
    [ "$((10#$number))" -le "$want_schema" ] || die 2 "$name is for a schema version above $want_schema"
    migration_files+=("$m")
    migration_targets+=("$target")
  done
fi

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

# What step 4 applies, rendered now from ../config/models.yaml, so that a
# configuration with a problem stops the deploy before anything changes.
config="$here/config/models.yaml"
for what in route limits gateway; do
  "$platformctl_bin" gateway render --config "$config" "$what" "$env_name" >"$tmp/$what.json" 2>"$tmp/render.log" ||
    { cat "$tmp/render.log" >&2; die 2 "platformctl gateway render $what $env_name failed; nothing was changed"; }
done
gateway=$(jq -er '.gateway' "$tmp/gateway.json") || die 2 "the rendered gateway settings name no gateway"
route_name=$(jq -er '.name' "$tmp/route.json") || die 2 "the rendered route has no name"
# The route made by hand on portfolio-dev (OQ-027) is never written.
[ "$route_name" != by-label ] || die 2 "the rendered route is named by-label, which is never written"
limit_count=$(jq -er '.limits | length' "$tmp/limits.json") || die 2 "the rendered limits are not the JSON expected"
say "rendered from config/models.yaml: route '$route_name' for gateway $gateway, $limit_count limits"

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

# 1b. Migrations: the columns schema.sql cannot add to an existing table
# (SQLite has no "add column if not exists"). The database's shape decides.
# The previous Worker keeps serving meanwhile; a migration only adds what it
# never reads (each file says why that is safe).
# columns_of TABLE OUTFILE: the table's column names, one per line.
columns_of() {
  wrangler d1 execute "$database" --env "$env_name" --remote --json \
    --command "select name from pragma_table_info('$1')" \
    >"$tmp/columns.json" 2>"$tmp/d1-columns.log" ||
    { tail -n 20 "$tmp/d1-columns.log" >&2; die 3 "could not read the columns of $1 from $database; the Worker was not touched"; }
  jq -r '.[0].results[].name' "$tmp/columns.json" 2>/dev/null >"$2" ||
    die 3 "the columns of $1 read back from $database are not the JSON expected; the Worker was not touched"
  [ -s "$2" ] || die 3 "$database has no table $1; the Worker was not touched"
}
for i in "${!migration_files[@]}"; do
  m=${migration_files[$i]}
  name=${m#"$store/"}
  table=${migration_targets[$i]%%.*}
  column=${migration_targets[$i]#*.}
  columns_of "$table" "$tmp/have-columns"
  if grep -qx -- "$column" "$tmp/have-columns"; then
    say "1b. $name: $database already has $table.$column; not applied"
    continue
  fi
  say "1b. $name: $database lacks $table.$column; applying it"
  wrangler d1 execute "$database" --env "$env_name" --remote --yes --file "$m" >"$tmp/d1-migrate.log" 2>&1 ||
    { tail -n 20 "$tmp/d1-migrate.log" >&2; die 3 "wrangler d1 execute --file $name failed; the Worker was not touched"; }
  tail -n 5 "$tmp/d1-migrate.log"
  columns_of "$table" "$tmp/have-columns"
  grep -qx -- "$column" "$tmp/have-columns" ||
    die 3 "$database still lacks $table.$column after $name; the Worker was not touched"
  say "1b. $name: applied; $database now has $table.$column"
done

# 2. Worker. If this fails, the previous version keeps serving (design;
# unconfirmed, T-02); steps 1 and 1b only add tables and nullable columns
# it does not read, so it keeps working on them.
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

# 4. The gateway's settings, the limits and the gateway route (T-16).
#
# Cloudflare's API with the edit token. The token reaches curl on standard
# input only, as the Worker secret does in get_health. An answer is kept in
# a file; what is printed of it is its status and, on a failure, at most
# 300 characters of its body (Cloudflare's error answers hold no key).
api="https://api.cloudflare.com/client/v4/accounts/$ACCOUNT/ai-gateway/gateways/$gateway"

# cf_api METHOD PATH OUTFILE [BODYFILE]: prints the HTTP status, or 000.
cf_api() {
  local code
  if [ -n "${4:-}" ]; then
    code=$(printf 'Authorization: Bearer %s\n' "$token" |
      curl -sS -o "$3" -w '%{http_code}' --max-time 30 -X "$1" -H @- -H 'Content-Type: application/json' \
        --data-binary "@$4" "$api$2" 2>/dev/null) || code=000
  else
    code=$(printf 'Authorization: Bearer %s\n' "$token" |
      curl -sS -o "$3" -w '%{http_code}' --max-time 30 -X "$1" -H @- "$api$2" 2>/dev/null) || code=000
  fi
  echo "${code:-000}"
}

# cut FILE: the start of an answer's body, on one line, for a message.
cut_body() { head -c 300 "$1" 2>/dev/null | tr '\n\r' '  '; }

# api_ok STATUS FILE WHAT: fails (9) unless the call answered 2xx with
# `success` not false.
api_ok() {
  case $1 in
  2??) ;;
  *) die 9 "$3 answered HTTP $1: $(cut_body "$2")" ;;
  esac
  [ "$(jq -r 'if type == "object" then (.success // true) else false end' "$2" 2>/dev/null)" = true ] ||
    die 9 "$3 answered HTTP $1 but not success: $(cut_body "$2")"
}

# 4a. The gateway's settings (R-043, R-046). Documented: GET of a gateway,
# whose object holds `authentication` and `collect_logs`.
say "4a. gateway: reading the settings of $gateway"
code=$(cf_api GET "" "$tmp/gw.json")
api_ok "$code" "$tmp/gw.json" "GET gateway $gateway"
for key in $(jq -r '.expect | keys[]' "$tmp/gateway.json"); do
  want=$(jq -c --arg k "$key" '.expect[$k]' "$tmp/gateway.json")
  have=$(jq -c --arg k "$key" '(.result // .data // {})[$k]' "$tmp/gw.json" 2>/dev/null) || have="not JSON"
  [ "$have" = "$want" ] || die 9 "gateway $gateway has $key = $have, the configuration requires $want (R-043, R-046)"
  say "4a. gateway: $key = $have, as required"
done

# 4b. Limits through the Worker (R-018). A new version and a new secret take
# a moment to be served (seen in T-02), so the call is repeated while the
# Worker cannot be reached, refuses the secret or answers 500 or above; a
# 400 names the limit the Worker refused and fails at once.
say "4b. limits: writing $limit_count limits through counts-$env_name /v1/limits"
written=
code=000
for i in $(seq 1 "$HEALTH_TRIES"); do
  code=$(printf 'Authorization: Bearer %s\n' "$secret" |
    curl -sS -o "$tmp/limits-answer.json" -w '%{http_code}' --max-time 10 -X POST -H @- \
      -H 'Content-Type: application/json' --data-binary "@$tmp/limits.json" "$url/v1/limits" 2>/dev/null) || code=000
  code=${code:-000}
  case $code in
  200)
    got_env=$(jq -r '.env // "none"' "$tmp/limits-answer.json" 2>/dev/null) || got_env="not JSON"
    [ "$got_env" = "$env_name" ] || die 8 "limits answered for env '$got_env', not '$env_name'"
    written=$(jq -r '.written // "none"' "$tmp/limits-answer.json" 2>/dev/null) || written="not JSON"
    break
    ;;
  000 | 401 | 404 | 5??) ;;
  *) die 8 "limits answered HTTP $code: $(cut_body "$tmp/limits-answer.json")" ;;
  esac
  [ "$i" = "$HEALTH_TRIES" ] || sleep "$HEALTH_WAIT"
done
[ "$code" = 200 ] || die 8 "limits did not answer 200 within $((HEALTH_TRIES * HEALTH_WAIT)) seconds (last status $code)"
[ "$written" = "$limit_count" ] || die 8 "limits wrote '$written' rows, not $limit_count"
say "4b. limits: $written written"

# 4c. The route. Every Cloudflare call this makes is in this one function,
# so that what the first run on main finds changes only here.
#
# Documented (developers.cloudflare.com/api/resources/ai_gateway/
# subresources/dynamic_routing/, read 2026-12-04), shapes partly seen:
#   GET  .../routes                         list; seen: `data.routes`, each
#                                           with id, name, version, deployment
#   POST .../routes                         create: {name, elements}
#   GET  .../routes/{id}                    one route: `result` with
#                                           elements, version {version_id},
#                                           deployment {version_id}
#   POST .../routes/{id}/versions           new version: {elements}; serves
#                                           no traffic until deployed
#   GET  .../routes/{id}/versions           `data.versions`, each with
#                                           version_id, created_at
#   POST .../routes/{id}/deployments        deploy: {version_id}
# NOT documented, guessed and proven only by the first run on main: which
# wrapper each answer uses (`result` or `data`, both are read), whether a
# new route is deployed at once, where a new version's id is given (read
# from the answer if present, else the newest of the version list), and
# that the elements a route shows are those of its deployed version. Seen
# on 2026-12-04 (runs 47375069988 and 47376121471): a route is created and
# a version deployed with the calls above, and `GET .../routes/{id}` holds
# the elements under `result.version.data`, not under `elements`. Any
# surprise fails the step with the status and the start of the answer.

# canon FILE FILTER: the elements selected by FILTER, keys sorted, elements
# sorted by id, on one line.
canon() { jq -cS "[$2[]] | sort_by(.id)" "$1"; }
# route_of FILE: the route object of a GET answer.
route_of='(.result // .data // .) | (.route // .)'

apply_route() {
  local code id want have deployed latest version_id
  want=$(canon "$tmp/route.json" .elements) || die 9 "the rendered route has no elements"
  jq -c '{elements: .elements}' "$tmp/route.json" >"$tmp/version-body.json"

  code=$(cf_api GET /routes "$tmp/routes.json")
  api_ok "$code" "$tmp/routes.json" "GET routes of $gateway"
  jq -e '(.data.routes // .result.routes // .result) | type == "array"' "$tmp/routes.json" >/dev/null 2>&1 ||
    die 9 "GET routes of $gateway: no list of routes in $(cut_body "$tmp/routes.json")"
  say "4c. route: $gateway holds $(jq -r '[(.data.routes // .result.routes // .result)[].name] | join(", ") | if . == "" then "no route" else . end' "$tmp/routes.json")"
  id=$(jq -r --arg n "$route_name" '[(.data.routes // .result.routes // .result)[] | select(.name == $n) | .id] |
    if length > 1 then "MANY" else (.[0] // "") end' "$tmp/routes.json")
  [ "$id" != MANY ] || die 9 "$gateway holds more than one route named $route_name; nothing changed"

  if [ -z "$id" ]; then
    say "4c. route: creating $route_name on $gateway"
    code=$(cf_api POST /routes "$tmp/created.json" "$tmp/route.json")
    api_ok "$code" "$tmp/created.json" "POST route $route_name"
    id=$(jq -r '(.result // .data // .) | (.route // .) | .id // empty' "$tmp/created.json")
    [ -n "$id" ] || die 9 "POST route $route_name gave no id: $(cut_body "$tmp/created.json")"
  fi
  case $id in
  *[!A-Za-z0-9_-]*) die 9 "route id '$id' is not the form expected" ;;
  esac

  code=$(cf_api GET "/routes/$id" "$tmp/route-now.json")
  api_ok "$code" "$tmp/route-now.json" "GET route $route_name ($id)"
  [ "$(jq -r "$route_of | .name" "$tmp/route-now.json")" = "$route_name" ] ||
    die 9 "route $id is not named $route_name; nothing changed"
  have=$(canon "$tmp/route-now.json" "$route_of | (.elements // .version.data)" 2>/dev/null) || have=none
  deployed=$(jq -r "$route_of | .deployment.version_id // empty" "$tmp/route-now.json")
  latest=$(jq -r "$route_of | .version.version_id // empty" "$tmp/route-now.json")

  if [ "$have" = "$want" ] && [ -n "$deployed" ] && [ "$deployed" = "$latest" ]; then
    say "4c. route: $route_name ($id) already holds the rendered elements, version $deployed deployed; nothing changed"
    return 0
  fi

  if [ "$have" = "$want" ] && [ -n "$latest" ]; then
    version_id=$latest
    say "4c. route: $route_name holds the rendered elements in version $version_id, not deployed"
  else
    say "4c. route: $route_name ($id) differs from the rendered elements; making a new version"
    code=$(cf_api POST "/routes/$id/versions" "$tmp/version.json" "$tmp/version-body.json")
    api_ok "$code" "$tmp/version.json" "POST version of $route_name"
    version_id=$(jq -r '(.result // .data // .) | (.version_id // .version.version_id // empty)' "$tmp/version.json")
    if [ -z "$version_id" ]; then
      code=$(cf_api GET "/routes/$id/versions" "$tmp/versions.json")
      api_ok "$code" "$tmp/versions.json" "GET versions of $route_name"
      version_id=$(jq -r '(.data.versions // .result.versions // .result // []) | sort_by(.created_at) | last | .version_id // empty' "$tmp/versions.json")
    fi
    [ -n "$version_id" ] || die 9 "the new version of $route_name has no id: $(cut_body "$tmp/version.json")"
  fi
  case $version_id in
  *[!A-Za-z0-9_-]*) die 9 "version id '$version_id' is not the form expected" ;;
  esac

  say "4c. route: deploying version $version_id of $route_name"
  jq -n --arg v "$version_id" '{version_id: $v}' >"$tmp/deploy-body.json"
  code=$(cf_api POST "/routes/$id/deployments" "$tmp/deployed.json" "$tmp/deploy-body.json")
  api_ok "$code" "$tmp/deployed.json" "POST deployment of $route_name"

  # Read back by observation.
  code=$(cf_api GET "/routes/$id" "$tmp/route-after.json")
  api_ok "$code" "$tmp/route-after.json" "GET route $route_name after the deployment"
  deployed=$(jq -r "$route_of | .deployment.version_id // empty" "$tmp/route-after.json")
  [ "$deployed" = "$version_id" ] ||
    die 9 "route $route_name reads back deployment '$deployed', not version $version_id"
  have=$(canon "$tmp/route-after.json" "$route_of | (.elements // .version.data)" 2>/dev/null) || have=none
  [ "$have" = "$want" ] ||
    die 9 "route $route_name reads back other elements than were rendered: $(cut_body "$tmp/route-after.json")"
  say "4c. route: $route_name reads back version $version_id deployed, with the rendered elements"
}
apply_route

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

# must_refuse none|wrong LABEL: health asked without the secret, or with a
# wrong one, must answer 401. A new Worker answered 404 here once
# (2026-12-08) after the call with the secret had answered 200: it was not
# yet served everywhere. So 404 and no answer are asked again, as above; any
# other answer (200 above all: the secret is not enforced) fails at once.
must_refuse() {
  for i in $(seq 1 "$HEALTH_TRIES"); do
    code=$(get_health "$1" "$tmp/$1.json")
    case $code in
    401) return 0 ;;
    404 | 000) ;;
    *) die 6 "health $2 answered $code, not 401" ;;
    esac
    [ "$i" = "$HEALTH_TRIES" ] || sleep "$HEALTH_WAIT"
  done
  die 6 "health $2 kept answering $code, not 401, for $((HEALTH_TRIES * HEALTH_WAIT)) seconds"
}
must_refuse none "without the secret"
must_refuse wrong "with a wrong secret"
say "5. verify: without the secret 401, with a wrong secret 401"

say "done: counts-$env_name deployed and verified"
