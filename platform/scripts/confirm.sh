#!/usr/bin/env bash
# Confirmation checks against the real providers, development keys only
# (design tasks T-01, T-02 and T-04, first part; SPEC R-015, R-017, R-022,
# R-039, R-056; OPEN_QUESTIONS OQ-027, OQ-040).
#
# This is fact-finding, not a test suite: each check sends one small request
# and prints what came back. A check that gets an unexpected answer is a
# finding to write into OPEN_QUESTIONS.md, so the script exits 0 unless a key
# is missing or a tool is not installed.
#
# It never prints a key. Response bodies are cut to 400 characters; none of
# the endpoints called here returns a key value.
#
# Not covered yet: the dynamic route (none is applied; T-16), embeddings and
# image input, the Railway checks of T-03, and the usage figures of T-04.
set -u

ACCOUNT="45269997070c24d696e17209fea4b432"
GATEWAY="portfolio-dev"
D1_DEV="124f9074-b723-4e12-b385-bb22c9abfa06"
D1_PROD="f403a3d3-ea8a-425e-9cd5-57f9ec19a45e"
GRAFANA_INSTANCE="1950583"
OTLP="https://otlp-gateway-prod-eu-central-0.grafana.net/otlp"
# The second run found `@cf/meta/llama-3.1-8b-instruct` retired on the chat
# completions address (HTTP 410). The default is the model Cloudflare's own
# page uses in its example; the workflow can name another.
WORKERS_MODEL="${CONFIRM_WORKERS_MODEL:-@cf/meta/llama-3.3-70b-instruct-fp8-fast}"
OPENROUTER_MODEL="${CONFIRM_OPENROUTER_MODEL:-particle-ai/particle-1}"

CF_API="https://api.cloudflare.com/client/v4"
GW="https://gateway.ai.cloudflare.com/v1/$ACCOUNT/$GATEWAY"

for tool in curl jq; do
  command -v "$tool" >/dev/null || { echo "confirm: $tool is not installed" >&2; exit 2; }
done
missing=0
for name in CLOUDFLARE_GATEWAY_TOKEN CLOUDFLARE_D1_TOKEN CLOUDFLARE_EDIT_TOKEN GRAFANA_OTLP_TOKEN; do
  if [ -z "${!name:-}" ]; then
    echo "confirm: $name is not set" >&2
    missing=1
  fi
done
[ "$missing" = 0 ] || exit 2

body=$(mktemp)
heads=$(mktemp)
trap 'rm -f "$body" "$heads"' EXIT

# call NAME curl-args... : one request; prints status, time and a cut body.
call() {
  local name=$1
  shift
  local out
  out=$(curl -sS -o "$body" -D "$heads" -w '%{http_code} %{time_total}' --max-time 30 "$@" 2>&1) || out="curl-failed $out"
  printf '\n== %s\n   status and seconds: %s\n' "$name" "$out"
  # The gateway's own answer headers (which step answered, the log id). None
  # of them carries a key.
  grep -i '^cf-aig-' "$heads" | tr -d '\r' | cut -c1-160 | sed 's/^/   header: /'
  printf '   body: '
  tr -d '\n' <"$body" | cut -c1-400
  printf '\n'
  : >"$body"
  : >"$heads"
}

chat='{"messages":[{"role":"user","content":"Reply with the single word: ok"}],"max_tokens":8}'

echo "# T-01: gateway"

for name in CLOUDFLARE_GATEWAY_TOKEN CLOUDFLARE_D1_TOKEN CLOUDFLARE_EDIT_TOKEN; do
  # The answer carries the token's id, which is not secret: a lookup of a
  # key's identifier (R-039).
  call "token verify, $name" "$CF_API/user/tokens/verify" \
    -H "Authorization: Bearer ${!name}"
done

call "Workers AI through the gateway, Run token in both headers" \
  "$GW/workers-ai/$WORKERS_MODEL" \
  -H "cf-aig-authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "Authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "Content-Type: application/json" -d "$chat"

call "Workers AI through the gateway, gateway header only" \
  "$GW/workers-ai/$WORKERS_MODEL" \
  -H "cf-aig-authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "Content-Type: application/json" -d "$chat"

# The first run got 401 on the two calls above (OQ-045). Cloudflare's pages,
# read on 2026-12-03, give two other forms: its REST API with the gateway
# named in a header, and the gateway's OpenAI-compatible address with the
# provider named in the model.
rest_chat="{\"model\":\"$WORKERS_MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"Reply with the single word: ok\"}],\"max_tokens\":8}"
compat_chat="{\"model\":\"workers-ai/$WORKERS_MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"Reply with the single word: ok\"}],\"max_tokens\":8}"

call "Workers AI by the REST API, gateway named in cf-aig-gateway-id" \
  "$CF_API/accounts/$ACCOUNT/ai/v1/chat/completions" \
  -H "Authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "cf-aig-gateway-id: $GATEWAY" \
  -H "Content-Type: application/json" -d "$rest_chat"

call "Workers AI by the REST API, no gateway named" \
  "$CF_API/accounts/$ACCOUNT/ai/v1/chat/completions" \
  -H "Authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "Content-Type: application/json" -d "$rest_chat"

call "Workers AI by the gateway's compat address, token in both headers" \
  "$GW/compat/chat/completions" \
  -H "cf-aig-authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "Authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "Content-Type: application/json" -d "$compat_chat"

call "Workers AI by the gateway's compat address, gateway header only" \
  "$GW/compat/chat/completions" \
  -H "cf-aig-authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "Content-Type: application/json" -d "$compat_chat"

call "OpenRouter by the gateway's compat address, stored key" \
  "$GW/compat/chat/completions" \
  -H "cf-aig-authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"model\":\"openrouter/$OPENROUTER_MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"Reply with the single word: ok\"}],\"max_tokens\":8}"

call "Workers AI through the gateway, no token (must be refused)" \
  "$GW/workers-ai/$WORKERS_MODEL" \
  -H "Content-Type: application/json" -d "$chat"

call "Workers AI directly, not through the gateway, Run token (OQ-027c)" \
  "$CF_API/accounts/$ACCOUNT/ai/run/$WORKERS_MODEL" \
  -H "Authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "Content-Type: application/json" -d "$chat"

call "OpenRouter through the gateway with the stored key ($OPENROUTER_MODEL)" \
  "$GW/openrouter/v1/chat/completions" \
  -H "cf-aig-authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "Content-Type: application/json" \
  -d "{\"model\":\"$OPENROUTER_MODEL\",\"messages\":[{\"role\":\"user\",\"content\":\"Reply with the single word: ok\"}],\"max_tokens\":8}"

call "gateway settings read with the edit token (logging, authentication)" \
  "$CF_API/accounts/$ACCOUNT/ai-gateway/gateways/$GATEWAY" \
  -H "Authorization: Bearer $CLOUDFLARE_EDIT_TOKEN"

echo
echo "# T-02: count store (D1 over the REST API)"

d1() { # d1 NAME DATABASE TOKEN SQL
  call "$1" "$CF_API/accounts/$ACCOUNT/d1/database/$2/query" \
    -H "Authorization: Bearer $3" -H "Content-Type: application/json" \
    -d "$(jq -cn --arg sql "$4" '{sql:$sql}')"
}

d1 "select 1 on counts-dev" "$D1_DEV" "$CLOUDFLARE_D1_TOKEN" "select 1 as one"
d1 "create the scratch table" "$D1_DEV" "$CLOUDFLARE_D1_TOKEN" \
  "create table if not exists confirm_scratch (k text primary key, n integer not null)"
d1 "start the scratch counter at 0" "$D1_DEV" "$CLOUDFLARE_D1_TOKEN" \
  "insert into confirm_scratch (k, n) values ('c', 0) on conflict (k) do update set n = 0"
# The conditional add in one statement (R-022): adds only while under 2, and
# says through `returning` whether it did. Sent three times: two rows back,
# then none.
for i in 1 2 3; do
  d1 "conditional add, attempt $i of 3 (limit 2)" "$D1_DEV" "$CLOUDFLARE_D1_TOKEN" \
    "update confirm_scratch set n = n + 1 where k = 'c' and n < 2 returning n"
done
d1 "drop the scratch table" "$D1_DEV" "$CLOUDFLARE_D1_TOKEN" "drop table confirm_scratch"
# Scope: nothing is written or read, the statement touches no table.
d1 "select 1 on counts-prod with the DEVELOPMENT token (scope)" "$D1_PROD" \
  "$CLOUDFLARE_D1_TOKEN" "select 1 as one"
d1 "select 1 on counts-dev with the gateway Run token (must be refused)" "$D1_DEV" \
  "$CLOUDFLARE_GATEWAY_TOKEN" "select 1 as one"

echo
echo "# T-04 and OQ-040: telemetry to Grafana Cloud"

now=$(date +%s)
start=$((now - 60))
metric() { # metric TEMPORALITY : one OTLP/JSON sum, 1 = delta, 2 = cumulative
  jq -cn --arg s "${start}000000000" --arg t "${now}000000000" --argjson temp "$1" '{
    resourceMetrics: [{
      resource: {attributes: [
        {key: "service.name", value: {stringValue: "platform-confirm"}},
        {key: "deployment.environment.name", value: {stringValue: "development"}}]},
      scopeMetrics: [{
        scope: {name: "platform.confirm"},
        metrics: [{
          name: (if $temp == 1 then "confirm_delta_total" else "confirm_cumulative_total" end),
          sum: {aggregationTemporality: $temp, isMonotonic: true,
            dataPoints: [{asInt: "1", startTimeUnixNano: $s, timeUnixNano: $t}]}}]}]}]}'
}
auth=$(printf '%s:%s' "$GRAFANA_INSTANCE" "$GRAFANA_OTLP_TOKEN" | base64 | tr -d '\n')

call "metrics, delta temporality (what the helpers send)" "$OTLP/v1/metrics" \
  -H "Authorization: Basic $auth" -H "Content-Type: application/json" -d "$(metric 1)"
call "metrics, cumulative temporality (for comparison)" "$OTLP/v1/metrics" \
  -H "Authorization: Basic $auth" -H "Content-Type: application/json" -d "$(metric 2)"
call "metrics with no token (must be refused)" "$OTLP/v1/metrics" \
  -H "Content-Type: application/json" -d "$(metric 1)"

echo
echo "confirm: done. Write the findings into platform/OPEN_QUESTIONS.md."
