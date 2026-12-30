#!/usr/bin/env bash
# Verify that two clean builds of the same source produce the same image.
#
# The comparison uses `--provenance=false` and `--sbom=false`. With the
# default attestation enabled, BuildKit embeds per-build metadata in the
# attestation manifest, so the OCI index digest differs even when every
# layer and the image manifest are byte-identical. The loaded image ID is
# the reproducible identity compared here.
#
# `docker/setup-buildx-action` selects a docker-container builder. On that
# driver, `docker build -t` does not populate the local image store unless
# `--load` is set, and a default SBOM attestation makes `--load` refuse the
# export. The first tag is removed after its ID is recorded so the second
# build does not have to keep two extra copies of the image on disk.
#
# Usage:
#   scripts/check_reproducible_build.sh [TAG-PREFIX]

set -euo pipefail

cd "$(dirname "$0")/.."

PREFIX="${1:-percival-deep-research:repro}"
VERSION="$(python3 -c 'import tomllib; print(tomllib.load(open("pyproject.toml","rb"))["project"]["version"])')"
SOURCE_SHA="$(git rev-parse HEAD)"
SOURCE_DATE_EPOCH="$(git log -1 --pretty=%ct)"
LOG_DIR="${TMPDIR:-/tmp}/repro-build-$$"
mkdir -p "$LOG_DIR"

if ! docker buildx version >/dev/null 2>&1; then
  echo "docker buildx is required" >&2
  exit 1
fi

build() {
  local tag="$1"
  local log="$LOG_DIR/build.log"
  if ! docker buildx build --load --progress=plain --no-cache \
      --provenance=false --sbom=false \
      --build-arg "VERSION=${VERSION}" \
      --build-arg "GIT_SHA=${SOURCE_SHA}" \
      --build-arg "SOURCE_DATE_EPOCH=${SOURCE_DATE_EPOCH}" \
      -t "$tag" . >"$log" 2>&1; then
    echo "build failed: ${tag}" >&2
    tail -n 40 "$log" >&2
    exit 1
  fi
}

build "${PREFIX}-a"
ID_A="$(docker image inspect "${PREFIX}-a" --format '{{.Id}}')"
docker image rm "${PREFIX}-a" >/dev/null
sleep 2
build "${PREFIX}-b"
ID_B="$(docker image inspect "${PREFIX}-b" --format '{{.Id}}')"
docker image rm "${PREFIX}-b" >/dev/null

if [ "${ID_A}" != "${ID_B}" ]; then
  echo "not reproducible: ${ID_A} != ${ID_B}" >&2
  exit 1
fi

echo "reproducible build: ${ID_A}"
