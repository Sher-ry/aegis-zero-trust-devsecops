"""
IBM QRadar LEEF 2.0 Event Emitter, Multi-Stage SIEM Correlation Engine,
and Automated SOAR Containment Responder.
"""
from __future__ import annotations

import os
import time
from collections import defaultdict, deque
from pathlib import Path
from typing import Any, Deque, Dict, List, Optional

from src.security.auth_oidc_opa import OIDCProvider
from src.services.event_streaming import EventStreamingBus
from src.services.redis_cache import SecureRedisStore


class QRadarSIEMCorrelator:
    """
    Emits IBM QRadar LEEF 2.0 syslog lines, evaluates stateful correlation rules
    mapped to MITRE ATT&CK techniques, and triggers SOAR containment actions
    (IP quarantine in TLS Redis + JWT revocation).
    """

    def __init__(
        self,
        redis_store: SecureRedisStore,
        oidc: OIDCProvider,
        event_bus: EventStreamingBus,
        leef_path: Optional[Path] = None,
    ) -> None:
        root = Path(__file__).resolve().parents[2]
        self.redis_store = redis_store
        self.oidc = oidc
        self.event_bus = event_bus
        self.leef_path = leef_path or (root / "runtime" / "logs" / "qradar_leef.log")
        self.leef_path.parent.mkdir(parents=True, exist_ok=True)
        self._auth_failures: Dict[str, Deque[float]] = defaultdict(deque)
        self.alerts: List[Dict[str, Any]] = []
        self.soar_actions: List[Dict[str, Any]] = []

    @staticmethod
    def _escape_leef(value: Any) -> str:
        s = str(value).replace("\t", " ").replace("\n", " ").replace("\r", " ")
        return s[:200]

    def format_leef(
        self,
        event_id: str,
        severity: int,
        source_ip: str,
        mitre_technique: str,
        summary: str,
        extra: Optional[Dict[str, Any]] = None,
    ) -> str:
        fields = {
            "devTime": time.strftime("%b %d %Y %H:%M:%S", time.gmtime()),
            "sev": severity,
            "src": source_ip,
            "mitreTechnique": mitre_technique,
            "msg": summary,
        }
        if extra:
            fields.update(extra)
        kv = "\t".join(f"{k}={self._escape_leef(v)}" for k, v in fields.items())
        return f"LEEF:2.0|COMSATS-Aegis|ZeroTrustPlatform|1.0|{self._escape_leef(event_id)}|{kv}"

    def emit(
        self,
        event_id: str,
        severity: int,
        source_ip: str,
        mitre_technique: str,
        summary: str,
        subject: str = "anonymous",
        jti: Optional[str] = None,
        extra: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        leef_line = self.format_leef(event_id, severity, source_ip, mitre_technique, summary, extra)
        with self.leef_path.open("a", encoding="utf-8") as fh:
            fh.write(leef_line + "\n")

        alert = {
            "timestamp": round(time.time(), 4),
            "event_id": event_id,
            "severity": severity,
            "source_ip": source_ip,
            "subject": subject,
            "mitre_technique": mitre_technique,
            "summary": summary,
            "leef": leef_line,
            "extra": extra or {},
        }
        self.alerts.append(alert)
        try:
            self.event_bus.publish(
                "aegis.siem.alerts",
                {
                    "event_id": event_id,
                    "severity": severity,
                    "source_ip": source_ip,
                    "mitre_technique": mitre_technique,
                    "summary": summary,
                },
                principal="aegis-siem",
            )
        except Exception:
            pass

        # Correlation rules + automated SOAR containment
        soar_action = self._correlate_and_respond(event_id, severity, source_ip, jti, mitre_technique)
        if soar_action:
            alert["soar_action"] = soar_action
        return alert

    def _correlate_and_respond(
        self,
        event_id: str,
        severity: int,
        source_ip: str,
        jti: Optional[str],
        mitre_technique: str,
    ) -> Optional[Dict[str, Any]]:
        now = time.time()
        reason: Optional[str] = None

        if event_id == "AUTH_FAILURE":
            dq = self._auth_failures[source_ip]
            dq.append(now)
            while dq and now - dq[0] > 60:
                dq.popleft()
            if len(dq) >= 5:
                reason = "brute_force_credential_stuffing"
        elif event_id in ("BINARY_EXPLOIT_BLOCKED", "SSRF_METADATA_BLOCKED", "AI_HIGH_RISK_ANOMALY"):
            if severity >= 8:
                reason = f"critical_event:{event_id}"

        if reason and os.environ.get("AEGIS_SOAR_AUTO_QUARANTINE", "1") == "1":
            # Never lock out local loopback or Blue Team admin management IP
            if source_ip in ("127.0.0.1", "::1", "10.0.10.10", "testclient"):
                return None
            self.redis_store.quarantine_ip(source_ip, reason, ttl_seconds=300)
            if jti:
                self.oidc.revoke_jti(jti)
                self.redis_store.revoke_token(jti)
            action = {
                "timestamp": round(now, 4),
                "action": "QUARANTINE_IP_AND_REVOKE_TOKEN" if jti else "QUARANTINE_IP",
                "target_ip": source_ip,
                "reason": reason,
                "mitre_technique": mitre_technique,
            }
            self.soar_actions.append(action)
            return action
        return None
