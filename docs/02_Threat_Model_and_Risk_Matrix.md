# Threat Model, Risk Matrix, and MITRE ATT&CK Mapping

**Project:** Aegis Cloud-Native Zero-Trust DevSecOps Platform  
**Course:** CYC386 — Secure Software Design & Development (Fall 2026)  
**Team Members:** Shaharyar Khan (`FA23-BCT-037`), Kamal Shah (`FA23-BCT-036`)  

---

## 1. Methodology

Threat modeling combines three complementary frameworks:
1. **STRIDE** for component-level threat enumeration across trust boundaries.
2. **PASTA** (Process for Attack Simulation and Threat Analysis) seven-stage risk-centric evaluation.
3. **DREAD** quantitative scoring (`Damage`, `Reproducibility`, `Exploitability`, `Affected Users`, `Discoverability`, each 1–10; mean score reported) alongside **MITRE ATT&CK** enterprise technique mapping.

## 2. Trust Boundaries

- **TB-1 (External Edge to Gateway PEP):** Untrusted HTTP/TLS clients and Red Team probes interacting with `aegis-api`.
- **TB-2 (Gateway PEP to Native C Binary Sandbox):** Structured telemetry frames passed over stdin pipe to `telemetry_parser_hardened`.
- **TB-3 (PEP to Control Plane):** Authenticated service calls to OPA (`:8181`) and HashiCorp Vault (`:8200`).
- **TB-4 (PEP to Data Plane):** TLS 1.3 Redis (`:16379`) and SASL_SSL Kafka event streaming topics.
- **TB-5 (Runtime Plane to SIEM/SOAR):** Promtail, Falco, Prometheus, and QRadar LEEF 2.0 event relay.

## 3. PASTA Seven-Stage Summary

| Stage | Activity | Aegis Output |
|---|---|---|
| 1. Define Objectives | Protect confidentiality/integrity of ledger records, secret material, and runtime host stability. | SR-01 through SR-13 with strict availability and auditability targets. |
| 2. Define Technical Scope | FastAPI microservices, C11 binary parser, Redis TLS, Kafka, Vault, OPA, Docker, Kubernetes, Terraform. | Complete inventory in `docs/03_Secure_Architecture_Blueprint.md`. |
| 3. Application Decomposition | Identify entry points (`/auth/token`, `/ledger/records`, `/webhooks/verify-endpoint`, `/telemetry/parse-binary`, `/ai/score`, `/admin/rotate-keys`). | C4 diagram (`docs/assets/c4_zero_trust_architecture.svg`) and trust boundaries TB-1..TB-5. |
| 4. Threat Analysis | Map known web, API, binary, container, and supply-chain attacks. | STRIDE table and MITRE ATT&CK matrix below. |
| 5. Vulnerability Analysis | Compare vulnerable vs hardened native parser, run SAST (Bandit) and IaC/config scans (Trivy, Hadolint). | Raw findings in `reports/raw/`. |
| 6. Attack Modeling | Execute 11 automated Red vs Blue attack scenarios against live services. | `src/demo/red_blue_simulation.py` and `reports/06_Red_vs_Blue_Team_Simulation_Report.md`. |
| 7. Risk & Impact Analysis | Rank residual risks using DREAD scores and verify automated SOAR containment. | Residual risk matrix confirming all critical threats mitigated. |

## 4. STRIDE, DREAD, and MITRE ATT&CK Risk Matrix

| ID | Component | STRIDE | Threat Scenario | MITRE ATT&CK | Inherent DREAD | Mitigation Control | Residual DREAD |
|---|---|---|---|---|---|---|---|
| TM-01 | Auth / JWT | S, E | Forged `alg:none` or HS256 key-confusion JWT | T1550.001 | 8.6 (High) | Pinned RS256 verification, JWKS, `jti` revocation in TLS Redis | 1.6 (Low) |
| TM-02 | Auth Endpoint | S, D | Automated credential stuffing / brute force | T1110.001 | 7.8 (High) | bcrypt hashing, rate limiter, QRadar rule + SOAR IP quarantine (5 fails/60s) | 2.0 (Low) |
| TM-03 | Ledger API | E, I | Auditor accessing confidential/restricted records | T1078 | 8.0 (High) | OPA RBAC/ABAC + Bell-LaPadula clearance enforcement | 1.4 (Low) |
| TM-04 | Ledger API | T, I | SQL injection via search query or XSS payload | T1190, T1189 | 8.8 (High) | Parameterized SQLite queries, input threat filter, HTML escaping, CSP | 1.6 (Low) |
| TM-05 | Key Rotation API | T, E | CSRF forcing unauthorized cryptographic rotation | T1552 | 7.6 (High) | HMAC-SHA256 CSRF token + admin role + MFA claim in OPA | 1.6 (Low) |
| TM-06 | Webhook Verifier | I | SSRF probing `169.254.169.254` or internal IPs | T1552.005 | 9.0 (Crit) | HTTPS-only, port 443, hostname allowlist, DNS IP validation, SOAR quarantine | 1.8 (Low) |
| TM-07 | Native C Parser | T, E, I | Stack buffer overflow via oversized payload | T1203 | 9.4 (Crit) | Bounded `memcpy`, stack canary, PIE, NX, Full RELRO, gVisor sandbox | 1.8 (Low) |
| TM-08 | Native C Parser | I | Format string stack disclosure (`%08x`) in tag | T1203 | 8.4 (High) | Strict tag allowlist, constant `"%s"` format, `-Werror=format-security` | 1.2 (Low) |
| TM-09 | Native C Parser | T, D | 16-bit integer overflow bypassing frame size check | T1203 | 8.2 (High) | `uint32_t` parsing, `__builtin_mul_overflow`, hard `MAX_FRAME_BYTES` | 1.2 (Low) |
| TM-10 | K8s / Containers | E | Container escape, root execution, mutable rootfs | T1611 | 8.8 (High) | Non-root UID `10001`, RO rootfs, `cap_drop: ALL`, PSS `restricted`, Kyverno/OPA | 2.0 (Low) |
| TM-11 | Data Plane | I, T | Cleartext Redis traffic or tampered Kafka event | T1040, T1565 | 8.0 (High) | TLS 1.3 + ACL Redis, AES-256-GCM payloads, Kafka SASL_SSL + HMAC envelopes | 1.8 (Low) |
| TM-12 | AI/ML Engine | T, D | Adversarial evasion masking malicious telemetry | T1071 | 7.2 (Med) | Hybrid IsolationForest + RandomForest ensemble, SHA-256 model integrity check | 2.4 (Low) |
| TM-13 | Supply Chain | T | Vulnerable dependency, Dockerfile drift, IaC flaw | T1195.002 | 7.8 (High) | Hadolint, Trivy FS/Config, Bandit, CodeQL, SonarQube, Helm & Terraform checks | 2.2 (Low) |
