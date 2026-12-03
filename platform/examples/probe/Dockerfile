# The probe, platform's sample service (platform/examples/probe/).
#
# BUILD CONTEXT IS THE platform/ FOLDER, not this one, because the probe is
# inside platform's Go module and imports lib/go/telemetry:
#
#   docker build -f examples/probe/Dockerfile -t probe platform/
#   (or, from inside platform/:  docker build -f examples/probe/Dockerfile -t probe .)
#
# On Railway the service's root directory is platform/ and its Dockerfile path
# is examples/probe/Dockerfile (set by the owner; see `platformctl railway plan`).

FROM golang:1.26-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY lib ./lib
COPY examples/probe ./examples/probe
# A static binary: no C library, so it runs in the minimal image below.
RUN CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags="-s -w" -o /out/probe ./examples/probe

# distroless "static" holds CA certificates (the telemetry store is reached
# over HTTPS) and nothing else; its "nonroot" tag runs as user 65532.
FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/probe /probe
USER 65532:65532
# The port is only a default: the probe listens on the PORT variable.
EXPOSE 8080
ENTRYPOINT ["/probe"]
