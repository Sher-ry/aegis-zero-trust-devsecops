# Live Defense and Demonstration Manual

**Course:** CYC386 — Secure Software Design & Development (Fall 2026)  
**Defense Date:** December 26, 2026  
**Instructor:** Mr. Ahmad Nawaz  
**Presenters:** Shaharyar Khan (`FA23-BCT-037`) and Kamal Shah (`FA23-BCT-036`)  

---

The [manual Arch Linux defense walkthrough](05_Arch_Linux_Manual_Defense.md) gives the exact commands and Grafana steps for the Docker Compose and kind demonstration from start to shutdown.

## 1. Environment Isolation

All tools, Python packages, caches, TLS certificates, compiled binaries, and logs reside strictly inside `/home/sherry/SSDD_labFinal/`. Before running manual commands, load the workspace environment:

```bash
source /home/sherry/SSDD_labFinal/scripts/env.sh
```

## 2. One-Command Live Demonstration (Interactive Web Console)

Start the full persistent live stack (TLS 1.3 Redis, HashiCorp Vault dev server, OPA REST server, and FastAPI gateway + interactive Live Defense Web Console) and open `http://127.0.0.1:18080/` in your browser:

```bash
./run_live_demo.sh
```

Options:
- `./run_live_demo.sh` — starts all 4 daemons, runs an initial warm-up, resets demo quarantines, auto-opens `http://127.0.0.1:18080/`, and stays running until you press `Ctrl+C`.
- `./run_live_demo.sh --no-browser` — same persistent mode without auto-launching a browser.
- `./run_live_demo.sh --batch` — runs the 11-scenario automated simulation, prints the summary, and exits cleanly.
- `./run_live_demo.sh --stop` — stops any lingering demo daemon processes.

Interactive URLs while running:
- **Live Defense Web Console:** `http://127.0.0.1:18080/`
- **OpenAPI / Swagger UI:** `http://127.0.0.1:18080/docs`
- **Prometheus Metrics:** `http://127.0.0.1:18080/metrics`
- **Daemon Health Check:** `http://127.0.0.1:18080/health`

## 3. One-Command DevSecOps Pipeline Audit

Run all local static analysis, container/IaC, Policy-as-Code, Prometheus, binary `checksec`, and `pytest` verification gates:

```bash
./ci/run_local_pipeline.sh
```

Raw logs are saved inside `reports/raw/`.

## 4. Suggested Oral Defense Flow (10–12 Minutes)

### Part A — Shaharyar Khan (`FA23-BCT-037`): Architecture, Binary Hardening, Containers, IaC
1. **Zero-Trust Architecture (2 min):** Walk through `docs/assets/c4_zero_trust_architecture.svg` (PEP/PDP split, Vault, TLS Redis, Kafka SASL_SSL).
2. **Web-Based Binary Hardening (2.5 min):** Show `reports/raw/binary_checksec.txt` comparing `telemetry_parser_vuln` vs `telemetry_parser_hardened`, then highlight stack overflow, format string, and integer overflow mitigations in `src/native/telemetry_parser.c`.
3. **Docker, Kubernetes, Policy-as-Code & IaC (2 min):** Point to `docker/Dockerfile.api` (multi-stage, non-root `UID 10001`), `k8s/policies/kyverno-policies.yaml`, `k8s/helm/aegis-platform/`, and `iac/vault.tf` + `reports/raw/kyverno_apply.txt` and `reports/raw/trivy_config.txt`.

### Part B — Kamal Shah (`FA23-BCT-036`): Threat Modelling, API Pentesting, AI/ML, SIEM/SOAR
1. **Threat Modelling & Frameworks (2 min):** Present STRIDE/PASTA/DREAD risk reduction and multi-framework compliance table in `docs/01_SRD_and_Framework_Mapping.md` and `docs/02_Threat_Model_and_Risk_Matrix.md`.
2. **Live Red vs. Blue Simulation (2.5 min):** Run `./run_live_demo.sh` live to demonstrate JWT forgery blocking, Bell-LaPadula OPA denial, SQLi/XSS/CSRF/SSRF defense, web binary exploit blocking, credential stuffing SOAR quarantine, and live Vault AES-256-GCM key rotation.
3. **AI/ML & IBM QRadar SIEM (1.5 min):** Show `reports/raw/ai_ml_metrics.json` (ROC-AUC, F1, false positive rate, adversarial evasion recall) and `monitor/qradar/` (LEEF 2.0 custom DSM, AQL queries, SOAR playbooks) alongside `runtime/logs/qradar_leef.log`.

## 5. Quick Verification Commands During Q&A

```bash
# Check binary security flags
checksec file src/native/bin/telemetry_parser_hardened
checksec file src/native/bin/telemetry_parser_vuln

# Run OPA Rego unit tests
opa test src/security/policies k8s/policies -v

# Apply Kyverno policies to K8s deployments
kyverno apply k8s/policies/kyverno-policies.yaml --resource k8s/manifests/04-api-deployment.yaml

# Re-train and score AI/ML anomaly ensemble
PYTHONPATH=. python -m src.ai_ml.anomaly_detector
```
