# Security Requirements Document (SRD) and Multi-Framework Mapping

**Project:** Aegis Cloud-Native Zero-Trust DevSecOps Platform  
**Course:** CYC386 — Secure Software Design & Development (Fall 2026)  
**Institution:** Department of Computer Science, COMSATS University Islamabad  
**Instructor:** Mr. Ahmad Nawaz  
**Team Members:** Shaharyar Khan (`FA23-BCT-037`), Kamal Shah (`FA23-BCT-036`)  
**Date:** December 26, 2026  

---

## 1. Purpose and Scope

This Security Requirements Document defines the verifiable functional and non-functional security requirements for the Aegis Cloud-Native Zero-Trust DevSecOps Platform. All requirements are derived directly from the CYC386 Fall 2026 final lab guidelines and mapped to concrete implementations, automated verification artifacts, and internationally recognized security frameworks.

## 2. Formal Security Requirements

| ID | Domain | Requirement Specification | Primary Implementation | Verification Method |
|---|---|---|---|---|
| SR-01 | Authentication | Authenticate subjects using OAuth2.0/OIDC RS256 asymmetric JWTs with JWKS discovery, bcrypt password hashing, and optional MFA verification. Reject `alg:none`, algorithm confusion, and revoked `jti`. | `src/security/auth_oidc_opa.py`, `src/services/app.py` | `pytest`, Red/Blue T1 |
| SR-02 | Authorization | Enforce Zero-Trust RBAC and ABAC via Open Policy Agent (OPA) incorporating Bell-LaPadula no-read-up clearance levels, Clark-Wilson constrained mutations, MFA gates, IP quarantine checks, and AI risk score thresholds (`< 0.75`). | `src/security/policies/authz.rego` | `opa test`, Red/Blue T2/T5 |
| SR-03 | Cryptography | Encrypt sensitive ledger records and session payloads at rest with AES-256-GCM authenticated encryption (96-bit nonce + AAD binding) and support seamless key rotation backed by HashiCorp Vault Transit. | `src/security/crypto_vault.py`, `iac/vault.tf` | `pytest`, Live Vault API |
| SR-04 | Transport Security | Mandate TLS 1.3 for Redis session store and mTLS/TLS 1.3 certificate hierarchy for microservice transport using ECDSA P-384 internal CA certificates. | `scripts/generate_certs.sh`, `src/services/redis_cache.py` | OpenSSL check, Live TLS Redis |
| SR-05 | Event Security | Enforce topic ACLs, JSON Schema validation, and HMAC-SHA256 message envelope signing across all event-driven topics (`aegis.auth.events`, `aegis.ledger.events`, `aegis.binary.telemetry`, `aegis.siem.alerts`). | `src/services/event_streaming.py` | `pytest` tamper & ACL tests |
| SR-06 | Input & API Defense | Eliminate SQL injection (parameterized queries), XSS (escaping + CSP), CSRF (HMAC token verification), and SSRF (HTTPS-only, allowlist, RFC1918/loopback/cloud metadata IP blocking). Emit strict security headers (HSTS, CSP, `X-Frame-Options: DENY`, `nosniff`). | `src/security/input_guards.py`, `src/services/app.py` | `pytest`, Red/Blue T3/T4/T6 |
| SR-07 | Memory & Binary Safety | Harden web-reachable native C telemetry parser against stack buffer overflow, format string disclosure, and integer overflow using bounded copies, constant format strings, checked arithmetic, memory scrubbing, PIE, Full RELRO, stack canaries, NX, CET, and `_FORTIFY_SOURCE=2`. | `src/native/telemetry_parser.c`, `src/native/Makefile` | `checksec`, `readelf`, Red/Blue T8/T9 |
| SR-08 | Container Hardening | Build minimal multi-stage Docker images pinned to explicit versions, running as non-root UID `10001` with read-only root filesystem, `cap_drop: ALL`, `no-new-privileges:true`, and segmented internal networks. | `docker/Dockerfile.api`, `docker/Dockerfile.worker`, `docker/docker-compose.hardened.yml` | `hadolint`, `trivy config` |
| SR-09 | Kubernetes & Policy-as-Code | Enforce Pod Security Standards (`restricted`), default-deny NetworkPolicies, least-privilege RBAC, gVisor `RuntimeClass`, Kyverno `ClusterPolicy`, and OPA Gatekeeper admission constraints. | `k8s/manifests/`, `k8s/policies/`, `k8s/helm/aegis-platform/` | `kyverno apply`, `opa test`, `helm lint` |
| SR-10 | IaC & Secrets Management | Provision Vault mounts (`kv-v2`, `transit`, `pki_int`), least-privilege policies, Kubernetes Auth backend, namespace quotas, and default-deny policies declaratively via Terraform. | `iac/*.tf` | `terraform fmt`, `trivy config` |
| SR-11 | CI/CD Security Gates | Automate SAST (Bandit, SonarQube, CodeQL), container/IaC scanning (Hadolint, Trivy), Policy-as-Code checks (OPA, Kyverno, Helm), unit/pentest execution, and DAST (OWASP ZAP). | `ci/github-actions-devsecops.yml`, `ci/Jenkinsfile`, `ci/run_local_pipeline.sh` | Local pipeline run |
| SR-12 | Runtime Monitoring & SIEM | Export Prometheus metrics and alert rules, configure Loki/Promtail and Falco syscall rules, emit IBM QRadar LEEF 2.0 events with custom DSM mappings and AQL queries, and execute automated SOAR containment (IP quarantine + JWT revocation). | `monitor/`, `src/services/siem_correlator.py` | `promtool`, Red/Blue T7/T10 |
| SR-13 | AI/ML Threat Detection | Train and verify a hybrid IsolationForest + RandomForest ensemble over 12 microservice telemetry features with SHA-256 model integrity verification and adversarial evasion testing. | `src/ai_ml/anomaly_detector.py` | `pytest`, AI evaluation JSON |

## 3. Multi-Framework Compliance Cross-Mapping

| Req ID | OWASP ASVS v5.0 | NIST CSF 2.0 | NIST SP 800-53 / 800-207 | ISO/IEC 27001 / 27034 | CSA CCM v4 | CIS Benchmark / Model |
|---|---|---|---|---|---|---|
| SR-01 | V2, V3 (Auth & Session) | PR.AA | IA-2, IA-5 / ZTA Identity | A.8.5, ISO 27034 ASC | IAM-02, IAM-09 | NIST SP 800-63B |
| SR-02 | V4 (Access Control) | PR.AA | AC-3, AC-6 / ZTA PDP | A.5.15, A.8.3 | IAM-05, IAM-11 | Bell-LaPadula, Clark-Wilson |
| SR-03 | V6 (Cryptography) | PR.DS | SC-12, SC-28 | A.8.24 | CEK-03, CEK-04 | FIPS 140-3 Aligned (AES-256-GCM) |
| SR-04 | V9 (Communication) | PR.DS | SC-8, SC-13 / ZTA Transport | A.8.20, A.8.21 | CEK-01, IVS-09 | TLS 1.3 Minimum |
| SR-05 | V10, V13 (API/Integrity) | PR.DS, DE.CM | SC-16, AU-9 | A.8.15, A.8.26 | LOG-03, AIS-04 | Zero-Trust Message Signing |
| SR-06 | V5, V12, V13 (Validation) | PR.PS, PR.DS | SI-10, SC-18 | A.8.28 | AIS-02, AIS-03 | OWASP API Top 10 (2023) |
| SR-07 | V5.4 (Memory Safety) | PR.PS | SI-16, SA-11 | A.8.25, A.8.28 | AIS-04, TVM-02 | OpenSSF Compiler Hardening |
| SR-08 | V14 (Configuration) | PR.PS | CM-2, CM-6, CM-7 | A.8.9, A.8.19 | IVS-01, IVS-07 | CIS Docker Benchmark v1.6 |
| SR-09 | V14 (Orchestration) | PR.IR, PR.PS | SC-7, AC-4 | A.8.20, A.8.22 | IVS-03, CCC-01 | CIS Kubernetes Benchmark v1.9 |
| SR-10 | V14.2 (IaC & Secrets) | PR.PS, GV.RM | CM-3, SC-12 | A.8.9, A.5.17 | CEK-08, CCC-02 | Least-Privilege Vault Policy |
| SR-11 | V14.1 (Build Pipeline) | PR.PS, ID.RA | SA-11, RA-5 | A.8.25, A.8.29 | AIS-06, TVM-03 | NIST SP 800-160 / SSDF |
| SR-12 | V7 (Logging & Monitoring) | DE.CM, RS.MI | AU-6, SI-4, IR-4 | A.8.15, A.8.16 | LOG-05, SEF-04 | Falco + QRadar LEEF 2.0 |
| SR-13 | V7.4, V10 (Anomaly) | DE.AE, RS.AN | SI-4, RA-3 | A.8.16 | LOG-12, SEF-02 | Adversarial ML Resilience |
