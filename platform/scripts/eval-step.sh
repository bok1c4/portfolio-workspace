#!/usr/bin/env bash
# The command of the gate's keyed eval step (gate.yml, job `evals`;
# OQ-072, OQ-077). It gives the eval run the telemetry header Grafana Cloud
# expects and then runs the project's eval command:
#
#   bash platform/scripts/eval-step.sh <project>
#
# Grafana's OTLP endpoint takes HTTP Basic authentication of the stack's
# instance ID and the write token (its "OpenTelemetry connection details"
# page). The environment holds the token as created (GRAFANA_OTLP_TOKEN), so
# the header is built here, from GRAFANA_INSTANCE_ID and that token:
#
#   OTEL_EXPORTER_OTLP_HEADERS=Authorization=Basic%20<base64 of id:token>
#
# The space is written %20, as OTEL_EXPORTER_OTLP_HEADERS asks; platform's
# helpers decode it. The derived value is masked in GitHub's log before it
# exists anywhere else, and GRAFANA_OTLP_TOKEN is removed from the
# environment before the command runs, so the project's code sees the
# header (C-002) and not the raw token. Without the token or the instance
# ID no header is set, and the run sends no telemetry.
set -euo pipefail

project=${1:?usage: eval-step.sh <project>}

if [ -n "${GRAFANA_OTLP_TOKEN:-}" ] && [ -n "${GRAFANA_INSTANCE_ID:-}" ]; then
	basic=$(printf '%s:%s' "$GRAFANA_INSTANCE_ID" "$GRAFANA_OTLP_TOKEN" | base64 | tr -d '\n')
	echo "::add-mask::$basic"
	export OTEL_EXPORTER_OTLP_HEADERS="Authorization=Basic%20$basic"
else
	echo "eval-step: no Grafana token or instance ID; the run sends no telemetry"
	unset OTEL_EXPORTER_OTLP_ENDPOINT
fi
unset GRAFANA_OTLP_TOKEN basic

exec platformctl run evals "$project"
