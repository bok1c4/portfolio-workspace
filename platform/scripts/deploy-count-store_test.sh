#!/usr/bin/env bash
# Tests of deploy-count-store.sh with wrangler, curl, git and sleep
# replaced by stubs: no network, no account, no key (T-11, second part).
# Run by scripts/test.sh. Each case names the requirement it proves:
#
#   R-006  a deploy whose key is missing fails and names the key, never its
#          value; no key is printed or placed on a command line.
#   R-025  the Worker deployed is the job's environment's, and the deploy
#          fails unless the Worker answers for that environment.
#   R-056  the count store's tables are created and read back before the
#          Worker is deployed; any failed step stops the deploy; a database
#          at schema version 1 is migrated (migrations/0002-questions.sql,
#          T-25) only when it lacks the column, and the column is read back
#          before the Worker is touched.
#
# Step 4 (T-16), with a stub of Cloudflare's API that keeps the gateway's
# routes in a file:
#
#   R-018  the limits rendered from config/models.yaml are written through
#          the Worker's `limits` call with the secret on standard input; a
#          refused or unanswered call fails the deploy.
#   R-017, R-019, R-055  the route `portfolio` rendered from the same file
#          is created, or given a new version, deployed and read back; a
#          second run with the same configuration changes nothing; the route
#          `by-label` is never written; a read-back that differs fails.
#   R-043, R-046  the gateway's settings are read back: a gateway without
#          authentication, or a production gateway that collects logs,
#          fails the deploy before anything is written.
set -eu
set -o pipefail

here=$(cd "$(dirname "$0")/.." && pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# A copy of the parts of platform/ the script reads, with a stub wrangler.
repo="$work/repo"
mkdir -p "$repo/platform/scripts" "$repo/platform/store/worker/node_modules/.bin" "$work/bin" "$work/state"
cp "$here/scripts/deploy-count-store.sh" "$repo/platform/scripts/"
cp "$here/store/schema.sql" "$repo/platform/store/"
cp -R "$here/store/migrations" "$repo/platform/store/"
mkdir -p "$repo/platform/config"
cp "$here/config/models.yaml" "$repo/platform/config/"
# The real platformctl renders the route and the limits (T-16).
(cd "$here" && go build -o "$work/bin/platformctl" ./cmd/platformctl)
schema_now=$(sed -n 's/^-- schema_version: \([0-9][0-9]*\)$/\1/p' "$here/store/schema.sql")
objects=$(grep -oiE 'create (table|index) if not exists [a-z_][a-z0-9_]*' "$here/store/schema.sql" | awk '{print $NF}' | tr '\n' ' ')

# Made-up values, new on every run, so that no value is written in this
# file for the key scan to find, and a leak check cannot match by chance.
TOKEN=$(od -An -N24 -tx1 /dev/urandom | tr -d ' \n')
SECRET=$(od -An -N32 -tx1 /dev/urandom | tr -d ' \n')

cat >"$work/bin/sleep" <<'EOF'
#!/bin/sh
exit 0
EOF

cat >"$work/bin/git" <<'EOF'
#!/usr/bin/env bash
echo "git $*" >>"$STUB_STATE/calls"
case "$*" in
*"rev-parse HEAD"*) echo "$STUB_HEAD" ;;
*ls-remote*)
  [ "${STUB_FAIL:-}" = ls-remote ] && exit 2
  printf '%s\trefs/heads/main\n' "$STUB_MAIN" ;;
*fetch*) exit 0 ;;
*diff*) exit "${STUB_DIFF_RC:-0}" ;;
*) exit 99 ;;
esac
EOF

cat >"$repo/platform/store/worker/node_modules/.bin/wrangler" <<'EOF'
#!/usr/bin/env bash
echo "wrangler $*" >>"$STUB_STATE/calls"
[ -z "${COUNT_STORE_SECRET:-}" ] || echo "LEAK: wrangler inherited COUNT_STORE_SECRET" >>"$STUB_STATE/calls"
[ -z "${CLOUDFLARE_EDIT_TOKEN:-}" ] || echo "LEAK: wrangler inherited CLOUDFLARE_EDIT_TOKEN" >>"$STUB_STATE/calls"
[ "${CLOUDFLARE_API_TOKEN:-}" = "$STUB_TOKEN" ] || echo "BAD: wrangler was not given the edit token" >>"$STUB_STATE/calls"
[ "${CLOUDFLARE_ACCOUNT_ID:-}" = 45269997070c24d696e17209fea4b432 ] || echo "BAD: wrangler was not given the account" >>"$STUB_STATE/calls"
# The database's reservations columns: version 1 lacks `question` until the
# migration file is applied (state file "migrated").
v1_columns="id day visitor_hmac wai_units or_requests applied"
columns() {
  if [ "${STUB_DB_VERSION:-2}" = 1 ] && [ ! -e "$STUB_STATE/migrated" ]; then echo "$v1_columns"
  else echo "$v1_columns question"; fi
}
case "$*" in
"d1 execute"*--file*migrations/0002-questions.sql*)
  [ "${STUB_FAIL:-}" = migration ] && { echo "X [ERROR] stub failure"; exit 1; }
  case " $(columns) " in *" question "*) echo "X [ERROR] duplicate column name: question"; exit 1 ;; esac
  [ "${STUB_FAIL:-}" = migration_noop ] || : >"$STUB_STATE/migrated"
  echo '[{"results":[],"success":true}]' ;;
"d1 execute"*--file*)
  [ "${STUB_FAIL:-}" = d1file ] && { echo "X [ERROR] stub failure"; exit 1; }
  echo '[{"results":[],"success":true}]' ;;
"d1 execute"*--command*pragma_table_info*)
  [ "${STUB_FAIL:-}" = pragma ] && { echo "X [ERROR] stub failure" >&2; exit 1; }
  case "$*" in
  *"pragma_table_info('reservations')"*) names=$(columns) ;;
  *) names= ;;
  esac
  printf '%s\n' $names | jq -R 'select(length > 0) | {name: .}' | jq -s '[{results: ., success: true}]' ;;
"d1 execute"*--command*)
  [ "${STUB_FAIL:-}" = d1read ] && { echo "X [ERROR] stub failure" >&2; exit 1; }
  names=$STUB_OBJECTS
  [ "${STUB_FAIL:-}" = missing ] && names=$(echo "$names" | tr ' ' '\n' | grep -v '^salts$' | tr '\n' ' ')
  printf '%s\n' $names _cf_KV | jq -R '{name: .}' | jq -s '[{results: ., success: true}]' ;;
deploy*)
  [ "${STUB_FAIL:-}" = deploy ] && { echo "X [ERROR] stub failure"; exit 1; }
  echo "Deployed stub" ;;
"secret put"*)
  cat >"$STUB_STATE/secret-received"
  [ "${STUB_FAIL:-}" = secret ] && { echo "X [ERROR] stub failure"; exit 1; }
  echo "Success! Uploaded secret COUNT_STORE_SECRET" ;;
*) echo "unexpected wrangler call" >&2; exit 99 ;;
esac
EOF

cat >"$work/bin/curl" <<'EOF'
#!/usr/bin/env bash
echo "curl $*" >>"$STUB_STATE/calls"
[ -z "${CLOUDFLARE_API_TOKEN:-}${CLOUDFLARE_EDIT_TOKEN:-}${COUNT_STORE_SECRET:-}" ] || echo "LEAK: curl inherited a key" >>"$STUB_STATE/calls"
out=/dev/null url= header= method=GET data=
while [ $# -gt 0 ]; do
  case $1 in
  -o) out=$2; shift ;;
  -w | --max-time) shift ;;
  -X) method=$2; shift ;;
  --data-binary) data=${2#@}; shift ;;
  -H)
    if [ "$2" = @- ]; then header=$(cat)
    elif [ "$2" != "Content-Type: application/json" ]; then echo "BAD: a header on the command line" >>"$STUB_STATE/calls"; fi
    shift ;;
  -*) ;;
  *) url=$1 ;;
  esac
  shift
done
reply() { printf '%s' "$2" >"$out"; printf '%s' "$1"; exit 0; }

# Cloudflare's API (T-16): the gateway's settings and its routes, kept in
# $STUB_STATE/routes.json. The edit token must come on standard input.
api="https://api.cloudflare.com/client/v4/accounts/45269997070c24d696e17209fea4b432/ai-gateway/gateways/$STUB_GATEWAY_WANTED"
case $url in
https://api.cloudflare.com/*)
  [ "$header" = "Authorization: Bearer $STUB_TOKEN" ] || echo "BAD: the API call lacks the edit token" >>"$STUB_STATE/calls"
  case $url in "$api" | "$api"/*) ;; *) echo "BAD: curl url $url" >>"$STUB_STATE/calls" ;; esac
  path=${url#"$api"}
  echo "api $method ${path:-/}" >>"$STUB_STATE/api"
  routes=$STUB_STATE/routes.json
  case "$method $path" in
  "GET ")
    [ "${STUB_FAIL:-}" = gateway ] && reply 403 '{"success":false,"errors":[{"code":10000,"message":"Authentication error"}]}'
    reply 200 "{\"success\":true,\"result\":{\"id\":\"$STUB_GATEWAY_WANTED\",\"authentication\":${STUB_GW_AUTH:-true},\"collect_logs\":${STUB_GW_LOGS:-false}}}" ;;
  "GET /routes")
    [ "${STUB_FAIL:-}" = list ] && reply 500 '{"success":false}'
    reply 200 "$(jq -c '{success: true, data: {routes: [.[] | {id, name, version, deployment}]}}' "$routes")" ;;
  "POST /routes")
    jq -e '.name and (.elements | type == "array")' "$data" >/dev/null || reply 400 '{"success":false}'
    jq --slurpfile b "$data" '. + [{id: "r-new", name: $b[0].name, versions: [{version_id: "v1", created_at: "t1", elements: $b[0].elements}], deployed: null}]' "$routes" >"$routes.new" && mv "$routes.new" "$routes"
    reply 200 "$(jq -c '{success: true, result: (.[] | select(.id == "r-new") | {id, name})}' "$routes")" ;;
  "GET /routes/"*/versions)
    id=${path#/routes/}; id=${id%/versions}
    reply 200 "$(jq -c --arg id "$id" '{success: true, data: {versions: [.[] | select(.id == $id) | .versions[] | {version_id, created_at, active: "false", data: "x"}]}}' "$routes")" ;;
  "POST /routes/"*/versions)
    id=${path#/routes/}; id=${id%/versions}
    n=$(jq --arg id "$id" '[.[] | select(.id == $id) | .versions[]] | length + 1' "$routes")
    jq --arg id "$id" --arg v "v$n" --arg t "t$n" --slurpfile b "$data" 'map(if .id == $id then .versions += [{version_id: $v, created_at: $t, elements: $b[0].elements}] else . end)' "$routes" >"$routes.new" && mv "$routes.new" "$routes"
    reply 200 "{\"success\":true,\"result\":{\"id\":\"$id\",\"name\":\"x\"}}" ;;
  "POST /routes/"*/deployments)
    id=${path#/routes/}; id=${id%/deployments}
    v=$(jq -r .version_id "$data")
    [ "${STUB_FAIL:-}" = deployment ] || {
      jq --arg id "$id" --arg v "$v" 'map(if .id == $id then .deployed = $v else . end)' "$routes" >"$routes.new" && mv "$routes.new" "$routes"
    }
    reply 200 '{"success":true,"result":{}}' ;;
  "GET /routes/"*)
    id=${path#/routes/}
    # The elements shown are the deployed version's, or the newest's when
    # none is deployed; STUB_ELEMENTS_CHANGED makes them read back changed.
    reply 200 "$(jq -c --arg id "$id" --arg changed "${STUB_ELEMENTS_CHANGED:-}" '.[] | select(.id == $id) |
      (.versions | last) as $latest | .deployed as $d |
      (first(.versions[] | select(.version_id == $d)) // $latest) as $shown |
      {success: true, result: {id, name,
        version: {version_id: $latest.version_id, active: true,
          data: (if $changed == "" then $shown.elements else ($shown.elements | map(. + {extra: 1})) end)},
        deployment: (if .deployed then {version_id: .deployed, deployment_id: "d"} else null end)}}' "$routes")" ;;
  *) echo "BAD: unexpected API call $method $path" >>"$STUB_STATE/calls"; reply 404 '{"success":false}' ;;
  esac
  ;;
"https://counts-$STUB_ENV_WANTED.bok1c4.workers.dev/v1/limits")
  [ "$method" = POST ] || echo "BAD: limits by $method" >>"$STUB_STATE/calls"
  [ "$header" = "Authorization: Bearer $STUB_SECRET" ] || echo "BAD: limits without the secret" >>"$STUB_STATE/calls"
  n=$(($(cat "$STUB_STATE/limits-tries" 2>/dev/null || echo 0) + 1))
  echo "$n" >"$STUB_STATE/limits-tries"
  [ "$n" -ge "${STUB_LIMITS_READY_AFTER:-1}" ] || reply 401 '{"error":"unauthorized"}'
  [ -z "${STUB_LIMITS_STATUS:-}" ] || reply "$STUB_LIMITS_STATUS" '{"error":"bad_input","field":"limits.model.simple"}'
  cp "$data" "$STUB_STATE/limits-received"
  reply 200 "{\"env\":\"${STUB_LIMITS_ENV:-$STUB_ENV}\",\"written\":$(jq '.limits | length' "$data")}" ;;
"https://counts-$STUB_ENV_WANTED.bok1c4.workers.dev/v1/health") ;;
*) echo "BAD: curl url $url" >>"$STUB_STATE/calls" ;;
esac
if [ "${STUB_HEALTH:-}" = never ]; then
  code=404 body='not found'
elif [ "$header" = "Authorization: Bearer $STUB_SECRET" ]; then
  n=$(($(cat "$STUB_STATE/authed" 2>/dev/null || echo 0) + 1))
  echo "$n" >"$STUB_STATE/authed"
  if [ "$n" -lt "${STUB_READY_AFTER:-1}" ]; then
    code=401 body="{\"env\":\"$STUB_ENV\",\"error\":\"unauthorized\"}"
  else
    code=200 body="{\"env\":\"$STUB_ENV\",\"schema\":${STUB_SCHEMA:-$STUB_SCHEMA_NOW}}"
  fi
else
  # STUB_UNAUTH_404_FIRST: a call without the secret answers 404 this many
  # times first, as a new Worker not yet served everywhere did (2026-12-08).
  u=$(($(cat "$STUB_STATE/unauthed" 2>/dev/null || echo 0) + 1))
  echo "$u" >"$STUB_STATE/unauthed"
  if [ "$u" -le "${STUB_UNAUTH_404_FIRST:-0}" ]; then
    code=404 body='not found'
  else
    code=${STUB_UNAUTH:-401} body="{\"env\":\"$STUB_ENV\",\"error\":\"unauthorized\"}"
  fi
fi
printf '%s' "$body" >"$out"
printf '%s' "$code"
EOF
chmod +x "$work/bin/"* "$repo/platform/store/worker/node_modules/.bin/wrangler"

failures=0
fail() {
  echo "FAIL: $case_name: $*" >&2
  failures=$((failures + 1))
}

# run NAME ARG [VAR=VALUE ...]: runs the script with only the given
# environment, keeps its output in $out and its status in $status.
# The gateway's routes before a run: by default only `by-label`, made by
# hand (OQ-027). A case sets ROUTES before `run` to start from another
# state, or KEEP=1 to keep the state of the run before (a second run).
BY_LABEL='[{"id":"r-bylabel","name":"by-label","versions":[{"version_id":"b1","created_at":"t0","elements":[{"id":"start","type":"start","outputs":{}}]}],"deployed":"b1"}]'
ROUTES=
KEEP=
run() {
  case_name=$1
  local arg=$2
  shift 2
  if [ -z "$KEEP" ]; then
    rm -rf "$work/state" && mkdir "$work/state"
    printf '%s' "${ROUTES:-$BY_LABEL}" >"$work/state/routes.json"
  fi
  : >"$work/state/calls" && : >"$work/state/api" && rm -f "$work/state/authed" "$work/state/limits-tries"
  ROUTES= KEEP=
  status=0
  out=$(env -i PATH="$work/bin:$PATH" HOME="$work" STUB_STATE="$work/state" \
    STUB_TOKEN="$TOKEN" STUB_SECRET="$SECRET" STUB_OBJECTS="$objects" \
    STUB_HEAD=aaaa STUB_MAIN=aaaa STUB_ENV="$arg" STUB_ENV_WANTED="$arg" STUB_GATEWAY_WANTED="portfolio-$arg" \
    STUB_SCHEMA_NOW="$schema_now" "$@" \
    bash "$repo/platform/scripts/deploy-count-store.sh" "$arg" 2>&1) || status=$?
  calls=$(cat "$work/state/calls")
  api_calls=$(cat "$work/state/api" 2>/dev/null || true)
}
# The route `portfolio` as it is in the stub after a run.
portfolio_route() { jq -c '.[] | select(.name == "portfolio")' "$work/state/routes.json"; }
rendered_elements() { "$work/bin/platformctl" gateway render --config "$repo/platform/config/models.yaml" route dev | jq -cS '.elements | sort_by(.id)'; }
expect_api() { grep -qxF -- "$1" <<<"$api_calls" || fail "no API call '$1'; calls: $(tr '\n' ';' <<<"$api_calls")"; }
expect_no_write() { ! grep -q '^api POST' <<<"$api_calls" || fail "a write was made: $(tr '\n' ';' <<<"$api_calls")"; }
expect_by_label_untouched() {
  ! grep -q 'r-bylabel' <<<"$api_calls" || fail "the route by-label was addressed: $api_calls"
  [ "$(jq -c '.[] | select(.name == "by-label")' "$work/state/routes.json")" = "$(jq -c '.[0]' <<<"$BY_LABEL")" ] ||
    fail "the route by-label changed"
}
keys=(CLOUDFLARE_EDIT_TOKEN="$TOKEN" COUNT_STORE_SECRET="$SECRET")

expect_status() { [ "$status" = "$1" ] || fail "exit status $status, want $1; output: $out"; }
expect_out() { grep -qF -- "$1" <<<"$out" || fail "output lacks '$1'; output: $out"; }
expect_call() { grep -qF -- "$1" <<<"$calls" || fail "no call '$1'"; }
expect_no_call() { ! grep -qF -- "$1" <<<"$calls" || fail "unexpected call '$1'"; }
# The wrangler calls, each named by what it does, joined by "|".
wrangler_order() {
  grep '^wrangler' <<<"$calls" | sed -E \
    -e 's#^(wrangler d1 execute [a-z-]+ --env [a-z]+ --remote --yes --file) .*/schema\.sql$#\1 schema#' \
    -e 's#^(wrangler d1 execute [a-z-]+ --env [a-z]+ --remote --yes --file) .*/migrations/(.*)$#\1 \2#' \
    -e 's#^(wrangler d1 execute [a-z-]+ --env [a-z]+ --remote --json --command) .*pragma_table_info.*$#\1 columns#' \
    -e 's#^(wrangler d1 execute [a-z-]+ --env [a-z]+ --remote --json --command) .*sqlite_master.*$#\1 objects#' |
    tr '\n' '|'
}
expect_clean() { # no key in the output or on any command line, no leak flag
  ! grep -qF -- "$SECRET" <<<"$out$calls" || fail "the secret appears in the output or a command line"
  ! grep -qF -- "$TOKEN" <<<"$out$calls" || fail "the edit token appears in the output or a command line"
  ! grep -qE '^(LEAK|BAD)' <<<"$calls" || fail "$(grep -E '^(LEAK|BAD)' <<<"$calls" | head -3)"
}

# R-006: a missing key stops the script at once and is named.
run r006_no_edit_token dev COUNT_STORE_SECRET="$SECRET"
expect_status 2
expect_out "CLOUDFLARE_EDIT_TOKEN is not set"
[ -z "$calls" ] || fail "something ran: $calls"
expect_clean

run r006_no_secret dev CLOUDFLARE_EDIT_TOKEN="$TOKEN"
expect_status 2
expect_out "COUNT_STORE_SECRET is not set"
[ -z "$calls" ] || fail "something ran: $calls"
expect_clean

run r006_empty_secret prod CLOUDFLARE_EDIT_TOKEN="$TOKEN" COUNT_STORE_SECRET=
expect_status 2
expect_out "COUNT_STORE_SECRET is not set"

run r006_short_secret dev CLOUDFLARE_EDIT_TOKEN="$TOKEN" COUNT_STORE_SECRET=short
expect_status 2
expect_out "shorter than 32"

run r006_secret_with_line_break dev CLOUDFLARE_EDIT_TOKEN="$TOKEN" COUNT_STORE_SECRET="$SECRET
"
expect_status 2
expect_out "line break"
expect_clean

run r006_bad_argument staging "${keys[@]}"
expect_status 2
expect_out "usage"

# R-006, R-025, R-056: the whole path, in order, for each environment.
for e in dev prod; do
  run "r025_${e}_deployed_and_verified" "$e" "${keys[@]}" STUB_READY_AFTER=3
  expect_status 0
  expect_out "done: counts-$e deployed and verified"
  expect_out "health 200, env $e, schema $schema_now"
  expect_out "already has reservations.question; not applied"
  expect_no_call "0002-questions.sql"
  expect_out "without the secret 401, with a wrong secret 401"
  order=$(wrangler_order)
  want="wrangler d1 execute counts-$e --env $e --remote --yes --file schema|wrangler d1 execute counts-$e --env $e --remote --json --command objects|wrangler d1 execute counts-$e --env $e --remote --json --command columns|wrangler deploy --env $e|wrangler secret put COUNT_STORE_SECRET --env $e|"
  [ "$order" = "$want" ] || fail "wrangler calls in the wrong order or form: $order"
  [ "$(grep -c '^wrangler' <<<"$calls")" = 5 ] || fail "want 5 wrangler calls: $calls"
  [ "$(cat "$work/state/secret-received")" = "$SECRET" ] || fail "wrangler secret put did not get the secret on standard input"
  # Step 4 (T-16): the limits rendered for this environment, and the route.
  "$work/bin/platformctl" gateway render --config "$repo/platform/config/models.yaml" limits "$e" >"$work/limits-$e.json"
  cmp -s "$work/state/limits-received" "$work/limits-$e.json" || fail "the Worker did not get the rendered limits"
  expect_out "4b. limits: $(jq '.limits | length' "$work/limits-$e.json") written"
  [ "$(jq -r '.limits["share.workers-ai"]' "$work/state/limits-received")" = "$([ "$e" = dev ] && echo 4000 || echo 6000)" ] ||
    fail "the $e share was not written"
  expect_api "api GET /"
  expect_api "api GET /routes"
  expect_api "api POST /routes"
  expect_api "api POST /routes/r-new/deployments"
  [ "$(portfolio_route | jq -r .deployed)" = v1 ] || fail "the route was not deployed: $(portfolio_route)"
  [ "$(portfolio_route | jq -cS '.versions[0].elements | sort_by(.id)')" = "$(rendered_elements)" ] ||
    fail "the route holds other elements than were rendered"
  expect_out "4c. route: portfolio reads back version v1 deployed, with the rendered elements"
  # Order: the gateway's settings, then the limits, then the route, then health.
  order=$(grep -E '^(curl|api)' <<<"$calls" | sed -E 's#^curl .*(/v1/[a-z]+)$#\1#; s#^curl .*api\.cloudflare\.com.*#api#' | uniq | tr '\n' ' ')
  [ "$order" = "api /v1/limits api /v1/health " ] || fail "step 4 and 5 calls in the wrong order: $order"
  expect_by_label_untouched
  expect_clean
done

# R-017, R-018 (T-16): a second run with the same configuration writes the
# same limits and changes nothing on the gateway.
run r018_first_run dev "${keys[@]}"
expect_status 0
KEEP=1
run r018_second_run_changes_nothing dev "${keys[@]}"
expect_status 0
expect_out "already holds the rendered elements, version v1 deployed; nothing changed"
expect_no_write
[ "$(portfolio_route | jq '.versions | length')" = 1 ] || fail "a version was added"
expect_by_label_untouched
expect_clean

# R-018: a route `portfolio` holding other elements (the configuration
# changed) gets a new version, deployed and read back.
ROUTES=$(jq -c '. + [{"id":"r-port","name":"portfolio","versions":[{"version_id":"v1","created_at":"t1","elements":[{"id":"start","type":"start","outputs":{"next":{"elementId":"end"}}},{"id":"end","type":"end","outputs":{}}]}],"deployed":"v1"}]' <<<"$BY_LABEL")
run r018_changed_route_gets_a_new_version dev "${keys[@]}"
expect_status 0
expect_api "api POST /routes/r-port/versions"
expect_api "api GET /routes/r-port/versions"
expect_api "api POST /routes/r-port/deployments"
! grep -qxF "api POST /routes" <<<"$api_calls" || fail "a second route was created"
[ "$(portfolio_route | jq -r .deployed)" = v2 ] || fail "version 2 not deployed: $(portfolio_route)"
[ "$(portfolio_route | jq -cS '.versions[1].elements | sort_by(.id)')" = "$(rendered_elements)" ] || fail "version 2 holds other elements"
expect_out "reads back version v2 deployed"
expect_by_label_untouched
expect_clean

# A version holding the rendered elements but not deployed is deployed,
# with no new version.
ROUTES=$(jq -c --argjson els "$("$work/bin/platformctl" gateway render --config "$repo/platform/config/models.yaml" route dev | jq -c .elements)" \
  '. + [{"id":"r-port","name":"portfolio","versions":[{"version_id":"v1","created_at":"t1","elements":$els}],"deployed":null}]' <<<"$BY_LABEL")
run r017_undeployed_version_is_deployed dev "${keys[@]}"
expect_status 0
expect_out "holds the rendered elements in version v1, not deployed"
! grep -q 'versions$' <<<"$api_calls" || fail "a version was made: $api_calls"
[ "$(portfolio_route | jq -r .deployed)" = v1 ] || fail "v1 not deployed"
expect_clean

# A deployment that does not take, or a read-back with other elements,
# fails the deploy (and health is never asked).
run r017_deployment_not_taken dev "${keys[@]}" STUB_FAIL=deployment
expect_status 9
expect_out "reads back deployment '', not version v1"
expect_no_call "/v1/health"
expect_clean

run r017_readback_differs dev "${keys[@]}" STUB_ELEMENTS_CHANGED=1
expect_status 9
expect_out "reads back other elements than were rendered"
expect_clean

# Two routes named portfolio: nothing is changed.
ROUTES=$(jq -c '. + [{"id":"r-a","name":"portfolio","versions":[{"version_id":"v1","created_at":"t1","elements":[]}],"deployed":"v1"},{"id":"r-b","name":"portfolio","versions":[{"version_id":"v1","created_at":"t1","elements":[]}],"deployed":"v1"}]' <<<"$BY_LABEL")
run r017_two_routes_named_portfolio dev "${keys[@]}"
expect_status 9
expect_out "more than one route named portfolio"
expect_no_write
expect_clean

run r017_routes_unreadable dev "${keys[@]}" STUB_FAIL=list
expect_status 9
expect_out "GET routes of portfolio-dev answered HTTP 500"
expect_no_write
expect_clean

# R-043, R-046: the gateway's settings are checked before anything is
# written to the gateway or the Worker's limits.
run r046_prod_gateway_collects_logs prod "${keys[@]}" STUB_GW_LOGS=true
expect_status 9
expect_out "gateway portfolio-prod has collect_logs = true, the configuration requires false (R-043, R-046)"
expect_no_call "/v1/limits"
expect_no_write
expect_clean

run r046_dev_gateway_may_collect_logs dev "${keys[@]}" STUB_GW_LOGS=true
expect_status 0
expect_clean

run r043_gateway_without_authentication dev "${keys[@]}" STUB_GW_AUTH=false
expect_status 9
expect_out "has authentication = false"
expect_no_call "/v1/limits"
expect_clean

run r043_gateway_unreadable prod "${keys[@]}" STUB_FAIL=gateway
expect_status 9
expect_out "GET gateway portfolio-prod answered HTTP 403"
expect_clean

# R-018: the limits call waits for the new secret, and fails on a refusal.
run r018_limits_wait_for_the_secret dev "${keys[@]}" STUB_LIMITS_READY_AFTER=3
expect_status 0
[ "$(cat "$work/state/limits-tries")" = 3 ] || fail "limits asked $(cat "$work/state/limits-tries") times, want 3"
expect_clean

run r018_limits_refused dev "${keys[@]}" STUB_LIMITS_STATUS=400
expect_status 8
expect_out "limits answered HTTP 400"
expect_out "limits.model.simple"
expect_no_write
expect_clean

run r018_limits_never_accepted dev "${keys[@]}" STUB_LIMITS_READY_AFTER=1000
expect_status 8
expect_out "limits did not answer 200"
expect_clean

# R-018: a configuration with a problem stops the deploy before anything
# changes.
cp "$repo/platform/config/models.yaml" "$work/models.yaml.good"
sed -i 's#^allowed_models: \[.*\]$#allowed_models: ["openrouter/google/gemini-x"]#' "$repo/platform/config/models.yaml"
grep -q '^allowed_models: \["openrouter/google/gemini-x"\]$' "$repo/platform/config/models.yaml" ||
	{ echo "FAIL: the test could not put a blocked model on the allowed list"; exit 1; }
run r044_blocked_model_stops_the_deploy dev "${keys[@]}"
cp "$work/models.yaml.good" "$repo/platform/config/models.yaml"
expect_status 2
expect_out "(R-044)"
expect_out "platformctl gateway render route dev failed; nothing was changed"
[ -z "$calls" ] || fail "something ran: $calls"
expect_clean

run r018_no_platformctl dev "${keys[@]}" PLATFORMCTL=/nonexistent/platformctl
expect_status 2
expect_out "platformctl is not installed"
[ -z "$calls" ] || fail "something ran: $calls"

# R-025: an answer from the other environment fails at once: at the first
# call with the secret (limits, step 4b), and at health.
run r025_wrong_env_at_limits dev "${keys[@]}" STUB_ENV=prod
expect_status 8
expect_out "limits answered for env 'prod', not 'dev'"
[ "$(cat "$work/state/limits-tries")" = 1 ] || fail "kept asking after a wrong env"
expect_no_write
expect_clean

run r025_wrong_env dev "${keys[@]}" STUB_ENV=prod STUB_LIMITS_ENV=dev
expect_status 6
expect_out "env 'prod', not 'dev'"
[ "$(cat "$work/state/authed")" = 1 ] || fail "kept asking after a wrong env"
expect_clean

# R-056: the schema version must be this commit's.
# The previous Worker still answering the previous schema version fails.
run r056_wrong_schema dev "${keys[@]}" STUB_SCHEMA=$((schema_now - 1))
expect_status 6
expect_out "kept answering schema '$((schema_now - 1))', not '$schema_now'"
expect_clean

# R-056 (T-25): a database at schema version 1, as counts-dev is before this
# change, is migrated after schema.sql and before the Worker is deployed,
# and the column is read back first.
for e in dev prod; do
  run "r056_${e}_version_1_migrated" "$e" "${keys[@]}" STUB_DB_VERSION=1
  expect_status 0
  expect_out "lacks reservations.question; applying it"
  expect_out "applied; counts-$e now has reservations.question"
  expect_out "done: counts-$e deployed and verified"
  want="wrangler d1 execute counts-$e --env $e --remote --yes --file schema|wrangler d1 execute counts-$e --env $e --remote --json --command objects|wrangler d1 execute counts-$e --env $e --remote --json --command columns|wrangler d1 execute counts-$e --env $e --remote --yes --file 0002-questions.sql|wrangler d1 execute counts-$e --env $e --remote --json --command columns|wrangler deploy --env $e|wrangler secret put COUNT_STORE_SECRET --env $e|"
  [ "$(wrangler_order)" = "$want" ] || fail "wrangler calls in the wrong order or form: $(wrangler_order)"
  expect_clean
done

# Run again on the migrated database (the same state): nothing applied.
run r056_second_run_applies_nothing dev "${keys[@]}" STUB_DB_VERSION=1
: >"$work/state/migrated"
status=0
out=$(env -i PATH="$work/bin:$PATH" HOME="$work" STUB_STATE="$work/state" \
  STUB_TOKEN="$TOKEN" STUB_SECRET="$SECRET" STUB_OBJECTS="$objects" \
  STUB_HEAD=aaaa STUB_MAIN=aaaa STUB_ENV=dev STUB_ENV_WANTED=dev STUB_GATEWAY_WANTED=portfolio-dev STUB_SCHEMA_NOW="$schema_now" \
  STUB_DB_VERSION=1 CLOUDFLARE_EDIT_TOKEN="$TOKEN" COUNT_STORE_SECRET="$SECRET" \
  bash "$repo/platform/scripts/deploy-count-store.sh" dev 2>&1) || status=$?
calls=$(cat "$work/state/calls")
expect_status 0
[ "$(grep -c '0002-questions.sql' <<<"$calls")" = 1 ] || fail "the migration ran again on the second run"
expect_out "already has reservations.question; not applied"
expect_clean

run r056_migration_fails dev "${keys[@]}" STUB_DB_VERSION=1 STUB_FAIL=migration
expect_status 3
expect_out "wrangler d1 execute --file migrations/0002-questions.sql failed; the Worker was not touched"
expect_no_call "wrangler deploy"
expect_no_call "wrangler secret put"
expect_no_call "curl"
expect_clean

run r056_migration_leaves_column_missing dev "${keys[@]}" STUB_DB_VERSION=1 STUB_FAIL=migration_noop
expect_status 3
expect_out "still lacks reservations.question after migrations/0002-questions.sql"
expect_no_call "wrangler deploy"
expect_no_call "curl"
expect_clean

run r056_columns_unreadable dev "${keys[@]}" STUB_FAIL=pragma
expect_status 3
expect_out "could not read the columns of reservations"
expect_no_call "0002-questions.sql"
expect_no_call "wrangler deploy"
expect_clean

# A migration that does not name its column stops everything before any
# call.
printf 'alter table x add column y text;\n' >"$repo/platform/store/migrations/0002-zz-unnamed.sql"
run r056_migration_without_target dev "${keys[@]}"
rm "$repo/platform/store/migrations/0002-zz-unnamed.sql"
expect_status 2
expect_out "0002-zz-unnamed.sql needs exactly one line"
[ -z "$calls" ] || fail "something ran: $calls"
expect_clean

# A migration for a schema version above schema.sql's stops everything too.
printf -- '-- applies_when_missing: reservations.later\nalter table reservations add column later text;\n' \
  >"$repo/platform/store/migrations/9999-later.sql"
run r056_migration_above_schema dev "${keys[@]}"
rm "$repo/platform/store/migrations/9999-later.sql"
expect_status 2
expect_out "9999-later.sql is for a schema version above $schema_now"
[ -z "$calls" ] || fail "something ran: $calls"
expect_clean

run r056_health_never_200 dev "${keys[@]}" STUB_HEALTH=never
expect_status 6
expect_out "did not answer 200"
expect_out "last status 404"
expect_clean

run r006_secret_never_accepted prod "${keys[@]}" STUB_READY_AFTER=1000
expect_status 6
expect_out "last status 401"
expect_clean

# R-006: a Worker that answers without the secret fails the deploy.
run r006_unauthenticated_not_refused dev "${keys[@]}" STUB_UNAUTH=200
expect_status 6
expect_out "without the secret answered 200, not 401"
expect_clean

# R-006: a new Worker that answers 404 for a while, as one did on
# 2026-12-08 before it was served everywhere, is asked again until it
# refuses with 401; the deploy then passes.
run r006_refusal_after_404s prod "${keys[@]}" STUB_UNAUTH_404_FIRST=3
expect_status 0
expect_out "without the secret 401, with a wrong secret 401"
expect_clean

# R-006: a Worker that never stops answering 404 without the secret fails.
run r006_refusal_never_seen dev "${keys[@]}" STUB_UNAUTH=404
expect_status 6
expect_out "without the secret kept answering 404, not 401"
expect_clean

# R-056: each failing step stops everything after it.
run r056_tables_fail dev "${keys[@]}" STUB_FAIL=d1file
expect_status 3
expect_no_call "wrangler deploy"
expect_no_call "curl"
expect_clean

run r056_tables_unreadable dev "${keys[@]}" STUB_FAIL=d1read
expect_status 3
expect_no_call "wrangler deploy"
expect_clean

run r056_table_missing dev "${keys[@]}" STUB_FAIL=missing
expect_status 3
expect_out "lacks: salts"
expect_no_call "wrangler deploy"
expect_clean

run r056_deploy_fails dev "${keys[@]}" STUB_FAIL=deploy
expect_status 4
expect_no_call "wrangler secret put"
expect_no_call "curl"
expect_clean

run r006_secret_put_fails prod "${keys[@]}" STUB_FAIL=secret
expect_status 5
expect_no_call "curl"
expect_clean

# A run older than main's count store deploys nothing; one whose count
# store is main's deploys; not knowing main fails.
run r056_superseded dev "${keys[@]}" STUB_MAIN=bbbb STUB_DIFF_RC=1
expect_status 0
expect_out "superseded"
expect_no_call "wrangler"
expect_clean

run r056_main_moved_same_store dev "${keys[@]}" STUB_MAIN=bbbb STUB_DIFF_RC=0
expect_status 0
expect_out "done: counts-dev deployed and verified"
expect_clean

run r056_main_unknown dev "${keys[@]}" STUB_FAIL=ls-remote
expect_status 7
expect_no_call "wrangler"
expect_clean

# The paths the `changed` job reads.
case_name=paths
paths=$(bash "$here/scripts/deploy-count-store.sh" paths)
[ "$paths" = "platform/store platform/config platform/gateway platform/scripts/deploy-count-store.sh platform/internal/gatewayconfig platform/cmd/platformctl/gateway_render.go" ] || fail "paths: $paths"

if [ "$failures" -gt 0 ]; then
  echo "deploy-count-store: $failures failure(s)" >&2
  exit 1
fi
echo "deploy-count-store: all cases passed"
