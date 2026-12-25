# Container, Kubernetes, Policy-as-Code, and IaC Compliance Report

**Project:** Aegis Cloud-Native Zero-Trust DevSecOps Platform  
**Course:** CYC386 — Secure Software Design & Development (Fall 2026)  
**Team Members:** Shaharyar Khan (`FA23-BCT-037`), Kamal Shah (`FA23-BCT-036`)  

---

## 1. Standalone Static Verification Baseline

| Tool & Version | Target | Result | High / Critical Findings | Status |
|---|---|---|---|---|
| Hadolint 2.17.0 | `docker/Dockerfile.api`, `docker/Dockerfile.worker` | Clean (0 errors, 0 warnings) | 0 / 0 | Pass |
| Trivy Config 0.77.0 | 16 targets (`docker/`, `iac/`, `k8s/manifests/`, `k8s/policies/`, `k8s/helm/`) | `Dockerfile.*` = 0, `iac` = 0, `k8s/policies` = 0 | 0 / 0 | Pass |
| OPA 1.23.3 (`opa test`) | `src/security/policies/authz.rego`, `k8s/policies/k8s_admission.rego` | `PASS: 9/9` | 0 | Pass |
| Kyverno CLI 1.20.0 | `k8s/policies/kyverno-policies.yaml` (`ValidatingPolicy` CEL) on API & Worker Deployments | `pass: 10, fail: 0, warn: 0, error: 0, skip: 0` | 0 | Pass |
| Helm 4.3.3 (`helm lint`) | `k8s/helm/aegis-platform` | `1 chart(s) linted, 0 chart(s) failed` | 0 | Pass |
| Terraform 1.17.3 | `iac/` (`fmt -check` + `init -backend=false` + `validate`) | `Success! The configuration is valid.` | 0 | Pass |
| promtool 3.17.0 | `monitor/prometheus/prometheus.yml` & `alert_rules.yml` | `SUCCESS: 1 rule files found, 5 rules found` | 0 | Pass |

## 2. Trivy Config Residual Findings (Low / Medium Only)

Across 98–99 CIS Kubernetes policy checks per Deployment manifest, Trivy reported zero High and zero Critical findings. The only remaining advisory is:
- `KSV-0125` (MEDIUM): Image references `ghcr.io/comsats-cyc386/aegis-api:1.0.0` and `aegis-worker:1.0.0` trigger Trivy's generic custom-registry allowlist hint until an organization registry policy is configured.
- All Dockerfiles, Terraform modules, RBAC, NetworkPolicy, RuntimeClass, Kyverno, and OPA Gatekeeper manifests scored **0 findings**.

## 3. CIS Docker & Kubernetes Benchmark Alignment

| Control | CIS Reference | Aegis Implementation |
|---|---|---|
| Non-root container user | Docker 4.1 / K8s 5.2.6 | `USER 10001:10001`, `runAsNonRoot: true`, `runAsUser: 10001` |
| Read-only root filesystem | Docker 5.12 / K8s 5.2.x | `read_only: true` (Compose), `readOnlyRootFilesystem: true` (K8s) |
| Privilege escalation disabled | Docker 5.25 / K8s 5.2.5 | `no-new-privileges:true`, `allowPrivilegeEscalation: false` |
| Drop all Linux capabilities | Docker 5.3 / K8s 5.2.8 | `cap_drop: [ALL]` / `capabilities.drop: ["ALL"]` |
| Explicit image versions | Docker 4.2 | Version-pinned tags enforced by Kyverno `aegis-disallow-latest-tag` |
| Seccomp & sandbox | K8s 5.7.2 | `seccompProfile.type: RuntimeDefault`, `RuntimeClass: runsc` |
| Pod Security Standards | K8s 5.2 | Namespace labeled `enforce: restricted`, `audit: restricted`, `warn: restricted` |
| Default-deny network policies | K8s 5.3.2 | `default-deny-all` ingress/egress + explicit allow rules |
| Disable SA token automount | K8s 5.1.6 | `automountServiceAccountToken: false` |
| Health probes & resource limits | Docker 4.6 / K8s 5.4 | `HEALTHCHECK`, liveness/readiness probes, CPU/memory requests & limits |

## 4. Terraform + HashiCorp Vault IaC Notes

- `iac/vault.tf` declaratively provisions `kv-v2` secrets (`secret/aegis/runtime`), `transit` AES-256-GCM key (`aegis-dek`, `deletion_allowed = false`, `exportable = false`, `auto_rotate_period`), internal `pki_int` EC P-384 CA role, Kubernetes Auth backend, and least-privilege `aegis-api-least-privilege` policy.
- `iac/kubernetes.tf` provisions the restricted `aegis-prod` namespace, `ResourceQuota`, and `tf-default-deny-all` `NetworkPolicy`.

Raw outputs: `reports/raw/hadolint.txt`, `reports/raw/trivy_config.txt`, `reports/raw/opa_test.txt`, `reports/raw/kyverno_apply.txt`, `reports/raw/helm_terraform.txt`, `reports/raw/promtool.txt`.

## 5. Live Container and Infrastructure Verification

| Control | Observed result | Evidence |
|---|---|---|
| Host Docker and Compose | Docker 29.9.2 and Compose 5.6.1 ran the pinned lab services. The API used TLS 1.3 and the worker consumed signed events over Kafka SASL_SSL and SCRAM-SHA-512. | [Service and TLS checks](raw/compose_live.txt), [Kafka worker](raw/kafka_worker_live.txt) |
| Image lint and scan | Both Dockerfiles passed Hadolint. Each Debian 13.8 image reported 53 High and zero Critical vulnerability findings. Trivy listed zero fixed versions. | [API](raw/trivy_api_image.json), [worker](raw/trivy_worker_image.json) |
| Kubernetes and admission | kind ran Kubernetes v1.37.0. The workloads and admission decisions are captured alongside the restricted namespace, NetworkPolicy and RBAC resources. The kind lab uses the node runtime. The Helm chart passed local lint and rendering. | [kind runtime](raw/kind_live.txt), [admission denials](raw/kind_admission.txt) |
| Terraform | The apply against live Vault and kind added 14 resources, updated the imported Vault KV mount and destroyed zero resources. State stays in `runtime/aegis.tfstate`. | [Apply summary, resource addresses, and outputs](raw/terraform_live_apply.txt) |
