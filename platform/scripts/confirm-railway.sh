#!/usr/bin/env bash
# What Railway's API lets a key read (design task T-03; SPEC R-026, R-027,
# R-031, R-052; OPEN_QUESTIONS OQ-033, OQ-063).
#
# Fact-finding, not a test suite: each check sends one read-only GraphQL
# query and prints what came back, so `platformctl railway verify` (T-18)
# can be built on what is seen. It changes nothing on Railway: every request
# is a `query`, never a `mutation`.
#
# Railway's schema can be read without a key, and on 2026-12-05 it listed
# every field asked for below. What is not known until this runs is whether
# the key the repository holds may read them.
#
# The log is public, so:
#   - the key reaches curl through a header file only this user can read,
#     never through a command line or a printed line;
#   - no query selects a name, an email address, a billing address, a payment
#     method or a token value;
#   - the workspace's id, read on the way, is replaced before printing;
#   - each answer is cut to 700 characters.
set -u

API="https://backboard.railway.com/graphql/v2"
PROJECT="681ad1d9-6525-427b-af28-e371ef7ade2d"
ENVIRONMENT="92436f94-1411-4a12-b175-8fe06339449b"
SERVICE="f24683ee-16a6-4b2d-9ce2-3e8c0d7fc54c"

for tool in curl jq; do
  command -v "$tool" >/dev/null || { echo "confirm-railway: $tool is not installed" >&2; exit 2; }
done
if [ -z "${RAILWAY_API_TOKEN:-}" ]; then
  echo "confirm-railway: RAILWAY_API_TOKEN is not set" >&2
  exit 2
fi

umask 077
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
printf 'Authorization: Bearer %s\n' "$RAILWAY_API_TOKEN" >"$work/bearer"
printf 'Project-Access-Token: %s\n' "$RAILWAY_API_TOKEN" >"$work/project"
auth="$work/bearer"
workspace=""

# ask NAME QUERY : one query; prints status, seconds and a cut answer. The
# whole answer stays in $work/last for the checks that read it.
ask() {
  local name=$1 query=$2 out
  jq -n --arg q "$query" '{query: $q}' >"$work/request"
  out=$(curl -sS -o "$work/last" -w '%{http_code} %{time_total}' --max-time 30 \
    "$API" -H "@$auth" -H 'Content-Type: application/json' \
    --data-binary "@$work/request" 2>&1) || out="curl-failed $out"
  printf '\n== %s\n   status and seconds: %s\n   answer: ' "$name" "$out"
  if [ -n "$workspace" ]; then
    tr -d '\n' <"$work/last" | sed "s/$workspace/(workspace)/g" | cut -c1-700
  else
    tr -d '\n' <"$work/last" | cut -c1-700
  fi
  printf '\n'
}

echo "# T-03: which kind of key this is"

# An account or workspace key is sent as a bearer token; a project key in its
# own header. `__typename` alone: it shows the key is accepted and prints
# nothing about the person.
ask "bearer: me" '{ me { __typename } }'
ask "bearer: apiToken" '{ apiToken { workspaces { __typename } } }'
auth="$work/project"
ask "project header: projectToken" '{ projectToken { projectId environmentId } }'
if jq -e '.data.projectToken.projectId' "$work/last" >/dev/null 2>&1; then
  echo "   the key is a project key; the checks below use its header"
else
  auth="$work/bearer"
  echo "   the checks below send the key as a bearer token"
fi

echo
echo "# T-03: the service's settings (R-026, R-031)"

ask "serviceInstance: sleeping, watch paths, root folder, builder, region" \
  "{ serviceInstance(environmentId: \"$ENVIRONMENT\", serviceId: \"$SERVICE\") { serviceName sleepApplication watchPatterns rootDirectory builder dockerfilePath railwayConfigFile region numReplicas healthcheckPath restartPolicyType source { repo image } } }"

ask "serviceInstanceLimits: the service's memory and CPU limit" \
  "{ serviceInstanceLimits(environmentId: \"$ENVIRONMENT\", serviceId: \"$SERVICE\") }"

ask "deployment triggers: branch and Wait for CI (checkSuites)" \
  "{ environment(id: \"$ENVIRONMENT\") { deploymentTriggers { edges { node { branch repository provider checkSuites validCheckSuites serviceId } } } } }"

echo
echo "# T-03: volumes and services of the project (R-031)"

ask "project: services and volumes" \
  "{ project(id: \"$PROJECT\") { isPublic prDeploys subscriptionType services { edges { node { id } } } volumes { edges { node { id } } } } }"

ask "environment: volume instances" \
  "{ environment(id: \"$ENVIRONMENT\") { volumeInstances { edges { node { id mountPath sizeMB serviceId } } } } }"

echo
echo "# T-03: the usage alert and the hard limit (R-027, R-052)"

# The limits hang off the workspace's customer. The workspace's id is read
# here and kept out of the log.
jq -n --arg q "{ project(id: \"$PROJECT\") { workspaceId } }" '{query: $q}' >"$work/request"
curl -sS -o "$work/last" --max-time 30 "$API" -H "@$auth" \
  -H 'Content-Type: application/json' --data-binary "@$work/request" 2>/dev/null
workspace=$(jq -r '.data.project.workspaceId // empty' "$work/last" 2>/dev/null)
case $workspace in
  *[!A-Za-z0-9-]*) workspace="" ;;
esac
if [ -z "$workspace" ]; then
  echo
  echo "== workspace id: the key could not read it; the limit checks are skipped"
else
  echo
  echo "== workspace id: read (not printed)"
  ask "usage limits: alert (softLimit) and hard limit" \
    "{ workspace(workspaceId: \"$workspace\") { customer { state isTrialing currentUsage usageLimit { softLimit hardLimit isOverLimit agentSoftLimitCents agentHardLimitCents } } } }"
  ask "workspace: plan and plan limits" \
    "{ workspace(workspaceId: \"$workspace\") { plan subscriptionPlanLimit projectCount } }"
fi

echo
echo "# T-03: usage figures (R-052, G-6)"

ask "estimatedUsage for the project, this billing period" \
  "{ estimatedUsage(projectId: \"$PROJECT\", measurements: [CPU_USAGE, MEMORY_USAGE_GB, NETWORK_TX_GB, DISK_USAGE_GB]) { measurement estimatedValue } }"

ask "usage for the project so far, by service" \
  "{ usage(projectId: \"$PROJECT\", measurements: [CPU_USAGE, MEMORY_USAGE_GB, NETWORK_TX_GB], groupBy: [SERVICE_ID]) { measurement value tags { serviceId } } }"

since=$(date -u -d '1 hour ago' +%Y-%m-%dT%H:%M:%SZ)
ask "metrics: the service's memory in the last hour" \
  "{ metrics(projectId: \"$PROJECT\", serviceId: \"$SERVICE\", environmentId: \"$ENVIRONMENT\", startDate: \"$since\", sampleRateSeconds: 600, measurements: [MEMORY_USAGE_GB, MEMORY_LIMIT_GB, CPU_LIMIT]) { measurement values { ts value } } }"

echo
echo "# T-03: the latest deployment, as the API shows it"

ask "deployments of the service" \
  "{ deployments(first: 2, input: { projectId: \"$PROJECT\", environmentId: \"$ENVIRONMENT\", serviceId: \"$SERVICE\" }) { edges { node { id status createdAt deploymentStopped } } } }"

echo
echo "confirm-railway: done"
exit 0
