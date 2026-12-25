"""
TLS 1.3-only launcher for the Aegis FastAPI gateway.

uvicorn's CLI cannot pin a minimum TLS version, so this launcher builds the
uvicorn Config, loads the certificate chain, and then hardens the generated
SSLContext to refuse anything below TLS 1.3 before serving.
"""
from __future__ import annotations

import os
import ssl

import uvicorn


def main() -> None:
    cert = os.environ.get("AEGIS_TLS_CERT", "/app/runtime/certs/server.crt")
    key = os.environ.get("AEGIS_TLS_KEY", "/app/runtime/certs/server.key")
    port = int(os.environ.get("AEGIS_PORT", "8443"))

    config = uvicorn.Config(
        "src.services.app:app",
        host=os.environ.get("AEGIS_BIND", "0.0.0.0"),
        port=port,
        ssl_certfile=cert,
        ssl_keyfile=key,
        server_header=False,
        proxy_headers=False,
        log_level=os.environ.get("AEGIS_LOG_LEVEL", "info"),
    )
    config.load()
    if config.ssl is not None:
        config.ssl.minimum_version = ssl.TLSVersion.TLSv1_3
        config.ssl.options |= ssl.OP_NO_COMPRESSION
    uvicorn.Server(config).run()


if __name__ == "__main__":
    main()
