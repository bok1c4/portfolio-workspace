# probe

Platform's own sample service. It exists to be the first real thing the
platform deploys and measures: a tiny HTTP server that uses the telemetry
helper the way every project's service will, and that does nothing while no
request arrives, so a Railway service built from it can sleep (R-013, R-026).

- `GET /healthz` answers `ok`.
- `GET /` answers JSON with the service name and the number of requests
  handled since the process started.
- `PORT` sets the port (default 8080).
- Telemetry goes to the store named by `OTEL_EXPORTER_OTLP_ENDPOINT` (and
  `OTEL_EXPORTER_OTLP_HEADERS`) only when a request has been handled. With
  neither set, nothing is sent and the probe works the same.
- On SIGTERM or SIGINT it stops accepting requests, finishes the ones in
  flight, sends the last request's telemetry and exits.

It needs no key. Its description is `platform/platform.yaml`.

Run it here: `go run ./examples/probe` from `platform/`.
Build the image: see the comment at the top of `Dockerfile` (the build context
is `platform/`).

Deployed on Railway since 2026-12-04, set as `platformctl railway plan`
prints, in the region EU West: `https://probe-production-f23fc0bd.up.railway.app`
(`platform/OPEN_QUESTIONS.md`, OQ-063).

On the stage 2 cluster since 2026-12-10, at `https://probe.bok1c4.com`
(`apps/probe/`, R-076); its image is built by the `images` workflow.
