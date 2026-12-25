"""
Generates the standard, minimalistic, monochrome 16:9 PowerPoint presentation
(/home/sherry/SSDD_labFinal/reports/Defense_Presentation_Slides.pptx)
using python-pptx with exact aspect-ratio diagram embedding and presenter notes.
"""
from __future__ import annotations

from pathlib import Path
from typing import Iterable, List, Optional, Sequence, Tuple

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[1]
OUT_PPTX = ROOT / "reports" / "Defense_Presentation_Slides.pptx"
LOGO_PNG = ROOT / "docs" / "assets" / "comsats_logo.png"
DIAGRAMS = ROOT / "docs" / "assets" / "diagrams_png"

# Strict monochrome academic palette
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
BLACK = RGBColor(0x11, 0x11, 0x11)
DARK = RGBColor(0x22, 0x22, 0x22)
MUTED = RGBColor(0x55, 0x55, 0x55)
HEADER_BG = RGBColor(0xEF, 0xEF, 0xEF)
ROW_ALT = RGBColor(0xF9, 0xF9, 0xF9)
RULE_GRAY = RGBColor(0xCC, 0xCC, 0xCC)

FONT_NAME = "Liberation Sans"
SLIDE_W = Inches(13.333)
SLIDE_H = Inches(7.5)
TOTAL_SLIDES = 15


def _set_slide_white(slide) -> None:
    bg = slide.background
    fill = bg.fill
    fill.solid()
    fill.fore_color.rgb = WHITE


def _add_rect_line(slide, x: float, y: float, w: float, h_pt: float, color: RGBColor = DARK) -> None:
    bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Pt(h_pt))
    bar.fill.solid()
    bar.fill.fore_color.rgb = color
    bar.line.fill.background()


def _add_text(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    size: float = 14,
    bold: bool = False,
    color: RGBColor = BLACK,
    align=PP_ALIGN.LEFT,
    valign=MSO_ANCHOR.TOP,
    font: str = FONT_NAME,
):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = valign
    tf.margin_left = Inches(0.02)
    tf.margin_right = Inches(0.02)
    tf.margin_top = Inches(0.02)
    tf.margin_bottom = Inches(0.02)
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    return tb


def _add_bullets(
    slide,
    x: float,
    y: float,
    w: float,
    h: float,
    items: Sequence[Tuple[str, str]],
    size: int = 14,
    space_after: int = 9,
) -> None:
    """Adds clean bullet items where the first element of each tuple is bold lead-in."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = Inches(0.04)
    tf.margin_right = Inches(0.04)
    tf.margin_top = Inches(0.04)
    tf.margin_bottom = Inches(0.04)

    for idx, (lead, rest) in enumerate(items):
        p = tf.paragraphs[0] if idx == 0 else tf.add_paragraph()
        p.space_after = Pt(space_after)
        p.line_spacing = 1.2
        p.alignment = PP_ALIGN.LEFT

        r0 = p.add_run()
        r0.text = "•  "
        r0.font.name = FONT_NAME
        r0.font.size = Pt(size)
        r0.font.bold = True
        r0.font.color.rgb = BLACK

        if lead:
            r1 = p.add_run()
            r1.text = lead + " "
            r1.font.name = FONT_NAME
            r1.font.size = Pt(size)
            r1.font.bold = True
            r1.font.color.rgb = BLACK

        r2 = p.add_run()
        r2.text = rest
        r2.font.name = FONT_NAME
        r2.font.size = Pt(size)
        r2.font.color.rgb = DARK


def _add_picture_fit(slide, img_path: Path, box_x: float, box_y: float, box_w: float, box_h: float):
    """Places an image centered inside a bounding box preserving exact native aspect ratio."""
    with Image.open(img_path) as im:
        px_w, px_h = im.size
    ratio = px_w / px_h
    target_w = box_w
    target_h = target_w / ratio
    if target_h > box_h:
        target_h = box_h
        target_w = target_h * ratio
    left = box_x + (box_w - target_w) / 2.0
    top = box_y + (box_h - target_h) / 2.0
    return slide.shapes.add_picture(str(img_path), Inches(left), Inches(top), width=Inches(target_w), height=Inches(target_h))


def _set_cell_borders(cell, top_w: Optional[str] = "6350", bottom_w: Optional[str] = "6350", top_hex: str = "CCCCCC", bottom_hex: str = "CCCCCC") -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for tag, width, color in (
        ("a:lnL", None, "FFFFFF"),
        ("a:lnR", None, "FFFFFF"),
        ("a:lnT", top_w, top_hex),
        ("a:lnB", bottom_w, bottom_hex),
    ):
        existing = tcPr.find(qn(tag))
        if existing is not None:
            tcPr.remove(existing)
        ln = OxmlElement(tag)
        if width is None:
            ln.set("w", "0")
            noFill = OxmlElement("a:noFill")
            ln.append(noFill)
        else:
            ln.set("w", width)
            solidFill = OxmlElement("a:solidFill")
            srgb = OxmlElement("a:srgbClr")
            srgb.set("val", color)
            solidFill.append(srgb)
            ln.append(solidFill)
        tcPr.append(ln)


def _add_table(
    slide,
    x: float,
    y: float,
    w: float,
    row_h: float,
    col_fracs: Sequence[float],
    headers: Sequence[str],
    rows: Sequence[Sequence[str]],
    font_size: float = 12,
    header_size: float = 12,
    header_h: Optional[float] = None,
):
    n_rows = len(rows) + 1
    n_cols = len(headers)
    hdr_h = header_h if header_h is not None else min(row_h, 0.44)
    total_h = hdr_h + row_h * len(rows)
    shape = slide.shapes.add_table(n_rows, n_cols, Inches(x), Inches(y), Inches(w), Inches(total_h))
    tbl = shape.table
    tbl.rows[0].height = Inches(hdr_h)
    for r_idx in range(1, n_rows):
        tbl.rows[r_idx].height = Inches(row_h)
    # Remove default PowerPoint theme style striping colors
    tblPr = tbl._tbl.tblPr
    for attr in ("bandRow", "firstRow", "bandCol", "lastRow", "firstCol", "lastCol"):
        if attr in tblPr.attrib:
            tblPr.set(attr, "0")

    for c_idx, frac in enumerate(col_fracs):
        tbl.columns[c_idx].width = Inches(w * frac)

    for c_idx, htext in enumerate(headers):
        cell = tbl.cell(0, c_idx)
        cell.fill.solid()
        cell.fill.fore_color.rgb = HEADER_BG
        cell.vertical_anchor = MSO_ANCHOR.MIDDLE
        cell.margin_left = Inches(0.08)
        cell.margin_right = Inches(0.08)
        cell.margin_top = Inches(0.05)
        cell.margin_bottom = Inches(0.05)
        p = cell.text_frame.paragraphs[0]
        p.alignment = PP_ALIGN.LEFT
        r = p.add_run()
        r.text = htext
        r.font.name = FONT_NAME
        r.font.size = Pt(header_size)
        r.font.bold = True
        r.font.color.rgb = BLACK
        _set_cell_borders(cell, top_w="15875", bottom_w="12700", top_hex="222222", bottom_hex="222222")

    for r_idx, row_vals in enumerate(rows, start=1):
        bg = ROW_ALT if r_idx % 2 == 0 else WHITE
        for c_idx, val in enumerate(row_vals):
            cell = tbl.cell(r_idx, c_idx)
            cell.fill.solid()
            cell.fill.fore_color.rgb = bg
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            cell.margin_left = Inches(0.08)
            cell.margin_right = Inches(0.08)
            cell.margin_top = Inches(0.04)
            cell.margin_bottom = Inches(0.04)
            p = cell.text_frame.paragraphs[0]
            p.alignment = PP_ALIGN.LEFT
            r = p.add_run()
            r.text = val
            r.font.name = FONT_NAME
            r.font.size = Pt(font_size)
            r.font.color.rgb = DARK
            b_hex = "222222" if r_idx == len(rows) else "CCCCCC"
            b_w = "12700" if r_idx == len(rows) else "6350"
            _set_cell_borders(cell, top_w="6350", bottom_w=b_w, top_hex="CCCCCC", bottom_hex=b_hex)
    return shape


def _add_notes(slide, text: str) -> None:
    ns = slide.notes_slide
    ns.notes_text_frame.text = text


def _setup_content_slide(prs: Presentation, slide_num: int, title: str, subtitle: str = ""):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # Blank layout
    _set_slide_white(slide)

    # Header title + crisp divider line
    _add_text(slide, 0.6, 0.38, 12.13, 0.48, title, size=23, bold=True, color=BLACK)
    if subtitle:
        _add_text(slide, 0.6, 0.88, 12.13, 0.30, subtitle, size=12, color=MUTED)
        _add_rect_line(slide, 0.6, 1.22, 12.13, 1.2, DARK)
    else:
        _add_rect_line(slide, 0.6, 0.96, 12.13, 1.2, DARK)

    # Footer
    _add_rect_line(slide, 0.6, 6.95, 12.13, 0.6, RULE_GRAY)
    _add_text(
        slide,
        0.6,
        7.02,
        9.5,
        0.30,
        "CYC386 — Aegis Zero-Trust DevSecOps Platform | COMSATS University Islamabad",
        size=12,
        color=MUTED,
    )
    _add_text(
        slide,
        10.7,
        7.02,
        2.03,
        0.30,
        f"Slide {slide_num} / {TOTAL_SLIDES}",
        size=12,
        color=MUTED,
        align=PP_ALIGN.RIGHT,
    )
    return slide


def build_presentation() -> Path:
    prs = Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H

    # ---------------- Slide 1: Title Slide ----------------
    s1 = prs.slides.add_slide(prs.slide_layouts[6])
    _set_slide_white(s1)
    _add_picture_fit(s1, LOGO_PNG, 5.766, 0.72, 1.80, 1.80)
    _add_text(s1, 0.8, 2.66, 11.73, 0.38, "COMSATS University Islamabad — Department of Computer Science", size=15, bold=True, color=DARK, align=PP_ALIGN.CENTER)
    _add_text(s1, 0.8, 3.06, 11.73, 0.34, "CYC386: Secure Software Design & Development  |  Fall 2026 Final Lab Defense", size=13, color=MUTED, align=PP_ALIGN.CENTER)
    _add_rect_line(s1, 2.8, 3.60, 7.73, 1.4, DARK)
    _add_text(s1, 0.8, 3.85, 11.73, 1.15, "Aegis: End-to-End Zero-Trust\nCloud-Native DevSecOps Platform", size=32, bold=True, color=BLACK, align=PP_ALIGN.CENTER)
    _add_rect_line(s1, 2.8, 5.20, 7.73, 1.4, DARK)
    _add_text(s1, 0.8, 5.48, 11.73, 0.40, "Shaharyar Khan (FA23-BCT-037)   |   Kamal Shah (FA23-BCT-036)", size=15, bold=True, color=BLACK, align=PP_ALIGN.CENTER)
    _add_text(s1, 0.8, 5.92, 11.73, 0.36, "Instructor: Mr. Ahmad Nawaz   |   Defense Date: December 26, 2026", size=13, color=MUTED, align=PP_ALIGN.CENTER)
    _add_notes(s1, "Welcome Mr. Ahmad Nawaz. We are Shaharyar Khan (FA23-BCT-037) and Kamal Shah (FA23-BCT-036), presenting Aegis — an end-to-end Zero-Trust cloud-native DevSecOps platform built and verified locally inside one self-contained workspace.")

    # ---------------- Slide 2: Scope & Team Ownership ----------------
    s2 = _setup_content_slide(prs, 2, "1. Project Scope, Objectives & Team Ownership", "Covering all 7 SSDLC phases and 13 security domains in the CYC386 Fall 2026 guidelines")
    _add_text(
        s2,
        0.6,
        1.38,
        12.13,
        0.56,
        "Objective: Design, build, harden, test, and defend a real microservices platform with Zero-Trust identity, native C memory safety, container/Kubernetes policy-as-code, Terraform + Vault IaC, AI/ML anomaly detection, and IBM QRadar LEEF 2.0 SIEM/SOAR.",
        size=13.5,
        color=DARK,
    )
    _add_table(
        s2,
        0.6,
        2.08,
        12.13,
        0.78,
        [0.20, 0.16, 0.64],
        ["Team Member", "Registration", "Primary Responsibilities"],
        [
            ["Shaharyar Khan", "FA23-BCT-037", "FastAPI microservices, Live Defense Web Console, C11 memory-safety hardening, Docker, Kubernetes, Kyverno/OPA, Helm chart, Terraform & HashiCorp Vault IaC."],
            ["Kamal Shah", "FA23-BCT-036", "SRD & multi-framework compliance mapping, STRIDE/PASTA/DREAD threat model, API pentesting, AI/ML anomaly detector, Falco rules, QRadar DSM/AQL & SOAR."],
        ],
        font_size=12.5,
        header_size=12.5,
        header_h=0.42,
    )
    _add_bullets(
        s2,
        0.6,
        4.38,
        12.13,
        2.25,
        [
            ("Self-Contained Workspace:", "All 14 DevSecOps CLI binaries, Python 3.12 runtime, TLS 1.3 certs, caches, and logs reside strictly inside /home/sherry/SSDD_labFinal/."),
            ("Live Running Stack:", "HashiCorp Vault 2.2.3, Redis 8.12.2 (TLS 1.3 + ACL), OPA 1.23.3 HTTP server, and FastAPI run together via one command (./run_live_demo.sh)."),
            ("Verified Deliverables:", "Complete source code, IaC, CI/CD configs, audit reports, Final_Project_Report.pdf, and interactive browser console."),
        ],
        size=13.5,
        space_after=8,
    )
    _add_notes(s2, "Highlight how duties were split cleanly between infrastructure/hardening (Shaharyar) and threat modeling/AI/SIEM/red-blue testing (Kamal), while every tool runs reproducibly from the project folder.")

    # ---------------- Slide 3: Full-Slide C4 Architecture Diagram ----------------
    s3 = _setup_content_slide(prs, 3, "2. C4 Container & Zero-Trust Architecture", "NIST SP 800-207 separation of Policy Enforcement Point (FastAPI) and Policy Decision Point (OPA)")
    _add_picture_fit(s3, DIAGRAMS / "c4_zero_trust_architecture.png", 0.55, 1.32, 12.23, 5.20)
    _add_text(
        s3,
        0.6,
        6.56,
        12.13,
        0.30,
        "Every API request crosses explicit trust boundaries: JWT verification -> TLS Redis session -> OPA policy decision -> encrypted storage & SIEM.",
        size=12,
        color=MUTED,
        align=PP_ALIGN.CENTER,
    )
    _add_notes(s3, "Walk left to right: untrusted clients/probes hit the FastAPI gateway (PEP). The gateway never trusts the network; it checks OPA (PDP) in under 1 ms, pulls keys from Vault, stores sessions in TLS 1.3 Redis, logs HMAC-signed Kafka events, and streams LEEF 2.0 alerts to QRadar/SOAR.")

    # ---------------- Slide 4: Full-Slide Defense-in-Depth Layers ----------------
    s4 = _setup_content_slide(prs, 4, "3. Six-Layer Defense-in-Depth Architecture", "Layered controls limit blast radius even if one individual safeguard is bypassed")
    _add_picture_fit(s4, DIAGRAMS / "threat_defense_layers.png", 0.55, 1.48, 12.23, 4.70)
    _add_text(
        s4,
        0.6,
        6.35,
        12.13,
        0.40,
        "No single point of failure: application defenses sit beneath container hardening, above native memory safety, and beside continuous AI/SIEM monitoring.",
        size=13,
        color=DARK,
        align=PP_ALIGN.CENTER,
    )
    _add_notes(s4, "Explain how each layer reinforces the others — for example, even if an attacker bypassed an API input filter, the hardened C parser blocks memory corruption, gVisor isolates syscalls, Falco alerts on child processes, and SOAR revokes the JWT.")

    # ---------------- Slide 5: Threat Modelling ----------------
    s5 = _setup_content_slide(prs, 5, "4. Threat Modelling: STRIDE, PASTA, DREAD & MITRE ATT&CK", "Average DREAD score (1-10) before controls (Inherent) vs. after controls (Residual)")
    _add_table(
        s5,
        0.6,
        1.38,
        12.13,
        0.50,
        [0.24, 0.12, 0.10, 0.10, 0.44],
        ["Threat Scenario", "MITRE", "Inherent", "Residual", "Verified Control"],
        [
            ["JWT alg:none forgery", "T1550.001", "8.6", "1.6", "Pinned RS256, JWKS discovery, JTI revocation"],
            ["Credential stuffing", "T1110.001", "7.8", "2.0", "bcrypt, rate limit, SOAR IP quarantine (5 fails)"],
            ["Privilege escalation (BLP)", "T1078", "8.0", "1.4", "OPA RBAC/ABAC + Bell-LaPadula no-read-up"],
            ["SQLi / XSS injection", "T1190", "8.8", "1.6", "Parameterized SQL, escaping, strict CSP"],
            ["SSRF metadata probe", "T1552.005", "9.0", "1.8", "HTTPS allowlist, IP filter, SOAR quarantine"],
            ["Stack buffer overflow", "T1203", "9.4", "1.8", "Bounds check, Canary, PIE, NX, gVisor sandbox"],
            ["Format string leak", "T1203", "8.4", "1.2", "Allowlist + constant \"%s\" + -Werror"],
            ["Container escape / root", "T1611", "8.8", "2.0", "UID 10001, RO rootfs, cap_drop: ALL, PSS"],
            ["Supply-chain CVEs", "T1195.002", "7.8", "2.2", "Trivy FS/Config, Hadolint, Bandit gates"],
        ],
        font_size=12,
        header_size=12,
        header_h=0.42,
    )
    _add_notes(s5, "Every High and Critical threat identified in STRIDE/PASTA drops to Low residual risk (<= 2.4) once verified controls are applied. Full 13-threat table is in docs/02_Threat_Model_and_Risk_Matrix.md.")

    # ---------------- Slide 6: Identity, OPA & Vault Crypto ----------------
    s6 = _setup_content_slide(prs, 6, "5. Identity, OPA Policy Engine & HashiCorp Vault", "Continuous authentication, authorization, and envelope encryption")
    _add_table(
        s6,
        0.6,
        1.38,
        12.13,
        0.78,
        [0.24, 0.76],
        ["Component", "Design & Verified Security Mechanism"],
        [
            ["OAuth2.0 / OIDC JWT", "RSA-2048 asymmetric RS256 signing; serves /.well-known/openid-configuration and /jwks.json. Rejects alg:none, HS256 confusion, and revoked JTIs."],
            ["OPA Policy Engine (PDP)", "Declarative authz.rego enforces RBAC, Bell-LaPadula clearance, Clark-Wilson CSRF, MFA on key rotation, IP quarantine, and AI risk < 0.75 (0.31-0.96 ms)."],
            ["AES-256-GCM Encryption", "Fresh 96-bit nonce per write + AAD binding (record_id / session_jti) blocks tampering and row swapping; versioned keyring decrypts rotated records."],
            ["HashiCorp Vault 2.2.3", "Live KV v2 secrets + Transit AES-256-GCM key generation and rotation (vault-v1 -> v2 -> v3+) + ECDSA P-384 internal CA issuing TLS 1.3 leaf certs."],
        ],
        font_size=12.5,
        header_size=12.5,
        header_h=0.42,
    )
    _add_text(
        s6,
        0.6,
        5.30,
        12.13,
        1.15,
        "Demo Proof: Clicking 'Auditor -> Confidential' triggers HTTP 403 (insufficient_clearance_blp). Clicking 'Rotate Vault AES-256 Key' as Shaharyar (admin + MFA + CSRF) rotates the live Vault Transit key version immediately while preserving backwards decryption.",
        size=12.5,
        color=MUTED,
    )
    _add_notes(s6, "Emphasize that policies are decoupled from Python application code inside authz.rego, and encryption keys come from a real running HashiCorp Vault Transit engine.")

    # ---------------- Slide 7: Web/API Guards, Redis & Kafka ----------------
    s7 = _setup_content_slide(prs, 7, "6. Web/API Security Guards, TLS Redis & Signed Kafka", "OWASP API Top 10 defenses and hardened data plane")
    _add_bullets(
        s7,
        0.6,
        1.52,
        12.13,
        5.0,
        [
            ("SQL Injection (SQLi):", "Strict parameterized SQLite queries (?) plus heuristic blocking and SIEM logging on search fields (T3 blocked with HTTP 400)."),
            ("Cross-Site Scripting (XSS):", "Script/handler payloads rejected (T4 HTTP 400), output HTML-escaped, and Web Console uses external JS with strict script-src 'self' CSP (zero unsafe-inline)."),
            ("Cross-Site Request Forgery (CSRF):", "State-changing mutations require HMAC-SHA256 X-CSRF-Token bound to user subject and session JTI, verified inside OPA (T5 blocked with HTTP 403)."),
            ("Server-Side Request Forgery (SSRF):", "Outbound webhooks restricted to HTTPS port 443 allowlisted hosts; blocks loopback, RFC1918, and 169.254.169.254 cloud metadata (T6 HTTP 400 + SOAR quarantine)."),
            ("Redis 8.12.2 (TLS 1.3 + ACL):", "Compiled from official source with BUILD_TLS=yes; default user disabled; encrypts stored sessions with AES-256-GCM; stores rate limits, revoked JTIs, and IP quarantines."),
            ("Apache Kafka Event Bus:", "SASL_SSL / SCRAM-SHA-512 adapter enforcing writer ACLs, required JSON Schema fields, and HMAC-SHA256 envelope tamper detection across 4 topics."),
        ],
        size=14,
        space_after=12,
    )
    _add_notes(s7, "Also mention the real bug we caught and fixed during browser testing: moving JS out of an inline script tag prevented literal </script> truncation and let us remove 'unsafe-inline' from CSP completely.")

    # ---------------- Slide 8: Full-Slide Binary & SIEM Flow Diagram ----------------
    s8 = _setup_content_slide(prs, 8, "7. Web-Based Binary Hardening & SIEM / SOAR Flow", "How untrusted frames are safely parsed, audited, scored, and contained")
    _add_picture_fit(s8, DIAGRAMS / "binary_and_siem_flow.png", 0.55, 1.40, 12.23, 4.95)
    _add_text(
        s8,
        0.6,
        6.45,
        12.13,
        0.35,
        "Only telemetry_parser_hardened (3A) executes behind POST /api/v1/telemetry/parse-binary; unhardened build (3B) is strictly for local comparison.",
        size=12,
        color=MUTED,
        align=PP_ALIGN.CENTER,
    )
    _add_notes(s8, "Explain the stdin pipe execution with no shell and 2-second timeout, plus how rejections feed directly into QRadar LEEF 2.0 logs and automatic SOAR IP quarantine/JWT revocation.")

    # ---------------- Slide 9: Native C Binary checksec Comparison ----------------
    s9 = _setup_content_slide(prs, 9, "8. Native C Memory Safety Audit (checksec 3.2.0)", "Side-by-side compiler hardening of src/native/telemetry_parser.c")
    _add_table(
        s9,
        0.6,
        1.38,
        12.13,
        0.48,
        [0.22, 0.24, 0.25, 0.29],
        ["Protection", "Vulnerable Build", "Hardened Build", "Effect"],
        [
            ["RELRO", "No RELRO", "Full RELRO (BIND_NOW)", "GOT marked read-only"],
            ["Stack Canary", "No Canary Found", "Canary Found", "Stops return-addr smash"],
            ["Intel CET (CFI)", "NO SHSTK & NO IBT", "SHSTK & IBT enabled", "Hardware CFI checks"],
            ["NX / GNU_STACK", "Disabled (RWE)", "Enabled (RW)", "No stack code exec"],
            ["PIE / ASLR", "PIE Disabled", "PIE Enabled", "Randomized base address"],
            ["FORTIFY_SOURCE", "No (0/5)", "Yes (2/5)", "Bounded libc hardening"],
        ],
        font_size=12,
        header_size=12,
        header_h=0.42,
    )
    _add_bullets(
        s9,
        0.6,
        5.02,
        12.13,
        1.68,
        [
            ("Format String (CWE-134):", "Vulnerable leaked 5652b62b.00000000.5652b629.004005f5; hardened rejected FORMAT_OR_INVALID_TAG (HTTP 400)."),
            ("Stack Overflow (CWE-121):", "160x 'B' corrupted guard 0x41414141 -> 0x42424242 in vuln build; hardened rejected safely via bounded memcpy."),
            ("Integer Wrap (CWE-190):", "256 x 256 wrapped to 0 in uint16_t vuln build; hardened blocked via __builtin_mul_overflow."),
        ],
        size=13,
        space_after=6,
    )
    _add_notes(s9, "Point out that both binaries are real compiled ELF x86-64 executables audited locally with checksec 3.2.0 and readelf -l. You can demo T8 and T9 live side-by-side inside the web console.")

    # ---------------- Slide 10: Docker, K8s, Policy-as-Code & IaC ----------------
    s10 = _setup_content_slide(prs, 10, "9. Docker, Kubernetes, Policy-as-Code & Terraform IaC", "Declarative hardening aligned with CIS Docker & Kubernetes Benchmarks")
    _add_table(
        s10,
        0.6,
        1.38,
        12.13,
        0.78,
        [0.24, 0.76],
        ["Layer", "Implemented Controls & Verification"],
        [
            ["Docker Multi-Stage", "Builds C binary in debian:12.8-slim; runs as UID 10001 in python:3.12.8-slim-bookworm with read_only: true, cap_drop: [ALL], no-new-privileges. Hadolint: 0 warnings."],
            ["Kubernetes Manifests", "Namespace aegis-prod enforces PSS restricted, automountServiceAccountToken: false, default-deny NetworkPolicy, gVisor RuntimeClass (runsc), quotas, and probes."],
            ["Policy-as-Code + Helm", "Modern Kyverno v1.20 CEL ValidatingPolicy (pass: 10, fail: 0) + OPA Gatekeeper & Rego tests (PASS: 9/9) + Helm chart (helm lint: 0 failed)."],
            ["Terraform + Vault IaC", "Provisions Vault kv-v2, transit AES-256-GCM rotation, pki_int EC P-384, K8s Auth, and K8s quotas. terraform validate: valid; Trivy Config: 0 High/Critical."],
        ],
        font_size=12.5,
        header_size=12.5,
        header_h=0.42,
    )
    _add_text(
        s10,
        0.6,
        5.30,
        12.13,
        1.15,
        "Note on Host Docker Daemon: Starting Docker requires sudo privileges on Arch Linux, so runtime validation runs natively on Linux while all Dockerfiles, Compose, K8s, Helm, Kyverno, OPA, and Terraform configs pass full local static/policy verification.",
        size=12.5,
        color=MUTED,
    )
    _add_notes(s10, "Highlight the migration to modern Kyverno v1.20 CEL ValidatingPolicy since Kyverno 1.20 removed legacy ClusterPolicy execution.")

    # ---------------- Slide 11: Full-Slide DevSecOps Pipeline Diagram ----------------
    s11 = _setup_content_slide(prs, 11, "10. Automated DevSecOps CI/CD Pipeline & Gates", "Fail-closed gates executed locally via ./ci/run_local_pipeline.sh, GitHub Actions & Jenkins")
    _add_picture_fit(s11, DIAGRAMS / "devsecops_pipeline.png", 0.55, 1.55, 12.23, 3.65)
    _add_bullets(
        s11,
        0.6,
        5.32,
        12.13,
        1.45,
        [
            ("Real CVE Remediation:", "Initial trivy fs flagged 10 CVEs (1 Critical, 9 High) in PyJWT 2.10.1 and cryptography 44.0.0. Upgrading to 2.15.1 & 51.0.1 dropped findings to 0."),
            ("Bandit SAST Remediation:", "Replaced pickle with SHA-256 verified joblib in the AI detector -> 0 High, 0 Medium across 2,844 LOC."),
            ("CI Integrations:", "Includes GitHub Actions workflow, Jenkinsfile, SonarQube properties, CodeQL config (Python + C), and OWASP ZAP rules."),
        ],
        size=13,
        space_after=7,
    )
    _add_notes(s11, "Judges love hearing real findings discovered and fixed by our own pipeline: 10 real CVEs caught by Trivy and Bandit Medium finding B301 fixed cleanly.")

    # ---------------- Slide 12: AI/ML Anomaly Detection ----------------
    s12 = _setup_content_slide(prs, 12, "11. AI/ML Hybrid Anomaly Detection Engine", "IsolationForest (unsupervised) + RandomForestClassifier (supervised) over 12 telemetry features")
    _add_table(
        s12,
        0.6,
        1.38,
        5.85,
        0.48,
        [0.62, 0.38],
        ["Evaluation Metric (n=1,575 Test)", "Value"],
        [
            ["Total / Train / Test Samples", "6,300 / 4,725 / 1,575"],
            ["Accuracy / Precision / Recall / F1", "1.0000"],
            ["ROC-AUC", "1.0000"],
            ["False Positive Rate (FP = 0)", "0.0000"],
            ["15% Adversarial Evasion Recall", "1.0000"],
            ["Live Binary Probe Score (T10)", "0.8531 (critical)"],
        ],
        font_size=12,
        header_size=12,
        header_h=0.42,
    )
    _add_table(
        s12,
        6.88,
        1.38,
        5.85,
        0.48,
        [0.68, 0.32],
        ["Top Feature Importances (RF)", "Weight"],
        [
            ["error_4xx_5xx_ratio", "0.2505"],
            ["off_hours_indicator", "0.2374"],
            ["special_char_ratio", "0.1971"],
            ["session_age_seconds", "0.1025"],
            ["payload_entropy", "0.0649"],
            ["req_rate_per_min", "0.0517"],
        ],
        font_size=12,
        header_size=12,
        header_h=0.42,
    )
    _add_bullets(
        s12,
        0.6,
        5.06,
        12.13,
        1.55,
        [
            ("Model Supply-Chain Integrity:", "Serialized with joblib and verified against a SHA-256 digest before loading; tampered files raise SecurityError."),
            ("Methodological Transparency:", "Controlled synthetic data yields cleaner separation than noisy production traffic; production requires periodic retraining on SOC labels."),
        ],
        size=13,
        space_after=8,
    )
    _add_notes(s12, "Explain why we combine IsolationForest (catches unseen anomalies trained only on normal data) with RandomForest (classifies 6 known attack patterns). Always be honest about the synthetic-data limitation if asked.")

    # ---------------- Slide 13: Runtime Security, Falco & QRadar ----------------
    s13 = _setup_content_slide(prs, 13, "12. Observability, Falco & IBM QRadar SIEM / SOAR", "Real-time metrics, syscall monitoring, LEEF 2.0 emission, and automated containment")
    _add_table(
        s13,
        0.6,
        1.38,
        12.13,
        0.76,
        [0.24, 0.76],
        ["Component", "Capabilities & Artifacts"],
        [
            ["Prometheus & Grafana", "Gateway exports live /metrics counters; promtool validates 5 alert rules (AuthFailure, BinaryExploit, SSRFProbe, AIAnomalySpike, SOARQuarantine)."],
            ["Falco Runtime Security", "4 custom syscall rules detect container shells, child processes from telemetry_parser_hardened, unauthorized TLS key reads, and 169.254.169.254 traffic."],
            ["Loki & Promtail", "Centralized log aggregation tailing and shipping structured QRadar LEEF 2.0 streams directly from runtime/logs/qradar_leef.log."],
            ["IBM QRadar & SOAR", "Emits authentic LEEF 2.0 syslog events + custom DSM XML (aegis_custom_dsm.xml) + 4 AQL threat-hunting queries + 4 automated SOAR playbooks (PB-001..PB-004)."],
        ],
        font_size=12.5,
        header_size=12.5,
        header_h=0.42,
    )
    _add_text(
        s13,
        0.6,
        5.20,
        12.13,
        1.40,
        "Sample Captured LEEF 2.0 Alert:\nLEEF:2.0|COMSATS-Aegis|ZeroTrustPlatform|1.0|BINARY_EXPLOIT_BLOCKED|devTime=Dec 25 2026 13:16:13\nsev=9  src=198.51.100.77  mitreTechnique=T1203  msg=Blocked frame (FORMAT_OR_INVALID_TAG)",
        size=12,
        color=DARK,
        font="Liberation Mono",
    )
    _add_notes(s13, "Note that full IBM QRadar is a commercial appliance requiring enterprise licensing and 24-32 GB RAM. We solve this honestly with genuine LEEF 2.0 logs, DSM XML, AQL queries, and a live local correlation + SOAR containment engine.")

    # ---------------- Slide 14: Empirical Pipeline & Live Red/Blue Results ----------------
    s14 = _setup_content_slide(prs, 14, "13. Empirical Verification & Live Red / Blue Results", "100% pass rate across automated CI gates and live multi-daemon attack simulation")
    _add_table(
        s14,
        0.6,
        1.38,
        5.85,
        0.48,
        [0.52, 0.48],
        ["Automated Pipeline Gate", "Verified Result"],
        [
            ["Bandit SAST (2,844 LOC)", "0 High / 0 Medium"],
            ["Trivy FS (vulns + secrets)", "0 Vulns / 0 Secrets"],
            ["Hadolint & Trivy Config", "0 Warn / 0 High-Crit"],
            ["OPA Rego Unit Tests", "PASS: 9/9"],
            ["Kyverno v1.20 CEL", "pass: 10, fail: 0"],
            ["Helm Lint & TF Validate", "0 Failed / Valid"],
            ["promtool & pytest Suite", "5 Rules / 14/14 Pass"],
        ],
        font_size=12,
        header_size=12,
        header_h=0.42,
    )
    _add_table(
        s14,
        6.88,
        1.38,
        5.85,
        0.48,
        [0.58, 0.42],
        ["Live Red / Blue (4 Daemons)", "HTTP / Outcome"],
        [
            ["T1: JWT alg:none forgery", "401 Rejected"],
            ["T2: OPA BLP escalation", "403 Denied"],
            ["T3-T4: SQLi & XSS probes", "400 Blocked"],
            ["T5: CSRF key rotation", "403 Denied"],
            ["T6: SSRF metadata probe", "400 + SOAR"],
            ["T7: Credential stuffing (x6)", "401x5 -> 403"],
            ["T8-T10 & B1: Binary/AI/Vault", "All Pass (11/11)"],
        ],
        font_size=12,
        header_size=12,
        header_h=0.42,
    )
    _add_text(
        s14,
        0.6,
        5.52,
        12.13,
        1.15,
        "Live Browser QA: Verified 0 JavaScript console errors, all 5 daemon health cards live (hashicorp-vault-live, redis-tls13-live, opa-server-live), side-by-side binary comparison, back-to-back idempotent 11/11 suite runs, and live Vault key rotation v1 -> v2 -> v3+.",
        size=13,
        color=DARK,
    )
    _add_notes(s14, "Summarize the concrete measured numbers: 0 High/Critical across all scanners, 14/14 pytest tests, 11/11 live Red/Blue scenarios verified both via CLI and directly inside the browser.")

    # ---------------- Slide 15: Compliance & Live Demo ----------------
    s15 = _setup_content_slide(prs, 15, "14. Multi-Framework Compliance & Live Demonstration", "Mapping across international standards and quick commands for oral defense")
    _add_table(
        s15,
        0.6,
        1.38,
        12.13,
        0.48,
        [0.30, 0.70],
        ["Framework / Standard", "Demonstrated Alignment"],
        [
            ["NIST CSF 2.0 & SP 800-207", "Govern, Identify, Protect, Detect, Respond + PEP/PDP Zero-Trust architecture."],
            ["OWASP ASVS v5.0 & API Top 10", "Auth, sessions, access control, SQLi/XSS/CSRF/SSRF defense, crypto, memory safety."],
            ["SABSA & ISO 27001 / 27034", "Six-layer traceability + Annex A controls + automated SDLC verification."],
            ["CSA CCM v4 & CIS Benchmarks", "Non-root UID 10001, RO rootfs, PSS restricted, default-deny NetworkPolicies, gVisor."],
            ["MITRE ATT&CK", "13 threats mapped, tested, alerted in LEEF 2.0, and auto-contained by SOAR."],
        ],
        font_size=12,
        header_size=12,
        header_h=0.42,
    )
    _add_text(s15, 0.6, 4.62, 12.13, 0.40, "Live Defense Demonstration Commands", size=16, bold=True, color=BLACK, align=PP_ALIGN.CENTER)
    _add_text(
        s15,
        0.6,
        5.08,
        12.13,
        0.82,
        "./run_live_demo.sh              # Starts Vault, TLS Redis, OPA & Web Console (http://127.0.0.1:18080/)\n./ci/run_local_pipeline.sh      # Runs all 10 automated SAST, IaC, Policy & pytest gates",
        size=12.5,
        color=DARK,
        font="Liberation Mono",
        align=PP_ALIGN.CENTER,
    )
    _add_text(s15, 0.6, 6.12, 12.13, 0.38, "Thank You — Questions & Live Demonstration", size=14, bold=True, color=MUTED, align=PP_ALIGN.CENTER)
    _add_notes(s15, "Switch immediately to the browser at http://127.0.0.1:18080/ to demonstrate live Vault key rotation, T8 binary format string side-by-side comparison, and the 11/11 Red vs Blue suite.")

    OUT_PPTX.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT_PPTX))
    return OUT_PPTX


if __name__ == "__main__":
    out = build_presentation()
    print(f"Generated {out} ({out.stat().st_size} bytes)")
