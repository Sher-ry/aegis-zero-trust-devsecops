#!/usr/bin/env bash
set -euo pipefail

source /home/sherry/SSDD_labFinal/scripts/env.sh
cd "$PROJECT_ROOT"
RAW="$PROJECT_ROOT/reports/raw"
mkdir -p "$RAW"

echo "=== Aegis Local DevSecOps Security Pipeline ==="

echo "[1/10] Compiling native C binaries (hardened + vulnerable comparison)..."
make -C src/native clean all > "$RAW/native_build.txt" 2>&1

echo "[2/10] Running checksec & readelf binary hardening audits..."
{
  echo "=== checksec: telemetry_parser_hardened ==="
  checksec file --no-banner "$PROJECT_ROOT/src/native/bin/telemetry_parser_hardened" 2>&1 || true
  echo ""
  echo "=== checksec: telemetry_parser_vuln ==="
  checksec file --no-banner "$PROJECT_ROOT/src/native/bin/telemetry_parser_vuln" 2>&1 || true
  echo ""
  echo "=== readelf GNU_RELRO / GNU_STACK (hardened) ==="
  readelf -l "$PROJECT_ROOT/src/native/bin/telemetry_parser_hardened" | grep -A1 -E "GNU_RELRO|GNU_STACK" || true
  echo "=== readelf GNU_RELRO / GNU_STACK (vuln) ==="
  readelf -l "$PROJECT_ROOT/src/native/bin/telemetry_parser_vuln" | grep -A1 -E "GNU_RELRO|GNU_STACK" || true
} > "$RAW/binary_checksec.txt"

echo "[3/10] Running Bandit Python SAST..."
bandit -r src/security src/services src/ai_ml -f json -o "$RAW/bandit.json" || true
bandit -r src/security src/services src/ai_ml -f txt -o "$RAW/bandit.txt" || true

echo "[4/10] Running Hadolint Dockerfile checks..."
hadolint docker/Dockerfile.api docker/Dockerfile.worker > "$RAW/hadolint.txt" 2>&1 || true

echo "[5/10] Running Trivy filesystem & IaC misconfiguration scans..."
trivy config --skip-dirs .tools,.venv,.cache,runtime,reports --severity LOW,MEDIUM,HIGH,CRITICAL --format table --output "$RAW/trivy_config.txt" . || true
trivy config --skip-dirs .tools,.venv,.cache,runtime,reports --severity HIGH,CRITICAL --format json --output "$RAW/trivy_config.json" . || true
trivy fs --skip-dirs .tools,.venv,.cache,runtime,reports --scanners vuln,secret --severity HIGH,CRITICAL --format table --output "$RAW/trivy_fs.txt" . || true

echo "[6/10] Running OPA Rego policy unit tests..."
opa test \
  src/security/policies/authz.rego \
  src/security/policies/authz_test.rego \
  k8s/policies/k8s_admission.rego \
  k8s/policies/k8s_admission_test.rego \
  -v > "$RAW/opa_test.txt" 2>&1

echo "[7/10] Running Kyverno policy verification against K8s deployments..."
kyverno apply k8s/policies/kyverno-policies.yaml \
  --resource k8s/manifests/04-api-deployment.yaml \
  --resource k8s/manifests/05-worker-deployment.yaml \
  > "$RAW/kyverno_apply.txt" 2>&1

echo "[8/10] Running Helm lint/template & Terraform fmt/validate..."
{
  echo "=== helm lint ==="
  helm lint k8s/helm/aegis-platform 2>&1
  echo ""
  echo "=== helm template ==="
  helm template aegis k8s/helm/aegis-platform > "$RAW/helm_rendered.yaml" 2>&1 && head -n 30 "$RAW/helm_rendered.yaml"
  echo ""
  echo "=== terraform fmt -check ==="
  terraform -chdir=iac fmt -check -diff 2>&1 || true
  echo ""
  echo "=== terraform init/validate ==="
  if terraform -chdir=iac init -backend=false -input=false > "$RAW/terraform_init.log" 2>&1; then
    terraform -chdir=iac validate 2>&1
  else
    echo "terraform init skipped or offline; fmt check executed."
    tail -n 10 "$RAW/terraform_init.log" || true
  fi
} > "$RAW/helm_terraform.txt"

echo "[9/10] Running Prometheus config & alert rule checks..."
{
  echo "=== promtool check config ==="
  promtool check config monitor/prometheus/prometheus.yml 2>&1
  echo ""
  echo "=== promtool check rules ==="
  promtool check rules monitor/prometheus/alert_rules.yml 2>&1
} > "$RAW/promtool.txt"

echo "[10/10] Running pytest security test suite & AI/ML evaluation..."
PYTHONPATH="$PROJECT_ROOT" pytest src/tests -v --tb=short > "$RAW/pytest.txt" 2>&1

echo "=== Pipeline completed. Raw reports written to $RAW ==="
ls -lh "$RAW"
