// Matching 15-Slide Minimalistic 16:9 Monochrome Defense Deck (PDF Companion to .pptx)
// COMSATS University Islamabad - CYC386 Fall 2026

#set page(
  paper: "presentation-16-9",
  margin: (top: 12mm, bottom: 11mm, left: 14mm, right: 14mm),
  footer: context {
    if counter(page).get().first() > 1 [
      #line(length: 100%, stroke: 0.45pt + luma(185))
      #v(2pt)
      #set text(size: 8.5pt, fill: luma(90), font: ("Liberation Sans", "DejaVu Sans"))
      #grid(
        columns: (1fr, auto),
        [CYC386 --- Aegis Zero-Trust DevSecOps Platform | COMSATS University Islamabad],
        [Slide #counter(page).display("1 / 1", both: true)],
      )
    ]
  },
)

#set text(font: ("Liberation Sans", "DejaVu Sans"), size: 11pt, fill: rgb("#111111"))
#set par(leading: 0.58em, spacing: 0.65em)

#let slide(title, subtitle: "", body) = [
  #pagebreak()
  #text(size: 16.5pt, weight: "bold")[#title]
  #if subtitle != "" [
    #v(-4pt)
    #text(size: 9.5pt, fill: luma(90))[#subtitle]
  ]
  #v(-4pt)
  #line(length: 100%, stroke: 0.8pt + rgb("#222222"))
  #v(5pt)
  #body
]

#set table(
  stroke: (x, y) => (
    top: if y == 0 { 0.85pt + rgb("#222222") } else { 0.35pt + luma(185) },
    bottom: 0.45pt + luma(170),
    left: none,
    right: none,
  ),
  fill: (x, y) => if y == 0 { luma(238) } else { none },
  inset: (x: 6pt, y: 4.5pt),
)

// Slide 1
#align(center + horizon)[
  #image("/docs/assets/comsats_logo.png", width: 28mm)
  #v(4mm)
  #text(size: 12pt, weight: "bold", fill: luma(40))[COMSATS University Islamabad --- Department of Computer Science]
  #v(2mm)
  #text(size: 10pt, fill: luma(90))[CYC386: Secure Software Design & Development #h(6pt)|#h(6pt) Fall 2026 Final Lab Defense]
  #v(7mm)
  #line(length: 60%, stroke: 0.8pt + rgb("#222222"))
  #v(5mm)
  #text(size: 24pt, weight: "bold")[Aegis: End-to-End Zero-Trust \ Cloud-Native DevSecOps Platform]
  #v(5mm)
  #line(length: 60%, stroke: 0.8pt + rgb("#222222"))
  #v(7mm)
  #text(size: 11.5pt, weight: "bold")[
    Shaharyar Khan (`FA23-BCT-037`) #h(10pt)|#h(10pt) Kamal Shah (`FA23-BCT-036`)
  ]
  #v(2mm)
  #text(size: 10.5pt, fill: luma(80))[
    Instructor: Mr. Ahmad Nawaz #h(10pt)|#h(10pt) Defense Date: December 26, 2026
  ]
]

// Slide 2
#slide("1. Project Scope, Objectives & Team Ownership", subtitle: "Covering all 7 SSDLC phases and 13 security domains in the CYC386 Fall 2026 guidelines")[
  #table(
    columns: (1.05fr, 0.85fr, 2.5fr),
    [*Team Member*], [*Registration*], [*Primary Responsibilities*],
    [Shaharyar Khan], [`FA23-BCT-037`], [FastAPI microservices, Live Defense Web Console, C11 memory-safety hardening, Docker, Kubernetes, Kyverno/OPA, Helm chart, Terraform & HashiCorp Vault IaC.],
    [Kamal Shah], [`FA23-BCT-036`], [SRD & multi-framework compliance mapping, STRIDE/PASTA/DREAD threat model, API pentesting, AI/ML anomaly detector, Falco rules, QRadar DSM/AQL & SOAR.],
  )
  #v(8pt)
  - *Self-Contained Workspace:* All 14 DevSecOps CLI binaries, Python 3.12 runtime, TLS 1.3 certs, caches, and logs reside strictly inside `/home/sherry/SSDD_labFinal/`.
  - *Live Running Stack:* HashiCorp Vault `2.2.3`, Redis `8.12.2` (TLS 1.3 + ACL), OPA `1.23.3` HTTP server, and FastAPI run together via `./run_live_demo.sh`.
]

// Slide 3
#slide("2. C4 Container & Zero-Trust Architecture", subtitle: "NIST SP 800-207 separation of Policy Enforcement Point (FastAPI) and Policy Decision Point (OPA)")[
  #align(center)[#image("/docs/assets/c4_zero_trust_architecture.svg", width: 93%)]
]

// Slide 4
#slide("3. Six-Layer Defense-in-Depth Architecture", subtitle: "Layered controls limit blast radius even if one individual safeguard is bypassed")[
  #align(center)[#v(6mm)#image("/docs/assets/threat_defense_layers.svg", width: 96%)]
]

// Slide 5
#slide("4. Threat Modelling: STRIDE, PASTA, DREAD & MITRE ATT&CK", subtitle: "Average DREAD score (1–10) before controls (Inherent) vs. after controls (Residual)")[
  #table(
    columns: (1.35fr, 0.8fr, 0.65fr, 0.65fr, 2.0fr),
    [*Threat Scenario*], [*MITRE*], [*Inh.*], [*Res.*], [*Verified Control*],
    [JWT `alg:none` forgery], [T1550.001], [8.6], [1.6], [Pinned RS256, JWKS discovery, JTI revocation],
    [Credential stuffing], [T1110.001], [7.8], [2.0], [bcrypt, rate limit, SOAR IP quarantine (5 fails)],
    [Privilege escalation (BLP)], [T1078], [8.0], [1.4], [OPA RBAC/ABAC + Bell-LaPadula no-read-up],
    [SQLi / XSS injection], [T1190], [8.8], [1.6], [Parameterized SQL, escaping, strict CSP],
    [SSRF metadata probe], [T1552.005], [9.0], [1.8], [HTTPS allowlist, IP filter, SOAR quarantine],
    [Stack buffer overflow], [T1203], [9.4], [1.8], [Bounds check, Canary, PIE, NX, gVisor sandbox],
    [Format string leak], [T1203], [8.4], [1.2], [Allowlist + constant `"%s"` + `-Werror`],
    [Container escape / root], [T1611], [8.8], [2.0], [UID 10001, RO rootfs, `cap_drop: ALL`, PSS],
    [Supply-chain CVEs], [T1195.002], [7.8], [2.2], [Trivy FS/Config, Hadolint, Bandit gates],
  )
]

// Slide 6
#slide("5. Identity, OPA Policy Engine & HashiCorp Vault", subtitle: "Continuous authentication, authorization, and envelope encryption")[
  #table(
    columns: (1.1fr, 3.1fr),
    [*Component*], [*Design & Verified Security Mechanism*],
    [OAuth2.0 / OIDC JWT], [RSA-2048 RS256 signing; publishes `/.well-known/openid-configuration` and `/jwks.json`. Rejects `alg:none`, key confusion, and revoked JTIs.],
    [OPA Policy Engine], [Declarative `authz.rego` enforces RBAC, Bell-LaPadula clearance, Clark-Wilson CSRF, MFA for key rotation, IP quarantine, and AI risk `< 0.75` (`0.31–0.96 ms`).],
    [AES-256-GCM Crypto], [Fresh 96-bit nonce + AAD binding (`record_id` / `jti`). Versioned key ring decrypts older rotated records seamlessly.],
    [HashiCorp Vault 2.2.3], [Live KV v2 credentials + Transit AES-256-GCM rotation (`v1 -> v2 -> v3+`) + ECDSA P-384 internal CA generating TLS 1.3 leaf certs.],
  )
]

// Slide 7
#slide("6. Web/API Security Guards, TLS Redis & Signed Kafka", subtitle: "OWASP API Top 10 defenses and hardened data plane")[
  - *SQL Injection (SQLi):* Parameterized SQLite queries (`?`) + heuristic blocking (`T3` HTTP `400`).
  - *Cross-Site Scripting (XSS):* Payload filter (`T4` HTTP `400`), HTML escaping, and external JS with strict `script-src 'self'` CSP (zero `'unsafe-inline'`).
  - *CSRF Protection:* HMAC-SHA256 `X-CSRF-Token` bound to subject and JTI, verified inside OPA (`T5` HTTP `403`).
  - *SSRF Defense:* HTTPS port `443` allowlist; blocks loopback, RFC1918, and `169.254.169.254` (`T6` HTTP `400` + SOAR quarantine).
  - *Redis 8.12.2 (TLS 1.3 + ACL):* Compiled with `BUILD_TLS=yes`; default user disabled; encrypts sessions with AES-256-GCM.
  - *Apache Kafka Event Bus:* `SASL_SSL` / `SCRAM-SHA-512` adapter enforcing writer ACLs, JSON Schema checks, and HMAC-SHA256 envelopes.
]

// Slide 8
#slide("7. Web-Based Binary Hardening & SIEM / SOAR Flow", subtitle: "How untrusted frames are safely parsed, audited, scored, and contained")[
  #align(center)[#v(4mm)#image("/docs/assets/binary_and_siem_flow.svg", width: 96%)]
]

// Slide 9
#slide("8. Native C Memory Safety Audit (checksec 3.2.0)", subtitle: "Side-by-side compiler hardening of src/native/telemetry_parser.c")[
  #table(
    columns: (1.1fr, 1.15fr, 1.25fr, 1.4fr),
    [*Protection*], [*Vulnerable Build*], [*Hardened Build*], [*Effect*],
    [RELRO], [No RELRO], [Full RELRO (`BIND_NOW`)], [GOT marked read-only],
    [Stack Canary], [No Canary Found], [Canary Found], [Stops return-addr smash],
    [Intel CET (CFI)], [NO SHSTK & NO IBT], [SHSTK & IBT enabled], [Hardware CFI checks],
    [NX / GNU_STACK], [Disabled (`RWE`)], [Enabled (`RW`)], [No stack code exec],
    [PIE / ASLR], [PIE Disabled], [PIE Enabled], [Randomized base address],
    [FORTIFY_SOURCE], [No (0/5)], [Yes (2/5)], [Bounded libc hardening],
  )
  #v(6pt)
  - *Format String:* Vulnerable leaked `5652b62b.00000000.5652b629.004005f5`; hardened rejected `FORMAT_OR_INVALID_TAG` (HTTP `400`).
  - *Stack Overflow (160x `'B'`):* Vulnerable corrupted `0x41414141 -> 0x42424242`; hardened rejected safely via bounded `memcpy`.
]

// Slide 10
#slide("9. Docker, Kubernetes, Policy-as-Code & Terraform IaC", subtitle: "Declarative hardening aligned with CIS Docker & Kubernetes Benchmarks")[
  #table(
    columns: (1.15fr, 3.25fr),
    [*Layer*], [*Implemented Controls & Verification*],
    [Docker Multi-Stage], [Builds C binary in `debian:12.8-slim`; ships read-only (`0555`) in `python:3.12.8-slim-bookworm` as `USER 10001:10001`. Compose: `read_only: true`, `cap_drop: [ALL]`, segmented networks. Hadolint: 0 warnings.],
    [Kubernetes], [Namespace `aegis-prod` enforces PSS `restricted`, `automountServiceAccountToken: false`, default-deny `NetworkPolicy`, gVisor `RuntimeClass` (`runsc`), resource limits, and health probes.],
    [Policy-as-Code], [Modern Kyverno v1.20 CEL `ValidatingPolicy` (`pass: 10, fail: 0`) + OPA Gatekeeper & Rego (`PASS: 9/9`). Helm chart (`helm lint`: 0 failed).],
    [Terraform + Vault], [Provisions Vault `kv-v2`, `transit` AES-256-GCM auto-rotation, `pki_int` EC P-384, Kubernetes Auth, and K8s quotas (`terraform validate`: valid; Trivy Config: 0 High/Critical).],
  )
]

// Slide 11
#slide("10. Automated DevSecOps CI/CD Pipeline & Gates", subtitle: "Fail-closed gates executed locally via ./ci/run_local_pipeline.sh, GitHub Actions & Jenkins")[
  #align(center)[#v(4mm)#image("/docs/assets/devsecops_pipeline.svg", width: 98%)]
  #v(6pt)
  - *Real CVE Remediation:* Initial `trivy fs` caught 10 CVEs (1 Critical, 9 High) in `PyJWT 2.10.1` & `cryptography 44.0.0` -> patched to `2.15.1` & `51.0.1` (*0 Vulns / 0 Secrets*).
  - *Bandit SAST:* Replaced `pickle` with SHA-256 verified `joblib` -> *0 High, 0 Medium* across `2,844 LOC`.
]

// Slide 12
#slide("11. AI/ML Hybrid Anomaly Detection Engine", subtitle: "IsolationForest (unsupervised) + RandomForestClassifier (supervised) over 12 telemetry features")[
  #grid(
    columns: (1fr, 1fr),
    gutter: 16pt,
    table(
      columns: (1.5fr, 0.9fr),
      [*Metric (n=1,575 Test)*], [*Value*],
      [Total / Train / Test], [6,300 / 4,725 / 1,575],
      [Accuracy / Prec / Rec / F1], [`1.0000`],
      [ROC-AUC], [`1.0000`],
      [False Positive Rate], [`0.0000`],
      [15% Adv. Evasion Recall], [`1.0000`],
      [Live Probe Score (`T10`)], [`0.8531` (critical)],
    ),
    table(
      columns: (1.6fr, 0.8fr),
      [*Top Feature (RF)*], [*Weight*],
      [`error_4xx_5xx_ratio`], [`0.2505`],
      [`off_hours_indicator`], [`0.2374`],
      [`special_char_ratio`], [`0.1971`],
      [`session_age_seconds`], [`0.1025`],
      [`payload_entropy`], [`0.0649`],
      [`req_rate_per_min`], [`0.0517`],
    ),
  )
  #v(6pt)
  - *Model Integrity:* SHA-256 digest verified before `joblib.load`. *Transparency:* Synthetic benchmark shows cleaner separation than noisy production telemetry.
]

// Slide 13
#slide("12. Observability, Falco & IBM QRadar SIEM / SOAR", subtitle: "Real-time metrics, syscall monitoring, LEEF 2.0 emission, and automated containment")[
  #table(
    columns: (1.1fr, 3.2fr),
    [*Component*], [*Capabilities & Artifacts*],
    [Prometheus & Grafana], [Live `/metrics` exporter; `promtool` validates 5 alert rules (`HighAuthFailureRate`, `BinaryExploitProbeDetected`, `SSRFProbeDetected`, `AIAnomalySpike`, `SOARQuarantineTriggered`).],
    [Falco Rules], [4 custom rules detect container shells, `telemetry_parser_hardened` child exec, unauthorized TLS key reads, and `169.254.169.254` connections.],
    [Loki & Promtail], [Centralized log shipping of `runtime/logs/qradar_leef.log`.],
    [IBM QRadar & SOAR], [Authentic LEEF 2.0 emitter + custom DSM XML + 4 AQL hunting queries + 4 automated SOAR playbooks (`PB-001..PB-004`).],
  )
]

// Slide 14
#slide("13. Empirical Verification & Live Red / Blue Results", subtitle: "100% pass rate across automated CI gates and live multi-daemon attack simulation")[
  #grid(
    columns: (1fr, 1fr),
    gutter: 16pt,
    table(
      columns: (1.4fr, 1.1fr),
      [*Pipeline Gate*], [*Result*],
      [Bandit SAST (`2,844 LOC`)], [0 High / 0 Medium],
      [Trivy FS (vulns + secrets)], [0 Vulns / 0 Secrets],
      [Hadolint & Trivy Config], [0 Warn / 0 High-Crit],
      [OPA Rego Tests], [`PASS: 9/9`],
      [Kyverno v1.20 CEL], [`pass: 10, fail: 0`],
      [Helm & Terraform], [0 Failed / Valid],
      [`promtool` & `pytest`], [5 Rules / `14/14` Pass],
    ),
    table(
      columns: (1.5fr, 1.0fr),
      [*Live Red / Blue*], [*Outcome*],
      [`T1`: JWT `alg:none`], [`401` Rejected],
      [`T2`: OPA BLP escalation], [`403` Denied],
      [`T3–T4`: SQLi & XSS], [`400` Blocked],
      [`T5`: CSRF key rotation], [`403` Denied],
      [`T6`: SSRF metadata], [`400` + SOAR],
      [`T7`: Cred stuffing (x6)], [`401x5 -> 403`],
      [`T8–T10` & `B1`], [All Pass (`11/11`)],
    ),
  )
  #v(6pt)
  - *Live Browser QA:* Verified 0 console errors, live daemon status cards, side-by-side binary comparison, idempotent back-to-back `11/11` suite runs, and live Vault key rotation.
]

// Slide 15
#slide("14. Multi-Framework Compliance & Live Demonstration", subtitle: "Mapping across international standards and quick commands for oral defense")[
  #table(
    columns: (1.35fr, 3.0fr),
    [*Framework / Standard*], [*Demonstrated Alignment*],
    [NIST CSF 2.0 & SP 800-207], [Govern, Identify, Protect, Detect, Respond + PEP/PDP Zero-Trust architecture.],
    [OWASP ASVS v5.0 & API Top 10], [Auth, sessions, access control, SQLi/XSS/CSRF/SSRF defense, crypto, memory safety.],
    [SABSA & ISO 27001 / 27034], [Six-layer traceability + Annex A controls + automated SDLC verification.],
    [CSA CCM v4 & CIS Benchmarks], [UID `10001`, RO rootfs, PSS `restricted`, default-deny NetworkPolicies, gVisor.],
    [MITRE ATT&CK], [13 threats mapped, tested, alerted in LEEF 2.0, and auto-contained by SOAR.],
  )
  #v(10pt)
  #align(center)[
    *Live Defense Console:* `./run_live_demo.sh` #h(8pt) → #h(8pt) `http://127.0.0.1:18080/` \
    *Full Pipeline Audit:* `./ci/run_local_pipeline.sh` \
    #v(4mm)
    #text(size: 13pt, weight: "bold", fill: luma(60))[Thank You --- Questions & Live Demonstration]
  ]
]
