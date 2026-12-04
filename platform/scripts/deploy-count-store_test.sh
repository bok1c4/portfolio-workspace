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
out=/dev/null url= header=
while [ $# -gt 0 ]; do
  case $1 in
  -o) out=$2; shift ;;
  -w | --max-time) shift ;;
  -H) [ "$2" = @- ] && header=$(cat) || echo "BAD: a header on the command line" >>"$STUB_STATE/calls"; shift ;;
  -*) ;;
  *) url=$1 ;;
  esac
  shift
done
[ "$url" = "https://counts-$STUB_ENV_WANTED.bok1c4.workers.dev/v1/health" ] || echo "BAD: curl url $url" >>"$STUB_STATE/calls"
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
  code=${STUB_UNAUTH:-401} body="{\"env\":\"$STUB_ENV\",\"error\":\"unauthorized\"}"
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
run() {
  case_name=$1
  local arg=$2
  shift 2
  rm -rf "$work/state" && mkdir "$work/state" && : >"$work/state/calls"
  status=0
  out=$(env -i PATH="$work/bin:$PATH" HOME="$work" STUB_STATE="$work/state" \
    STUB_TOKEN="$TOKEN" STUB_SECRET="$SECRET" STUB_OBJECTS="$objects" \
    STUB_HEAD=aaaa STUB_MAIN=aaaa STUB_ENV="$arg" STUB_ENV_WANTED="$arg" STUB_SCHEMA_NOW="$schema_now" "$@" \
    bash "$repo/platform/scripts/deploy-count-store.sh" "$arg" 2>&1) || status=$?
  calls=$(cat "$work/state/calls")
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
  expect_clean
done

# R-025: an answer from the other environment fails at once.
run r025_wrong_env dev "${keys[@]}" STUB_ENV=prod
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
  STUB_HEAD=aaaa STUB_MAIN=aaaa STUB_ENV=dev STUB_ENV_WANTED=dev STUB_SCHEMA_NOW="$schema_now" \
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
[ "$paths" = "platform/store platform/config platform/gateway platform/scripts/deploy-count-store.sh" ] || fail "paths: $paths"

if [ "$failures" -gt 0 ]; then
  echo "deploy-count-store: $failures failure(s)" >&2
  exit 1
fi
echo "deploy-count-store: all cases passed"
