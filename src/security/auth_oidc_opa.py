"""
OAuth2.0 / OIDC RS256 token issuer & verifier + Zero-Trust OPA Policy Evaluator.
"""
from __future__ import annotations

import base64
import json
import os
import secrets
import subprocess
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple

import httpx
import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa


def _int_to_b64url(n: int) -> str:
    length = (n.bit_length() + 7) // 8
    return base64.urlsafe_b64encode(n.to_bytes(length, "big")).rstrip(b"=").decode("ascii")


class OIDCProvider:
    """Issues and verifies RS256 OAuth2/OIDC JWTs with JWKS publishing and replay defense."""

    def __init__(self, issuer: str = "https://aegis.comsats.local", audience: str = "aegis-api") -> None:
        self.issuer = issuer
        self.audience = audience
        self.kid = f"aegis-rs256-{secrets.token_hex(4)}"
        self._private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        self._public_key = self._private_key.public_key()
        self._private_pem = self._private_key.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        self._public_pem = self._public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        self._revoked_jti: Set[str] = set()

    def openid_configuration(self) -> Dict[str, Any]:
        return {
            "issuer": self.issuer,
            "token_endpoint": "/api/v1/auth/token",
            "jwks_uri": "/.well-known/jwks.json",
            "id_token_signing_alg_values_supported": ["RS256"],
            "grant_types_supported": ["password", "client_credentials"],
            "scopes_supported": ["openid", "profile", "ledger:read", "ledger:write", "admin:rotate"],
        }

    def jwks(self) -> Dict[str, Any]:
        nums = self._public_key.public_numbers()
        return {
            "keys": [
                {
                    "kty": "RSA",
                    "use": "sig",
                    "kid": self.kid,
                    "alg": "RS256",
                    "n": _int_to_b64url(nums.n),
                    "e": _int_to_b64url(nums.e),
                }
            ]
        }

    def issue_token(
        self,
        subject: str,
        role: str,
        mfa_verified: bool = False,
        ttl_seconds: int = 900,
    ) -> Tuple[str, Dict[str, Any]]:
        now = int(time.time())
        jti = secrets.token_hex(16)
        claims = {
            "iss": self.issuer,
            "aud": self.audience,
            "sub": subject,
            "role": role,
            "mfa": mfa_verified,
            "iat": now,
            "nbf": now - 2,
            "exp": now + ttl_seconds,
            "jti": jti,
        }
        token = jwt.encode(claims, self._private_pem, algorithm="RS256", headers={"kid": self.kid})
        return token, claims

    def revoke_jti(self, jti: str) -> None:
        self._revoked_jti.add(jti)

    def verify_token(self, token: str) -> Dict[str, Any]:
        # Strictly pin allowed algorithms to RS256 (blocks alg:none & HS256 key confusion)
        header = jwt.get_unverified_header(token)
        if header.get("alg") != "RS256":
            raise jwt.InvalidAlgorithmError(f"Rejected algorithm: {header.get('alg')}")
        claims = jwt.decode(
            token,
            self._public_pem,
            algorithms=["RS256"],
            audience=self.audience,
            issuer=self.issuer,
            options={"require": ["exp", "iat", "sub", "jti", "role"]},
        )
        if claims.get("jti") in self._revoked_jti:
            raise jwt.InvalidTokenError("Token has been revoked")
        return claims


class OPAAuthorizer:
    """
    Evaluates Zero-Trust RBAC + ABAC authorization decisions using:
      1. Live OPA REST server (AEGIS_OPA_URL, e.g. http://127.0.0.1:18181)
      2. Local `opa eval` binary against src/security/policies/authz.rego
      3. Deterministic Python mirror if OPA binary is unavailable
    """

    def __init__(
        self,
        opa_url: Optional[str] = None,
        policy_path: Optional[Path] = None,
        opa_bin: Optional[Path] = None,
    ) -> None:
        root = Path(__file__).resolve().parents[2]
        self.opa_url = (opa_url or os.environ.get("AEGIS_OPA_URL", "http://127.0.0.1:18181")).rstrip("/")
        self.policy_path = policy_path or (root / "src" / "security" / "policies" / "authz.rego")
        self.opa_bin = opa_bin or (root / ".tools" / "bin" / "opa")
        self.last_engine = "uninitialized"

    def evaluate(self, input_doc: Dict[str, Any]) -> Tuple[bool, List[str]]:
        # 1. Try live OPA HTTP server
        try:
            with httpx.Client(timeout=1.0) as client:
                r = client.post(
                    f"{self.opa_url}/v1/data/aegis/authz",
                    json={"input": input_doc},
                )
                if r.status_code == 200:
                    result = r.json().get("result", {})
                    self.last_engine = "opa-server-live"
                    return bool(result.get("allow", False)), list(result.get("deny_reasons", []))
        except Exception:
            pass

        # 2. Fallback to local `opa eval` CLI
        if self.opa_bin.exists() and self.policy_path.exists():
            try:
                proc = subprocess.run(
                    [
                        str(self.opa_bin),
                        "eval",
                        "--format=json",
                        "-d",
                        str(self.policy_path),
                        "-I",
                        "data.aegis.authz",
                    ],
                    input=json.dumps(input_doc),
                    text=True,
                    capture_output=True,
                    timeout=3.0,
                    check=False,
                )
                if proc.returncode == 0:
                    payload = json.loads(proc.stdout)
                    value = payload["result"][0]["expressions"][0]["value"]
                    self.last_engine = "opa-cli-eval"
                    return bool(value.get("allow", False)), list(value.get("deny_reasons", []))
            except Exception:
                pass

        # 3. Last-resort deterministic mirror (exact match of authz.rego)
        self.last_engine = "python-fallback"
        return self._local_mirror(input_doc)

    @staticmethod
    def _local_mirror(inp: Dict[str, Any]) -> Tuple[bool, List[str]]:
        levels = {"public": 1, "internal": 2, "confidential": 3, "restricted": 4}
        clearance = {"auditor": 2, "operator": 3, "analyst": 3, "admin": 4}
        reasons: List[str] = []
        if inp.get("source_quarantined"):
            reasons.append("source_ip_quarantined")
        if inp.get("risk_score", 0.0) >= 0.75:
            reasons.append("ai_risk_score_exceeded")
        action = inp.get("action", "")
        role = inp.get("role", "")
        cls = inp.get("classification", "internal")
        if action in ("read", "write") and clearance.get(role, 0) < levels.get(cls, 99):
            reasons.append("insufficient_clearance_blp")
        if action == "rotate_keys" and not inp.get("mfa_verified"):
            reasons.append("mfa_required_for_admin_action")
        if action in ("write", "rotate_keys") and not inp.get("csrf_valid"):
            reasons.append("csrf_token_missing_or_invalid")

        if reasons or not inp.get("authenticated"):
            return False, reasons
        if action == "read":
            return clearance.get(role, 0) >= levels.get(cls, 99), []
        if action == "write":
            return role in {"operator", "analyst", "admin"} and clearance.get(role, 0) >= levels.get(cls, 99), []
        if action == "parse_binary":
            return role in {"operator", "analyst", "admin"}, []
        if action == "rotate_keys":
            return role == "admin" and bool(inp.get("mfa_verified")), []
        if action == "verify_webhook":
            return role in {"analyst", "admin"}, []
        if action == "ai_score":
            return role in {"operator", "analyst", "admin", "auditor"}, []
        return False, ["default_deny"]
