"""
Input validation, XSS/SQLi/Format-string detection, CSRF HMAC protection,
and SSRF outbound URL defense.
"""
from __future__ import annotations

import hashlib
import hmac
import html
import ipaddress
import re
import secrets
import socket
from typing import Dict, List, Set, Tuple
from urllib.parse import urlparse

SQLI_PATTERNS = [
    re.compile(r"(?i)(\bunion\b.+\bselect\b)"),
    re.compile(r"(?i)(\bor\b\s+['\"]?1['\"]?\s*=\s*['\"]?1)"),
    re.compile(r"(?i)(;\s*(drop|delete|alter|insert|update|exec)\b)"),
    re.compile(r"(?i)(--\s*$|/\*.*\*/)"),
    re.compile(r"(?i)(\bsleep\s*\(|\bbenchmark\s*\()"),
]

XSS_PATTERNS = [
    re.compile(r"(?i)<\s*script\b"),
    re.compile(r"(?i)javascript\s*:"),
    re.compile(r"(?i)on(error|load|click|mouseover)\s*="),
    re.compile(r"(?i)<\s*(iframe|object|embed|svg)\b"),
]

CMD_FMT_PATTERNS = [
    re.compile(r"(%0?[0-9]*[xXpPnNsS]){2,}"),
    re.compile(r"(\$\(|`[^`]+`|;\s*(cat|id|whoami|sh|bash|nc|curl)\b)"),
]

DEFAULT_ALLOWED_WEBHOOK_HOSTS: Set[str] = {
    "hooks.aegis.example.com",
    "siem.comsats.edu.pk",
    "alerts.internal.invalid",
}

METADATA_HOSTS: Set[str] = {
    "169.254.169.254",
    "metadata.google.internal",
    "metadata.internal",
}


def inspect_payload_threats(text: str) -> List[str]:
    """Detects suspicious injection patterns for defensive rejection & SIEM telemetry."""
    if not text:
        return []
    hits: List[str] = []
    if any(p.search(text) for p in SQLI_PATTERNS):
        hits.append("sqli_attempt")
    if any(p.search(text) for p in XSS_PATTERNS):
        hits.append("xss_attempt")
    if any(p.search(text) for p in CMD_FMT_PATTERNS):
        hits.append("format_or_cmd_injection")
    return hits


def sanitize_text_output(value: str, max_len: int = 256) -> str:
    """Escapes HTML entities and strips control characters."""
    cleaned = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", value[:max_len])
    return html.escape(cleaned, quote=True)


def validate_outbound_url_ssrf(
    url: str,
    allowed_hosts: Set[str] | None = None,
) -> Tuple[bool, str]:
    """
    Zero-Trust SSRF guard:
      - Requires HTTPS scheme and default port 443
      - Rejects embedded userinfo credentials
      - Enforces explicit hostname allowlist
      - Rejects loopback, RFC1918 private, link-local, multicast, reserved,
        and cloud metadata IPs both literally and after DNS resolution.
    """
    allow = allowed_hosts if allowed_hosts is not None else DEFAULT_ALLOWED_WEBHOOK_HOSTS
    try:
        parsed = urlparse(url.strip())
    except Exception:
        return False, "malformed_url"

    if parsed.scheme.lower() != "https":
        return False, "disallowed_scheme_https_required"
    if parsed.username or parsed.password:
        return False, "userinfo_not_permitted"
    host = (parsed.hostname or "").lower()
    if not host:
        return False, "missing_hostname"
    if parsed.port not in (None, 443):
        return False, "disallowed_port_only_443"
    if host in METADATA_HOSTS:
        return False, "cloud_metadata_endpoint_blocked"

    # Check literal IP first
    try:
        ip = ipaddress.ip_address(host)
        if _is_disallowed_ip(ip):
            return False, f"disallowed_ip_range:{ip}"
    except ValueError:
        pass

    if host not in allow:
        return False, "hostname_not_in_allowlist"

    # Resolve DNS if resolvable and verify none point to internal networks
    try:
        infos = socket.getaddrinfo(host, 443, proto=socket.IPPROTO_TCP)
        for info in infos:
            addr = info[4][0]
            ip = ipaddress.ip_address(addr)
            if _is_disallowed_ip(ip):
                return False, f"resolved_ip_blocked:{addr}"
    except socket.gaierror:
        # Allowlisted synthetic domains in offline lab stay permitted after passing checks
        pass

    return True, "allowed_https_allowlisted"


def _is_disallowed_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


class CSRFManager:
    """HMAC-SHA256 stateless CSRF tokens bound to user subject and session jti."""

    def __init__(self, secret: bytes | None = None) -> None:
        self._secret = secret or secrets.token_bytes(32)

    def generate(self, session_jti: str, subject: str) -> str:
        msg = f"{session_jti}:{subject}".encode("utf-8")
        return hmac.new(self._secret, msg, hashlib.sha256).hexdigest()

    def verify(self, token: str, session_jti: str, subject: str) -> bool:
        if not token:
            return False
        expected = self.generate(session_jti, subject)
        return hmac.compare_digest(token, expected)


SECURITY_HEADERS: Dict[str, str] = {
    "Strict-Transport-Security": "max-age=63072000; includeSubDomains; preload",
    "Content-Security-Policy": "default-src 'none'; frame-ancestors 'none'; base-uri 'none'",
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "no-referrer",
    "Permissions-Policy": "geolocation=(), microphone=(), camera=()",
    "Cache-Control": "no-store",
}
