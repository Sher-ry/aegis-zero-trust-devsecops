#!/usr/bin/env python3
"""Check the running Aegis Compose stack using ordinary API requests."""

import json
import os
import ssl
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]
LEDGER = "/api/v1/ledger/records"


def check(response: httpx.Response, status: int) -> dict:
    if response.status_code != status:
        raise RuntimeError(f"{response.request.method} {response.request.url.path}: expected {status}, got {response.status_code}")
    return response.json()


def main() -> None:
    context = ssl.create_default_context(cafile=str(ROOT / "runtime/certs/ca.crt"))
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    results = []

    with httpx.Client(base_url="https://localhost:8443", verify=context, timeout=15, trust_env=False) as client:
        health = check(client.get("/health"), 200)
        live_modes = {
            "vault_mode": "hashicorp-vault-live",
            "redis_mode": "redis-tls13-live",
            "kafka_mode": "apache-kafka-sasl-ssl-live",
            "opa_last_engine": "opa-server-live",
        }
        for component, expected in live_modes.items():
            if health.get(component) != expected:
                raise RuntimeError(f"{component}: expected {expected}, got {health.get(component)}")
        results.append({"check": "live integrations over verified API TLS", "status": 200, "modes": live_modes})

        check(client.get("/.well-known/openid-configuration"), 200)
        jwks = check(client.get("/.well-known/jwks.json"), 200)
        if not jwks.get("keys"):
            raise RuntimeError("JWKS returned no signing keys")
        results.append({"check": "OIDC discovery and JWKS", "status": 200})

        check(client.get(LEDGER), 401)
        results.append({"check": "anonymous ledger request", "status": 401})
        login = check(client.post("/api/v1/auth/token", json={
            "username": "auditor",
            "password": os.environ["AEGIS_LAB_SMOKE_PASSWORD"],
        }), 200)
        if login.get("role") != "auditor":
            raise RuntimeError("unexpected role in the demo auditor session")
        results.append({"check": "demo auditor authentication", "status": 200})
        headers = {"Authorization": f"Bearer {login['access_token']}"}

        check(client.get(LEDGER, headers=headers, params={"classification": "internal"}), 200)
        results.append({"check": "auditor reads internal ledger", "status": 200})
        denied = check(client.get(LEDGER, headers=headers, params={"classification": "restricted"}), 403)
        if denied.get("detail", {}).get("error") != "opa_denied":
            raise RuntimeError("restricted ledger request was not denied by OPA")
        results.append({"check": "auditor denied restricted ledger access", "status": 403})

        health = check(client.get("/health"), 200)
        if any(health.get(component) != mode for component, mode in live_modes.items()):
            raise RuntimeError("an integration entered fallback mode during the check")

    print(json.dumps({"checks_passed": len(results), "checks": results}, indent=2))


if __name__ == "__main__":
    main()
