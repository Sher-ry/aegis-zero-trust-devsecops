#!/usr/bin/env bash
set -euo pipefail

source /home/sherry/SSDD_labFinal/scripts/env.sh
BIN_DIR="$PROJECT_ROOT/.tools/bin"
BUILD_DIR="$PROJECT_ROOT/.cache/build"
mkdir -p "$BIN_DIR" "$BUILD_DIR"

log() { printf '[install] %s\n' "$*"; }

# Helper to download from URL with retries
fetch() {
  local url="$1"
  local dest="$2"
  curl -fsSL --retry 3 --retry-delay 2 -H "User-Agent: AegisDevSecOpsInstaller/1.0" -o "$dest" "$url"
}

# Helper to resolve latest GitHub release asset URL matching a regex
gh_asset_url() {
  local repo="$1"
  local pattern="$2"
  curl -fsSL -H "User-Agent: AegisDevSecOpsInstaller/1.0" \
    "https://api.github.com/repos/${repo}/releases/latest" \
    | jq -r --arg pat "$pattern" '.assets[] | select(.name | test($pat)) | .browser_download_url' \
    | head -n 1
}

# 1. HashiCorp Vault
if [[ ! -x "$BIN_DIR/vault" ]]; then
  log "Installing HashiCorp Vault..."
  VAULT_VER="$(curl -fsSL https://api.releases.hashicorp.com/v1/releases/vault/latest | jq -r '.version')"
  log "Vault latest version: $VAULT_VER"
  fetch "https://releases.hashicorp.com/vault/${VAULT_VER}/vault_${VAULT_VER}_linux_amd64.zip" "$BUILD_DIR/vault.zip"
  unzip -qo "$BUILD_DIR/vault.zip" -d "$BUILD_DIR/vault_extract"
  install -m 0755 "$BUILD_DIR/vault_extract/vault" "$BIN_DIR/vault"
  rm -rf "$BUILD_DIR/vault.zip" "$BUILD_DIR/vault_extract"
fi

# 2. HashiCorp Terraform
if [[ ! -x "$BIN_DIR/terraform" ]]; then
  log "Installing HashiCorp Terraform..."
  TF_VER="$(curl -fsSL https://api.releases.hashicorp.com/v1/releases/terraform/latest | jq -r '.version')"
  log "Terraform latest version: $TF_VER"
  fetch "https://releases.hashicorp.com/terraform/${TF_VER}/terraform_${TF_VER}_linux_amd64.zip" "$BUILD_DIR/terraform.zip"
  unzip -qo "$BUILD_DIR/terraform.zip" -d "$BUILD_DIR/tf_extract"
  install -m 0755 "$BUILD_DIR/tf_extract/terraform" "$BIN_DIR/terraform"
  rm -rf "$BUILD_DIR/terraform.zip" "$BUILD_DIR/tf_extract"
fi

# 3. Open Policy Agent (OPA)
if [[ ! -x "$BIN_DIR/opa" ]]; then
  log "Installing Open Policy Agent (OPA)..."
  OPA_URL="$(gh_asset_url "open-policy-agent/opa" "^opa_linux_amd64_static$")"
  [[ -n "$OPA_URL" ]] || { log "ERROR: Could not resolve OPA asset URL"; exit 1; }
  fetch "$OPA_URL" "$BIN_DIR/opa"
  chmod 0755 "$BIN_DIR/opa"
fi

# 4. Kyverno CLI
if [[ ! -x "$BIN_DIR/kyverno" ]]; then
  log "Installing Kyverno CLI..."
  KYV_URL="$(gh_asset_url "kyverno/kyverno" "^kyverno-cli_.*_linux_x86_64\\.tar\\.gz$")"
  [[ -n "$KYV_URL" ]] || { log "ERROR: Could not resolve Kyverno CLI asset URL"; exit 1; }
  fetch "$KYV_URL" "$BUILD_DIR/kyverno.tar.gz"
  mkdir -p "$BUILD_DIR/kyv_extract"
  tar -xzf "$BUILD_DIR/kyverno.tar.gz" -C "$BUILD_DIR/kyv_extract"
  install -m 0755 "$BUILD_DIR/kyv_extract/kyverno" "$BIN_DIR/kyverno"
  rm -rf "$BUILD_DIR/kyverno.tar.gz" "$BUILD_DIR/kyv_extract"
fi

# 5. Helm
if [[ ! -x "$BIN_DIR/helm" ]]; then
  log "Installing Helm..."
  HELM_VER="$(curl -fsSL https://api.github.com/repos/helm/helm/releases/latest | jq -r '.tag_name')"
  fetch "https://get.helm.sh/helm-${HELM_VER}-linux-amd64.tar.gz" "$BUILD_DIR/helm.tar.gz"
  mkdir -p "$BUILD_DIR/helm_extract"
  tar -xzf "$BUILD_DIR/helm.tar.gz" -C "$BUILD_DIR/helm_extract"
  install -m 0755 "$BUILD_DIR/helm_extract/linux-amd64/helm" "$BIN_DIR/helm"
  rm -rf "$BUILD_DIR/helm.tar.gz" "$BUILD_DIR/helm_extract"
fi

# 6. kubectl
if [[ ! -x "$BIN_DIR/kubectl" ]]; then
  log "Installing kubectl..."
  KUBE_VER="$(curl -fsSL https://dl.k8s.io/release/stable.txt)"
  fetch "https://dl.k8s.io/release/${KUBE_VER}/bin/linux/amd64/kubectl" "$BIN_DIR/kubectl"
  chmod 0755 "$BIN_DIR/kubectl"
fi

# 7. Trivy
if [[ ! -x "$BIN_DIR/trivy" ]]; then
  log "Installing Trivy..."
  TRIVY_URL="$(gh_asset_url "aquasecurity/trivy" "^trivy_.*_Linux-64bit\\.tar\\.gz$")"
  [[ -n "$TRIVY_URL" ]] || { log "ERROR: Could not resolve Trivy asset URL"; exit 1; }
  fetch "$TRIVY_URL" "$BUILD_DIR/trivy.tar.gz"
  mkdir -p "$BUILD_DIR/trivy_extract"
  tar -xzf "$BUILD_DIR/trivy.tar.gz" -C "$BUILD_DIR/trivy_extract"
  install -m 0755 "$BUILD_DIR/trivy_extract/trivy" "$BIN_DIR/trivy"
  rm -rf "$BUILD_DIR/trivy.tar.gz" "$BUILD_DIR/trivy_extract"
fi

# 8. Hadolint
if [[ ! -x "$BIN_DIR/hadolint" ]]; then
  log "Installing Hadolint..."
  HADO_URL="$(gh_asset_url "hadolint/hadolint" "^hadolint-[Ll]inux-x86_64$")"
  [[ -n "$HADO_URL" ]] || HADO_URL="https://github.com/hadolint/hadolint/releases/latest/download/hadolint-Linux-x86_64"
  fetch "$HADO_URL" "$BIN_DIR/hadolint"
  chmod 0755 "$BIN_DIR/hadolint"
fi

# 9. Prometheus & promtool
if [[ ! -x "$BIN_DIR/prometheus" || ! -x "$BIN_DIR/promtool" ]]; then
  log "Installing Prometheus & promtool..."
  PROM_URL="$(gh_asset_url "prometheus/prometheus" "^prometheus-.*\\.linux-amd64\\.tar\\.gz$")"
  [[ -n "$PROM_URL" ]] || { log "ERROR: Could not resolve Prometheus asset URL"; exit 1; }
  fetch "$PROM_URL" "$BUILD_DIR/prom.tar.gz"
  mkdir -p "$BUILD_DIR/prom_extract"
  tar -xzf "$BUILD_DIR/prom.tar.gz" -C "$BUILD_DIR/prom_extract" --strip-components=1
  install -m 0755 "$BUILD_DIR/prom_extract/prometheus" "$BIN_DIR/prometheus"
  install -m 0755 "$BUILD_DIR/prom_extract/promtool" "$BIN_DIR/promtool"
  rm -rf "$BUILD_DIR/prom.tar.gz" "$BUILD_DIR/prom_extract"
fi

# 10. Typst (academic PDF typesetting)
if [[ ! -x "$BIN_DIR/typst" ]]; then
  log "Installing Typst..."
  TYPST_URL="$(gh_asset_url "typst/typst" "^typst-x86_64-unknown-linux-musl\\.tar\\.xz$")"
  [[ -n "$TYPST_URL" ]] || { log "ERROR: Could not resolve Typst asset URL"; exit 1; }
  fetch "$TYPST_URL" "$BUILD_DIR/typst.tar.xz"
  mkdir -p "$BUILD_DIR/typst_extract"
  tar -xJf "$BUILD_DIR/typst.tar.xz" -C "$BUILD_DIR/typst_extract" --strip-components=1
  install -m 0755 "$BUILD_DIR/typst_extract/typst" "$BIN_DIR/typst"
  rm -rf "$BUILD_DIR/typst.tar.xz" "$BUILD_DIR/typst_extract"
fi

# 11. checksec
if [[ ! -x "$BIN_DIR/checksec" ]]; then
  log "Installing checksec..."
  # Support both shell script and newer Go releases
  CS_URL="$(curl -fsSL https://api.github.com/repos/slimm609/checksec/releases/latest \
    | jq -r '.assets[] | select(.name | test("linux_amd64")) | .browser_download_url' | head -n 1 || true)"
  if [[ -n "${CS_URL:-}" && "$CS_URL" != "null" ]]; then
    if [[ "$CS_URL" == *.tar.gz ]]; then
      fetch "$CS_URL" "$BUILD_DIR/checksec.tar.gz"
      mkdir -p "$BUILD_DIR/cs_extract"
      tar -xzf "$BUILD_DIR/checksec.tar.gz" -C "$BUILD_DIR/cs_extract"
      CS_BIN="$(find "$BUILD_DIR/cs_extract" -type f -name 'checksec*' | head -n 1)"
      install -m 0755 "$CS_BIN" "$BIN_DIR/checksec"
      rm -rf "$BUILD_DIR/checksec.tar.gz" "$BUILD_DIR/cs_extract"
    else
      fetch "$CS_URL" "$BIN_DIR/checksec"
      chmod 0755 "$BIN_DIR/checksec"
    fi
  else
    fetch "https://raw.githubusercontent.com/slimm609/checksec.sh/main/checksec" "$BIN_DIR/checksec"
    chmod 0755 "$BIN_DIR/checksec"
  fi
fi

# 12. Redis with TLS 1.3 (compiled from official stable source)
if [[ ! -x "$BIN_DIR/redis-server" || ! -x "$BIN_DIR/redis-cli" ]]; then
  log "Compiling Redis with TLS 1.3 support from official source..."
  fetch "https://download.redis.io/redis-stable.tar.gz" "$BUILD_DIR/redis-stable.tar.gz"
  mkdir -p "$BUILD_DIR/redis_src"
  tar -xzf "$BUILD_DIR/redis-stable.tar.gz" -C "$BUILD_DIR/redis_src" --strip-components=1
  make -C "$BUILD_DIR/redis_src" BUILD_TLS=yes USE_SYSTEMD=no MALLOC=libc -j"$(nproc)" redis-server
  make -C "$BUILD_DIR/redis_src" BUILD_TLS=yes USE_SYSTEMD=no MALLOC=libc -j"$(nproc)" redis-cli
  install -m 0755 "$BUILD_DIR/redis_src/src/redis-server" "$BIN_DIR/redis-server"
  install -m 0755 "$BUILD_DIR/redis_src/src/redis-cli" "$BIN_DIR/redis-cli"
  rm -rf "$BUILD_DIR/redis-stable.tar.gz" "$BUILD_DIR/redis_src"
fi

log "Verifying installed toolchain versions:"
"$BIN_DIR/vault" version
"$BIN_DIR/terraform" version | head -n 1
"$BIN_DIR/opa" version | head -n 1
"$BIN_DIR/kyverno" version | head -n 2
"$BIN_DIR/helm" version --short
"$BIN_DIR/kubectl" version --client | head -n 1
"$BIN_DIR/trivy" --version | head -n 1
"$BIN_DIR/hadolint" --version
"$BIN_DIR/prometheus" --version | head -n 1
"$BIN_DIR/promtool" --version | head -n 1
"$BIN_DIR/typst" --version
"$BIN_DIR/checksec" --version 2>&1 | head -n 1 || true
"$BIN_DIR/redis-server" --version
"$BIN_DIR/redis-cli" --version
log "All workspace tools installed successfully in $BIN_DIR"
