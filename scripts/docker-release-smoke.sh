#!/usr/bin/env bash
set -euo pipefail

if [[ $# -ne 2 ]]; then
  echo "Usage: $0 IMAGE VERSION" >&2
  exit 2
fi
image=$1
version=$2
test "$(docker image inspect "$image" --format '{{index .Config.Labels "org.opencontainers.image.version"}}')" = "$version"
# HTTP mode declares EXPOSE 8000. Do not require the image to expose nothing.
# The probe checks that the running container published no host ports.

# CI runners have Python but do not install the project. Provision only the
# MCP client used by the fixture; the server image is never rebuilt.
venv=$(mktemp -d)
trap 'rm -rf "$venv"' EXIT
python3 -m venv "$venv"
"$venv/bin/pip" install --disable-pip-version-check 'mcp==1.30.0'
"$venv/bin/python" scripts/docker_direct_pipeline_probe.py "$image" --expected-version "$version"
