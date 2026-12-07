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
# The second part of T-01 (the dynamic route with a live request, embeddings,
# image input, a tool call and a JSON-schema answer per model) is the section
# "T-01, second part" below. The Railway checks of T-03 are in
# `confirm-railway.sh`, with their own job, and the usage figures of T-04
# in `confirm-usage.sh`.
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
# The fallback of config/models.yaml (owner, 2026-12-04, OQ-058). The free
# variant: an id without `:free` may be billed (OQ-058 (a)). It does not read
# images, so no image is sent to it below.
OPENROUTER_MODEL="${CONFIRM_OPENROUTER_MODEL:-recursive/flint-v1.1:free}"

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
last=$(mktemp) # the whole body of the latest answer, for the checks that read it
trap 'rm -f "$body" "$heads" "$last"' EXIT

# call NAME curl-args... : one request; prints status, time and a cut body.
call() {
  local name=$1
  shift
  local out
  out=$(curl -sS -o "$body" -D "$heads" -w '%{http_code} %{time_total}' --max-time 30 "$@" 2>&1) || out="curl-failed $out"
  printf '\n== %s\n   status and seconds: %s\n' "$name" "$out"
  # The gateway's own answer headers (which step answered, the log id). None
  # of them carries a key.
  cp "$body" "$last"
  grep -i '^cf-aig-' "$heads" | tr -d '\r' | cut -c1-160 | sed 's/^/   header: /'
  printf '   body: '
  # OpenRouter's error answers name the account's user id; it is not a key,
  # but it does not belong in a public log, so it is cut out before printing.
  tr -d '\n' <"$body" | sed -E 's/"user_id":"[^"]*"/"user_id":"(removed)"/g' | cut -c1-"${CUT:-400}"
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
echo "# T-01, second part: route, embeddings, images, tools, structured answers"

# The models of the map (D-043) and the fallback (D-052). The Workers AI ids
# are written from the decision's names and are themselves unconfirmed: a 4xx
# on one of them is a finding. Each can be overridden from the environment.
M_SIMPLE="${CONFIRM_MODEL_SIMPLE:-@cf/ibm-granite/granite-4.0-h-micro}"
M_MEDIUM="${CONFIRM_MODEL_MEDIUM:-@cf/google/gemma-4-26b-a4b-it}"
M_HARD="${CONFIRM_MODEL_HARD:-@cf/openai/gpt-oss-120b}"
M_EMBED="${CONFIRM_MODEL_EMBED:-@cf/baai/bge-m3}"

compat() { # compat NAME JSON-BODY [extra curl args]
  local name=$1 data=$2
  shift 2
  call "$name" "$GW/compat/chat/completions" \
    -H "cf-aig-authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
    -H "Content-Type: application/json" -d "$data" "$@"
}

# A token's identifier (R-039, OQ-054b): the account-owned form of the check,
# beside the user form above.
call "token verify, account form, CLOUDFLARE_GATEWAY_TOKEN" \
  "$CF_API/accounts/$ACCOUNT/tokens/verify" \
  -H "Authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN"

# The names Workers AI lists for the models of the map. May be refused: the
# edit token may hold no Workers AI read permission.
for word in granite gemma gpt-oss bge-m3; do
  call "Workers AI model search: $word" \
    "$CF_API/accounts/$ACCOUNT/ai/models/search?search=$word&per_page=20" \
    -H "Authorization: Bearer $CLOUDFLARE_EDIT_TOKEN"
  jq -r '.result[]?.name' "$last" 2>/dev/null | sed 's/^/   model: /'
done

# The dynamic routes of the development gateway. Cloudflare's pages name no
# address for them; this one was a guess that answered.
CUT=3000 call "dynamic routes of $GATEWAY (address is a guess)" \
  "$CF_API/accounts/$ACCOUNT/ai-gateway/gateways/$GATEWAY/routes" \
  -H "Authorization: Bearer $CLOUDFLARE_EDIT_TOKEN"
# Seen on 2026-12-04: the address answers, with the routes under `data.routes`.
routes=$(jq -r '.data.routes[]?.name // empty' "$last" 2>/dev/null | head -5)
route_ids=$(jq -r '.data.routes[]?.id // empty' "$last" 2>/dev/null | head -5)
for rid in $route_ids; do
  # What the route holds (its elements and conditions). The address is a guess.
  CUT=4000 call "dynamic route $rid (address is a guess)" \
    "$CF_API/accounts/$ACCOUNT/ai-gateway/gateways/$GATEWAY/routes/$rid" \
    -H "Authorization: Bearer $CLOUDFLARE_EDIT_TOKEN"
done
[ -n "${CONFIRM_ROUTE:-}" ] && routes="$CONFIRM_ROUTE"
if [ -z "$routes" ]; then
  echo "   no route name found; name one in CONFIRM_ROUTE to call it"
fi
for route in $routes; do
  for label in simple medium hard; do
    compat "route dynamic/$route with label $label" \
      "$(jq -cn --arg m "dynamic/$route" '{model:$m,messages:[{role:"user",content:"Reply with the single word: ok"}],max_tokens:8}')" \
      -H "cf-aig-metadata: {\"label\":\"$label\",\"tier\":\"primary\",\"fallback_allowed\":true,\"image\":false}"
  done
  compat "route dynamic/$route with no metadata" \
    "$(jq -cn --arg m "dynamic/$route" '{model:$m,messages:[{role:"user",content:"Reply with the single word: ok"}],max_tokens:8}')"
done

# Embeddings (R-024): three forms, to learn which the gateway takes.
embed_body=$(jq -cn --arg m "workers-ai/$M_EMBED" '{model:$m,input:["one short text","another"]}')
call "embeddings by the gateway's compat address" "$GW/compat/embeddings" \
  -H "cf-aig-authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "Content-Type: application/json" -d "$embed_body"
jq -c '{model, usage, vectors: (.data|length?), dims: (.data[0].embedding|length?)}' "$last" 2>/dev/null | sed 's/^/   shape: /'
call "embeddings by the REST API, gateway named in cf-aig-gateway-id" \
  "$CF_API/accounts/$ACCOUNT/ai/v1/embeddings" \
  -H "Authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "cf-aig-gateway-id: $GATEWAY" \
  -H "Content-Type: application/json" \
  -d "$(jq -cn --arg m "$M_EMBED" '{model:$m,input:["one short text","another"]}')"
jq -c '{model, usage, vectors: (.data|length?), dims: (.data[0].embedding|length?)}' "$last" 2>/dev/null | sed 's/^/   shape: /'
call "embeddings by the gateway's provider address" "$GW/workers-ai/$M_EMBED" \
  -H "cf-aig-authorization: Bearer $CLOUDFLARE_GATEWAY_TOKEN" \
  -H "Content-Type: application/json" -d '{"text":["one short text","another"]}'

# One call per model of the map and the fallback: plain, with a tool offered,
# and with a JSON-schema answer requested (owner, OQ-052 (c)).
tool='[{"type":"function","function":{"name":"get_weather","description":"Weather for a city","parameters":{"type":"object","properties":{"city":{"type":"string"}},"required":["city"]}}}]'
schema='{"type":"json_schema","json_schema":{"name":"answer","schema":{"type":"object","properties":{"city":{"type":"string"}},"required":["city"]}}}'
for model in "workers-ai/$M_SIMPLE" "workers-ai/$M_MEDIUM" "workers-ai/$M_HARD" "openrouter/$OPENROUTER_MODEL"; do
  compat "plain call, $model" \
    "$(jq -cn --arg m "$model" '{model:$m,messages:[{role:"user",content:"Reply with the single word: ok"}],max_tokens:64}')"
  jq -c '{model, finish: .choices[0].finish_reason, usage}' "$last" 2>/dev/null | sed 's/^/   shape: /'
  compat "tool offered, $model" \
    "$(jq -cn --arg m "$model" --argjson t "$tool" '{model:$m,messages:[{role:"user",content:"What is the weather in Paris? Use the tool."}],tools:$t,max_tokens:128}')"
  jq -c '{finish: .choices[0].finish_reason, tool_calls: .choices[0].message.tool_calls}' "$last" 2>/dev/null | sed 's/^/   shape: /'
  compat "JSON-schema answer, $model" \
    "$(jq -cn --arg m "$model" --argjson f "$schema" '{model:$m,messages:[{role:"user",content:"Name the capital of France as JSON."}],response_format:$f,max_tokens:128}')"
  jq -c '{finish: .choices[0].finish_reason, content: .choices[0].message.content}' "$last" 2>/dev/null | sed 's/^/   shape: /'
done

# An image (R-055): a 16x16 red PNG, sent to the model the map marks as
# reading images only. The fallback does not read images and a request with
# an image has no fallback (S-9, approved 2026-12-04; OQ-058), so none is sent
# to it. The first run sent 1x1 and Workers AI refused it: an image must be at
# least 10 pixels each way.
png="data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAABAAAAAQCAIAAACQkWg2AAAAFklEQVR42mP4z8BAEmIY1TCqYfhqAACQ+f8B8u7oVwAAAABJRU5ErkJggg=="
for model in "workers-ai/$M_MEDIUM"; do
  compat "image input, $model" \
    "$(jq -cn --arg m "$model" --arg u "$png" '{model:$m,messages:[{role:"user",content:[{type:"text",text:"What colour is this image? One word."},{type:"image_url",image_url:{url:$u}}]}],max_tokens:256}')"
  jq -c '{finish: .choices[0].finish_reason, content: .choices[0].message.content, usage}' "$last" 2>/dev/null | sed 's/^/   shape: /' 
done

# Other free OpenRouter models (OQ-058): which of them the account's privacy
# settings let through (no endpoint that trains on request data, R-045), and
# what each can do. One plain call each; only a model that answers gets the
# tool, JSON-schema and image calls. Google's free models are left out
# (R-044, D-051), and nvidia's and liquid's (blocked for training, SQ-009).
# Only ids ending in `:free` are called, so nothing here can be billed.
CANDIDATES="${CONFIRM_OPENROUTER_CANDIDATES:-baidu/ernie-5.5-flash-preview:free recursive/flint-v1.1:free scaledown/toolcall:free respan/span-01-lite:free}"
if [ "${CONFIRM_PROBE_FREE:-false}" = true ]; then
  echo
  echo "# OQ-058: other free OpenRouter models"
  for candidate in $CANDIDATES; do
    case $candidate in
    *:free) ;;
    *)
      echo "   skipped $candidate: its id does not end in :free"
      continue
      ;;
    esac
    compat "free candidate, plain call, $candidate" \
      "$(jq -cn --arg m "openrouter/$candidate" '{model:$m,messages:[{role:"user",content:"Reply with the single word: ok"}],max_tokens:256}')"
    jq -c '{model, provider, finish: .choices[0].finish_reason, content: .choices[0].message.content, usage}' "$last" 2>/dev/null | sed 's/^/   shape: /'
    jq -e '.choices[0].message' "$last" >/dev/null 2>&1 || continue
    compat "free candidate, tool offered, $candidate" \
      "$(jq -cn --arg m "openrouter/$candidate" --argjson t "$tool" '{model:$m,messages:[{role:"user",content:"What is the weather in Paris? Use the tool."}],tools:$t,max_tokens:256}')"
    jq -c '{finish: .choices[0].finish_reason, tool_calls: .choices[0].message.tool_calls}' "$last" 2>/dev/null | sed 's/^/   shape: /'
    compat "free candidate, JSON-schema answer, $candidate" \
      "$(jq -cn --arg m "openrouter/$candidate" --argjson f "$schema" '{model:$m,messages:[{role:"user",content:"Name the capital of France as JSON."}],response_format:$f,max_tokens:256}')"
    jq -c '{finish: .choices[0].finish_reason, content: .choices[0].message.content}' "$last" 2>/dev/null | sed 's/^/   shape: /'
    compat "free candidate, image input, $candidate" \
      "$(jq -cn --arg m "openrouter/$candidate" --arg u "$png" '{model:$m,messages:[{role:"user",content:[{type:"text",text:"What colour is this image? One word."},{type:"image_url",image_url:{url:$u}}]}],max_tokens:256}')"
    jq -c '{finish: .choices[0].finish_reason, content: .choices[0].message.content}' "$last" 2>/dev/null | sed 's/^/   shape: /'
  done
fi

# OQ-078: reasoning and a 400-token answer. The medium model and the
# fallback spent a short output limit on reasoning and answered empty or cut
# off (confirm run 47765919348; ask-boris's eval run 2). Each call asks for a
# JSON object of about the size of ask-boris's answer, with max_tokens 400
# (its R-021), as is and with each way of turning reasoning off: Workers AI's
# `chat_template_kwargs.enable_thinking` (the model page's schema; default
# true) and OpenRouter's `reasoning` object (`effort: "none"`, `enabled:
# false`). Every model of the map gets the switch, to see that it is harmless
# where it means nothing, and the route is called with it to see that the
# gateway passes it on. 12 calls, under 100 Workers AI units and 3
# OpenRouter requests; nothing here can be billed (`:free` ids only).
if [ "${CONFIRM_REASONING:-false}" = true ]; then
  echo
  echo "# OQ-078: reasoning and a 400-token answer"
  r_route="${CONFIRM_ROUTE:-portfolio}"
  r_prompt='Answer as a JSON object with the keys "answer" (two or three sentences: why is the sky blue?) and "sources" (an empty list). Return only the JSON object.'
  r_off='{"enable_thinking":false}'
  # body MODEL [EXTRA-JSON]: the request, with the extra fields merged in.
  r_body() {
    jq -cn --arg m "$1" --arg p "$r_prompt" --argjson x "${2:-{\}}" \
      '{model:$m,messages:[{role:"user",content:$p}],response_format:{type:"json_object"},max_tokens:400} + $x'
  }
  # What came back: why it ended, the tokens, how much reasoning was
  # returned, whether the content parses as JSON, and its first 160 characters.
  r_shape() {
    jq -c '{model, finish: .choices[0].finish_reason, usage,
      reasoning_chars: ((.choices[0].message.reasoning_content // .choices[0].message.reasoning // "") | length),
      content_is_json: ((.choices[0].message.content // "") | (try (fromjson | type == "object") catch false)),
      content: ((.choices[0].message.content // "") | .[0:160])}' "$last" 2>/dev/null | sed 's/^/   shape: /'
  }
  for model in "workers-ai/$M_MEDIUM" "workers-ai/$M_SIMPLE" "workers-ai/$M_HARD"; do
    compat "reasoning as is, 400 tokens, $model" "$(r_body "$model")"
    r_shape
    compat "enable_thinking false, 400 tokens, $model" \
      "$(r_body "$model" "{\"chat_template_kwargs\":$r_off}")"
    r_shape
  done
  # Run 47769283061 (2026-12-07) showed that flint refuses any `reasoning`
  # switch ("Reasoning is mandatory for this endpoint and cannot be
  # disabled", HTTP 400) and answers a whole JSON object at 400 tokens as is,
  # and that gemma's switch passes the route. So the library would send only
  # `chat_template_kwargs`, and the route sends the fallback the same body:
  # flint must take it. Each call below is that body.
  r_kwargs="{\"chat_template_kwargs\":$r_off}"
  compat "enable_thinking false alone, 400 tokens, fallback" \
    "$(r_body "openrouter/$OPENROUTER_MODEL" "$r_kwargs")"
  r_shape
  # Through the route, as the library would call it, for each label and the
  # fallback tier: the gateway passes the field on, and every model it picks
  # answers whole.
  for label in simple medium hard; do
    compat "route dynamic/$r_route, label $label, tier primary, enable_thinking false" \
      "$(r_body "dynamic/$r_route" "$r_kwargs")" \
      -H "cf-aig-metadata: {\"label\":\"$label\",\"tier\":\"primary\",\"fallback_allowed\":true,\"image\":false}"
    r_shape
  done
  compat "route dynamic/$r_route, label medium, tier fallback, enable_thinking false" \
    "$(r_body "dynamic/$r_route" "$r_kwargs")" \
    -H "cf-aig-metadata: {\"label\":\"medium\",\"tier\":\"fallback\",\"fallback_allowed\":true,\"image\":false}"
  r_shape
  # The fallback at a small limit, as is: does its mandatory reasoning leave
  # room for a short answer (the plain call of run 47765919348 had 64)?
  compat "fallback as is, 64 tokens" \
    "$(r_body "openrouter/$OPENROUTER_MODEL" '{"max_tokens":64}')"
  r_shape
fi

# A model that does not exist: what a fault looks like, beside the 410 of a
# retired model.
compat "a model name that does not exist" \
  '{"model":"workers-ai/@cf/none/no-such-model","messages":[{"role":"user","content":"ok"}],"max_tokens":8}'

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
