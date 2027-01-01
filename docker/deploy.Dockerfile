# syntax=docker/dockerfile:1.7
FROM golang:1.27.5-bookworm AS builder
ARG TARGETOS=linux
ARG TARGETARCH=amd64
ARG VERSION=unknown
ARG REVISION=unknown
ARG BUILD_HOST_KERNEL=unknown
ARG BUILD_TOOLCHAIN=unknown
ARG BUILDHOST=unknown
ARG BUILT_AT=unknown
WORKDIR /src
COPY go.mod ./
COPY cmd/deploy-theme ./cmd/deploy-theme
RUN CGO_ENABLED=0 GOOS=${TARGETOS} GOARCH=${TARGETARCH} \
    go build -trimpath -ldflags="-s -w \
      -X main.buildHostKernel=${BUILD_HOST_KERNEL} \
      -X main.buildToolchain=${BUILD_TOOLCHAIN} \
      -X main.buildHost=${BUILDHOST} \
      -X main.buildVersion=${VERSION} \
      -X main.buildRevision=${REVISION} \
      -X main.buildTime=${BUILT_AT}" -o /out/deploy-theme ./cmd/deploy-theme

FROM scratch
ARG VERSION=unknown
ARG REVISION=unknown
ARG BUILD_HOST_KERNEL=unknown
ARG BUILD_TOOLCHAIN=unknown
ARG BUILDHOST=unknown
ARG BUILT_AT=unknown
LABEL org.opencontainers.image.title="SeasonalForge theme installer" \
      org.opencontainers.image.description="One-shot installer for the SeasonalForge Forgejo customization" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${REVISION}" \
      org.opencontainers.image.created="${BUILT_AT}" \
      org.opencontainers.image.build-host="${BUILDHOST}" \
      org.opencontainers.image.build-host-kernel="${BUILD_HOST_KERNEL}" \
      org.opencontainers.image.build-toolchain="${BUILD_TOOLCHAIN}" \
      org.opencontainers.image.licenses="AGPL-3.0-only"
COPY --from=builder /out/deploy-theme /deploy-theme
COPY custom /payload
COPY dist/deploy-manifest.json /payload/manifest.json
COPY LICENSE /licenses/LICENSE
COPY LICENSES /licenses
USER 65532:65532
ENTRYPOINT ["/deploy-theme"]
CMD ["install", "--target", "/target", "--state", "/state"]
