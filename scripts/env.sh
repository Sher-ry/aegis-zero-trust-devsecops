#!/usr/bin/env bash
# Isolated workspace environment configuration.
# Keeps all tools, caches, Python runtime, temp files, and runtime state inside the project folder.

export PROJECT_ROOT="/home/sherry/SSDD_labFinal"
export PATH="$PROJECT_ROOT/.venv/bin:$PROJECT_ROOT/.tools/bin:$PATH"
export UV_CACHE_DIR="$PROJECT_ROOT/.cache/uv"
export UV_PYTHON_INSTALL_DIR="$PROJECT_ROOT/.tools/python"
export PIP_CACHE_DIR="$PROJECT_ROOT/.cache/pip"
export TRIVY_CACHE_DIR="$PROJECT_ROOT/.cache/trivy"
export HELM_CACHE_HOME="$PROJECT_ROOT/.cache/helm"
export HELM_CONFIG_HOME="$PROJECT_ROOT/.cache/helm-config"
export HELM_DATA_HOME="$PROJECT_ROOT/.cache/helm-data"
export TF_DATA_DIR="$PROJECT_ROOT/.cache/terraform"
export TF_PLUGIN_CACHE_DIR="$PROJECT_ROOT/.cache/terraform-plugins"
export XDG_CACHE_HOME="$PROJECT_ROOT/.cache/xdg"
export XDG_CONFIG_HOME="$PROJECT_ROOT/.cache/xdg-config"
export XDG_DATA_HOME="$PROJECT_ROOT/.cache/xdg-data"
export TMPDIR="$PROJECT_ROOT/.cache/tmp"
export HOME_ORIG="$HOME"

mkdir -p \
  "$PROJECT_ROOT/.tools/bin" \
  "$PROJECT_ROOT/.tools/python" \
  "$PROJECT_ROOT/.cache/uv" \
  "$PROJECT_ROOT/.cache/trivy" \
  "$PROJECT_ROOT/.cache/helm" \
  "$PROJECT_ROOT/.cache/helm-config" \
  "$PROJECT_ROOT/.cache/helm-data" \
  "$PROJECT_ROOT/.cache/terraform" \
  "$PROJECT_ROOT/.cache/terraform-plugins" \
  "$PROJECT_ROOT/.cache/build" \
  "$PROJECT_ROOT/.cache/tmp" \
  "$PROJECT_ROOT/runtime/certs" \
  "$PROJECT_ROOT/runtime/logs" \
  "$PROJECT_ROOT/runtime/data" \
  "$PROJECT_ROOT/runtime/pids"
