# health, the health address the site checks (platform/cmd/health/; R-074).
#
# BUILD CONTEXT IS THE platform/ FOLDER, because health is inside platform's
# Go module and imports lib/go/telemetry:
#
#   docker build -f cmd/health/Dockerfile -t health platform/
#
# Built and pushed by the `images` workflow (R-076; cluster.yaml, `images`).

FROM golang:1.26-alpine AS build
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY lib ./lib
COPY cmd/health ./cmd/health
RUN CGO_ENABLED=0 GOOS=linux go build -trimpath -ldflags="-s -w" -o /out/health ./cmd/health

FROM gcr.io/distroless/static-debian12:nonroot
COPY --from=build /out/health /health
USER 65532:65532
EXPOSE 8080
ENTRYPOINT ["/health"]
