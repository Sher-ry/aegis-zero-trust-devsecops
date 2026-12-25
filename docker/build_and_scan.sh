#!/usr/bin/env bash
set -euo pipefail
source "$(dirname -- "${BASH_SOURCE[0]}")/../scripts/env.sh"

echo "[docker] Running Hadolint static checks..."
hadolint "$PROJECT_ROOT/docker/Dockerfile.api" "$PROJECT_ROOT/docker/Dockerfile.worker"

echo "[docker] Running Trivy misconfiguration scan..."
trivy config --severity HIGH,CRITICAL --exit-code 0 "$PROJECT_ROOT/docker"

if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  echo "[docker] Building hardened images with BuildKit..."
  docker buildx build --load -f "$PROJECT_ROOT/docker/Dockerfile.api" -t aegis-api:1.0.0 "$PROJECT_ROOT"
  docker buildx build --load -f "$PROJECT_ROOT/docker/Dockerfile.worker" -t aegis-worker:1.0.0 "$PROJECT_ROOT"
  for image in aegis-api:1.0.0 aegis-worker:1.0.0; do
    trivy image --scanners vuln --severity HIGH,CRITICAL "$image"
  done
else
  echo "[docker] Docker daemon access is required to build and scan both images." >&2
  exit 1
fi
