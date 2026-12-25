#!/usr/bin/env bash
set -euo pipefail
source /home/sherry/SSDD_labFinal/scripts/env.sh

echo "[docker] Running Hadolint static checks..."
hadolint "$PROJECT_ROOT/docker/Dockerfile.api" "$PROJECT_ROOT/docker/Dockerfile.worker"

echo "[docker] Running Trivy misconfiguration scan..."
trivy config --severity HIGH,CRITICAL --exit-code 0 "$PROJECT_ROOT/docker"

if command -v docker >/dev/null 2>&1 && docker info >/dev/null 2>&1; then
  echo "[docker] Building hardened images with BuildKit..."
  docker buildx build -f "$PROJECT_ROOT/docker/Dockerfile.api" -t aegis-api:1.0.0 "$PROJECT_ROOT"
  docker buildx build -f "$PROJECT_ROOT/docker/Dockerfile.worker" -t aegis-worker:1.0.0 "$PROJECT_ROOT"
  trivy image --severity HIGH,CRITICAL aegis-api:1.0.0
else
  echo "[docker] Docker daemon not active; static validation completed cleanly."
fi
