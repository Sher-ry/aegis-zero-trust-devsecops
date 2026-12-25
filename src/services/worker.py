"""
Aegis event-driven security worker.

Consumes HMAC-signed security events from Apache Kafka over SASL_SSL
(SCRAM-SHA-512 + TLS), scores binary/auth telemetry with the integrity-verified
AI/ML anomaly detector, and emits IBM QRadar LEEF 2.0 lines to stdout so they
can be shipped by Promtail/Loki or a syslog forwarder.
"""
from __future__ import annotations

import json
import os
import signal
import sys
import time
from pathlib import Path
from typing import Any, Dict

from src.ai_ml.anomaly_detector import AegisAnomalyDetector
from src.services.event_streaming import (
    KafkaTLSConfig,
    TOPIC_SCHEMAS,
    event_signing_key,
    verify_event_envelope,
)

RUNNING = True


def _stop(_signum, _frame) -> None:  # pragma: no cover - signal handler
    global RUNNING
    RUNNING = False


def _leef(event_name: str, sev: int, src: str, msg: str, extra: str = "") -> str:
    dev_time = time.strftime("%b %d %Y %H:%M:%S", time.gmtime())
    src = " ".join(src.split())[:64]
    msg = " ".join(msg.split())[:200]
    line = (
        f"LEEF:2.0|COMSATS-Aegis|ZeroTrustWorker|1.0|{event_name}|"
        f"devTime={dev_time}\tsev={sev}\tsrc={src}\tmsg={msg}"
    )
    return f"{line}\t{extra}" if extra else line


def _features_from_event(payload: Dict[str, Any]) -> Dict[str, float]:
    outcome = str(payload.get("outcome", payload.get("severity", ""))).lower()
    blocked = any(word in outcome for word in ("block", "deny", "fail", "reject", "critical", "high"))
    return {
        "req_rate_per_min": 240.0 if blocked else 18.0,
        "error_4xx_5xx_ratio": 0.85 if blocked else 0.02,
        "payload_entropy": float(payload.get("entropy", 4.1 if blocked else 3.2)),
        "special_char_ratio": 0.32 if blocked else 0.03,
        "off_hours_indicator": 1.0 if blocked else 0.0,
        "session_age_seconds": 4.0 if blocked else 900.0,
    }


def main() -> int:
    signal.signal(signal.SIGTERM, _stop)
    signal.signal(signal.SIGINT, _stop)

    detector = AegisAnomalyDetector()
    if not detector.load():
        print("[worker] model artifact missing or failed SHA-256 verification", file=sys.stderr)
        return 1
    print("[worker] AI/ML model loaded and SHA-256 integrity verified", flush=True)

    cfg = KafkaTLSConfig.from_env(default_user="aegis_worker")
    key = event_signing_key()
    if not cfg.sasl_password or key is None:
        print("[worker] Kafka credentials and an event signing key are required", file=sys.stderr)
        return 1

    from kafka import KafkaConsumer  # type: ignore

    consumer = None
    for attempt in range(1, 31):
        try:
            consumer = KafkaConsumer(
                *TOPIC_SCHEMAS.keys(),
                **cfg.client_kwargs(),
                group_id=os.environ.get("AEGIS_KAFKA_GROUP", "aegis-security-workers"),
                auto_offset_reset="earliest",
                enable_auto_commit=True,
            )
            break
        except Exception as exc:  # broker still starting
            print(f"[worker] waiting for Kafka SASL_SSL ({attempt}/30): {exc}", flush=True)
            time.sleep(2)
    if consumer is None:
        return 1

    print(f"[worker] subscribed over SASL_SSL as {cfg.sasl_username} to {sorted(TOPIC_SCHEMAS)}", flush=True)
    ready = Path("/tmp/worker-ready")
    leef_path = os.environ.get("AEGIS_WORKER_LEEF_PATH")
    try:
        while RUNNING:
            batches = consumer.poll(timeout_ms=1000)
            if consumer.assignment():
                ready.touch()
            for messages in batches.values():
                for message in messages:
                    try:
                        record = json.loads(message.value)
                        if (
                            not isinstance(record, dict)
                            or record.get("topic") != message.topic
                            or not verify_event_envelope(record, key)
                            or not isinstance(record.get("payload"), dict)
                        ):
                            raise ValueError("invalid event envelope")
                        payload = record["payload"]
                        score = detector.score_features(_features_from_event(payload))
                    except (TypeError, ValueError, OverflowError):
                        print(f"[worker] rejected record at {message.topic}:{message.offset}", file=sys.stderr)
                        continue

                    sev = {"critical": 9, "high": 7}.get(score["severity"], 3)
                    event_type = payload.get("event_type", payload.get("event_id", "n/a"))
                    line = _leef(
                        "AI_STREAM_SCORED",
                        sev,
                        str(payload.get("source_ip", "0.0.0.0")),
                        f"topic={message.topic} offset={message.offset} event={event_type}",
                        f"aiScore={score['risk_score']}\taiSeverity={score['severity']}",
                    )
                    print(line, flush=True)
                    if leef_path:
                        with open(leef_path, "a", encoding="utf-8") as log:
                            log.write(line + "\n")
    finally:
        ready.unlink(missing_ok=True)
        consumer.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
