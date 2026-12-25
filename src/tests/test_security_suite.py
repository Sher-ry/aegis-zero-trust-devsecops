"""
Comprehensive security & functional test suite covering:
  - OAuth2/OIDC RS256 JWT & JWKS verification
  - OPA Zero-Trust RBAC/ABAC & Bell-LaPadula
  - AES-256-GCM encryption at rest & key rotation backwards-compatibility
  - TLS 1.3 Redis sessions & revocation
  - Kafka schema/ACL & HMAC tamper detection
  - SQLi, XSS, CSRF, SSRF API pentesting
  - Native C binary hardened vs vulnerable memory safety checks
  - AI/ML ensemble detection accuracy & SHA-256 model integrity
"""
from __future__ import annotations

import base64
import json
import subprocess
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from src.ai_ml.anomaly_detector import AegisAnomalyDetector
from src.security.crypto_vault import KeyRingCrypto
from src.security.input_guards import validate_outbound_url_ssrf
from src.services.app import create_app
from src.services.event_streaming import EventStreamingBus

ROOT = Path(__file__).resolve().parents[2]
HARDENED_BIN = ROOT / "src" / "native" / "bin" / "telemetry_parser_hardened"
VULN_BIN = ROOT / "src" / "native" / "bin" / "telemetry_parser_vuln"


@pytest.fixture()
def client() -> TestClient:
    return TestClient(create_app())


def _login(client: TestClient, username: str, password: str, mfa: str | None = None, ip: str = "10.1.0.10") -> dict:
    resp = client.post(
        "/api/v1/auth/token",
        json={"username": username, "password": password, "mfa_code": mfa},
        headers={"X-Demo-Source-IP": ip},
    )
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_oidc_discovery_and_jwks(client: TestClient) -> None:
    cfg = client.get("/.well-known/openid-configuration").json()
    assert cfg["id_token_signing_alg_values_supported"] == ["RS256"]
    jwks = client.get("/.well-known/jwks.json").json()
    assert jwks["keys"][0]["alg"] == "RS256"
    assert jwks["keys"][0]["kty"] == "RSA"


def test_security_headers_present(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert "max-age=" in r.headers["Strict-Transport-Security"]
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert "default-src 'none'" in r.headers["Content-Security-Policy"]


def test_jwt_alg_none_and_tampering_rejected(client: TestClient) -> None:
    h = base64.urlsafe_b64encode(b'{"alg":"none","typ":"JWT"}').rstrip(b"=").decode()
    p = base64.urlsafe_b64encode(b'{"sub":"eve","role":"admin"}').rstrip(b"=").decode()
    r = client.get("/api/v1/ledger/records", headers={"Authorization": f"Bearer {h}.{p}."})
    assert r.status_code == 401


def test_aes256_gcm_key_rotation_backwards_decrypt() -> None:
    kr = KeyRingCrypto()
    ct_v1 = kr.encrypt("sensitive-ledger-entry", aad=b"rec-1")
    old_kid = kr.active_kid
    rot = kr.rotate_key()
    assert rot["active_kid"] != old_kid
    # Older ciphertext still decrypts seamlessly under retained key ring
    assert kr.decrypt(ct_v1, aad=b"rec-1") == "sensitive-ledger-entry"
    ct_v2 = kr.reencrypt(ct_v1, aad=b"rec-1")
    assert rot["active_kid"] in ct_v2
    assert kr.decrypt(ct_v2, aad=b"rec-1") == "sensitive-ledger-entry"


def test_kafka_schema_acl_and_hmac_tamper_detection(tmp_path: Path) -> None:
    bus = EventStreamingBus(log_path=tmp_path / "kafka.jsonl")
    rec = bus.publish(
        "aegis.ledger.events",
        {"event_type": "create", "record_id": "r1", "actor": "shaharyar", "classification": "internal"},
    )
    assert bus.verify_envelope(rec)
    tampered = json.loads(json.dumps(rec))
    tampered["payload"]["classification"] = "public"
    assert not bus.verify_envelope(tampered)
    with pytest.raises(ValueError):
        bus.publish("aegis.ledger.events", {"event_type": "incomplete"})
    with pytest.raises(ValueError):
        bus.publish(
            "aegis.ledger.events",
            {"event_type": "create", "record_id": "r2", "actor": "rogue", "classification": "internal"},
            principal="untrusted-svc",
        )


def test_ledger_crud_and_blp_authorization(client: TestClient) -> None:
    admin = _login(client, "shaharyar", "AegisAdmin!2026", mfa="370037", ip="10.2.0.1")
    auditor = _login(client, "auditor", "AegisAudit!2026", ip="10.2.0.2")

    # Admin write succeeds with CSRF
    w = client.post(
        "/api/v1/ledger/records",
        json={"title": "Quarterly Audit", "payload": "verified-data-2026", "classification": "confidential"},
        headers={"Authorization": f"Bearer {admin['access_token']}", "X-CSRF-Token": admin["csrf_token"]},
    )
    assert w.status_code == 200, w.text

    # Write without CSRF denied by OPA
    w_nocsrf = client.post(
        "/api/v1/ledger/records",
        json={"title": "No CSRF", "payload": "blocked", "classification": "internal"},
        headers={"Authorization": f"Bearer {admin['access_token']}"},
    )
    assert w_nocsrf.status_code == 403

    # Auditor cannot read confidential (Bell-LaPadula no-read-up)
    r_denied = client.get(
        "/api/v1/ledger/records?classification=confidential",
        headers={"Authorization": f"Bearer {auditor['access_token']}"},
    )
    assert r_denied.status_code == 403

    # Admin can read decrypted confidential record
    r_ok = client.get(
        "/api/v1/ledger/records?classification=confidential",
        headers={"Authorization": f"Bearer {admin['access_token']}"},
    )
    assert r_ok.status_code == 200
    assert any(rec["payload"] == "verified-data-2026" for rec in r_ok.json()["records"])


def test_sqli_and_xss_api_pentest(client: TestClient) -> None:
    admin = _login(client, "shaharyar", "AegisAdmin!2026", mfa="370037", ip="10.2.0.3")
    hdr = {"Authorization": f"Bearer {admin['access_token']}", "X-CSRF-Token": admin["csrf_token"]}
    r_sqli = client.get("/api/v1/ledger/records?classification=internal&search=foo' UNION SELECT 1,2--", headers=hdr)
    assert r_sqli.status_code == 400
    r_xss = client.post(
        "/api/v1/ledger/records",
        json={"title": "<script>alert(1)</script>", "payload": "x", "classification": "internal"},
        headers=hdr,
    )
    assert r_xss.status_code == 400


def test_ssrf_defense_blocks_private_and_metadata(client: TestClient) -> None:
    assert not validate_outbound_url_ssrf("http://169.254.169.254/latest/meta-data/")[0]
    assert not validate_outbound_url_ssrf("https://127.0.0.1/admin")[0]
    assert not validate_outbound_url_ssrf("https://10.0.0.5/internal")[0]
    assert not validate_outbound_url_ssrf("https://hooks.aegis.example.com:8443/hook")[0]
    assert validate_outbound_url_ssrf("https://hooks.aegis.example.com/ingest")[0]

    kamal = _login(client, "kamal", "AegisAnalyst!2026", mfa="360036", ip="10.2.0.4")
    r = client.post(
        "/api/v1/webhooks/verify-endpoint",
        json={"target_url": "http://169.254.169.254/latest/meta-data/"},
        headers={"Authorization": f"Bearer {kamal['access_token']}", "X-Demo-Source-IP": "192.0.2.55"},
    )
    assert r.status_code == 400


def test_native_c_binary_hardened_vs_vulnerable(client: TestClient) -> None:
    assert HARDENED_BIN.exists() and VULN_BIN.exists()

    # Valid frame accepted by hardened binary
    valid = "AEGIS1|4|16|sensor-01|abcdef0123456789"
    p_ok = subprocess.run([str(HARDENED_BIN)], input=valid + "\n", text=True, capture_output=True, check=False)
    assert p_ok.returncode == 0
    assert json.loads(p_ok.stdout)["status"] == "accepted"

    # Format string leaks hex in vulnerable build, blocked cleanly in hardened build
    fmt = "AEGIS1|4|16|%08x.%08x.%08x|safe"
    p_vfmt = subprocess.run([str(VULN_BIN)], input=fmt + "\n", text=True, capture_output=True, check=False)
    p_hfmt = subprocess.run([str(HARDENED_BIN)], input=fmt + "\n", text=True, capture_output=True, check=False)
    assert "deadbeef" in p_vfmt.stdout.lower() or "." in p_vfmt.stdout
    assert p_hfmt.returncode == 2
    assert json.loads(p_hfmt.stdout)["code"] == "FORMAT_OR_INVALID_TAG"

    # Integer overflow wraps past MAX_FRAME_BYTES in 16-bit vuln build, rejected by hardened
    int_ovf = "AEGIS1|256|256|tag1|safe"
    p_vint = subprocess.run([str(VULN_BIN)], input=int_ovf + "\n", text=True, capture_output=True, check=False)
    p_hint = subprocess.run([str(HARDENED_BIN)], input=int_ovf + "\n", text=True, capture_output=True, check=False)
    assert json.loads(p_vint.stdout)["computed_bytes"] == 0
    assert p_hint.returncode == 2
    assert json.loads(p_hint.stdout)["code"] == "INTEGER_OVERFLOW_OR_LIMIT"

    # Stack buffer overflow corrupts guard in vuln build (64-byte buf), rejected by hardened (128-byte cap)
    bof = "AEGIS1|2|8|tag1|" + ("B" * 160)
    p_vbof = subprocess.run([str(VULN_BIN)], input=bof + "\n", text=True, capture_output=True, check=False)
    p_hbof = subprocess.run([str(HARDENED_BIN)], input=bof + "\n", text=True, capture_output=True, check=False)
    assert "true" in p_vbof.stdout or p_vbof.returncode != 0
    assert p_hbof.returncode == 2
    assert json.loads(p_hbof.stdout)["code"] == "PAYLOAD_BOUNDS_OR_CHAR_VIOLATION"

    # Web endpoint accepts valid frame and rejects malicious frame
    op = _login(client, "operator", "AegisOps!2026", ip="10.2.0.5")
    hdr = {"Authorization": f"Bearer {op['access_token']}", "X-Demo-Source-IP": "10.2.0.5"}
    w_ok = client.post("/api/v1/telemetry/parse-binary", json={"frame": valid}, headers=hdr)
    assert w_ok.status_code == 200
    w_bad = client.post("/api/v1/telemetry/parse-binary", json={"frame": fmt}, headers=hdr)
    assert w_bad.status_code == 400


def test_ai_ml_detector_accuracy_and_scoring() -> None:
    det = AegisAnomalyDetector()
    metrics = det.train_and_evaluate(save=True)
    assert metrics["roc_auc"] >= 0.98
    assert metrics["f1_score"] >= 0.95
    assert metrics["false_positive_rate"] <= 0.05

    normal_score = det.score_features({
        "req_rate_per_min": 18,
        "payload_size_bytes": 240,
        "payload_entropy": 4.0,
        "auth_failures_60s": 0,
        "unique_endpoints_60s": 3,
        "special_char_ratio": 0.03,
        "format_specifier_count": 0,
        "binary_frame_ratio": 0.05,
        "outbound_ip_is_internal": 0,
        "error_4xx_5xx_ratio": 0.01,
        "off_hours_indicator": 0,
        "session_age_seconds": 600,
    })
    assert not normal_score["is_anomalous"]
    assert normal_score["risk_score"] < 0.40


def test_credential_stuffing_triggers_soar_quarantine(client: TestClient) -> None:
    bad_ip = "203.0.113.200"
    for _ in range(5):
        r = client.post(
            "/api/v1/auth/token",
            json={"username": "shaharyar", "password": "incorrect"},
            headers={"X-Demo-Source-IP": bad_ip},
        )
        assert r.status_code == 401
    blocked = client.post(
        "/api/v1/auth/token",
        json={"username": "shaharyar", "password": "AegisAdmin!2026"},
        headers={"X-Demo-Source-IP": bad_ip},
    )
    assert blocked.status_code == 403
    assert blocked.json()["detail"] == "source_ip_quarantined"


def test_live_defense_console_and_csp_scoping(client: TestClient) -> None:
    r = client.get("/")
    assert r.status_code == 200
    assert "text/html" in r.headers["content-type"]
    assert "Aegis Zero-Trust" in r.text
    assert "FA23-BCT-037" in r.text
    assert "script-src 'self'" in r.headers["Content-Security-Policy"]
    assert "unsafe-inline" not in r.headers["Content-Security-Policy"]
    assert 'src="/assets/dashboard.js"' in r.text
    assert 'href="/assets/dashboard.css"' in r.text
    assert "onclick=" not in r.text
    assert "</script>" not in r.text.split('<script src="/assets/dashboard.js"')[0]

    rcss = client.get("/assets/dashboard.css")
    assert rcss.status_code == 200
    assert "text/css" in rcss.headers["content-type"]

    rjs = client.get("/assets/dashboard.js")
    assert rjs.status_code == 200
    assert "javascript" in rjs.headers["content-type"]

    rfav = client.get("/favicon.ico")
    assert rfav.status_code == 200
    assert rfav.headers["content-type"] == "image/png"

    # Ensure API routes keep strict default-src 'none' CSP
    rh = client.get("/health")
    assert "default-src 'none'" in rh.headers["Content-Security-Policy"]

    # Ensure /docs uses Swagger-compatible CSP instead of blocking scripts
    rd = client.get("/docs")
    assert rd.status_code == 200
    assert "cdn.jsdelivr.net" in rd.headers["Content-Security-Policy"]

    rl = client.get("/assets/comsats_logo.png")
    assert rl.status_code == 200
    assert rl.headers["content-type"] == "image/png"


def test_demo_telemetry_binary_compare_and_reset(client: TestClient) -> None:
    t = client.get("/api/v1/demo/telemetry")
    assert t.status_code == 200
    data = t.json()
    assert "metrics" in data and "recent_leef_lines" in data

    bc = client.post(
        "/api/v1/demo/binary-compare",
        json={"frame": "AEGIS1|4|16|%08x.%08x.%08x.%08x|normaldata"},
        headers={"X-Demo-Source-IP": "198.51.100.77"},
    )
    assert bc.status_code == 200
    pair = bc.json()
    assert pair["hardened"]["returncode"] == 2
    assert "FORMAT_OR_INVALID_TAG" in pair["hardened"]["stdout"]

    rs = client.post("/api/v1/demo/reset-quarantine")
    assert rs.status_code == 200
    assert rs.json()["status"] == "ok"


def test_demo_run_suite_idempotent(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    import src.demo.red_blue_simulation as sim_mod

    monkeypatch.setenv("AEGIS_SELF_URL", "")
    res1 = client.post("/api/v1/demo/run-suite")
    assert res1.status_code == 200
    d1 = res1.json()
    assert d1["passed_scenarios"] == 11 and d1["total_scenarios"] == 11

    res2 = client.post("/api/v1/demo/run-suite")
    assert res2.status_code == 200
    d2 = res2.json()
    assert d2["passed_scenarios"] == 11 and d2["total_scenarios"] == 11
