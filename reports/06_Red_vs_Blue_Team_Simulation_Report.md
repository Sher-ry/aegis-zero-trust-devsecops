# Red Team vs. Blue Team Live Simulation Report

**Project:** Aegis Cloud-Native Zero-Trust DevSecOps Platform  
**Course:** CYC386 — Secure Software Design & Development (Fall 2026)  
**Team Members:** Shaharyar Khan (`FA23-BCT-037`), Kamal Shah (`FA23-BCT-036`)  

---

## 1. Live Environment Topology

Executed end-to-end via `./run_live_demo.sh` against live local daemons (`mode: live-http:http://127.0.0.1:18080`, total duration `0.652 s`):
- **HashiCorp Vault 2.2.3 (dev server):** `hashicorp-vault-live` (`127.0.0.1:18200`, Transit AES-256-GCM + KV v2)
- **Redis 8.12.2 (TLS 1.3 + ACL):** `redis-tls13-live` (`127.0.0.1:16379`)
- **Open Policy Agent 1.23.3 (HTTP PDP):** `opa-server-live` (`127.0.0.1:18181`, sub-millisecond evaluation `0.33–0.96 ms`)
- **FastAPI Aegis Gateway:** `127.0.0.1:18080`
- **Event Bus:** HMAC-SHA256 signed topic broker (`28` published events)

## 2. Scenario Execution Results (`11/11 Passed`)

| ID | Scenario | MITRE ATT&CK | HTTP Code | Outcome |
|---|---|---|---|---|
| T1 | JWT `alg:none` Forgery | T1550.001 | `401` | Rejected (`Rejected algorithm: none`) |
| T2 | OPA Bell-LaPadula Privilege Escalation | T1078 | `403` | Denied (`insufficient_clearance_blp`) |
| T3 | SQL Injection via Search Parameter | T1190 | `400` | Blocked (`sqli_attempt`) |
| T4 | XSS Payload via Ledger Create | T1189 | `400` | Blocked (`xss_attempt`) |
| T5 | CSRF Bypass on Admin Key Rotation | T1552 | `403` | Denied (`csrf_token_missing_or_invalid`) |
| T6 | SSRF Cloud Metadata (`169.254.169.254`) | T1552.005 | `400` | Blocked + SOAR quarantine & JWT revoked |
| T7 | Credential Stuffing (5 fails + retry) | T1110.001 | `403` | `[401,401,401,401,401,403]` quarantined |
| T8 | Web Binary Format String (`%08x` x4) | T1203 | `400` | Blocked (`FORMAT_OR_INVALID_TAG`); vuln leaked hex |
| T9 | Web Binary Stack Overflow (160x `'B'`) | T1203 | `400` | Blocked (`PAYLOAD_BOUNDS_OR_CHAR_VIOLATION`); vuln corrupted `0x42424242` |
| T10 | AI/ML High-Entropy Overflow Probe | T1071 | `200` | Flagged `risk_score=0.8531` (`critical`) + SOAR |
| B1 | Authorized Admin Key Rotation (MFA+CSRF) | Defense | `200` | Live Vault Transit rotated `vault-v1-51e7c64c` -> `vault-v2-53584c9e` |

## 3. Automated SOAR Containment Actions (`4` Executed)

| Target IP | Action | Trigger Reason | MITRE |
|---|---|---|---|
| `203.0.113.66` | `QUARANTINE_IP_AND_REVOKE_TOKEN` | `critical_event:SSRF_METADATA_BLOCKED` | T1552.005 |
| `203.0.113.99` | `QUARANTINE_IP` | `brute_force_credential_stuffing` | T1110.001 |
| `198.51.100.77` | `QUARANTINE_IP_AND_REVOKE_TOKEN` | `critical_event:BINARY_EXPLOIT_BLOCKED` | T1203 |
| `198.51.100.88` | `QUARANTINE_IP_AND_REVOKE_TOKEN` | `critical_event:AI_HIGH_RISK_ANOMALY` | T1071 |

## 4. Captured IBM QRadar LEEF 2.0 Sample (`monitor/qradar/leef_sample_events.log`)

```text
LEEF:2.0|COMSATS-Aegis|ZeroTrustPlatform|1.0|QUARANTINED_IP_LOGIN_BLOCK|devTime=Dec 25 2026 12:36:29	sev=7	src=203.0.113.99	mitreTechnique=T1110	msg=Blocked login from SOAR-quarantined IP
LEEF:2.0|COMSATS-Aegis|ZeroTrustPlatform|1.0|BINARY_EXPLOIT_BLOCKED|devTime=Dec 25 2026 12:36:29	sev=9	src=198.51.100.77	mitreTechnique=T1203	msg=Hardened C parser blocked frame (FORMAT_OR_INVALID_TAG, len=42, fmt=4)	binarySignal=FORMAT_OR_INVALID_TAG	entropy=4.166
LEEF:2.0|COMSATS-Aegis|ZeroTrustPlatform|1.0|AI_HIGH_RISK_ANOMALY|devTime=Dec 25 2026 12:36:29	sev=9	src=198.51.100.88	mitreTechnique=T1071	msg=AI ensemble detected anomaly risk_score=0.8531	aiScore=0.8531
LEEF:2.0|COMSATS-Aegis|ZeroTrustPlatform|1.0|KEY_ROTATED|devTime=Dec 25 2026 12:36:29	sev=3	src=10.0.10.10	mitreTechnique=T1552	msg=AES-256-GCM DEK rotated to vault-v2-53584c9e (hashicorp-vault-live)
```

## 5. Prometheus `/metrics` Scrape Snapshot

```text
aegis_http_requests_total 27
aegis_auth_success_total 6
aegis_auth_failure_total 5
aegis_opa_allow_total 7
aegis_opa_deny_total 2
aegis_injection_blocks_total 2
aegis_ssrf_blocks_total 1
aegis_binary_blocked_total 2
aegis_ai_anomalies_total 1
aegis_key_rotations_total 1
aegis_siem_alerts_total 15
aegis_soar_actions_total 4
aegis_kafka_events_total 28
```
