#!/usr/bin/env bash
# The command of the release's keyed step (gate.yml, job `release`;
# release.yml; R-083, ADR-0010). It gives the release the telemetry header
# Grafana Cloud expects, as eval-step.sh does for an eval run, and then runs
# the project's release command:
#
#   bash platform/scripts/release-step.sh <project>
#
# The header is built from GRAFANA_INSTANCE_ID and the production write
# token, masked in GitHub's log before it exists anywhere else, and
# GRAFANA_OTLP_TOKEN is removed from the environment before the command
# runs, so the project's code sees the header (C-002) and not the raw token.
# Without the token or the instance ID no header is set and the release
# sends no telemetry; the release itself still runs.
set -euo pipefail

project=${1:?usage: release-step.sh <project>}

if [ -n "${GRAFANA_OTLP_TOKEN:-}" ] && [ -n "${GRAFANA_INSTANCE_ID:-}" ]; then
	basic=$(printf '%s:%s' "$GRAFANA_INSTANCE_ID" "$GRAFANA_OTLP_TOKEN" | base64 | tr -d '\n')
	echo "::add-mask::$basic"
	export OTEL_EXPORTER_OTLP_HEADERS="Authorization=Basic%20$basic"
else
	echo "release-step: no Grafana token or instance ID; the release sends no telemetry"
	unset OTEL_EXPORTER_OTLP_ENDPOINT
fi
unset GRAFANA_OTLP_TOKEN basic

exec platformctl run release "$project"
