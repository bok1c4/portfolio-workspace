# ADR-0003: Telemetry goes straight to the store, flushed at the end of each request

- Status: Proposed
- Date: 2026-12-03
- Related: R-007 to R-014, D-029, D-041

## Context

D-029 fixes Grafana Cloud fed by OpenTelemetry, "at request time only, so
services can sleep". Railway treats any outbound packet, telemetry
included, as activity that keeps a service awake, and puts a service to
sleep 5 to 10 minutes after the last one (Railway's documentation, read
2026-12-03). The OpenTelemetry SDK by default exports metrics on a timer
and batches traces and logs on timers. Grafana's documentation recommends
a collector (Alloy) for production and calls direct sending the option for
development and testing.

## Decision

Services send OTLP over HTTP directly to Grafana Cloud. The SDK's periodic
metric export and batching timers are not used; a request wrapper flushes
all three signals once at the end of the request, at the same time, with
retries off and one budget of 1 second, and drops what was not accepted.

## Alternatives considered

- **A collector on Railway.** It is an always-on, stateful-ish service,
  which D-041 forbids, and it would use the memory budget.
- **The SDK's defaults.** The metric timer alone would send a packet every
  minute and no service would ever sleep.
- **A collector elsewhere (for example on the laptop in stage 2).** D-029
  already plans Alloy on the cluster for stage 2; stage 1 has nowhere to
  run it.

## Consequences

- Services can sleep, which the whole Railway budget depends on.
- We go against Grafana's recommendation for production. Without a
  collector there is no retry buffer: telemetry of a request is lost if the
  store is unreachable at that moment (accepted by R-014).
- Every service holds a write-only token for the store.
- The behaviour is implemented once per language: Python and Go in this
  slice, TypeScript when a Vercel consumer needs it.
- Metrics arrive as one point per request, not at regular intervals;
  dashboards and later the incident agent must expect gaps while a service
  sleeps.
