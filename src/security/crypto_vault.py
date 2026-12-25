"""
Cryptographic key management, AES-256-GCM encryption at rest,
key rotation, and HashiCorp Vault HTTP integration.
"""
from __future__ import annotations

import base64
import hashlib
import os
import secrets
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional, Tuple

import httpx
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF


@dataclass
class KeyRecord:
    kid: str
    key: bytes
    created_at: float = field(default_factory=time.time)
    active: bool = True


class VaultClient:
    """
    HTTP client for HashiCorp Vault (KV v2 + Transit AES-256-GCM engine).
    Connects to a live Vault server when AEGIS_VAULT_ADDR and AEGIS_VAULT_TOKEN
    are reachable, with a clearly labelled local ephemeral fallback for unit tests.
    """

    def __init__(
        self,
        addr: Optional[str] = None,
        token: Optional[str] = None,
        transit_key: str = "aegis-dek",
        timeout: float = 2.0,
    ) -> None:
        self.addr = (addr or os.environ.get("AEGIS_VAULT_ADDR", "http://127.0.0.1:18200")).rstrip("/")
        self.token = token or os.environ.get("AEGIS_VAULT_TOKEN", "")
        self.transit_key = transit_key
        self.timeout = timeout
        self.mode = "local-fallback"
        self._last_lease_id: Optional[str] = None

    def _headers(self) -> Dict[str, str]:
        return {"X-Vault-Token": self.token}

    def is_available(self) -> bool:
        if not self.token:
            return False
        try:
            with httpx.Client(timeout=self.timeout) as client:
                resp = client.get(f"{self.addr}/v1/sys/health", headers=self._headers())
                return resp.status_code in (200, 429, 472, 473)
        except Exception:
            return False

    def bootstrap_dev_mounts(self) -> bool:
        """Enable kv-v2 (if absent) and transit engine on a dev Vault instance."""
        if not self.is_available():
            self.mode = "local-fallback"
            return False
        try:
            with httpx.Client(timeout=self.timeout) as client:
                mounts = client.get(f"{self.addr}/v1/sys/mounts", headers=self._headers()).json()
                if "transit/" not in mounts:
                    client.post(
                        f"{self.addr}/v1/sys/mounts/transit",
                        headers=self._headers(),
                        json={"type": "transit"},
                    )
                client.post(
                    f"{self.addr}/v1/transit/keys/{self.transit_key}",
                    headers=self._headers(),
                    json={"type": "aes256-gcm96"},
                )
                secret_url = f"{self.addr}/v1/secret/data/aegis/runtime"
                if client.get(secret_url, headers=self._headers()).status_code == 404:
                    client.post(
                        secret_url,
                        headers=self._headers(),
                        json={
                            "options": {"cas": 0},
                            "data": {
                                "redis_acl_user": "aegis_svc",
                                "kafka_sasl_user": "aegis_producer",
                                "rotation_epoch": str(int(time.time())),
                            },
                        },
                    )
            self.mode = "hashicorp-vault-live"
            return True
        except Exception:
            self.mode = "local-fallback"
            return False

    def get_secret(self, path: str = "aegis/runtime") -> Dict[str, Any]:
        if self.mode == "hashicorp-vault-live" or self.is_available():
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.get(
                        f"{self.addr}/v1/secret/data/{path}",
                        headers=self._headers(),
                    )
                    if resp.status_code == 200:
                        self.mode = "hashicorp-vault-live"
                        payload = resp.json()
                        self._last_lease_id = payload.get("lease_id") or None
                        return {
                            "source": "hashicorp-vault-kv2",
                            "data": payload["data"]["data"],
                            "version": payload["data"]["metadata"].get("version", 1),
                        }
            except Exception:
                pass
        return {
            "source": "local-fallback",
            "data": {"redis_acl_user": "aegis_svc", "kafka_sasl_user": "aegis_producer"},
            "version": 1,
        }

    def transit_rotate(self) -> Dict[str, Any]:
        if self.mode == "hashicorp-vault-live" or self.is_available():
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(
                        f"{self.addr}/v1/transit/keys/{self.transit_key}/rotate",
                        headers=self._headers(),
                    )
                    if resp.status_code in (200, 204):
                        info = client.get(
                            f"{self.addr}/v1/transit/keys/{self.transit_key}",
                            headers=self._headers(),
                        ).json()
                        self.mode = "hashicorp-vault-live"
                        return {
                            "source": "hashicorp-vault-transit",
                            "latest_version": info["data"]["latest_version"],
                        }
            except Exception:
                pass
        return {"source": "local-fallback", "latest_version": 0}

    def fetch_data_key_material(self) -> Tuple[str, bytes]:
        """Requests a fresh AES-256 data key from Vault Transit or HKDF fallback."""
        if self.mode == "hashicorp-vault-live" or self.is_available():
            try:
                with httpx.Client(timeout=self.timeout) as client:
                    resp = client.post(
                        f"{self.addr}/v1/transit/datakey/plaintext/{self.transit_key}",
                        headers=self._headers(),
                    )
                    if resp.status_code == 200:
                        data = resp.json()["data"]
                        raw = base64.b64decode(data["plaintext"])
                        kv = data.get("key_version", 1)
                        self.mode = "hashicorp-vault-live"
                        kid = f"vault-v{kv}-{secrets.token_hex(4)}"
                        return kid, raw[:32]
            except Exception:
                pass
        seed = secrets.token_bytes(32)
        derived = HKDF(
            algorithm=hashes.SHA256(),
            length=32,
            salt=secrets.token_bytes(16),
            info=b"aegis-aes256-gcm-dek",
        ).derive(seed)
        return f"local-v1-{secrets.token_hex(4)}", derived


class KeyRingCrypto:
    """
    AES-256-GCM authenticated encryption engine supporting live key rotation
    and backwards decryption of previous key versions (kid).
    """

    def __init__(self, vault_client: Optional[VaultClient] = None) -> None:
        self.vault = vault_client or VaultClient()
        self._keys: Dict[str, KeyRecord] = {}
        self.active_kid: str = ""
        self.rotation_count: int = 0
        self.rotate_key(initial=True)

    def rotate_key(self, initial: bool = False) -> Dict[str, Any]:
        vault_meta = {}
        if not initial:
            vault_meta = self.vault.transit_rotate()
        kid, raw_key = self.vault.fetch_data_key_material()
        if len(raw_key) != 32:
            raise ValueError("AES-256-GCM requires exactly 32-byte key material")
        for rec in self._keys.values():
            rec.active = False
        self._keys[kid] = KeyRecord(kid=kid, key=raw_key, active=True)
        self.active_kid = kid
        if not initial:
            self.rotation_count += 1
        return {
            "active_kid": self.active_kid,
            "total_keys_retained": len(self._keys),
            "rotation_count": self.rotation_count,
            "vault_mode": self.vault.mode,
            "vault_meta": vault_meta,
        }

    def encrypt(self, plaintext: str, aad: Optional[bytes] = None) -> str:
        rec = self._keys[self.active_kid]
        nonce = secrets.token_bytes(12)  # 96-bit GCM nonce
        aes = AESGCM(rec.key)
        ct = aes.encrypt(nonce, plaintext.encode("utf-8"), aad)
        envelope = base64.urlsafe_b64encode(nonce + ct).decode("ascii")
        return f"enc:v1:{rec.kid}:{envelope}"

    def decrypt(self, ciphertext_envelope: str, aad: Optional[bytes] = None) -> str:
        parts = ciphertext_envelope.split(":", 3)
        if len(parts) != 4 or parts[0] != "enc" or parts[1] != "v1":
            raise ValueError("Invalid ciphertext envelope format")
        _, _, kid, b64_data = parts
        rec = self._keys.get(kid)
        if rec is None:
            raise KeyError(f"Unknown key id: {kid}")
        raw = base64.urlsafe_b64decode(b64_data.encode("ascii"))
        nonce, ct = raw[:12], raw[12:]
        aes = AESGCM(rec.key)
        pt = aes.decrypt(nonce, ct, aad)
        return pt.decode("utf-8")

    def reencrypt(self, ciphertext_envelope: str, aad: Optional[bytes] = None) -> str:
        return self.encrypt(self.decrypt(ciphertext_envelope, aad=aad), aad=aad)

    def digest_sha256(self, data: str) -> str:
        return hashlib.sha256(data.encode("utf-8")).hexdigest()
