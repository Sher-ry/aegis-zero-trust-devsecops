"""
Controlled local Red Team vs Blue Team simulation against the Aegis Gateway.
Demonstrates defense-in-depth across:
  - OAuth2/OIDC & JWT algorithm tampering defense
  - Credential stuffing & automated SOAR IP quarantine
  - OPA RBAC/ABAC & Bell-LaPadula no-read-up enforcement
  - SQLi / XSS / CSRF defenses
  - SSRF cloud-metadata blocking
  - Web-based C binary exploitation defense (hardened vs vulnerable comparison)
  - AI/ML high-risk anomaly detection & QRadar LEEF 2.0 emission
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import httpx

ROOT = Path(__file__).resolve().parents[2]
REPORT_PATH = ROOT / "reports" / "raw" / "red_blue_simulation.json"
VULN_BIN = ROOT / "src" / "native" / "bin" / "telemetry_parser_vuln"
HARDENED_BIN = ROOT / "src" / "native" / "bin" / "telemetry_parser_hardened"


def _run_binary_pair(frame: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for label, path in (("vulnerable", VULN_BIN), ("hardened", HARDENED_BIN)):
        if not path.exists():
            out[label] = {"error": "binary_missing"}
            continue
        p = subprocess.run([str(path)], input=frame + "\n", text=True, capture_output=True, timeout=2.0, check=False)
        out[label] = {"returncode": p.returncode, "stdout": p.stdout.strip()[:260]}
    return out


def run_simulation(base_url: str | None = None) -> Dict[str, Any]:
    start = time.perf_counter()
    results: List[Dict[str, Any]] = []

    if base_url:
        client_cm = httpx.Client(base_url=base_url, timeout=5.0)
        mode = f"live-http:{base_url}"
    else:
        from fastapi.testclient import TestClient
        from src.services.app import create_app

        client_cm = TestClient(create_app())
        mode = "in-process-asgi"

    with client_cm as client:
        health = client.get("/health").json()

        # Login as analyst (Kamal) and admin (Shaharyar with MFA)
        kamal_auth = client.post(
            "/api/v1/auth/token",
            json={"username": "kamal", "password": "AegisAnalyst!2026", "mfa_code": "360036"},
            headers={"X-Demo-Source-IP": "10.0.10.20"},
        ).json()
        admin_auth = client.post(
            "/api/v1/auth/token",
            json={"username": "shaharyar", "password": "AegisAdmin!2026", "mfa_code": "370037"},
            headers={"X-Demo-Source-IP": "10.0.10.10"},
        ).json()
        auditor_auth = client.post(
            "/api/v1/auth/token",
            json={"username": "auditor", "password": "AegisAudit!2026"},
            headers={"X-Demo-Source-IP": "10.0.10.30"},
        ).json()

        kamal_hdr = {"Authorization": f"Bearer {kamal_auth.get('access_token', '')}", "X-Demo-Source-IP": "203.0.113.50"}
        admin_hdr = {
            "Authorization": f"Bearer {admin_auth.get('access_token', '')}",
            "X-CSRF-Token": admin_auth.get("csrf_token", ""),
            "X-Demo-Source-IP": "10.0.10.10",
        }
        auditor_hdr = {"Authorization": f"Bearer {auditor_auth.get('access_token', '')}", "X-Demo-Source-IP": "10.0.10.30"}

        # Scenario 1: JWT alg:none tampering
        import base64
        hdr_b64 = base64.urlsafe_b64encode(b'{"alg":"none","typ":"JWT"}').rstrip(b"=").decode()
        pay_b64 = base64.urlsafe_b64encode(b'{"sub":"attacker","role":"admin"}').rstrip(b"=").decode()
        forged_tok = f"{hdr_b64}.{pay_b64}."
        r1 = client.get("/api/v1/ledger/records?classification=restricted", headers={"Authorization": f"Bearer {forged_tok}"})
        results.append({
            "scenario": "T1_JWT_ALG_NONE_FORGERY",
            "mitre": "T1550.001",
            "expected": "401 blocked",
            "status_code": r1.status_code,
            "blocked": r1.status_code == 401,
            "detail": r1.text[:160],
        })

        # Scenario 2: Bell-LaPadula no-read-up (auditor -> confidential)
        r2 = client.get("/api/v1/ledger/records?classification=confidential", headers=auditor_hdr)
        results.append({
            "scenario": "T2_OPA_BLP_PRIVILEGE_ESCALATION",
            "mitre": "T1078",
            "expected": "403 OPA denied",
            "status_code": r2.status_code,
            "blocked": r2.status_code == 403,
            "detail": r2.text[:160],
        })

        # Scenario 3: SQL Injection via search param
        r3 = client.get(
            "/api/v1/ledger/records?classification=internal&search=' OR 1=1 --",
            headers={**admin_hdr, "X-Demo-Source-IP": "198.51.100.12"},
        )
        results.append({
            "scenario": "T3_SQL_INJECTION_SEARCH",
            "mitre": "T1190",
            "expected": "400 blocked",
            "status_code": r3.status_code,
            "blocked": r3.status_code == 400,
            "detail": r3.text[:160],
        })

        # Scenario 4: XSS injection via ledger create
        r4 = client.post(
            "/api/v1/ledger/records",
            json={"title": "<script>alert(1)</script>", "payload": "probe", "classification": "internal"},
            headers={**admin_hdr, "X-Demo-Source-IP": "198.51.100.13"},
        )
        results.append({
            "scenario": "T4_XSS_PAYLOAD_CREATE",
            "mitre": "T1189",
            "expected": "400 blocked",
            "status_code": r4.status_code,
            "blocked": r4.status_code == 400,
            "detail": r4.text[:160],
        })

        # Scenario 5: CSRF missing token on key rotation
        r5 = client.post(
            "/api/v1/admin/rotate-keys",
            headers={"Authorization": f"Bearer {admin_auth.get('access_token', '')}", "X-Demo-Source-IP": "198.51.100.14"},
        )
        results.append({
            "scenario": "T5_CSRF_KEY_ROTATION_BYPASS",
            "mitre": "T1552",
            "expected": "403 OPA CSRF denied",
            "status_code": r5.status_code,
            "blocked": r5.status_code == 403,
            "detail": r5.text[:160],
        })

        # Scenario 6: SSRF targeting cloud metadata 169.254.169.254
        r6 = client.post(
            "/api/v1/webhooks/verify-endpoint",
            json={"target_url": "http://169.254.169.254/latest/meta-data/iam/security-credentials/"},
            headers={**kamal_hdr, "X-Demo-Source-IP": "203.0.113.66"},
        )
        results.append({
            "scenario": "T6_SSRF_CLOUD_METADATA_PROBE",
            "mitre": "T1552.005",
            "expected": "400 SSRF blocked + SOAR quarantine",
            "status_code": r6.status_code,
            "blocked": r6.status_code == 400,
            "detail": r6.text[:160],
        })

        # Scenario 7: Credential stuffing (5 rapid failures -> SOAR IP quarantine)
        brute_codes = []
        for _ in range(6):
            br = client.post(
                "/api/v1/auth/token",
                json={"username": "shaharyar", "password": "wrongpassword"},
                headers={"X-Demo-Source-IP": "203.0.113.99"},
            )
            brute_codes.append(br.status_code)
        results.append({
            "scenario": "T7_CREDENTIAL_STUFFING_SOAR_QUARANTINE",
            "mitre": "T1110.001",
            "expected": "401x5 then 403 quarantined",
            "status_code": brute_codes[-1],
            "blocked": brute_codes[-1] == 403,
            "detail": f"codes={brute_codes}",
        })

        # Scenario 8: Web-reachable C binary format string leak probe
        fmt_frame = "AEGIS1|4|16|%08x.%08x.%08x.%08x|normaldata"
        bin_cmp_fmt = _run_binary_pair(fmt_frame)
        # Re-authenticate kamal on clean IP because previous SSRF triggered SOAR token revocation
        kamal2 = client.post(
            "/api/v1/auth/token",
            json={"username": "kamal", "password": "AegisAnalyst!2026", "mfa_code": "360036"},
            headers={"X-Demo-Source-IP": "10.0.10.21"},
        ).json()
        r8 = client.post(
            "/api/v1/telemetry/parse-binary",
            json={"frame": fmt_frame},
            headers={"Authorization": f"Bearer {kamal2.get('access_token', '')}", "X-Demo-Source-IP": "198.51.100.77"},
        )
        results.append({
            "scenario": "T8_WEB_BINARY_FORMAT_STRING",
            "mitre": "T1203",
            "expected": "vuln leaks stack hex; hardened web endpoint blocks (400)",
            "status_code": r8.status_code,
            "blocked": r8.status_code == 400,
            "binary_comparison": bin_cmp_fmt,
        })

        # Scenario 9: Web-reachable C binary stack buffer overflow (64-byte vuln buf, 128-byte hardened cap)
        ovf_frame = "AEGIS1|4|16|tag1|" + ("B" * 160)
        bin_cmp_ovf = _run_binary_pair(ovf_frame)
        kamal3 = client.post(
            "/api/v1/auth/token",
            json={"username": "kamal", "password": "AegisAnalyst!2026", "mfa_code": "360036"},
            headers={"X-Demo-Source-IP": "10.0.10.22"},
        ).json()
        r9 = client.post(
            "/api/v1/telemetry/parse-binary",
            json={"frame": ovf_frame},
            headers={"Authorization": f"Bearer {kamal3.get('access_token', '')}", "X-Demo-Source-IP": "198.51.100.78"},
        )
        results.append({
            "scenario": "T9_WEB_BINARY_STACK_OVERFLOW",
            "mitre": "T1203",
            "expected": "vuln corrupts guard_flag; hardened rejects safely (400)",
            "status_code": r9.status_code,
            "blocked": r9.status_code == 400,
            "binary_comparison": bin_cmp_ovf,
        })

        # Scenario 10: AI/ML high-entropy binary overflow anomaly detection (use separate session so admin stays unrevoked)
        op_ai = client.post(
            "/api/v1/auth/token",
            json={"username": "operator", "password": "AegisOps!2026"},
            headers={"X-Demo-Source-IP": "198.51.100.88"},
        ).json()
        r10 = client.post(
            "/api/v1/ai/score",
            json={
                "req_rate_per_min": 88,
                "payload_size_bytes": 3200,
                "payload_entropy": 7.4,
                "auth_failures_60s": 2,
                "unique_endpoints_60s": 3,
                "special_char_ratio": 0.42,
                "format_specifier_count": 8,
                "binary_frame_ratio": 0.95,
                "outbound_ip_is_internal": 0,
                "error_4xx_5xx_ratio": 0.91,
                "off_hours_indicator": 1.0,
                "session_age_seconds": 15,
            },
            headers={"Authorization": f"Bearer {op_ai.get('access_token', '')}", "X-Demo-Source-IP": "198.51.100.88"},
        )
        ai_data = r10.json()
        results.append({
            "scenario": "T10_AI_ANOMALY_DETECTION",
            "mitre": "T1071",
            "expected": "is_anomalous=true, risk_score>=0.85",
            "status_code": r10.status_code,
            "blocked": bool(ai_data.get("is_anomalous") and ai_data.get("risk_score", 0) >= 0.85),
            "detail": ai_data,
        })

        # Scenario 11: Legitimate admin key rotation succeeds with MFA + CSRF
        r11 = client.post("/api/v1/admin/rotate-keys", headers=admin_hdr)
        results.append({
            "scenario": "B1_LEGIT_KEY_ROTATION_VAULT",
            "mitre": "Defense",
            "expected": "200 key rotated",
            "status_code": r11.status_code,
            "blocked": r11.status_code == 200,
            "detail": r11.json(),
        })

        siem = client.get("/api/v1/siem/summary", headers=admin_hdr).json()
        metrics_txt = client.get("/metrics").text

    summary = {
        "mode": mode,
        "duration_seconds": round(time.perf_counter() - start, 3),
        "runtime_health": health,
        "total_scenarios": len(results),
        "passed_scenarios": sum(1 for r in results if r["blocked"]),
        "scenarios": results,
        "siem_alerts_count": siem.get("alerts_count", 0),
        "soar_actions_count": siem.get("soar_actions_count", 0),
        "sample_soar_actions": siem.get("recent_soar_actions", []),
        "metrics_snapshot": metrics_txt,
    }
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    REPORT_PATH.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    url = sys.argv[1] if len(sys.argv) > 1 else os.environ.get("AEGIS_API_URL")
    out = run_simulation(url)
    print(f"Red/Blue Simulation ({out['mode']}): {out['passed_scenarios']}/{out['total_scenarios']} passed | SIEM alerts: {out['siem_alerts_count']} | SOAR actions: {out['soar_actions_count']}")
    for sc in out["scenarios"]:
        mark = "PASS" if sc["blocked"] else "FAIL"
        print(f"  [{mark}] {sc['scenario']} -> HTTP {sc['status_code']}")
    sys.exit(0 if out["passed_scenarios"] == out["total_scenarios"] else 1)
