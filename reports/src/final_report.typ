// Detailed Section-per-Page Minimalistic Academic Report
// COMSATS University Islamabad - CYC386 Fall 2026

#set document(
  title: "Aegis: End-to-End Zero-Trust Cloud-Native DevSecOps Platform",
  author: ("Shaharyar Khan (FA23-BCT-037)", "Kamal Shah (FA23-BCT-036)"),
  date: datetime(year: 2026, month: 12, day: 26),
)

#set page(
  paper: "a4",
  margin: (top: 17mm, bottom: 16mm, left: 17mm, right: 17mm),
  header: context {
    if counter(page).get().first() > 1 [
      #set text(size: 8.5pt, fill: luma(85), font: ("Liberation Sans", "DejaVu Sans"))
      #grid(
        columns: (1fr, auto),
        [CYC386 --- Secure Software Design & Development],
        [COMSATS University Islamabad],
      )
      #v(-4pt)
      #line(length: 100%, stroke: 0.45pt + luma(170))
    ]
  },
  footer: context {
    if counter(page).get().first() > 1 [
      #line(length: 100%, stroke: 0.45pt + luma(170))
      #v(2pt)
      #set text(size: 8.5pt, fill: luma(85), font: ("Liberation Sans", "DejaVu Sans"))
      #grid(
        columns: (1fr, auto),
        [Shaharyar Khan (FA23-BCT-037) | Kamal Shah (FA23-BCT-036)],
        [Page #counter(page).display("1 / 1", both: true)],
      )
    ]
  },
)

#set text(
  font: ("Liberation Serif", "DejaVu Serif"),
  size: 9.2pt,
  fill: rgb("#111111"),
  lang: "en",
)

#set par(justify: true, leading: 0.54em, spacing: 0.68em)
#set heading(numbering: "1.1")

#show heading.where(level: 1): it => [
  #set text(font: ("Liberation Sans", "DejaVu Sans"), size: 13.5pt, weight: "bold", fill: rgb("#111111"))
  #v(1pt)
  #it
  #v(-6pt)
  #line(length: 100%, stroke: 0.85pt + rgb("#222222"))
  #v(4pt)
]

#show heading.where(level: 2): it => [
  #set text(font: ("Liberation Sans", "DejaVu Sans"), size: 10.2pt, weight: "bold", fill: rgb("#111111"))
  #v(5pt)
  #it
  #v(1pt)
]

#show table: set text(size: 7.9pt)
#set table(
  stroke: (x, y) => (
    top: if y == 0 { 0.85pt + rgb("#222222") } else { 0.35pt + luma(185) },
    bottom: 0.45pt + luma(165),
    left: none,
    right: none,
  ),
  fill: (x, y) => if y == 0 { luma(238) } else { none },
  inset: (x: 5pt, y: 3.6pt),
)

#show raw.where(block: true): it => block(
  width: 100%,
  fill: luma(246),
  stroke: 0.45pt + luma(195),
  inset: 7pt,
  radius: 0pt,
  text(size: 7.4pt, font: ("Liberation Mono", "DejaVu Sans Mono"), it),
)

#let note_box(title, body) = block(
  width: 100%,
  fill: luma(246),
  stroke: (left: 2.2pt + rgb("#222222"), top: 0.35pt + luma(200), right: 0.35pt + luma(200), bottom: 0.35pt + luma(200)),
  inset: (x: 10pt, y: 7pt),
  [
    #text(font: ("Liberation Sans", "DejaVu Sans"), size: 9pt, weight: "bold")[#title]
    #v(2pt)
    #set text(size: 9.2pt)
    #body
  ],
)

// ===================== PAGE 1: COVER PAGE =====================
#align(center)[
  #v(14mm)
  #image("/docs/assets/comsats_logo.png", width: 38mm)
  #v(8mm)
  #text(font: ("Liberation Sans", "DejaVu Sans"), size: 15.5pt, weight: "bold")[
    COMSATS University Islamabad
  ]
  #v(3mm)
  #text(font: ("Liberation Sans", "DejaVu Sans"), size: 11.5pt, fill: luma(60))[
    Department of Computer Science
  ]
  #v(14mm)
  #line(length: 68%, stroke: 0.9pt + rgb("#222222"))
  #v(9mm)
  #text(font: ("Liberation Sans", "DejaVu Sans"), size: 10.5pt, fill: luma(70), tracking: 1.1pt)[
    CYC386 --- SECURE SOFTWARE DESIGN & DEVELOPMENT
  ]
  #v(5mm)
  #text(font: ("Liberation Sans", "DejaVu Sans"), size: 21pt, weight: "bold")[
    Aegis: End-to-End Zero-Trust \ Cloud-Native DevSecOps Platform
  ]
  #v(5mm)
  #text(size: 11pt, fill: luma(65))[
    Final Lab Project Report --- Fall 2026
  ]
  #v(9mm)
  #line(length: 68%, stroke: 0.9pt + rgb("#222222"))

  #v(24mm)
  #block(width: 82%)[
    #table(
      columns: (1.2fr, 1fr),
      align: (left, left),
      [*Submitted By*], [*Registration Number*],
      [Shaharyar Khan], [`FA23-BCT-037`],
      [Kamal Shah], [`FA23-BCT-036`],
    )
  ]

  #v(14mm)
  #text(size: 10.5pt)[
    *Submitted To:* Mr. Ahmad Nawaz \
    *Institution:* COMSATS University Islamabad \
    *Defense Date:* December 26, 2026
  ]
]

// ===================== PAGE 2: TABLE OF CONTENTS =====================
#pagebreak()
#heading(numbering: none, outlined: false)[Table of Contents]
#v(4pt)
#outline(title: none, indent: 1.6em, depth: 2)

// ===================== PAGE 3: ABSTRACT & SYSTEM WALKTHROUGH =====================
#pagebreak()
#heading(numbering: none, outlined: false)[Abstract and Executive Overview]

Modern software platforms rarely fail because of a single missing firewall rule. In real deployments, breaches combine weak authentication, excessive service permissions, unvalidated API inputs, memory-safety defects in native libraries, misconfigured containers, leaked secrets, and slow incident detection. *Aegis* was built for the CYC386 Secure Software Design & Development final lab examination to demonstrate how all of those layers can be engineered, verified, and operated together as one coherent Zero-Trust system.

Rather than relying on diagrams or theoretical write-ups alone, Aegis implements working software and verified infrastructure across the full lifecycle:
- *Live Microservices & Security Daemons:* A FastAPI API gateway with an interactive Live Defense Web Console (`http://127.0.0.1:18080/`), backed by live *HashiCorp Vault 2.2.3*, *Redis 8.12.2 compiled with TLS 1.3 and ACLs*, and an *Open Policy Agent (OPA) 1.23.3 HTTP server*.
- *Web-Reachable Native C Hardening:* A dual-build C11 telemetry parser (`telemetry_parser.c`) compiled both *without* protections (to safely reproduce format-string leaks, stack buffer overflows, and integer wrap-arounds) and *with* modern compiler defenses (`Full RELRO`, `Stack Canary`, `Intel CET`, `NX`, `PIE`, `FORTIFY_SOURCE=2`).
- *Containers, Orchestration & Policy-as-Code:* Hardened multi-stage Dockerfiles, Docker Compose network segmentation, Kubernetes manifests with Pod Security Standards (`restricted`), default-deny NetworkPolicies, a Helm chart, modern *Kyverno v1.20 CEL* admission policies, *OPA Gatekeeper* rules, and *Terraform + Vault* Infrastructure-as-Code.
- *AI/ML, Observability & SIEM/SOAR:* A hybrid `IsolationForest` + `RandomForestClassifier` anomaly detector (integrity-checked via SHA-256), Prometheus/Grafana/Loki observability, Falco syscall rules, and *IBM QRadar LEEF 2.0* event streaming with automated SOAR containment (IP quarantine and immediate JWT revocation).

#heading(level: 2, numbering: none, outlined: false)[Plain-Language Walkthrough of One Request]

To make the rest of this report easy to follow, consider what happens whenever a user or attacker sends a request to Aegis:
1. *Identity Check:* The API gateway verifies that the caller holds a valid, unexpired `RS256` JWT signed by the platform's RSA-2048 key and checks that the token has not been revoked in TLS 1.3 Redis.
2. *Zero-Trust Policy Check:* The gateway asks Open Policy Agent (OPA) whether that specific role, security clearance, MFA state, CSRF token, IP reputation, and AI risk score permit the requested action (`0.33–0.96 ms`).
3. *Input & Memory Protection:* Input guards reject SQLi, XSS, and SSRF attempts. Binary telemetry frames are piped over `stdin` (never via a shell) to the hardened C11 executable with a 2-second timeout.
4. *Encrypted Storage & Event Logging:* Accepted ledger entries are encrypted with AES-256-GCM using Vault-issued keys and recorded on an HMAC-signed event bus.
5. *Detection & Automatic Containment:* Suspicious events emit *IBM QRadar LEEF 2.0* alerts. Critical attacks automatically quarantine the source IP in Redis and revoke its active JWT token.

#v(8pt)
#note_box("Headline Verification Summary")[
  All 14 DevSecOps CLI utilities and Python 3.12 run inside `/home/sherry/SSDD_labFinal`. Automated checks achieved *0 High/Critical* issues in Bandit, Trivy FS (10 CVEs remediated), Trivy Config, and Hadolint; *9/9* passing OPA tests; *10/10* passing Kyverno checks; *14/14* passing `pytest` tests; and *11/11* passing live Red Team vs. Blue Team scenarios against live Vault, TLS 1.3 Redis, OPA, and FastAPI services.
]

// ===================== SECTION 1 =====================
#pagebreak()
= Introduction, SSDLC Methodology, and Team Roles

Cloud-native applications split logic across APIs, caches, message brokers, databases, containers, and orchestrators. That flexibility creates a larger attack surface: a leaked credential in Git, an overly permissive container, or a single memory-unsafe parser can compromise the entire deployment. Security must therefore be embedded into every stage of the *Secure Software Development Lifecycle (SSDLC)* rather than bolted on after coding finishes.

== Project Scope Across the Seven SSDLC Phases

Aegis mirrors the seven phases prescribed in the CYC386 Fall 2026 guidelines:

#table(
  columns: (0.85fr, 1.55fr, 2.2fr),
  [*Phase*], [*Focus Area*], [*Deliverables Implemented in Aegis*],
  [Phase 1], [Requirements & Threat Model], [13 formal security requirements (`SR-01..SR-13`), STRIDE, PASTA, DREAD scoring, MITRE ATT&CK matrix, and compliance mapping (`docs/01_*`, `docs/02_*`).],
  [Phase 2], [Secure Architecture], [NIST SP 800-207 Zero-Trust PEP/PDP design, 6-layer SABSA mapping, C4 and defense-in-depth vector diagrams (`docs/03_*`, `docs/assets/`).],
  [Phase 3], [Implementation & Binary Safety], [FastAPI gateway, OIDC RS256 + OPA, Vault AES-256-GCM, TLS 1.3 Redis, signed Kafka bus, dual-build C11 parser, AI/ML ensemble, and `pytest` suite (`src/`).],
  [Phase 4], [Containers, K8s & Policies], [Multi-stage non-root Dockerfiles, segmented Compose topology, PSS `restricted` K8s manifests, Kyverno v1.20 CEL policies, OPA Gatekeeper, and Helm chart (`docker/`, `k8s/`).],
  [Phase 5], [IaC & Secrets Management], [Terraform modules provisioning Vault (`kv-v2`, `transit`, `pki_int`, K8s Auth), namespace quotas, and default-deny NetworkPolicies (`iac/`).],
  [Phase 6], [CI/CD, Monitoring & SIEM], [GitHub Actions, Jenkinsfile, SonarQube, CodeQL, OWASP ZAP configs, Prometheus/Grafana/Loki, Falco rules, and IBM QRadar DSM/AQL/SOAR (`ci/`, `monitor/`).],
  [Phase 7], [Live Defense & Evaluation], [10-stage local pipeline, 11-scenario live Red/Blue simulation, interactive web console (`http://127.0.0.1:18080/`), audit reports, PDF report, and `.pptx` slides (`reports/`).],
)

== Team Division of Responsibilities

#table(
  columns: (1.15fr, 0.9fr, 2.5fr),
  [*Member*], [*Registration*], [*Primary Responsibilities*],
  [Shaharyar Khan], [`FA23-BCT-037`], [Lead Developer & DevSecOps Engineer: FastAPI microservices, Live Defense Web Console, C11 memory-safety hardening (`telemetry_parser.c`), Docker/Kubernetes manifests, Kyverno/OPA policies, Helm chart, Terraform & HashiCorp Vault IaC.],
  [Kamal Shah], [`FA23-BCT-036`], [Security Analyst & Red/Blue Team Lead: SRD & multi-framework compliance mapping, STRIDE/PASTA/DREAD threat modelling, API pentesting, AI/ML hybrid anomaly detection, Falco rules, IBM QRadar DSM/AQL & SOAR playbooks.],
)

== Plain-English Guide to the Repository

Every file and tool stays isolated inside `/home/sherry/SSDD_labFinal` (activated via `source scripts/env.sh`):

#table(
  columns: (1.15fr, 3.45fr),
  [*Directory / File*], [*What It Contains*],
  [`/docs`], [Security requirements, threat model, architecture blueprint, oral defense manual, COMSATS logo, and SVG/PNG vector diagrams.],
  [`/src`], [All application code: native C parser (`native/`), auth/crypto/guards (`security/`), FastAPI/Redis/Kafka/SIEM (`services/`), AI/ML (`ai_ml/`), simulation (`demo/`), and tests (`tests/`).],
  [`/docker`], [Hardened multi-stage Dockerfiles, pinned `requirements.txt`, segmented `docker-compose.hardened.yml`, and scan script.],
  [`/k8s`], [Kubernetes namespaces/RBAC/NetworkPolicies/Deployments, Kyverno CEL & OPA Gatekeeper policies, and Helm chart.],
  [`/iac`], [Terraform IaC modules for HashiCorp Vault secrets/encryption/PKI, hardened K8s namespace, and data-plane configs.],
  [`/ci`], [GitHub Actions, Jenkinsfile, SonarQube, CodeQL, OWASP ZAP config, and executable `run_local_pipeline.sh`.],
  [`/monitor`], [Prometheus config & alert rules, Grafana dashboard, Loki/Promtail configs, Falco rules, and IBM QRadar DSM/AQL/SOAR files.],
  [`/reports`], [Seven Markdown audit reports, raw tool logs (`raw/`), this PDF report, and `Defense_Presentation_Slides.pptx` / `.pdf`.],
  [`run_live_demo.sh`], [One-command launcher starting TLS 1.3 Redis, Vault, OPA, and FastAPI with the interactive web console.],
)

// ===================== SECTION 2 =====================
#pagebreak()
= Security Requirements and Threat Modelling

Before writing production code, teams must agree on *what* must be protected and *which attacks* are most likely. Aegis defines 13 formal security requirements (`SR-01` through `SR-13`) and evaluates risks using four industry-standard methods together:
- *STRIDE* identifies threat categories per component (*Spoofing*, *Tampering*, *Repudiation*, *Information Disclosure*, *Denial of Service*, *Elevation of Privilege*).
- *PASTA* walks through seven stages connecting business impact to realistic technical attack paths.
- *DREAD* scores every threat from `1` to `10` across *Damage*, *Reproducibility*, *Exploitability*, *Affected Users*, and *Discoverability* (average reported) both *before* controls (*Inherent Risk*) and *after* controls (*Residual Risk*).
- *MITRE ATT&CK* maps each scenario to its exact adversarial technique identifier (for example, `T1203` for Exploitation for Client/Binary Execution).

== Five Trust Boundaries Analyzed

A *trust boundary* marks where data moves from a lower-trust zone to a higher-trust zone and therefore requires strict verification:
- *TB-1 (External Edge to API Gateway):* Untrusted browsers, scripts, and Red Team probes communicating with FastAPI.
- *TB-2 (API Gateway to C Binary Sandbox):* Structured telemetry frames passed over `stdin` to `telemetry_parser_hardened`.
- *TB-3 (Gateway to Control Plane):* Service requests to Open Policy Agent (`:18181`) and HashiCorp Vault (`:18200`).
- *TB-4 (Gateway to Data Plane):* Encrypted sessions in Redis TLS 1.3 (`:16379`) and signed Kafka topic logs.
- *TB-5 (Runtime Plane to SIEM/SOAR):* Alert metrics, Falco syscall rules, and QRadar `LEEF 2.0` correlation events.

== STRIDE, DREAD, and MITRE ATT&CK Risk Reduction Table

Every high and critical threat is reduced to *Low* residual risk through concrete technical controls verified in automated tests:

#table(
  columns: (0.5fr, 1.25fr, 0.55fr, 0.78fr, 0.72fr, 0.72fr, 1.38fr),
  [*ID*], [*Threat Scenario*], [*STR.*], [*MITRE*], [*Inh.*], [*Res.*], [*Control Verified*],
  [TM-01], [Forged JWT `alg:none`], [S, E], [T1550.001], [8.6], [1.6], [Pinned RS256, JWKS, JTI revocation],
  [TM-02], [Credential stuffing], [S, D], [T1110.001], [7.8], [2.0], [bcrypt, rate limit, SOAR quarantine],
  [TM-03], [Privilege escalation], [E, I], [T1078], [8.0], [1.4], [OPA RBAC/ABAC + Bell-LaPadula],
  [TM-04], [SQLi / XSS injection], [T, I], [T1190], [8.8], [1.6], [Parameterized SQL, escaping, CSP],
  [TM-05], [CSRF key rotation], [T, E], [T1552], [7.6], [1.6], [HMAC CSRF + MFA + Admin in OPA],
  [TM-06], [SSRF metadata probe], [I], [T1552.005], [9.0], [1.8], [HTTPS allowlist + IP filter + SOAR],
  [TM-07], [Stack buffer overflow], [T,E,I], [T1203], [9.4], [1.8], [Bounds check, Canary, PIE, NX, gVisor],
  [TM-08], [Format string leak], [I], [T1203], [8.4], [1.2], [Allowlist + constant `"%s"` format],
  [TM-09], [16-bit integer wrap], [T, D], [T1203], [8.2], [1.2], [`uint32` + `__builtin_mul_overflow`],
  [TM-10], [Container escape], [E], [T1611], [8.8], [2.0], [UID 10001, RO FS, `cap_drop: ALL`],
  [TM-11], [Data-plane tamper], [I, T], [T1040], [8.0], [1.8], [TLS 1.3 Redis + HMAC Kafka bus],
  [TM-12], [AI evasion traffic], [T, D], [T1071], [7.2], [2.4], [IF + RF ensemble + SHA-256 check],
  [TM-13], [Supply-chain CVEs], [T], [T1195.002], [7.8], [2.2], [Trivy FS/Config, Hadolint, Bandit],
)

== Core Security Requirements (`SR-01` to `SR-13`)

In summary, the 13 requirements mandate: RS256 OIDC authentication (`SR-01`), OPA Zero-Trust authorization (`SR-02`), AES-256-GCM encryption with key rotation (`SR-03`), TLS 1.3 transport (`SR-04`), HMAC-signed event streaming (`SR-05`), SQLi/XSS/CSRF/SSRF guards (`SR-06`), hardened C binary execution (`SR-07`), CIS-hardened containers (`SR-08`), restricted Kubernetes & Policy-as-Code (`SR-09`), declarative Terraform/Vault IaC (`SR-10`), automated CI/CD security gates (`SR-11`), Falco & QRadar SIEM/SOAR telemetry (`SR-12`), and SHA-256-verified AI/ML anomaly detection (`SR-13`). Complete requirement traceability is recorded in `docs/01_SRD_and_Framework_Mapping.md`.

// ===================== SECTION 3 =====================
#pagebreak()
= Zero-Trust and SABSA Security Architecture

Traditional "castle-and-moat" networks trust everything once a user gets inside the perimeter. Under *NIST SP 800-207 (Zero Trust Architecture)*, Aegis removes implicit network trust entirely. Every request is authenticated, authorized, encrypted, and logged regardless of where it originates.

The architecture separates two critical roles:
- *Policy Enforcement Point (PEP) --- FastAPI Gateway:* Intercepts every HTTP request, verifies identity tokens, applies input guards, executes the isolated C parser, and refuses access whenever the PDP says no.
- *Policy Decision Point (PDP) --- Open Policy Agent (`authz.rego`):* Evaluates declarative policy rules independently using user role, resource classification, MFA status, CSRF token validity, IP quarantine status, and AI risk score.

#figure(
  image("/docs/assets/c4_zero_trust_architecture.svg", width: 82%),
  caption: [C4 Container and Zero-Trust PEP/PDP architecture showing the four trust zones and data flows across the Aegis platform.],
)

== Six-Layer Defense-in-Depth

If a single control fails or is bypassed, the next layer still limits damage. Figure 2 summarizes how Aegis stacks governance, secrets/infrastructure, container isolation, API identity, binary memory safety, and runtime SIEM/SOAR response.

#figure(
  image("/docs/assets/threat_defense_layers.svg", width: 82%),
  caption: [Six-layer defense-in-depth control architecture aligning standards with technical mechanisms.],
)

== SABSA Architectural Alignment

#table(
  columns: (1.05fr, 1.35fr, 2.4fr),
  [*SABSA Layer*], [*Focus*], [*Concrete Aegis Implementation*],
  [Contextual], [Mission & Risk], [Protect ledger confidentiality, data integrity, and runtime stability under active attacks.],
  [Conceptual], [Strategy], [Combine Zero-Trust identity, memory safety, policy-as-code, AI detection, and automated SOAR.],
  [Logical], [Security Services], [OIDC RS256, OPA RBAC/ABAC/BLP, AES-256-GCM, TLS 1.3 Redis, HMAC Kafka, LEEF 2.0 SIEM.],
  [Physical], [Mechanisms], [Non-root UID `10001` containers, RO rootfs, gVisor `RuntimeClass`, hardened C11 binary.],
  [Component], [Tools], [FastAPI, OPA, Vault, Terraform, Helm, Kyverno, Trivy, Hadolint, Bandit, scikit-learn, Prometheus.],
  [Operational], [Assurance], [Automated 10-stage pipeline, Vault key rotation, Falco alerts, and SOAR containment playbooks.],
)

// ===================== SECTION 4 =====================
#pagebreak()
= Identity, Policy Engine (OPA), and Cryptography

Strong access control answers two questions reliably: *Who are you?* (Authentication) and *Are you allowed to perform this exact action right now?* (Authorization). Cryptography then guarantees that data stays confidential and untampered both while moving across the network and while stored on disk.

== OAuth2.0 / OIDC Authentication with Asymmetric RS256 JWTs

In `src/security/auth_oidc_opa.py`, Aegis acts as an OAuth2.0/OIDC provider publishing standard discovery metadata at `/.well-known/openid-configuration` and public keys at `/.well-known/jwks.json`. Key design choices prevent common JWT attacks:
- *Asymmetric `RS256` (RSA-2048):* Only the auth issuer holds the private signing key; verifiers only need the public key.
- *Strict Algorithm Pinning:* The verifier explicitly rejects any token whose header specifies `"alg": "none"` or tries to switch from `RS256` to symmetric `HS256` (*key-confusion attack*).
- *Password Hashing (`bcrypt`):* User credentials are stored exclusively as salted `bcrypt` hashes — zero plaintext passwords exist in the directory.
- *Unique Token IDs (`jti`) & Instant Revocation:* Every token carries a random `jti` stored as an encrypted session in TLS 1.3 Redis. If SOAR detects an attack, revoking that `jti` terminates access immediately even before the token's 15-minute expiration.

== Zero-Trust Authorization with OPA (`src/security/policies/authz.rego`)

Authorization is written in declarative *Rego* rather than scattered across `if` statements in application code. The policy combines multiple classic security models:
- *RBAC (Role-Based):* Roles are `auditor`, `operator`, `analyst`, and `admin`.
- *Bell-LaPadula ("No Read-Up"):* Data has four sensitivity levels (`public = 1`, `internal = 2`, `confidential = 3`, `restricted = 4`). An `auditor` (clearance `2`) can read `internal` data but is automatically denied `confidential` data (`T2` test).
- *Clark-Wilson (Constrained Mutations):* Modifying ledger records requires both sufficient clearance *and* a verified HMAC CSRF token bound to the user's session.
- *ABAC & Dynamic Signals:* Rotating cryptographic keys strictly requires `role == "admin"` *and* `mfa_verified == true`. Any quarantined IP or AI risk score `>= 0.75` results in automatic denial.

== AES-256-GCM Encryption, Key Rotation, and HashiCorp Vault

Sensitive ledger payloads and Redis sessions are encrypted using *AES-256-GCM* (Authenticated Encryption with Associated Data) in `src/security/crypto_vault.py`. Each encryption generates a fresh 96-bit random nonce and binds *Associated Authenticated Data (AAD)* (`record_id` for database rows, `jti` for Redis sessions). This prevents an attacker from silently modifying ciphertext or copying an encrypted value from one record into another.

Ciphertexts use a versioned envelope format: `enc:v1:<key_id>:<base64(nonce + ciphertext)>`. When an administrator triggers key rotation (`POST /api/v1/admin/rotate-keys`), Aegis requests a fresh 256-bit data key from the live *HashiCorp Vault Transit* engine (`vault-v1` → `vault-v2` → `vault-v3`). Old key versions remain retained strictly for reading legacy records while all new writes use the rotated key immediately.

== Internal ECDSA P-384 PKI and TLS 1.3 Transport

The script `scripts/generate_certs.sh` generates an internal ECDSA P-384 Certificate Authority and leaf certificates with Subject Alternative Names (`localhost`, `aegis-api`, `redis-tls`, `kafka`, `vault`, `opa`) enforcing *TLS 1.3* minimum for encrypted service-to-service communication.

// ===================== SECTION 5 =====================
#pagebreak()
= Application Security Guards, Redis TLS 1.3, and Kafka

Even properly authenticated users can submit malicious inputs. This section explains how Aegis defends its REST API, caching layer, and asynchronous event bus against the most prevalent web and cloud-native attacks (OWASP API Security Top 10).

== Defending Against SQLi, XSS, CSRF, and SSRF (`src/security/input_guards.py`)

#table(
  columns: (0.95fr, 1.45fr, 2.3fr),
  [*Attack Class*], [*What an Attacker Tries*], [*How Aegis Blocks It*],
  [SQL Injection (SQLi)], [Passes `' OR 1=1 --` or `UNION SELECT` in search fields to dump unauthorized rows.], [All SQLite queries use *strict parameterized placeholders (`?`)* so input is never parsed as SQL, plus pattern inspection blocks and logs probes to QRadar (`HTTP 400`).],
  [Cross-Site Scripting (XSS)], [Injects `<script>alert(1)</script>` or `onerror=` into record titles to hijack browsers.], [Input filter rejects script/handler payloads (`HTTP 400`), output HTML-escapes text, and the web console serves external JS with strict *`Content-Security-Policy: script-src 'self'`* (no `'unsafe-inline'`).],
  [Cross-Site Request Forgery (CSRF)], [Tricks an authenticated user's browser into triggering state-changing endpoints.], [State-changing routes (`write`, `rotate_keys`) require an HMAC-SHA256 `X-CSRF-Token` cryptographically bound to both `session_jti` and `subject`, verified inside OPA.],
  [Server-Side Request Forgery (SSRF)], [Asks a webhook endpoint to fetch `http://169.254.169.254/latest/meta-data/` to steal cloud credentials.], [Validator mandates HTTPS on port `443`, enforces an explicit domain allowlist, blocks embedded userinfo, and rejects loopback, RFC1918 private, link-local, and metadata IPs both literally and after DNS resolution.],
)

Additionally, every API response emits hardened HTTP security headers: `Strict-Transport-Security` (2-year HSTS), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, and `Permissions-Policy`.

== Real-World Bug Fix During Hardening (Inline `</script>`)

During live browser testing, our first single-file web console accidentally placed `"<script>alert(1)</script>"` inside an inline `<script>` tag. Per HTML5 parsing rules, browsers close `<script>` at the first literal `</script>`, even inside a JavaScript string. Refactoring the Live Defense Console into separate static files (`/assets/dashboard.css` and `/assets/dashboard.js`) eliminated that bug permanently and enabled tightening the browser CSP from `'unsafe-inline'` to pure `script-src 'self'`.

== Hardened TLS 1.3 Redis (`src/services/redis_cache.py`)

Redis `8.12.2` was compiled directly from official source inside this workspace with `BUILD_TLS=yes`. During live execution it disables the default unauthenticated user (`default off`), requires ACL password authentication (`aegis_svc`), enforces *TLS 1.3*, encrypts every stored session payload with AES-256-GCM before writing it to memory, tracks per-IP token-bucket rate limits, and stores active SOAR IP quarantines and revoked JWT `jti` entries.

== Event-Driven Streaming Bus (`src/services/event_streaming.py`)

Microservice events flow across four topics: `aegis.auth.events`, `aegis.ledger.events`, `aegis.binary.telemetry`, and `aegis.siem.alerts`. The adapter configures Apache Kafka with `SASL_SSL` (`SCRAM-SHA-512`) and provides an embedded persistent JSONL broker so standalone demos work without external containers. Before any event is accepted, the bus enforces *topic writer ACLs*, checks *required JSON Schema fields*, and appends an *HMAC-SHA256 integrity signature* so post-write tampering is immediately detected.

// ===================== SECTION 6 =====================
#pagebreak()
= Memory Safety and Web-Based Binary Hardening

Python protects developers from direct pointer arithmetic, yet real-world cloud services frequently call C/C++ libraries or native helper binaries for high-speed parsing. A single defect inside a web-reachable native binary can leak secrets from memory or grant attackers remote code execution.

To demonstrate both *exploitation risk* and *modern mitigation*, `src/native/telemetry_parser.c` implements a structured frame parser (`MAGIC|COUNT|ITEM_SIZE|TAG|PAYLOAD`) built in two versions by `src/native/Makefile`:
- `telemetry_parser_vuln`: intentionally compiled without modern mitigations strictly for controlled, non-weaponized local comparison.
- `telemetry_parser_hardened`: the *only* binary invoked behind the authenticated endpoint `POST /api/v1/telemetry/parse-binary`.

#figure(
  image("/docs/assets/binary_and_siem_flow.svg", width: 92%),
  caption: [Execution and containment flow for web-submitted binary telemetry frames comparing hardened and unhardened builds.],
)

== Plain-English Explanation of the Three C Vulnerabilities & Fixes

1. *Format String Vulnerability (`CWE-134`):* In the vulnerable build, user-supplied `tag` is passed directly as the format string (`snprintf(buf, sizeof(buf), tag)`). Submitting `%08x.%08x.%08x.%08x` tricks `snprintf` into printing raw stack memory — leaking `"5652b62b.00000000.5652b629.004005f5"`. *Fix:* Strict character allowlist (`[a-zA-Z0-9._-]`), constant format specifier `"%s"`, and `-Werror=format-security`.
2. *Stack Buffer Overflow (`CWE-121`):* Unbounded `strcpy` copies any payload into a 64-byte stack buffer. Sending 160 `'B'` (`0x42`) characters overwrites the adjacent stack guard variable from `0x41414141` to `0x42424242` (`memory_corrupted: true`, exit `3`). *Fix:* Explicit `strnlen` bounds check, `memcpy` strictly capped below buffer size, and `explicit_bzero` memory scrubbing before return.
3. *16-Bit Integer Overflow (`CWE-190`):* Multiplying `count = 256` by `item_size = 256` inside a `uint16_t` wraps modulo `65,536` to `0`, silently bypassing the `MAX_FRAME_BYTES` check. *Fix:* `uint32_t` parsing with `__builtin_mul_overflow`, rejecting any overflow or oversized frame (`INTEGER_OVERFLOW_OR_LIMIT`).

== Binary Hardening Audit (`checksec 3.2.0` & `readelf -l`)

#table(
  columns: (1.05fr, 1.05fr, 1.2fr, 1.8fr),
  [*Mitigation*], [*Vulnerable Build*], [*Hardened Build*], [*What It Prevents*],
  [RELRO], [No RELRO], [*Full RELRO*], [Locks Global Offset Table read-only (`BIND_NOW`).],
  [Stack Canary], [No Canary Found], [*Canary Found*], [Detects stack corruption before function return.],
  [Intel CET (CFI)], [NO SHSTK / IBT], [*SHSTK & IBT*], [Hardware shadow stack & indirect branch checks.],
  [NX / Stack], [Disabled (`RWE`)], [*Enabled (`RW`)*], [Blocks executing injected data on the stack.],
  [PIE / ASLR], [PIE Disabled], [*PIE Enabled*], [Randomizes executable load address each run.],
  [FORTIFY], [No (0/5)], [*Yes (2/5)*], [Adds compile/runtime bounds checks to libc calls.],
  [Sandbox], [N/A (CLI only)], [*gVisor + No Shell*], [stdin pipe, 2s timeout, `runsc` kernel isolation.],
)

// ===================== SECTION 7 =====================
#pagebreak()
= Containers, Kubernetes, Policy-as-Code, and IaC

Hardening application code is insufficient if the container runs as `root` with write access to the filesystem or unrestricted cluster networking. Aegis applies *CIS Docker Benchmark* and *CIS Kubernetes Benchmark* controls declaratively so insecure deployments are rejected automatically before they start.

== Hardened Docker Architecture (`/docker`)

- *Multi-Stage Build (`docker/Dockerfile.api`):* Stage 1 (`debian:12.8-slim`) compiles `telemetry_parser_hardened` with full GCC hardening flags; Stage 2 (`python:3.12.8-slim-bookworm`) copies only the compiled read-only binary (`chmod 0555`) and Python dependencies — removing `gcc`, `make`, and headers from production images.
- *Non-Root & Read-Only:* Containers execute as unprivileged `USER 10001:10001` with `read_only: true`, `no-new-privileges:true`, `cap_drop: [ALL]`, resource limits, and explicit `HEALTHCHECK` probes.
- *Network Segmentation (`docker-compose.hardened.yml`):* Isolates services across four bridge networks — `edge_net`, `core_net` (internal), `data_net` (internal), and `siem_net` (internal) — preventing external callers from reaching Redis, Vault, OPA, or Kafka directly.

== Kubernetes Security & Helm Packaging (`/k8s`)

- *Pod Security Standards (`00-namespace-pss.yaml`):* Namespace `aegis-prod` sets `enforce: restricted`, `audit: restricted`, and `warn: restricted`.
- *Least-Privilege RBAC (`01-rbac.yaml`):* Disables automatic token mounting (`automountServiceAccountToken: false`) and grants read access only to the named runtime `ConfigMap`.
- *Default-Deny Networking (`02-network-policies.yaml`):* Blocks all pod ingress and egress by default, then explicitly allows only required ports (`8443`, `8181`, `6379`, `9093`, `8200`, DNS `53`).
- *gVisor Sandboxing (`03-runtimeclass.yaml`):* Assigns `runtimeClassName: aegis-gvisor-sandbox` (`runsc`) to isolate system calls for pods handling untrusted binary frames.
- *Helm Chart (`k8s/helm/aegis-platform/`):* Templates deployments, services, service accounts, and NetworkPolicies cleanly (`helm lint`: *0 charts failed*).

== Policy-as-Code: Kyverno v1.20 (CEL) and OPA Gatekeeper

Both engines enforce cluster guardrails automatically at admission time:
- *Kyverno v1.20 (`k8s/policies/kyverno-policies.yaml`):* Uses modern `policies.kyverno.io/v1 ValidatingPolicy` CEL expressions (migrated off legacy `ClusterPolicy`, which Kyverno 1.20 removed) enforcing `runAsNonRoot: true`, `readOnlyRootFilesystem: true`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, and forbidding `:latest` tags. Verified result: *`pass: 10, fail: 0, warn: 0, error: 0`*.
- *OPA Gatekeeper & Rego (`k8s/policies/`):* Enforces identical invariants via `ConstraintTemplate` + unit-tested `k8s_admission.rego` (`opa test`: *`PASS: 9/9`*).

== Terraform + HashiCorp Vault Infrastructure-as-Code (`/iac`)

Rather than configuring Vault manually in a GUI, `iac/vault.tf`, `iac/kubernetes.tf`, and `iac/data_plane.tf` define the entire security control plane as version-controlled code:
- Enables `kv-v2` secrets (`secret/aegis/runtime`), `transit` AES-256-GCM encryption (`aegis-dek` with `deletion_allowed = false`, `exportable = false`, and automatic rotation), and `pki_int` (ECDSA P-384 short-lived mTLS certs).
- Configures Vault's *Kubernetes Auth backend* bound strictly to `aegis-api-sa` in `aegis-prod` with a least-privilege policy (`read` runtime secrets, `update` datakey/rotate only).
- Verified via `terraform fmt -check` and `terraform init -backend=false && terraform validate`: *`Success! The configuration is valid.`*

// ===================== SECTION 8 =====================
#pagebreak()
= DevSecOps Pipeline, AI/ML Detection, and SIEM/SOAR

Security must keep pace with continuous code changes. Aegis pairs a *fail-closed CI/CD pipeline* (blocking promotion on any critical flaw) with *runtime anomaly detection* and *automated incident containment* once services are running.

#figure(
  image("/docs/assets/devsecops_pipeline.svg", width: 94%),
  caption: [Six-stage DevSecOps CI/CD security pipeline automated locally via `ci/run_local_pipeline.sh` and mirrored in GitHub Actions and Jenkins.],
)

== Automated CI/CD Security Gates (`/ci`)

The repository provides CI definitions for *GitHub Actions* (`github-actions-devsecops.yml`), *Jenkins* (`Jenkinsfile`), *SonarQube* (`sonar-project.properties`), *CodeQL* (`codeql-config.yml` for Python and C/C++), and *OWASP ZAP* (`zap-api-scan.conf`). Locally, `./ci/run_local_pipeline.sh` executes 10 real checks end-to-end: GCC build, `checksec` + `readelf`, Bandit SAST, Hadolint, Trivy Config, Trivy FS (vulnerabilities + secrets), OPA Rego tests, Kyverno CLI apply, Helm lint/template + Terraform validate, `promtool`, and `pytest`.

== Hybrid AI/ML Threat and Anomaly Detection (`src/ai_ml/anomaly_detector.py`)

Rule-based filters catch known signatures, while machine learning detects unusual behavioral combinations. Aegis trains a *hybrid ensemble* combining two complementary models over 12 behavioral features (request rate, payload size, Shannon entropy, auth failures, endpoint spread, special-char ratio, format specifiers, binary frame ratio, internal IP flag, 4xx/5xx ratio, off-hours indicator, and session age):
- *`IsolationForest` (Unsupervised, 150 trees):* Trained strictly on *normal* traffic to flag unfamiliar zero-day outliers.
- *`RandomForestClassifier` (Supervised, 200 trees):* Trained across normal traffic plus 6 attack classes (credential stuffing, SQLi/XSS fuzzing, binary overflow probes, SSRF metadata probes, slow exfiltration, and adversarial evasion).
- *Combined Score & Integrity:* Final score `= 0.65 * P_RF + 0.35 * sigmoid(-3.5 * decision_IF)`. The serialized `joblib` model is checked against its *SHA-256 hash* before loading, preventing tampered-model deserialization.

#table(
  columns: (1.5fr, 0.85fr, 1.55fr, 0.85fr),
  [*Evaluation Metric (n=1,575 test)*], [*Value*], [*Top Feature Importance*], [*Weight*],
  [Accuracy / Precision / Recall / F1], [`1.0000`], [`error_4xx_5xx_ratio`], [`0.2505`],
  [ROC-AUC], [`1.0000`], [`off_hours_indicator`], [`0.2374`],
  [False Positive Rate (`FP=0`)], [`0.0000`], [`special_char_ratio`], [`0.1971`],
  [15% Adversarial Evasion Recall], [`1.0000`], [`session_age_seconds`], [`0.1025`],
)

*Transparency Note:* On the controlled 6,300-sample synthetic dataset (`TN=1,050, FP=0, FN=0, TP=525`), class boundaries are cleaner than in noisy production traffic. Real deployments require periodic retraining against labeled SOC incidents to maintain low false positives under concept drift.

== Observability, Falco, and IBM QRadar SIEM/SOAR (`/monitor`)

- *Prometheus, Grafana & Loki:* `/metrics` exposes real-time counters verified against 5 `promtool`-validated alert rules (`HighAuthFailureRate`, `BinaryExploitProbeDetected`, `SSRFProbeDetected`, `AIAnomalySpike`, `SOARQuarantineTriggered`).
- *Falco Runtime Rules (`aegis_falco_rules.yaml`):* Flags container shells (`sh`, `bash`, `curl`, `nc`), child-process execution by `telemetry_parser_hardened`, unauthorized reads of TLS private keys, and outbound connections to `169.254.169.254`.
- *IBM QRadar & SOAR:* Emits authentic *LEEF 2.0* syslog events paired with a custom DSM XML parser (`aegis_custom_dsm.xml`), 4 threat-hunting AQL queries (`qradar_aql_queries.sql`), and 4 automated SOAR playbooks (`PB-001`..`PB-004`) that quarantine attacker IPs in TLS 1.3 Redis and revoke active JWT tokens immediately.

// ===================== SECTION 9 =====================
#pagebreak()
= Empirical Verification Results and Live Evaluation

Every result below was produced directly by executing the installed workspace tools and live daemons — no mock or placeholder metrics are used.

== Automated Pipeline Scoreboard (`ci/run_local_pipeline.sh` — Exit Code 0)

#table(
  columns: (1.45fr, 0.85fr, 2.0fr, 0.55fr),
  [*Tool / Suite*], [*Version*], [*Measured Output*], [*Status*],
  [GCC 11+ & `checksec`], [3.2.0], [Full RELRO, Canary, CET, NX, PIE, FORTIFY enabled], [Pass],
  [Bandit SAST], [1.9.4], [0 High, 0 Medium, 19 Low (`2,844 LOC`)], [Pass],
  [Trivy FS (vulns + secrets)], [0.77.0], [0 Vulnerabilities, 0 Secrets (10 CVEs remediated)], [Pass],
  [Hadolint], [2.17.0], [0 errors, 0 warnings], [Pass],
  [Trivy Config], [0.77.0], [0 High / 0 Critical across 16 targets], [Pass],
  [OPA Rego Unit Tests], [1.23.3], [`PASS: 9/9` (authz + K8s admission)], [Pass],
  [Kyverno CLI (CEL)], [1.20.0], [`pass: 10, fail: 0, warn: 0, error: 0`], [Pass],
  [Helm Lint & Template], [4.3.3], [`1 chart(s) linted, 0 chart(s) failed`], [Pass],
  [Terraform fmt & validate], [1.17.3], [`Success! The configuration is valid.`], [Pass],
  [promtool Config & Rules], [3.17.0], [1 rule file, 5 alert rules valid], [Pass],
  [pytest Security Suite], [9.2.0], [`14 passed` in `10.65s` (incl. idempotent suite)], [Pass],
)

*Real Security Findings Remediated:* (1) Initial `trivy fs` caught *10 CVEs (1 Critical, 9 High)* in older pins (`PyJWT 2.10.1`, `cryptography 44.0.0`); upgrading to `2.15.1` and `51.0.1` eliminated all 10. (2) Initial Bandit flagged `B301` (`pickle.loads`); replacing it with SHA-256-verified `joblib` reduced Medium/High findings to *0*.

== Live Red Team vs. Blue Team Simulation & Web Console (`./run_live_demo.sh`)

All 4 daemons ran live simultaneously: `hashicorp-vault-live` (`:18200`), `redis-tls13-live` (`:16379`), `opa-server-live` (`:18181`, `0.31–0.96 ms` latency), and the FastAPI gateway + interactive monochrome Web Console (`http://127.0.0.1:18080/`). All `11/11` scenarios passed repeatedly with zero console errors:

#table(
  columns: (0.45fr, 1.5fr, 0.72fr, 0.55fr, 1.68fr),
  [*ID*], [*Attack / Defense Scenario*], [*MITRE*], [*HTTP*], [*Verified Result*],
  [T1], [JWT `alg:none` forgery], [T1550.001], [`401`], [Rejected (`Rejected algorithm: none`)],
  [T2], [Auditor → Confidential (BLP)], [T1078], [`403`], [OPA denied (`insufficient_clearance_blp`)],
  [T3], [SQL injection search], [T1190], [`400`], [Blocked (`sqli_attempt`)],
  [T4], [XSS payload create], [T1189], [`400`], [Blocked (`xss_attempt`)],
  [T5], [CSRF key rotation bypass], [T1552], [`403`], [OPA denied (`csrf_token_missing_or_invalid`)],
  [T6], [SSRF cloud metadata probe], [T1552.005], [`400`], [Blocked + SOAR quarantine & JTI revoke],
  [T7], [Credential stuffing (x6)], [T1110.001], [`403`], [`401 x5` then `403` quarantined],
  [T8], [Binary format string], [T1203], [`400`], [Hardened rejected; vuln leaked stack hex],
  [T9], [Binary stack overflow (160x B)], [T1203], [`400`], [Hardened rejected; vuln corrupted `0x42424242`],
  [T10], [AI high-entropy anomaly], [T1071], [`200`], [Flagged `risk_score=0.8531` + SOAR],
  [B1], [Authorized Vault key rotation], [Defense], [`200`], [Live Transit rotated `v1` → `v2` (and `v3+`)],
)

```text
LEEF:2.0|COMSATS-Aegis|ZeroTrustPlatform|1.0|BINARY_EXPLOIT_BLOCKED|devTime=Dec 25 2026 13:16:13 sev=9 src=198.51.100.77 mitreTechnique=T1203 msg=Hardened C parser blocked frame (FORMAT_OR_INVALID_TAG, len=42, fmt=4) entropy=4.166
LEEF:2.0|COMSATS-Aegis|ZeroTrustPlatform|1.0|AI_HIGH_RISK_ANOMALY|devTime=Dec 25 2026 13:16:13 sev=9 src=198.51.100.88 mitreTechnique=T1071 msg=AI ensemble detected anomaly risk_score=0.8531 aiScore=0.8531
LEEF:2.0|COMSATS-Aegis|ZeroTrustPlatform|1.0|KEY_ROTATED|devTime=Dec 25 2026 13:16:13 sev=3 src=10.0.10.10 mitreTechnique=T1552 msg=AES-256-GCM DEK rotated to vault-v3-5376de53 (hashicorp-vault-live)
```

// ===================== SECTION 10 =====================
#pagebreak()
= Multi-Framework Compliance Matrix, Scope Notes, and Conclusion

To demonstrate readiness for real enterprise governance, Aegis maps every implemented control across eight security frameworks and standards required by the CYC386 syllabus:

#table(
  columns: (1.25fr, 2.35fr, 1.2fr),
  [*Framework / Standard*], [*Key Controls Demonstrated in Aegis*], [*Primary Evidence*],
  [NIST CSF 2.0], [Govern, Identify, Protect, Detect, and Respond functions mapped across all 13 requirements (`SR-01..SR-13`).], [`docs/01_SRD_*`],
  [NIST SP 800-207], [Zero-Trust PEP/PDP separation (FastAPI + OPA), short-lived Vault secrets, TLS 1.3, dynamic risk thresholds.], [`src/security/`, `docs/03_*`],
  [OWASP ASVS v5.0 & API Top 10], [RS256 auth, encrypted sessions, BLP/RBAC access control, SQLi/XSS/CSRF/SSRF defense, memory safety, logging.], [`src/tests/`, `reports/02_*`],
  [SABSA], [Six-layer traceability from Contextual mission goals down to Operational SOAR playbooks.], [`docs/03_*`],
  [ISO/IEC 27001 & 27034], [Annex A (`A.5.15`, `A.8.3`, `A.8.9`, `A.8.15`, `A.8.16`, `A.8.24`, `A.8.28`) and application security controls.], [`reports/raw/`, `ci/`],
  [CSA CCM v4], [Cloud controls spanning IAM, CEK, IVS, LOG, AIS, TVM, SEF, and CCC domains.], [`iac/`, `k8s/`, `docker/`],
  [CIS Docker & K8s], [Non-root UID `10001`, RO rootfs, `cap_drop: ALL`, PSS `restricted`, default-deny NetworkPolicies, gVisor.], [`docker/`, `k8s/`, `reports/04_*`],
  [MITRE ATT&CK], [13 threats mapped (`T1040`, `T1071`, `T1078`, `T1110`, `T1189`, `T1190`, `T1203`, `T1550`, `T1552`, `T1611`) with SOAR.], [`docs/02_*`, `monitor/qradar/`],
)

== Honest Scope Boundaries and Enterprise Deployment Notes

Two components have documented environment boundaries outside an unprivileged Linux workstation:
1. *Docker Daemon & Live Kubernetes Cluster:* Starting Docker on Arch Linux requires host `sudo` privileges (`pacman` + `systemctl`). All Dockerfiles, hardened Compose topologies, Kubernetes manifests, Helm charts, Kyverno CEL policies, and OPA Gatekeeper constraints are complete and statically verified via `hadolint`, `trivy config`, `kyverno apply`, `opa test`, and `helm lint`.
2. *Commercial IBM QRadar Console:* A full QRadar virtual appliance requires proprietary licensing and 24--32 GB dedicated RAM. Aegis emits real *LEEF 2.0* syslog events, ships ready-to-import DSM XML (`aegis_custom_dsm.xml`), AQL hunting queries, and SOAR playbooks, and pairs them with a live local correlation and containment engine so the entire detection-to-response loop runs interactively on a laptop.

== Conclusion

The Aegis platform confirms that defense-in-depth is practical, testable, and understandable when designed in from the start of the SSDLC. Every layer — from a single line of C checking integer multiplication overflow to Terraform provisioning HashiCorp Vault and Kyverno enforcing restricted Kubernetes pods — works together and produces auditable evidence. With one command (`./run_live_demo.sh`), reviewers can authenticate, encrypt and decrypt records, rotate live Vault keys, replay 11 attack scenarios, compare vulnerable vs. hardened native binaries side by side, and inspect live QRadar `LEEF 2.0` telemetry and SOAR containment actions in real time.

#v(14mm)
#line(length: 100%, stroke: 0.5pt + luma(170))
#v(4pt)
#align(center)[
  #set text(size: 9pt, fill: luma(80))
  End of Report --- Aegis Zero-Trust Cloud-Native DevSecOps Platform \
  Shaharyar Khan (`FA23-BCT-037`) | Kamal Shah (`FA23-BCT-036`) | Instructor: Mr. Ahmad Nawaz \
  Department of Computer Science, COMSATS University Islamabad --- Fall 2026
]
