# Aegis Cloud-Native Zero-Trust DevSecOps Platform

**Course:** CYC386 — Secure Software Design & Development (Fall 2026, Final Lab Examination)  
**Institution:** Department of Computer Science, COMSATS University Islamabad  
**Instructor:** Mr. Ahmad Nawaz  
**Defense Date:** December 26, 2026  

| Name | Registration Number | Role and Responsibilities |
|---|---|---|
| Shaharyar Khan | `FA23-BCT-037` | Lead Developer & DevSecOps Engineer (Microservices, C Binary Hardening, Docker/Kubernetes, Policy-as-Code, Terraform & Vault IaC) |
| Kamal Shah | `FA23-BCT-036` | Security Analyst & Red/Blue Team Lead (Threat Modelling, Compliance Frameworks, API Pentesting, AI/ML Anomaly Detection, Falco & QRadar SIEM/SOAR) |

---

## Overview

Aegis is an end-to-end, security-by-design cloud-native microservices platform demonstrating multi-layer defense across application code, native memory safety, container/orchestration hardening, infrastructure-as-code, CI/CD security gates, AI/ML anomaly detection, and SIEM/SOAR response.

The local Python environment, DevSecOps binaries, caches, certificates, and logs live in the project directory. Docker manages the Compose and kind runtimes on the lab host.

## Repository Structure

```text
.
├── docs/                  SRD, Threat Model, Architecture Blueprint, Defense Manual, SVG diagrams, COMSATS logo
├── src/
│   ├── native/            Dual-build C11 telemetry parser (hardened vs. vulnerable) + Makefile
│   ├── security/          OIDC RS256, OPA Rego policies, AES-256-GCM/Vault client, SQLi/XSS/CSRF/SSRF guards
│   ├── services/          FastAPI Gateway, TLS 1.3 Redis adapter, Kafka SASL_SSL bus, QRadar LEEF SIEM/SOAR
│   ├── ai_ml/             Hybrid IsolationForest + RandomForest threat anomaly detector
│   ├── demo/              11-scenario Red Team vs. Blue Team simulation
│   └── tests/             Automated security, binary hardening, crypto, and API pentest suite
├── docker/                Multi-stage hardened Dockerfiles, docker-compose.hardened.yml, build/scan script
├── k8s/                   Hardened manifests, PSS, NetworkPolicies, RuntimeClass, Kyverno, OPA Gatekeeper, Helm chart
├── iac/                   Terraform + HashiCorp Vault (KV v2, Transit AES-256-GCM, PKI, K8s Auth)
├── ci/                    GitHub Actions, Jenkinsfile, SonarQube, CodeQL, OWASP ZAP config, local pipeline runner
├── monitor/               Prometheus, Grafana dashboard, Loki/Promtail, Falco rules, IBM QRadar DSM/AQL/SOAR
├── reports/               Detailed Markdown audit reports, raw tool outputs, and Typst/PPTX generator sources
├── scripts/               Workspace isolation env.sh, tool installer, TLS 1.3 certificate generator
└── run_live_demo.sh       One-command live defense launcher
```

## Quick Start

### 1. Load Isolated Workspace Environment
```bash
source scripts/env.sh
```

### 2. Run Complete Local DevSecOps Pipeline
Executes native C builds, `checksec`, `readelf`, Bandit, Hadolint, Trivy (config + fs), OPA tests, Kyverno CLI apply, Helm lint/template, Terraform fmt/validate, `promtool`, and `pytest`:
```bash
./ci/run_local_pipeline.sh
```

### 3. Run Live Red Team vs. Blue Team Demonstration (Interactive Web Console)
Launches local TLS 1.3 Redis, HashiCorp Vault (dev), Open Policy Agent server, and the FastAPI Aegis Gateway with the interactive Live Defense Web Console at `http://127.0.0.1:18080/` (stays running until `Ctrl+C`). Pass `--batch` for a one-shot CLI run or `--stop` to clean up:
```bash
./run_live_demo.sh
```

### 4. Start the container lab

For the configured Arch Linux workstation, follow the [manual live defense walkthrough](docs/05_Arch_Linux_Manual_Defense.md) for startup commands, Grafana clicks, evidence to show, and shutdown.

Docker with access to the running daemon and `setfacl` are required for the local certificate mounts. The web console and demo IP header are disabled in the Compose gateway.

```bash
./scripts/prepare_compose.sh
docker compose --env-file runtime/compose/lab.env -f docker/docker-compose.hardened.yml up -d --build
curl --cacert runtime/certs/ca.crt https://localhost:8443/health
```

The [container and IaC report](reports/04_Container_K8s_IaC_Compliance_Report.md) includes the kind admission, Terraform apply, and image scan evidence. The [live defense report](reports/06_Red_vs_Blue_Team_Simulation_Report.md) records the six Compose smoke checks, Kafka worker scoring and Falco alert. The [passive ZAP report](reports/raw/zap_passive.json) covers five API reads.

The kind lab uses the existing Compose Kafka broker for its worker. To reproduce the setup, create the `aegis` cluster with the pinned node image, install the pinned admission controllers, and apply the policy manifests before running `scripts/deploy_kind_lab.sh`. The script loads the local images, provisions lab-only TLS and Kafka inputs, and waits for the workloads to be Ready.

```bash
kind create cluster --name aegis --image kindest/node:v1.37.0 --kubeconfig runtime/aegis.kubeconfig
export KUBECONFIG="$PWD/runtime/aegis.kubeconfig"
helm repo add kyverno https://kyverno.github.io/kyverno/
helm repo add gatekeeper https://open-policy-agent.github.io/gatekeeper/charts
helm upgrade --install kyverno kyverno/kyverno --version 3.10.0 -n kyverno --create-namespace --wait
helm upgrade --install gatekeeper gatekeeper/gatekeeper --version 3.24.0 -n gatekeeper-system --create-namespace --wait
kubectl apply -f k8s/policies/kyverno-policies.yaml -f k8s/policies/opa-gatekeeper-template.yaml
kubectl wait --for=condition=Established crd/k8saegisrestrictedpod.constraints.gatekeeper.sh
kubectl apply -f k8s/policies/opa-gatekeeper-constraints.yaml
```

For a fresh Terraform run, start with Vault alone using the commands below. The full Compose start follows the apply. Import the pre-existing `secret` KV mount, then apply with the ignored lab state file. The Terraform provider reads `VAULT_TOKEN` from the environment.

```bash
source scripts/env.sh
./scripts/prepare_compose.sh
docker compose --env-file runtime/compose/lab.env -f docker/docker-compose.hardened.yml up -d --wait vault
source runtime/compose/lab.env
export VAULT_TOKEN="$VAULT_DEV_ROOT_TOKEN_ID"
export TF_VAR_vault_address=http://127.0.0.1:18200
export TF_VAR_kubeconfig_path="$KUBECONFIG"
export TF_VAR_redis_acl_password="$REDIS_PASSWORD"
export TF_VAR_kafka_scram_password="$KAFKA_PRODUCER_PASSWORD"
terraform -chdir=iac init
terraform -chdir=iac import -state=../runtime/aegis.tfstate vault_mount.kv_v2 secret
terraform -chdir=iac apply -state=../runtime/aegis.tfstate
unset VAULT_TOKEN TF_VAR_redis_acl_password TF_VAR_kafka_scram_password
docker compose --env-file runtime/compose/lab.env -f docker/docker-compose.hardened.yml up -d --build
./scripts/deploy_kind_lab.sh
```

## Deliverables Index

### Documentation (`/docs`)
- [01_SRD_and_Framework_Mapping.md](docs/01_SRD_and_Framework_Mapping.md)
- [02_Threat_Model_and_Risk_Matrix.md](docs/02_Threat_Model_and_Risk_Matrix.md)
- [03_Secure_Architecture_Blueprint.md](docs/03_Secure_Architecture_Blueprint.md)
- [04_Live_Defense_and_Demo_Manual.md](docs/04_Live_Defense_and_Demo_Manual.md)

### Reports (`/reports`)
> **Note:** Compiled binary deliverables (`Final_Project_Report.pdf`, `Defense_Presentation_Slides.pptx`, and `Defense_Presentation_Slides.pdf`) are excluded from version control and can be regenerated locally from `reports/src/` (`typst`) and `scripts/generate_pptx.py`.

- [01_SAST_and_Code_Security_Report.md](reports/01_SAST_and_Code_Security_Report.md)
- [02_API_Pentest_and_DAST_Report.md](reports/02_API_Pentest_and_DAST_Report.md)
- [03_Web_Binary_Exploit_and_Memory_Safety_Report.md](reports/03_Web_Binary_Exploit_and_Memory_Safety_Report.md)
- [04_Container_K8s_IaC_Compliance_Report.md](reports/04_Container_K8s_IaC_Compliance_Report.md)
- [05_AI_ML_Anomaly_Detection_Report.md](reports/05_AI_ML_Anomaly_Detection_Report.md)
- [06_Red_vs_Blue_Team_Simulation_Report.md](reports/06_Red_vs_Blue_Team_Simulation_Report.md)
- [07_Executive_Compliance_Report.md](reports/07_Executive_Compliance_Report.md)

## Notes on Enterprise Components

- **IBM QRadar SIEM:** Because IBM QRadar is a commercial appliance requiring dedicated RAM/licensing, the platform emits authentic IBM QRadar **LEEF 2.0** syslog streams (`runtime/logs/qradar_leef.log`), ships production custom DSM XML (`monitor/qradar/aegis_custom_dsm.xml`), AQL threat-hunting queries (`monitor/qradar/qradar_aql_queries.sql`), and SOAR playbooks (`monitor/qradar/soar_response_playbooks.yaml`), backed by a live local correlation & containment engine.
