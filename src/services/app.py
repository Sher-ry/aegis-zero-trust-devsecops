"""
Aegis Zero-Trust Cloud-Native Microservices API Gateway (FastAPI).
Integrates:
  - OAuth2.0 / OIDC RS256 JWT + JWKS discovery
  - Open Policy Agent (OPA) RBAC/ABAC + Bell-LaPadula authorization
  - HashiCorp Vault KV v2 / Transit + AES-256-GCM encryption at rest with rotation
  - TLS 1.3 Redis encrypted session management & rate limiting
  - Kafka SASL_SSL event bus adapter with JSON Schema Registry & HMAC signing
  - Parameterized SQLite ledger (SQLi-safe) + XSS/CSRF/SSRF guards
  - Isolated execution of hardened native C telemetry parser
  - AI/ML hybrid anomaly scoring
  - IBM QRadar LEEF 2.0 SIEM emitter + SOAR containment
  - Prometheus /metrics exporter
"""
from __future__ import annotations

import json
import math
import os
import sqlite3
import subprocess
import time
import uuid
from collections import Counter
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Dict, List, Optional

import bcrypt
import httpx
import jwt
from fastapi import FastAPI, Header, HTTPException, Request, Response
from fastapi.responses import FileResponse, HTMLResponse, PlainTextResponse
from pydantic import BaseModel, Field

from src.ai_ml.anomaly_detector import AegisAnomalyDetector
from src.services.dashboard_ui import DASHBOARD_CSS, DASHBOARD_HTML, DASHBOARD_JS
from src.security.auth_oidc_opa import OIDCProvider, OPAAuthorizer
from src.security.crypto_vault import KeyRingCrypto, VaultClient
from src.security.input_guards import (
    CSRFManager,
    SECURITY_HEADERS,
    inspect_payload_threats,
    sanitize_text_output,
    validate_outbound_url_ssrf,
)
from src.services.event_streaming import EventStreamingBus
from src.services.redis_cache import SecureRedisStore
from src.services.siem_correlator import QRadarSIEMCorrelator

ROOT_DIR = Path(__file__).resolve().parents[2]
DB_PATH = ROOT_DIR / "runtime" / "data" / "aegis_ledger.sqlite3"
HARDENED_PARSER = ROOT_DIR / "src" / "native" / "bin" / "telemetry_parser_hardened"


def _shannon_entropy(text: str) -> float:
    if not text:
        return 0.0
    counts = Counter(text)
    length = len(text)
    return -sum((c / length) * math.log2(c / length) for c in counts.values())


class TokenRequest(BaseModel):
    username: str = Field(min_length=3, max_length=64)
    password: str = Field(min_length=4, max_length=128)
    mfa_code: Optional[str] = Field(default=None, max_length=12)


class LedgerCreateRequest(BaseModel):
    title: str = Field(min_length=1, max_length=120)
    payload: str = Field(min_length=1, max_length=2048)
    classification: str = Field(default="internal", pattern="^(public|internal|confidential|restricted)$")


class WebhookVerifyRequest(BaseModel):
    target_url: str = Field(min_length=8, max_length=512)


class BinaryFrameRequest(BaseModel):
    frame: str = Field(min_length=1, max_length=4096)


class AIScoreRequest(BaseModel):
    req_rate_per_min: float = 20.0
    payload_size_bytes: float = 250.0
    payload_entropy: float = 4.1
    auth_failures_60s: float = 0.0
    unique_endpoints_60s: float = 3.0
    special_char_ratio: float = 0.04
    format_specifier_count: float = 0.0
    binary_frame_ratio: float = 0.0
    outbound_ip_is_internal: float = 0.0
    error_4xx_5xx_ratio: float = 0.02
    off_hours_indicator: float = 0.0
    session_age_seconds: float = 300.0


class AegisState:
    def __init__(self) -> None:
        self.vault = VaultClient()
        self.vault.bootstrap_dev_mounts()
        self.crypto = KeyRingCrypto(vault_client=self.vault)
        self.oidc = OIDCProvider()
        self.opa = OPAAuthorizer()
        self.csrf = CSRFManager()
        self.redis = SecureRedisStore(crypto=self.crypto)
        self.bus = EventStreamingBus()
        self.siem = QRadarSIEMCorrelator(self.redis, self.oidc, self.bus)
        self.ai = AegisAnomalyDetector()
        self.ai.load() or self.ai.train_and_evaluate(save=True)

        # In-memory bcrypt-hashed demo directory (zero plaintext passwords)
        self.users: Dict[str, Dict[str, Any]] = {
            "shaharyar": {
                "hash": bcrypt.hashpw(b"AegisAdmin!2026", bcrypt.gensalt(rounds=4)),
                "role": "admin",
                "mfa_secret": "370037",
            },
            "kamal": {
                "hash": bcrypt.hashpw(b"AegisAnalyst!2026", bcrypt.gensalt(rounds=4)),
                "role": "analyst",
                "mfa_secret": "360036",
            },
            "operator": {
                "hash": bcrypt.hashpw(b"AegisOps!2026", bcrypt.gensalt(rounds=4)),
                "role": "operator",
                "mfa_secret": None,
            },
            "auditor": {
                "hash": bcrypt.hashpw(b"AegisAudit!2026", bcrypt.gensalt(rounds=4)),
                "role": "auditor",
                "mfa_secret": None,
            },
        }

        self.metrics: Dict[str, int] = {
            "http_requests_total": 0,
            "auth_success_total": 0,
            "auth_failure_total": 0,
            "opa_allow_total": 0,
            "opa_deny_total": 0,
            "injection_blocks_total": 0,
            "ssrf_blocks_total": 0,
            "binary_accepted_total": 0,
            "binary_blocked_total": 0,
            "ai_anomalies_total": 0,
            "key_rotations_total": 0,
        }
        self._init_db()

    def _init_db(self) -> None:
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ledger_records (
                    record_id TEXT PRIMARY KEY,
                    actor TEXT NOT NULL,
                    classification TEXT NOT NULL,
                    title_sanitized TEXT NOT NULL,
                    payload_ciphertext TEXT NOT NULL,
                    integrity_sha256 TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )
            conn.commit()


state: AegisState


def create_app() -> FastAPI:
    global state
    state = AegisState()

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield

    app = FastAPI(
        title="Aegis Zero-Trust Platform API",
        version="1.0.0",
        description="CYC386 Secure Software Design & Development - COMSATS University Islamabad",
        lifespan=lifespan,
    )

    @app.middleware("http")
    async def security_headers_and_metrics(request: Request, call_next):
        state.metrics["http_requests_total"] += 1
        response = await call_next(request)
        path = request.url.path
        for hdr, val in SECURITY_HEADERS.items():
            response.headers[hdr] = val
        # Keep strict default-src 'none' on all API routes; scope browser UI CSP only to HTML pages.
        if path == "/":
            response.headers["Content-Security-Policy"] = (
                "default-src 'self'; script-src 'self'; "
                "style-src 'self'; img-src 'self' data:; "
                "connect-src 'self'; frame-ancestors 'none'; base-uri 'none'"
            )
            response.headers["Cache-Control"] = "no-cache"
        elif path in ("/assets/dashboard.css", "/assets/dashboard.js"):
            response.headers["Cache-Control"] = "no-cache"
        elif path in ("/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json"):
            response.headers["Content-Security-Policy"] = (
                "default-src 'self' https://cdn.jsdelivr.net; "
                "script-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "style-src 'self' 'unsafe-inline' https://cdn.jsdelivr.net; "
                "img-src 'self' data: https://fastapi.tiangolo.com; "
                "connect-src 'self'; frame-ancestors 'none'"
            )
        return response

    def _client_ip(request: Request) -> str:
        fwd = request.headers.get("X-Demo-Source-IP")
        if fwd and os.environ.get("AEGIS_ALLOW_DEMO_IP_HEADER", "1") == "1":
            return fwd[:64]
        return request.client.host if request.client else "127.0.0.1"

    def _authenticate(authorization: Optional[str]) -> Dict[str, Any]:
        if not authorization or not authorization.startswith("Bearer "):
            raise HTTPException(status_code=401, detail="missing_bearer_token")
        token = authorization.split(" ", 1)[1].strip()
        try:
            claims = state.oidc.verify_token(token)
        except jwt.PyJWTError as exc:
            raise HTTPException(status_code=401, detail=f"invalid_token:{exc}") from exc
        if state.redis.is_token_revoked(claims["jti"]):
            raise HTTPException(status_code=401, detail="token_revoked")
        if state.redis.get_session(claims["jti"]) is None:
            raise HTTPException(status_code=401, detail="session_expired_or_missing")
        return claims

    def _authorize(
        claims: Dict[str, Any],
        action: str,
        classification: str,
        source_ip: str,
        csrf_token: Optional[str] = None,
        risk_score: float = 0.08,
    ) -> None:
        csrf_ok = True
        if action in ("write", "rotate_keys"):
            csrf_ok = state.csrf.verify(csrf_token or "", claims["jti"], claims["sub"])
        inp = {
            "authenticated": True,
            "role": claims["role"],
            "action": action,
            "classification": classification,
            "mfa_verified": bool(claims.get("mfa", False)),
            "csrf_valid": csrf_ok,
            "source_quarantined": state.redis.is_ip_quarantined(source_ip),
            "risk_score": risk_score,
        }
        allowed, reasons = state.opa.evaluate(inp)
        if allowed:
            state.metrics["opa_allow_total"] += 1
            return
        state.metrics["opa_deny_total"] += 1
        state.siem.emit(
            event_id="OPA_POLICY_DENY",
            severity=6,
            source_ip=source_ip,
            mitre_technique="T1078",
            summary=f"OPA denied {action} on {classification} for {claims['sub']}: {reasons}",
            subject=claims["sub"],
            jti=claims["jti"],
        )
        raise HTTPException(status_code=403, detail={"error": "opa_denied", "reasons": reasons})

    @app.get("/health")
    def health() -> Dict[str, Any]:
        if state.opa.last_engine == "uninitialized":
            try:
                with httpx.Client(timeout=0.5) as client:
                    if client.get(f"{state.opa.opa_url}/health").status_code == 200:
                        state.opa.last_engine = "opa-server-live"
            except Exception:
                pass
        return {
            "status": "ok",
            "vault_mode": state.vault.mode,
            "redis_mode": state.redis.mode,
            "kafka_mode": state.bus.mode,
            "opa_last_engine": state.opa.last_engine,
            "active_dek_kid": state.crypto.active_kid,
        }

    def _ensure_demo_enabled() -> None:
        if os.environ.get("AEGIS_DEMO_CONSOLE_ENABLED", "1") != "1":
            raise HTTPException(status_code=404, detail="demo_console_disabled")

    @app.get("/", response_class=HTMLResponse, include_in_schema=False)
    def live_console() -> HTMLResponse:
        _ensure_demo_enabled()
        return HTMLResponse(content=DASHBOARD_HTML)

    @app.get("/assets/dashboard.css", include_in_schema=False)
    def dashboard_css() -> Response:
        _ensure_demo_enabled()
        return Response(content=DASHBOARD_CSS, media_type="text/css; charset=utf-8")

    @app.get("/assets/dashboard.js", include_in_schema=False)
    def dashboard_js() -> Response:
        _ensure_demo_enabled()
        return Response(content=DASHBOARD_JS, media_type="application/javascript; charset=utf-8")

    @app.get("/favicon.ico", include_in_schema=False)
    def favicon() -> FileResponse:
        logo_path = ROOT_DIR / "docs" / "assets" / "comsats_logo.png"
        if not logo_path.exists():
            raise HTTPException(status_code=404, detail="favicon_not_found")
        return FileResponse(logo_path, media_type="image/png")

    @app.get("/assets/comsats_logo.png", include_in_schema=False)
    def comsats_logo() -> FileResponse:
        logo_path = ROOT_DIR / "docs" / "assets" / "comsats_logo.png"
        if not logo_path.exists():
            raise HTTPException(status_code=404, detail="logo_not_found")
        return FileResponse(logo_path, media_type="image/png")

    @app.get("/api/v1/demo/telemetry", include_in_schema=False)
    def demo_telemetry() -> Dict[str, Any]:
        _ensure_demo_enabled()
        leef_lines: List[str] = []
        if state.siem.leef_path.exists():
            leef_lines = state.siem.leef_path.read_text(encoding="utf-8", errors="replace").splitlines()[-15:]
        kafka_events: List[Dict[str, Any]] = []
        if state.bus.log_path.exists():
            for raw_line in state.bus.log_path.read_text(encoding="utf-8", errors="replace").splitlines()[-8:]:
                try:
                    kafka_events.append(json.loads(raw_line))
                except json.JSONDecodeError:
                    continue
        return {
            "metrics": dict(state.metrics),
            "siem_alerts_total": len(state.siem.alerts),
            "soar_actions_total": len(state.siem.soar_actions),
            "recent_alerts": state.siem.alerts[-15:],
            "recent_soar_actions": state.siem.soar_actions[-10:],
            "recent_leef_lines": leef_lines,
            "recent_kafka_events": kafka_events,
        }

    @app.post("/api/v1/demo/binary-compare", include_in_schema=False)
    def demo_binary_compare(req: BinaryFrameRequest, request: Request) -> Dict[str, Any]:
        _ensure_demo_enabled()
        from src.demo.red_blue_simulation import _run_binary_pair

        pair = _run_binary_pair(req.frame)
        hard = pair.get("hardened", {})
        if hard.get("returncode", 0) != 0:
            state.metrics["binary_blocked_total"] += 1
            src_ip = _client_ip(request)
            if src_ip in ("127.0.0.1", "::1", "testclient"):
                src_ip = "198.51.100.75"
            fmt_count = req.frame.count("%")
            sev = 9 if (fmt_count >= 2 or len(req.frame) > 150) else 6
            state.siem.emit(
                event_id="BINARY_EXPLOIT_BLOCKED",
                severity=sev,
                source_ip=src_ip,
                mitre_technique="T1203",
                summary=f"Demo console binary compare blocked frame (len={len(req.frame)}, fmt={fmt_count})",
                subject="demo-console",
                extra={"binarySignal": "HARDENED_REJECT", "entropy": round(_shannon_entropy(req.frame), 3)},
            )
        else:
            state.metrics["binary_accepted_total"] += 1
        return pair

    @app.post("/api/v1/demo/reset-quarantine", include_in_schema=False)
    def demo_reset_quarantine() -> Dict[str, Any]:
        _ensure_demo_enabled()
        demo_ips = [
            "127.0.0.1",
            "::1",
            "10.0.10.10",
            "10.0.10.20",
            "10.0.10.21",
            "10.0.10.22",
            "10.0.10.25",
            "10.0.10.30",
            "198.51.100.12",
            "198.51.100.13",
            "198.51.100.14",
            "198.51.100.75",
            "198.51.100.77",
            "198.51.100.78",
            "198.51.100.88",
            "203.0.113.50",
            "203.0.113.66",
            "203.0.113.99",
        ]
        for ip in demo_ips:
            state.redis.clear_quarantine(ip)
            state.redis.clear_rate_limits(f"auth:{ip}")
        state.siem._auth_failures.clear()
        return {"status": "ok", "cleared_ips": len(demo_ips)}

    @app.post("/api/v1/demo/run-suite", include_in_schema=False)
    def demo_run_suite() -> Dict[str, Any]:
        _ensure_demo_enabled()
        from src.demo.red_blue_simulation import run_simulation

        # Clear stale demo IP quarantines and auth rate-limit buckets so repeated runs are idempotent
        demo_reset_quarantine()
        target_url = os.environ.get("AEGIS_SELF_URL", "http://127.0.0.1:18080")
        return run_simulation(target_url)

    @app.get("/.well-known/openid-configuration")
    def openid_config() -> Dict[str, Any]:
        return state.oidc.openid_configuration()

    @app.get("/.well-known/jwks.json")
    def jwks() -> Dict[str, Any]:
        return state.oidc.jwks()

    @app.post("/api/v1/auth/token")
    def issue_token(req: TokenRequest, request: Request) -> Dict[str, Any]:
        src_ip = _client_ip(request)
        if state.redis.is_ip_quarantined(src_ip):
            state.siem.emit(
                event_id="QUARANTINED_IP_LOGIN_BLOCK",
                severity=7,
                source_ip=src_ip,
                mitre_technique="T1110",
                summary="Blocked login from SOAR-quarantined IP",
                subject=req.username,
            )
            raise HTTPException(status_code=403, detail="source_ip_quarantined")

        allowed_rate, _ = state.redis.check_rate_limit(f"auth:{src_ip}", limit=30, window_seconds=60)
        if not allowed_rate:
            raise HTTPException(status_code=429, detail="rate_limit_exceeded")

        user = state.users.get(req.username)
        if not user or not bcrypt.checkpw(req.password.encode("utf-8"), user["hash"]):
            state.metrics["auth_failure_total"] += 1
            state.siem.emit(
                event_id="AUTH_FAILURE",
                severity=5,
                source_ip=src_ip,
                mitre_technique="T1110.001",
                summary=f"Failed authentication for user={req.username}",
                subject=req.username,
            )
            state.bus.publish(
                "aegis.auth.events",
                {"event_type": "auth_failure", "subject": req.username, "source_ip": src_ip, "outcome": "deny"},
            )
            raise HTTPException(status_code=401, detail="invalid_credentials")

        mfa_ok = bool(user["mfa_secret"] and req.mfa_code == user["mfa_secret"])
        token, claims = state.oidc.issue_token(subject=req.username, role=user["role"], mfa_verified=mfa_ok)
        csrf_tok = state.csrf.generate(claims["jti"], req.username)
        state.redis.store_session(
            claims["jti"],
            {"sub": req.username, "role": user["role"], "mfa": mfa_ok, "ip": src_ip},
            ttl_seconds=900,
        )
        state.metrics["auth_success_total"] += 1
        state.bus.publish(
            "aegis.auth.events",
            {"event_type": "auth_success", "subject": req.username, "source_ip": src_ip, "outcome": "allow"},
        )
        return {
            "access_token": token,
            "token_type": "Bearer",
            "expires_in": 900,
            "role": user["role"],
            "mfa_verified": mfa_ok,
            "csrf_token": csrf_tok,
        }

    @app.post("/api/v1/ledger/records")
    def create_record(
        req: LedgerCreateRequest,
        request: Request,
        authorization: Optional[str] = Header(default=None),
        x_csrf_token: Optional[str] = Header(default=None),
    ) -> Dict[str, Any]:
        src_ip = _client_ip(request)
        claims = _authenticate(authorization)
        _authorize(claims, "write", req.classification, src_ip, csrf_token=x_csrf_token)

        threats = inspect_payload_threats(req.title) + inspect_payload_threats(req.payload)
        if threats:
            state.metrics["injection_blocks_total"] += 1
            state.siem.emit(
                event_id="INJECTION_BLOCKED",
                severity=7,
                source_ip=src_ip,
                mitre_technique="T1190",
                summary=f"Blocked input injection ({','.join(sorted(set(threats)))})",
                subject=claims["sub"],
                jti=claims["jti"],
            )
            raise HTTPException(status_code=400, detail={"error": "malicious_input_blocked", "threats": sorted(set(threats))})

        rec_id = str(uuid.uuid4())
        safe_title = sanitize_text_output(req.title, max_len=120)
        ct = state.crypto.encrypt(req.payload, aad=rec_id.encode("utf-8"))
        digest = state.crypto.digest_sha256(req.payload)
        created_at = time.time()

        with sqlite3.connect(DB_PATH) as conn:
            conn.execute(
                """
                INSERT INTO ledger_records
                    (record_id, actor, classification, title_sanitized, payload_ciphertext, integrity_sha256, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (rec_id, claims["sub"], req.classification, safe_title, ct, digest, created_at),
            )
            conn.commit()

        state.bus.publish(
            "aegis.ledger.events",
            {
                "event_type": "ledger_record_created",
                "record_id": rec_id,
                "actor": claims["sub"],
                "classification": req.classification,
            },
        )
        return {
            "record_id": rec_id,
            "classification": req.classification,
            "title_sanitized": safe_title,
            "encryption_kid": state.crypto.active_kid,
            "integrity_sha256": digest,
        }

    @app.get("/api/v1/ledger/records")
    def list_records(
        request: Request,
        classification: str = "internal",
        search: Optional[str] = None,
        authorization: Optional[str] = Header(default=None),
    ) -> Dict[str, Any]:
        src_ip = _client_ip(request)
        claims = _authenticate(authorization)
        _authorize(claims, "read", classification, src_ip)

        if search:
            threats = inspect_payload_threats(search)
            if threats:
                state.metrics["injection_blocks_total"] += 1
                state.siem.emit(
                    event_id="SQLI_QUERY_BLOCKED",
                    severity=7,
                    source_ip=src_ip,
                    mitre_technique="T1190",
                    summary=f"Blocked SQLi/XSS query parameter: {','.join(threats)}",
                    subject=claims["sub"],
                    jti=claims["jti"],
                )
                raise HTTPException(status_code=400, detail={"error": "malicious_query_blocked", "threats": threats})

        # Strictly parameterized SQLite query
        with sqlite3.connect(DB_PATH) as conn:
            conn.row_factory = sqlite3.Row
            if search:
                rows = conn.execute(
                    "SELECT * FROM ledger_records WHERE classification = ? AND title_sanitized LIKE ? ORDER BY created_at DESC LIMIT 50",
                    (classification, f"%{search}%"),
                ).fetchall()
            else:
                rows = conn.execute(
                    "SELECT * FROM ledger_records WHERE classification = ? ORDER BY created_at DESC LIMIT 50",
                    (classification,),
                ).fetchall()

        results: List[Dict[str, Any]] = []
        for row in rows:
            try:
                plaintext = state.crypto.decrypt(row["payload_ciphertext"], aad=row["record_id"].encode("utf-8"))
            except KeyError:
                plaintext = "[encrypted-with-previous-ephemeral-key]"
            results.append(
                {
                    "record_id": row["record_id"],
                    "actor": row["actor"],
                    "classification": row["classification"],
                    "title_sanitized": row["title_sanitized"],
                    "payload": plaintext,
                    "integrity_sha256": row["integrity_sha256"],
                }
            )
        return {"count": len(results), "records": results}

    @app.post("/api/v1/webhooks/verify-endpoint")
    def verify_webhook(
        req: WebhookVerifyRequest,
        request: Request,
        authorization: Optional[str] = Header(default=None),
    ) -> Dict[str, Any]:
        src_ip = _client_ip(request)
        claims = _authenticate(authorization)
        _authorize(claims, "verify_webhook", "confidential", src_ip)

        ok, reason = validate_outbound_url_ssrf(req.target_url)
        if not ok:
            state.metrics["ssrf_blocks_total"] += 1
            sev = 9 if "metadata" in reason or "loopback" in reason or "169.254" in req.target_url else 7
            state.siem.emit(
                event_id="SSRF_METADATA_BLOCKED" if sev >= 9 else "SSRF_ENDPOINT_BLOCKED",
                severity=sev,
                source_ip=src_ip,
                mitre_technique="T1552.005",
                summary=f"Blocked outbound SSRF attempt ({reason}): {req.target_url[:80]}",
                subject=claims["sub"],
                jti=claims["jti"],
            )
            raise HTTPException(status_code=400, detail={"error": "ssrf_blocked", "reason": reason})
        return {"allowed": True, "reason": reason}

    @app.post("/api/v1/telemetry/parse-binary")
    def parse_binary(
        req: BinaryFrameRequest,
        request: Request,
        authorization: Optional[str] = Header(default=None),
    ) -> Dict[str, Any]:
        src_ip = _client_ip(request)
        claims = _authenticate(authorization)
        _authorize(claims, "parse_binary", "internal", src_ip)

        if not HARDENED_PARSER.exists():
            raise HTTPException(status_code=503, detail="hardened_binary_not_built")

        # Execute hardened native binary strictly via argv-less stdin pipe inside timeout
        try:
            proc = subprocess.run(
                [str(HARDENED_PARSER)],
                input=req.frame + "\n",
                text=True,
                capture_output=True,
                timeout=2.0,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            state.metrics["binary_blocked_total"] += 1
            raise HTTPException(status_code=408, detail="binary_sandbox_timeout") from exc

        try:
            parsed = json.loads(proc.stdout.strip() or "{}")
        except json.JSONDecodeError:
            parsed = {"status": "rejected", "code": "UNPARSEABLE_OUTPUT"}

        if proc.returncode != 0 or parsed.get("status") != "accepted":
            state.metrics["binary_blocked_total"] += 1
            entropy = round(_shannon_entropy(req.frame), 3)
            fmt_count = req.frame.count("%")
            sev = 9 if (fmt_count >= 2 or len(req.frame) > 180 or parsed.get("code") == "INTEGER_OVERFLOW_OR_LIMIT") else 6
            state.siem.emit(
                event_id="BINARY_EXPLOIT_BLOCKED",
                severity=sev,
                source_ip=src_ip,
                mitre_technique="T1203",
                summary=f"Hardened C parser blocked frame ({parsed.get('code')}, len={len(req.frame)}, fmt={fmt_count})",
                subject=claims["sub"],
                jti=claims["jti"],
                extra={"binarySignal": parsed.get("code", "UNKNOWN"), "entropy": entropy},
            )
            state.bus.publish(
                "aegis.binary.telemetry",
                {"event_type": "binary_frame_blocked", "build": "hardened", "outcome": "blocked", "source_ip": src_ip},
            )
            raise HTTPException(status_code=400, detail={"error": "binary_frame_rejected", "parser_response": parsed})

        state.metrics["binary_accepted_total"] += 1
        state.bus.publish(
            "aegis.binary.telemetry",
            {"event_type": "binary_frame_accepted", "build": "hardened", "outcome": "accepted", "source_ip": src_ip},
        )
        return parsed

    @app.post("/api/v1/ai/score")
    def score_ai(
        req: AIScoreRequest,
        request: Request,
        authorization: Optional[str] = Header(default=None),
    ) -> Dict[str, Any]:
        src_ip = _client_ip(request)
        claims = _authenticate(authorization)
        _authorize(claims, "ai_score", "internal", src_ip)

        result = state.ai.score_features(req.model_dump())
        if result["is_anomalous"]:
            state.metrics["ai_anomalies_total"] += 1
            sev = 9 if result["risk_score"] >= 0.85 else 6
            state.siem.emit(
                event_id="AI_HIGH_RISK_ANOMALY",
                severity=sev,
                source_ip=src_ip,
                mitre_technique="T1071",
                summary=f"AI ensemble detected anomaly risk_score={result['risk_score']}",
                subject=claims["sub"],
                jti=claims["jti"],
                extra={"aiScore": result["risk_score"]},
            )
        return result

    @app.post("/api/v1/admin/rotate-keys")
    def rotate_keys(
        request: Request,
        authorization: Optional[str] = Header(default=None),
        x_csrf_token: Optional[str] = Header(default=None),
    ) -> Dict[str, Any]:
        src_ip = _client_ip(request)
        claims = _authenticate(authorization)
        _authorize(claims, "rotate_keys", "restricted", src_ip, csrf_token=x_csrf_token)

        info = state.crypto.rotate_key()
        state.metrics["key_rotations_total"] += 1
        state.siem.emit(
            event_id="KEY_ROTATED",
            severity=3,
            source_ip=src_ip,
            mitre_technique="T1552",
            summary=f"AES-256-GCM DEK rotated to {info['active_kid']} ({info['vault_mode']})",
            subject=claims["sub"],
            jti=claims["jti"],
        )
        return info

    @app.get("/api/v1/siem/summary")
    def siem_summary(authorization: Optional[str] = Header(default=None)) -> Dict[str, Any]:
        claims = _authenticate(authorization)
        if claims["role"] not in ("admin", "analyst", "auditor"):
            raise HTTPException(status_code=403, detail="forbidden")
        return {
            "alerts_count": len(state.siem.alerts),
            "soar_actions_count": len(state.siem.soar_actions),
            "recent_alerts": state.siem.alerts[-10:],
            "recent_soar_actions": state.siem.soar_actions[-10:],
        }

    @app.get("/metrics", response_class=PlainTextResponse)
    def metrics() -> str:
        lines = [
            "# HELP aegis_requests_total Total HTTP requests handled by Aegis Gateway",
            "# TYPE aegis_requests_total counter",
        ]
        for k, v in state.metrics.items():
            lines.append(f"aegis_{k} {v}")
        lines.append(f"aegis_siem_alerts_total {len(state.siem.alerts)}")
        lines.append(f"aegis_soar_actions_total {len(state.siem.soar_actions)}")
        lines.append(f"aegis_kafka_events_total {state.bus.published_count}")
        return "\n".join(lines) + "\n"

    return app


app = create_app()
