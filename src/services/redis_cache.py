"""
Hardened TLS 1.3 Redis session & rate-limiter adapter with AES-256-GCM
encrypted session payloads and automatic in-memory encrypted fallback.
"""
from __future__ import annotations

import json
import os
import ssl
import time
from pathlib import Path
from typing import Any, Dict, Optional, Set, Tuple

import redis

from src.security.crypto_vault import KeyRingCrypto


class SecureRedisStore:
    """
    Stores encrypted sessions, revoked JWT IDs, quarantined IPs, and
    token-bucket rate-limit counters in TLS 1.3 Redis (with ACL auth).
    """

    def __init__(
        self,
        crypto: KeyRingCrypto,
        host: str = "127.0.0.1",
        port: int = 16379,
        username: Optional[str] = None,
        password: Optional[str] = None,
        ca_cert: Optional[Path] = None,
    ) -> None:
        root = Path(__file__).resolve().parents[2]
        self.crypto = crypto
        self.host = os.environ.get("AEGIS_REDIS_HOST", host)
        self.port = int(os.environ.get("AEGIS_REDIS_PORT", str(port)))
        self.username = username or os.environ.get("AEGIS_REDIS_USER", "aegis_svc")
        self.password = password or os.environ.get("AEGIS_REDIS_PASSWORD", "")
        self.ca_cert = ca_cert or (root / "runtime" / "certs" / "ca.crt")
        self.mode = "in-memory-encrypted-fallback"
        self._client: Optional[redis.Redis] = None
        self._mem_sessions: Dict[str, Tuple[str, float]] = {}
        self._mem_revoked: Set[str] = set()
        self._mem_quarantine: Dict[str, float] = {}
        self._mem_rates: Dict[str, Tuple[int, float]] = {}
        self.try_connect()

    def try_connect(self) -> bool:
        if not self.password or not self.ca_cert.exists():
            self.mode = "in-memory-encrypted-fallback"
            return False
        try:
            ssl_ctx = ssl.create_default_context(cafile=str(self.ca_cert))
            ssl_ctx.minimum_version = ssl.TLSVersion.TLSv1_3
            ssl_ctx.check_hostname = True
            client = redis.Redis(
                host=self.host,
                port=self.port,
                username=self.username,
                password=self.password,
                ssl=True,
                ssl_ca_certs=str(self.ca_cert),
                ssl_cert_reqs="required",
                ssl_min_version=ssl.TLSVersion.TLSv1_3,
                decode_responses=True,
                socket_connect_timeout=1.5,
                socket_timeout=1.5,
            )
            if client.ping():
                self._client = client
                self.mode = "redis-tls13-live"
                return True
        except Exception:
            self._client = None
            self.mode = "in-memory-encrypted-fallback"
        return False

    def store_session(self, jti: str, data: Dict[str, Any], ttl_seconds: int = 900) -> str:
        ciphertext = self.crypto.encrypt(json.dumps(data), aad=jti.encode("utf-8"))
        key = f"aegis:sess:{jti}"
        if self._client is not None:
            try:
                self._client.setex(key, ttl_seconds, ciphertext)
                return ciphertext
            except Exception:
                self.mode = "in-memory-encrypted-fallback"
        self._mem_sessions[key] = (ciphertext, time.time() + ttl_seconds)
        return ciphertext

    def get_session(self, jti: str) -> Optional[Dict[str, Any]]:
        key = f"aegis:sess:{jti}"
        raw: Optional[str] = None
        if self._client is not None:
            try:
                raw = self._client.get(key)
            except Exception:
                self.mode = "in-memory-encrypted-fallback"
        if raw is None and key in self._mem_sessions:
            val, exp = self._mem_sessions[key]
            if exp > time.time():
                raw = val
            else:
                self._mem_sessions.pop(key, None)
        if raw is None:
            return None
        return json.loads(self.crypto.decrypt(raw, aad=jti.encode("utf-8")))

    def revoke_token(self, jti: str, ttl_seconds: int = 1800) -> None:
        if self._client is not None:
            try:
                self._client.setex(f"aegis:revoked:{jti}", ttl_seconds, "1")
                self._client.delete(f"aegis:sess:{jti}")
                return
            except Exception:
                self.mode = "in-memory-encrypted-fallback"
        self._mem_revoked.add(jti)
        self._mem_sessions.pop(f"aegis:sess:{jti}", None)

    def is_token_revoked(self, jti: str) -> bool:
        if self._client is not None:
            try:
                return bool(self._client.exists(f"aegis:revoked:{jti}"))
            except Exception:
                self.mode = "in-memory-encrypted-fallback"
        return jti in self._mem_revoked

    def quarantine_ip(self, ip: str, reason: str, ttl_seconds: int = 600) -> None:
        if self._client is not None:
            try:
                self._client.setex(f"aegis:quarantine:{ip}", ttl_seconds, reason)
                return
            except Exception:
                self.mode = "in-memory-encrypted-fallback"
        self._mem_quarantine[ip] = time.time() + ttl_seconds

    def is_ip_quarantined(self, ip: str) -> bool:
        if self._client is not None:
            try:
                return bool(self._client.exists(f"aegis:quarantine:{ip}"))
            except Exception:
                self.mode = "in-memory-encrypted-fallback"
        exp = self._mem_quarantine.get(ip)
        if exp is None:
            return False
        if exp <= time.time():
            self._mem_quarantine.pop(ip, None)
            return False
        return True

    def clear_quarantine(self, ip: str) -> None:
        if self._client is not None:
            try:
                self._client.delete(f"aegis:quarantine:{ip}")
            except Exception:
                pass
        self._mem_quarantine.pop(ip, None)

    def clear_rate_limits(self, prefix_key: str) -> None:
        pattern = f"aegis:rl:{prefix_key}:*"
        if self._client is not None:
            try:
                keys = list(self._client.scan_iter(match=pattern))
                if keys:
                    self._client.delete(*keys)
            except Exception:
                pass
        prefix = f"aegis:rl:{prefix_key}:"
        for k in [key for key in self._mem_rates if key.startswith(prefix)]:
            self._mem_rates.pop(k, None)

    def check_rate_limit(self, key: str, limit: int = 60, window_seconds: int = 60) -> Tuple[bool, int]:
        bucket = f"aegis:rl:{key}:{int(time.time() // window_seconds)}"
        if self._client is not None:
            try:
                count = int(self._client.incr(bucket))
                if count == 1:
                    self._client.expire(bucket, window_seconds)
                return count <= limit, count
            except Exception:
                self.mode = "in-memory-encrypted-fallback"
        now = time.time()
        count, exp = self._mem_rates.get(bucket, (0, now + window_seconds))
        if now > exp:
            count, exp = 0, now + window_seconds
        count += 1
        self._mem_rates[bucket] = (count, exp)
        return count <= limit, count
