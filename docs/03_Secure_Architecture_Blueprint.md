# Secure Architecture Blueprint (SABSA and Zero-Trust)

**Project:** Aegis Cloud-Native Zero-Trust DevSecOps Platform  
**Course:** CYC386 — Secure Software Design & Development (Fall 2026)  
**Team Members:** Shaharyar Khan (`FA23-BCT-037`), Kamal Shah (`FA23-BCT-036`)  

---

## 1. Zero-Trust Architecture Principles (NIST SP 800-207)

The platform enforces continuous verification without implicit network trust:
1. **No Implicit Perimeter Trust:** Every API call requires a verified RS256 OAuth2/OIDC token, an active encrypted session in TLS 1.3 Redis, and a per-request authorization evaluation by Open Policy Agent (OPA).
2. **PEP/PDP Separation:** The FastAPI gateway functions as the Policy Enforcement Point (PEP); OPA (`src/security/policies/authz.rego`) functions as the independent Policy Decision Point (PDP).
3. **Least Privilege & Ephemeral Credentials:** HashiCorp Vault manages KV v2 secrets, Transit AES-256-GCM encryption keys with rotation, and internal PKI certificates. Kubernetes workloads mount no unnecessary tokens (`automountServiceAccountToken: false`).
4. **Segmented East-West Communication:** Docker Compose separates `edge_net`, `core_net`, `data_net`, and `siem_net` (last three marked `internal: true`). Kubernetes deploys a default-deny `NetworkPolicy` permitting only explicit service-to-service ports.

## 2. Architecture Diagrams

- C4 Container & Zero-Trust Architecture: `docs/assets/c4_zero_trust_architecture.svg`
- Automated DevSecOps CI/CD Pipeline: `docs/assets/devsecops_pipeline.svg`
- Defense-in-Depth Control Layers: `docs/assets/threat_defense_layers.svg`

## 3. SABSA Architectural Layers

| SABSA Layer | View | Aegis Design Implementation |
|---|---|---|
| Contextual | Business & Mission | Maintain confidentiality, integrity, and auditability of telemetry and ledger records under active adversary conditions. |
| Conceptual | Security Strategy | Multi-layer defense: Zero-Trust identity, cryptographic protection, memory-safe native execution, policy-as-code, AI anomaly detection, and SIEM/SOAR response. |
| Logical | Security Services | OIDC RS256 + JWKS, OPA RBAC/ABAC/BLP, AES-256-GCM key ring, TLS 1.3 Redis, HMAC-signed Kafka topics, Falco runtime policies, QRadar LEEF 2.0 correlation. |
| Physical | Mechanisms & Hardening | Debian/Python 3.12 non-root containers (`UID 10001`), read-only rootfs, gVisor `RuntimeClass`, GCC hardened C11 binary (`PIE`, `Full RELRO`, `NX`, stack canaries, CET). |
| Component | Tools & Artifacts | FastAPI, OPA, HashiCorp Vault, Terraform, Helm, Kyverno, Trivy, Hadolint, Bandit, scikit-learn, Prometheus, Grafana, Loki, Falco, IBM QRadar DSM/AQL. |
| Operational | Lifecycle & Assurance | Continuous CI/CD security gates (`ci/run_local_pipeline.sh`), automated key rotation, real-time SIEM alerts, and SOAR containment playbooks (`PB-001`..`PB-004`). |

## 4. Cryptographic Design

- **Asymmetric Identity Signing:** RSA-2048 keys generating `RS256` JWTs with `kid` header and `/.well-known/jwks.json` discovery. Algorithm confusion and `alg:none` are explicitly rejected prior to signature validation.
- **Data-at-Rest Encryption:** AES-256-GCM with fresh 96-bit CSPRNG nonces per encryption and record-ID/session-JTI Additional Authenticated Data (AAD) binding to prevent ciphertext relocation attacks.
- **Key Rotation:** Versioned key ring (`enc:v1:<kid>:<base64(nonce+ciphertext)>`) backed by HashiCorp Vault Transit datakey generation. Previous `kid` entries remain retained strictly for decryption while new writes use the rotated key.
- **Transport PKI:** Internal ECDSA P-384 Root CA issuing leaf certificates with Subject Alternative Names for `localhost`, `aegis-api`, `redis-tls`, `kafka`, `vault`, and `opa` enforcing TLS 1.3 minimum.

## 5. Native Binary Sandboxing Architecture

The web-facing endpoint `POST /api/v1/telemetry/parse-binary` isolates C parsing logic in an external hardened executable (`src/native/bin/telemetry_parser_hardened`):
- Invoked without a shell (`subprocess.run([...])`) using a stdin pipe and a 2-second timeout.
- Compiled with `-O2 -fstack-protector-strong -D_FORTIFY_SOURCE=2 -fPIE -fcf-protection=full -pie -Wl,-z,relro,-z,now -Wl,-z,noexecstack -Werror=format-security`.
- Inside Kubernetes, the API pod is assigned `runtimeClassName: aegis-gvisor-sandbox` (`runsc`) to isolate kernel syscalls.
- Falco monitors the process tree to trigger a `CRITICAL` alert if `telemetry_parser_hardened` ever spawns a child process.
