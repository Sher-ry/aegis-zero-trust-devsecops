"""
Event-Driven Streaming Bus (Apache Kafka SASL_SSL adapter + JSON Schema Registry
validation + HMAC-signed durable local topic log for standalone execution).
"""
from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple


# Lightweight JSON Schema Registry definitions enforcing strict event contracts
TOPIC_SCHEMAS: Dict[str, Dict[str, Any]] = {
    "aegis.auth.events": {
        "required": ["event_type", "subject", "source_ip", "outcome"],
        "acl_writers": {"aegis-api", "aegis-auth"},
    },
    "aegis.ledger.events": {
        "required": ["event_type", "record_id", "actor", "classification"],
        "acl_writers": {"aegis-api"},
    },
    "aegis.binary.telemetry": {
        "required": ["event_type", "build", "outcome", "source_ip"],
        "acl_writers": {"aegis-api", "aegis-sandbox"},
    },
    "aegis.siem.alerts": {
        "required": ["event_id", "severity", "source_ip", "mitre_technique", "summary"],
        "acl_writers": {"aegis-api", "aegis-siem", "aegis-ai"},
    },
}


def event_signing_key() -> Optional[bytes]:
    value = os.environ.get("AEGIS_EVENT_SIGNING_KEY")
    if value is None:
        return None
    key = bytes.fromhex(value)
    if len(key) != 32:
        raise ValueError("AEGIS_EVENT_SIGNING_KEY must contain 32 bytes in hex")
    return key


def verify_event_envelope(record: Dict[str, Any], key: bytes) -> bool:
    signature = record.get("hmac_sha256")
    if not isinstance(signature, str) or not signature.isascii():
        return False
    unsigned = {name: value for name, value in record.items() if name != "hmac_sha256"}
    canonical = json.dumps(unsigned, sort_keys=True, separators=(",", ":"))
    expected = hmac.new(key, canonical.encode("utf-8"), hashlib.sha256).hexdigest()
    return hmac.compare_digest(signature, expected)


@dataclass
class KafkaTLSConfig:
    bootstrap_servers: str = "kafka:9093"
    security_protocol: str = "SASL_SSL"
    sasl_mechanism: str = "SCRAM-SHA-512"
    sasl_username: str = "aegis_producer"
    sasl_password: str = ""
    ssl_cafile: str = "/app/runtime/certs/ca.crt"

    @classmethod
    def from_env(cls, default_user: str = "aegis_producer") -> "KafkaTLSConfig":
        return cls(
            bootstrap_servers=os.environ.get("AEGIS_KAFKA_BOOTSTRAP", "kafka:9093"),
            sasl_username=os.environ.get("AEGIS_KAFKA_USER", default_user),
            sasl_password=os.environ.get("AEGIS_KAFKA_PASSWORD", ""),
            ssl_cafile=os.environ.get("AEGIS_KAFKA_CAFILE", "/app/runtime/certs/ca.crt"),
        )

    def client_kwargs(self) -> Dict[str, Any]:
        """Common kafka-python-ng SASL_SSL (SCRAM-SHA-512 over TLS) client settings."""
        return {
            "bootstrap_servers": self.bootstrap_servers,
            "security_protocol": self.security_protocol,
            "sasl_mechanism": self.sasl_mechanism,
            "sasl_plain_username": self.sasl_username,
            "sasl_plain_password": self.sasl_password,
            "ssl_cafile": self.ssl_cafile,
            "ssl_check_hostname": True,
        }


class EventStreamingBus:
    """
    Validates topic ACLs & JSON schemas, HMAC-signs envelopes to detect tampering,
    persists topics to runtime/data/kafka_topics.jsonl, and optionally relays to
    a live Apache Kafka cluster when AEGIS_KAFKA_BOOTSTRAP is set.
    """

    def __init__(
        self,
        log_path: Optional[Path] = None,
        principal: str = "aegis-api",
        signing_key: Optional[bytes] = None,
    ) -> None:
        root = Path(__file__).resolve().parents[2]
        self.log_path = log_path or (root / "runtime" / "data" / "kafka_topics.jsonl")
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        self.principal = principal
        self._signing_key = signing_key or event_signing_key() or secrets.token_bytes(32)
        self._subscribers: Dict[str, List[Callable[[Dict[str, Any]], None]]] = {}
        self._published_count = 0
        self.mode = "embedded-signed-broker"
        self.kafka_config = KafkaTLSConfig.from_env()
        self._kafka_producer = None
        if os.environ.get("AEGIS_KAFKA_LIVE", "0") == "1":
            self._init_live_kafka()

    def _init_live_kafka(self) -> None:
        try:
            from kafka import KafkaProducer  # type: ignore

            producer = KafkaProducer(
                **self.kafka_config.client_kwargs(),
                value_serializer=lambda v: json.dumps(v).encode("utf-8"),
                acks="all",
                request_timeout_ms=5000,
                max_block_ms=5000,
            )
            if not producer.partitions_for(next(iter(TOPIC_SCHEMAS))):
                raise ConnectionError("Kafka topic metadata unavailable over SASL_SSL")
            self._kafka_producer = producer
            self.mode = "apache-kafka-sasl-ssl-live"
        except Exception:
            self._kafka_producer = None
            self.mode = "embedded-signed-broker"

    def validate_event(self, topic: str, payload: Dict[str, Any], principal: Optional[str] = None) -> Tuple[bool, str]:
        actor = principal or self.principal
        schema = TOPIC_SCHEMAS.get(topic)
        if schema is None:
            return False, f"unknown_topic:{topic}"
        if actor not in schema["acl_writers"]:
            return False, f"acl_denied:{actor}->topic:{topic}"
        missing = [k for k in schema["required"] if k not in payload]
        if missing:
            return False, f"schema_missing_fields:{','.join(missing)}"
        return True, "ok"

    def _sign(self, envelope_json: str) -> str:
        return hmac.new(self._signing_key, envelope_json.encode("utf-8"), hashlib.sha256).hexdigest()

    def verify_envelope(self, record: Dict[str, Any]) -> bool:
        return verify_event_envelope(record, self._signing_key)

    def subscribe(self, topic: str, handler: Callable[[Dict[str, Any]], None]) -> None:
        self._subscribers.setdefault(topic, []).append(handler)

    def publish(self, topic: str, payload: Dict[str, Any], principal: Optional[str] = None) -> Dict[str, Any]:
        ok, reason = self.validate_event(topic, payload, principal=principal)
        if not ok:
            raise ValueError(f"Kafka schema/ACL rejection: {reason}")

        self._published_count += 1
        unsigned = {
            "topic": topic,
            "offset": self._published_count,
            "timestamp": round(time.time(), 4),
            "principal": principal or self.principal,
            "payload": payload,
        }
        canonical = json.dumps(unsigned, sort_keys=True, separators=(",", ":"))
        record = {**unsigned, "hmac_sha256": self._sign(canonical)}

        with self.log_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(record) + "\n")

        if self._kafka_producer is not None:
            try:
                self._kafka_producer.send(topic, record).get(timeout=3)
                self.mode = "apache-kafka-sasl-ssl-live"
            except Exception:
                self.mode = "embedded-signed-broker"

        for handler in self._subscribers.get(topic, []):
            handler(record)
        return record

    @property
    def published_count(self) -> int:
        return self._published_count
