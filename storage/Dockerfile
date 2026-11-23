FROM golang:1.24-bookworm AS build
ENV CGO_ENABLED=0 GOTOOLCHAIN=auto GOBIN=/out
RUN go install -trimpath github.com/minio/minio@RELEASE.2025-10-15T17-29-55Z

FROM alpine:3.23
COPY --from=build /out/minio /usr/local/bin/minio
RUN addgroup -S minio && adduser -S -G minio -h /data minio && chown minio:minio /data
USER minio
EXPOSE 9000
ENTRYPOINT ["minio"]
CMD ["server", "/data"]
