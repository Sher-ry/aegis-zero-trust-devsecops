"""
Minimalistic monochrome interactive Live Defense & SOC Web Console.
Separated into external static HTML, CSS, and JS with zero inline scripts/styles,
zero external CDNs, zero emojis, and strict monochrome academic styling.
"""
from __future__ import annotations

DASHBOARD_CSS = """\
:root {
  --bg: #ffffff;
  --surface: #f7f7f7;
  --surface-alt: #efefef;
  --ink: #111111;
  --muted: #555555;
  --border: #d0d0d0;
  --border-strong: #222222;
}
* { box-sizing: border-box; }
body {
  margin: 0;
  padding: 0;
  background: var(--bg);
  color: var(--ink);
  font-family: "Liberation Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", Arial, sans-serif;
  font-size: 13.5px;
  line-height: 1.45;
}
.container {
  max-width: 1180px;
  margin: 0 auto;
  padding: 20px 24px 48px;
}
header {
  display: flex;
  align-items: center;
  gap: 18px;
  padding-bottom: 14px;
  border-bottom: 1.5px solid var(--border-strong);
  margin-bottom: 16px;
}
header img {
  width: 58px;
  height: 58px;
  object-fit: contain;
  flex-shrink: 0;
}
header h1 {
  margin: 0;
  font-size: 19px;
  font-weight: 700;
  letter-spacing: -0.01em;
}
header .sub {
  margin: 2px 0 0;
  font-size: 12px;
  color: var(--muted);
}
header .meta {
  margin-left: auto;
  text-align: right;
  font-size: 11.5px;
  color: var(--muted);
  white-space: nowrap;
}
header .meta a {
  color: var(--ink);
  text-decoration: underline;
}
.status-strip {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 10px;
  margin-bottom: 20px;
}
.stat-card {
  border: 1px solid var(--border);
  background: var(--surface);
  padding: 10px 12px;
}
.stat-card .k {
  font-size: 10px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--muted);
}
.stat-card .v {
  margin-top: 3px;
  font-family: "Liberation Mono", "DejaVu Sans Mono", ui-monospace, monospace;
  font-size: 11.5px;
  font-weight: 600;
  word-break: break-all;
}
section {
  border: 1px solid var(--border);
  margin-bottom: 18px;
  background: var(--bg);
}
section > h2 {
  margin: 0;
  padding: 10px 14px;
  font-size: 13px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  background: var(--surface);
  border-bottom: 1px solid var(--border);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
}
section > h2 span.hint {
  font-size: 11px;
  font-weight: 400;
  text-transform: none;
  letter-spacing: 0;
  color: var(--muted);
}
.sec-body { padding: 14px; }
.grid-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
}
.btn-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 10px;
}
button {
  appearance: none;
  border: 1px solid var(--border-strong);
  background: var(--bg);
  color: var(--ink);
  padding: 6px 11px;
  font-family: inherit;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  border-radius: 0;
}
button:hover { background: var(--surface-alt); }
button.primary {
  background: var(--ink);
  color: var(--bg);
}
button.primary:hover { background: #333333; }
button:disabled {
  opacity: 0.5;
  cursor: wait;
}
.field-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-bottom: 8px;
}
input[type="text"], select {
  border: 1px solid var(--border);
  padding: 6px 8px;
  font-family: inherit;
  font-size: 12px;
  color: var(--ink);
  background: var(--bg);
  border-radius: 0;
}
input[type="text"] { flex: 1; min-width: 160px; }
.session-box {
  border: 1px solid var(--border);
  background: var(--surface);
  padding: 8px 10px;
  font-family: "Liberation Mono", ui-monospace, monospace;
  font-size: 11px;
  margin-bottom: 10px;
}
pre.out {
  margin: 8px 0 0;
  padding: 10px;
  border: 1px solid var(--border);
  background: var(--surface);
  font-family: "Liberation Mono", "DejaVu Sans Mono", ui-monospace, monospace;
  font-size: 11px;
  line-height: 1.4;
  overflow-x: auto;
  max-height: 220px;
  white-space: pre-wrap;
  word-break: break-word;
}
#leef-log { max-height: 240px; }
.hidden { display: none !important; }
table {
  width: 100%;
  border-collapse: collapse;
  font-size: 11.5px;
  margin-top: 8px;
}
th, td {
  text-align: left;
  padding: 6px 8px;
  border-bottom: 1px solid var(--border);
  vertical-align: top;
}
th {
  background: var(--surface);
  border-top: 1px solid var(--border-strong);
  border-bottom: 1px solid var(--border-strong);
  font-size: 10.5px;
  text-transform: uppercase;
  letter-spacing: 0.03em;
}
.mono {
  font-family: "Liberation Mono", "DejaVu Sans Mono", ui-monospace, monospace;
  font-size: 11px;
}
.tag {
  display: inline-block;
  border: 1px solid var(--border-strong);
  padding: 1px 5px;
  font-family: "Liberation Mono", ui-monospace, monospace;
  font-size: 10px;
  font-weight: 700;
}
.tag-pass { background: var(--ink); color: var(--bg); }
.tag-fail { background: var(--bg); color: var(--ink); border-style: dashed; }
.counters {
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 8px;
  margin-bottom: 12px;
}
.counter-box {
  border: 1px solid var(--border);
  padding: 8px 10px;
  background: var(--surface);
}
.counter-box .n {
  font-family: "Liberation Mono", ui-monospace, monospace;
  font-size: 18px;
  font-weight: 700;
  line-height: 1.1;
}
.counter-box .lbl {
  font-size: 10px;
  color: var(--muted);
  margin-top: 2px;
  text-transform: uppercase;
}
.subsection-label {
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.03em;
  color: var(--muted);
  margin: 12px 0 6px;
}
.subsection-label:first-child { margin-top: 0; }
.binary-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-top: 8px;
}
.binary-panel {
  border: 1px solid var(--border);
  padding: 8px 10px;
  background: var(--surface);
}
.binary-panel h3 {
  margin: 0 0 4px;
  font-size: 11.5px;
  font-weight: 700;
}
@media (max-width: 900px) {
  .status-strip { grid-template-columns: repeat(2, 1fr); }
  .counters { grid-template-columns: repeat(3, 1fr); }
  .grid-2, .binary-grid { grid-template-columns: 1fr; }
  header { flex-wrap: wrap; }
  header .meta { margin-left: 0; text-align: left; }
}
"""

DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Aegis Zero-Trust Live Defense Console — COMSATS CYC386</title>
<link rel="icon" type="image/png" href="/favicon.ico">
<link rel="stylesheet" href="/assets/dashboard.css">
<script src="/assets/dashboard.js" defer></script>
</head>
<body>
<div class="container">
  <header>
    <img src="/assets/comsats_logo.png" alt="COMSATS University Islamabad Logo">
    <div>
      <h1>Aegis Zero-Trust Cloud-Native DevSecOps Platform</h1>
      <p class="sub">COMSATS University Islamabad — Department of Computer Science | CYC386 Live Defense Console</p>
    </div>
    <div class="meta">
      <div>Shaharyar Khan (FA23-BCT-037) | Kamal Shah (FA23-BCT-036)</div>
      <div>Instructor: Mr. Ahmad Nawaz | <a href="/docs">OpenAPI /docs</a> | <a href="/metrics">Prometheus /metrics</a></div>
    </div>
  </header>

  <div class="status-strip" id="health-strip">
    <div class="stat-card"><div class="k">HashiCorp Vault</div><div class="v" id="st-vault">checking...</div></div>
    <div class="stat-card"><div class="k">Redis (TLS 1.3 + ACL)</div><div class="v" id="st-redis">checking...</div></div>
    <div class="stat-card"><div class="k">OPA Policy Engine</div><div class="v" id="st-opa">checking...</div></div>
    <div class="stat-card"><div class="k">Kafka Signed Bus</div><div class="v" id="st-kafka">checking...</div></div>
    <div class="stat-card"><div class="k">Active Vault DEK</div><div class="v" id="st-dek">checking...</div></div>
  </div>

  <section>
    <h2>
      <span>1. Blue Team — Authorized Zero-Trust Operations</span>
      <span class="hint">OAuth2/OIDC RS256 + OPA RBAC/ABAC/BLP + AES-256-GCM + Vault Rotation</span>
    </h2>
    <div class="sec-body">
      <div class="subsection-label">Authenticate (One-Click OIDC RS256 Login)</div>
      <div class="btn-row">
        <button type="button" class="primary" id="btn-login-admin">Shaharyar (admin + MFA)</button>
        <button type="button" id="btn-login-analyst">Kamal (analyst + MFA)</button>
        <button type="button" id="btn-login-operator">Operator</button>
        <button type="button" id="btn-login-auditor">Auditor (BLP lvl 2)</button>
        <button type="button" id="btn-rotate-key">Rotate Vault AES-256 Key</button>
      </div>
      <div class="session-box" id="session-info">No active session. Click a login button above (or any Blue Team action auto-logs in as admin + MFA).</div>

      <div class="grid-2">
        <div>
          <div class="subsection-label">AES-256-GCM Encrypted Ledger (SQLi-Safe)</div>
          <div class="field-row">
            <input type="text" id="rec-title" value="Defense Audit Record" placeholder="Record title">
            <select id="rec-cls">
              <option value="public">public (lvl 1)</option>
              <option value="internal" selected>internal (lvl 2)</option>
              <option value="confidential">confidential (lvl 3)</option>
              <option value="restricted">restricted (lvl 4)</option>
            </select>
          </div>
          <div class="field-row">
            <input type="text" id="rec-payload" value="Verified telemetry payload 2026" placeholder="Secret payload">
          </div>
          <div class="btn-row">
            <button type="button" id="btn-write-rec">Write Encrypted Record</button>
            <button type="button" id="btn-read-rec">Read &amp; Decrypt Records</button>
          </div>
        </div>
        <div>
          <div class="subsection-label">Hardened Native C Telemetry Parser (Valid Frame)</div>
          <div class="field-row">
            <input type="text" id="bin-frame" class="mono" value="AEGIS1|4|16|sensor-01|abcdef0123456789">
          </div>
          <div class="btn-row">
            <button type="button" id="btn-valid-bin">Submit Valid Frame to API</button>
            <button type="button" id="btn-cmp-bin">Compare Vuln vs Hardened Binary</button>
          </div>
        </div>
      </div>
      <pre class="out" id="blue-out">Blue Team response output will appear here.</pre>
    </div>
  </section>

  <section>
    <h2>
      <span>2. Red Team — Live Attack Simulation &amp; Binary Hardening Comparison</span>
      <span class="hint">Controlled local probes against live Vault, TLS Redis, OPA, C11 Parser, and AI Engine</span>
    </h2>
    <div class="sec-body">
      <div class="btn-row">
        <button type="button" class="primary" id="btn-run-suite">Run All 11 Red vs. Blue Scenarios</button>
        <button type="button" id="btn-reset-q">Reset SOAR IP Quarantines</button>
      </div>
      <div class="subsection-label">Individual One-Click Red Team Probes</div>
      <div class="btn-row">
        <button type="button" id="btn-t1">T1: JWT alg:none</button>
        <button type="button" id="btn-t2">T2: OPA BLP Escalation</button>
        <button type="button" id="btn-t3">T3: SQL Injection</button>
        <button type="button" id="btn-t4">T4: XSS Payload</button>
        <button type="button" id="btn-t5">T5: CSRF Bypass</button>
        <button type="button" id="btn-t6">T6: SSRF Metadata</button>
        <button type="button" id="btn-t7">T7: Credential Stuffing</button>
        <button type="button" id="btn-t8">T8: Binary Format String</button>
        <button type="button" id="btn-t9">T9: Binary Stack Overflow</button>
        <button type="button" id="btn-t10">T10: AI Anomaly Score</button>
      </div>
      <pre class="out" id="red-out">Click any scenario button above or run all 11 scenarios to inspect live defenses.</pre>
      <div id="binary-cmp-container" class="hidden">
        <div class="subsection-label">Side-by-Side Native C Binary Output (Educational PoC)</div>
        <div class="binary-grid">
          <div class="binary-panel">
            <h3>Vulnerable Build (telemetry_parser_vuln)</h3>
            <pre class="out" id="bin-vuln-out"></pre>
          </div>
          <div class="binary-panel">
            <h3>Hardened Build (telemetry_parser_hardened)</h3>
            <pre class="out" id="bin-hard-out"></pre>
          </div>
        </div>
      </div>
      <div id="suite-table-container"></div>
    </div>
  </section>

  <section>
    <h2>
      <span>3. Live Telemetry — Prometheus Counters, IBM QRadar LEEF 2.0 &amp; SOAR Actions</span>
      <span class="hint">Auto-refreshes every 2 seconds</span>
    </h2>
    <div class="sec-body">
      <div class="counters">
        <div class="counter-box"><div class="n" id="m-req">0</div><div class="lbl">HTTP Requests</div></div>
        <div class="counter-box"><div class="n" id="m-opa-deny">0</div><div class="lbl">OPA Denials</div></div>
        <div class="counter-box"><div class="n" id="m-inj">0</div><div class="lbl">SQLi/XSS/SSRF</div></div>
        <div class="counter-box"><div class="n" id="m-bin">0</div><div class="lbl">Binary Blocks</div></div>
        <div class="counter-box"><div class="n" id="m-siem">0</div><div class="lbl">LEEF Alerts</div></div>
        <div class="counter-box"><div class="n" id="m-soar">0</div><div class="lbl">SOAR Actions</div></div>
      </div>

      <div class="grid-2">
        <div>
          <div class="subsection-label">Active SOAR Containment Log (IP Quarantine &amp; JTI Revocation)</div>
          <pre class="out" id="soar-log">No SOAR actions recorded yet.</pre>
        </div>
        <div>
          <div class="subsection-label">Recent HMAC-Signed Kafka Topic Events</div>
          <pre class="out" id="kafka-log">Waiting for events...</pre>
        </div>
      </div>

      <div class="subsection-label">IBM QRadar LEEF 2.0 Syslog Stream (runtime/logs/qradar_leef.log)</div>
      <pre class="out" id="leef-log">Waiting for LEEF events...</pre>
    </div>
  </section>
</div>
</body>
</html>
"""

DASHBOARD_JS = r"""(function () {
  "use strict";

  let session = null;

  function byId(id) {
    return document.getElementById(id);
  }

  function pretty(obj) {
    return typeof obj === "string" ? obj : JSON.stringify(obj, null, 2);
  }

  function setOut(id, title, data) {
    byId(id).textContent = title + "\n" + pretty(data);
  }

  async function safeJson(resp) {
    const txt = await resp.text();
    try {
      return JSON.parse(txt);
    } catch (_) {
      return txt;
    }
  }

  async function refreshHealth() {
    try {
      const r = await fetch("/health");
      const d = await safeJson(r);
      byId("st-vault").textContent = d.vault_mode || "unknown";
      byId("st-redis").textContent = d.redis_mode || "unknown";
      byId("st-opa").textContent = d.opa_last_engine || "unknown";
      byId("st-kafka").textContent = d.kafka_mode || "unknown";
      byId("st-dek").textContent = d.active_dek_kid || "unknown";
    } catch (e) {
      byId("st-vault").textContent = "unreachable";
    }
  }

  async function refreshTelemetry() {
    try {
      const r = await fetch("/api/v1/demo/telemetry");
      if (!r.ok) return;
      const d = await safeJson(r);
      const m = d.metrics || {};
      byId("m-req").textContent = m.http_requests_total ?? 0;
      byId("m-opa-deny").textContent = m.opa_deny_total ?? 0;
      byId("m-inj").textContent = (m.injection_blocks_total ?? 0) + (m.ssrf_blocks_total ?? 0);
      byId("m-bin").textContent = m.binary_blocked_total ?? 0;
      byId("m-siem").textContent = d.siem_alerts_total ?? 0;
      byId("m-soar").textContent = d.soar_actions_total ?? 0;

      const soarLines = (d.recent_soar_actions || []).slice().reverse().map(function (a) {
        return "[" + a.mitre_technique + "] " + a.action + " target=" + a.target_ip + " reason=" + a.reason;
      });
      byId("soar-log").textContent = soarLines.length ? soarLines.join("\n") : "No SOAR actions recorded yet.";

      const kafkaLines = (d.recent_kafka_events || []).slice().reverse().map(function (ev) {
        const h = String(ev.hmac_sha256 || "").slice(0, 12);
        return "offset=" + ev.offset + " topic=" + ev.topic + " hmac=" + h + "... payload=" + JSON.stringify(ev.payload);
      });
      byId("kafka-log").textContent = kafkaLines.length ? kafkaLines.join("\n") : "No Kafka events yet.";

      const leefLines = (d.recent_leef_lines || []).slice().reverse();
      byId("leef-log").textContent = leefLines.length ? leefLines.join("\n") : "No LEEF 2.0 events recorded yet.";
    } catch (_) {
      // Ignore transient polling hiccups
    }
  }

  async function loginAs(username, password, mfaCode, sourceIp) {
    const r = await fetch("/api/v1/auth/token", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Demo-Source-IP": sourceIp || "10.0.10.10"
      },
      body: JSON.stringify({ username: username, password: password, mfa_code: mfaCode })
    });
    const d = await safeJson(r);
    if (r.ok) {
      session = Object.assign({ username: username }, d);
      byId("session-info").textContent =
        "Active user=" + username +
        " | role=" + d.role +
        " | mfa=" + d.mfa_verified +
        " | jwt=" + String(d.access_token || "").slice(0, 36) + "..." +
        " | csrf=" + String(d.csrf_token || "").slice(0, 18) + "...";
      setOut("blue-out", "POST /api/v1/auth/token -> HTTP " + r.status, {
        role: d.role,
        mfa_verified: d.mfa_verified,
        expires_in: d.expires_in
      });
    } else {
      setOut("blue-out", "POST /api/v1/auth/token -> HTTP " + r.status, d);
    }
    refreshHealth();
    refreshTelemetry();
    return { status: r.status, data: d };
  }

  async function ensureToken(username, password, mfaCode, ip) {
    const r = await fetch("/api/v1/auth/token", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Demo-Source-IP": ip
      },
      body: JSON.stringify({ username: username, password: password, mfa_code: mfaCode })
    });
    return { status: r.status, data: await safeJson(r) };
  }

  async function ensureBlueSession() {
    if (session && session.access_token) return true;
    const res = await loginAs("shaharyar", "AegisAdmin!2026", "370037", "10.0.10.10");
    return res.status === 200;
  }

  async function createLedgerRecord() {
    if (!(await ensureBlueSession())) return;
    const r = await fetch("/api/v1/ledger/records", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + session.access_token,
        "X-CSRF-Token": session.csrf_token,
        "X-Demo-Source-IP": "10.0.10.10"
      },
      body: JSON.stringify({
        title: byId("rec-title").value,
        payload: byId("rec-payload").value,
        classification: byId("rec-cls").value
      })
    });
    setOut("blue-out", "POST /api/v1/ledger/records -> HTTP " + r.status, await safeJson(r));
    refreshHealth();
    refreshTelemetry();
  }

  async function readLedgerRecords() {
    if (!(await ensureBlueSession())) return;
    const cls = byId("rec-cls").value;
    const r = await fetch("/api/v1/ledger/records?classification=" + encodeURIComponent(cls), {
      headers: {
        "Authorization": "Bearer " + session.access_token,
        "X-Demo-Source-IP": "10.0.10.10"
      }
    });
    setOut("blue-out", "GET /api/v1/ledger/records?classification=" + cls + " -> HTTP " + r.status, await safeJson(r));
    refreshHealth();
    refreshTelemetry();
  }

  async function rotateVaultKeys() {
    if (!(await ensureBlueSession())) return;
    const r = await fetch("/api/v1/admin/rotate-keys", {
      method: "POST",
      headers: {
        "Authorization": "Bearer " + session.access_token,
        "X-CSRF-Token": session.csrf_token,
        "X-Demo-Source-IP": "10.0.10.10"
      }
    });
    setOut("blue-out", "POST /api/v1/admin/rotate-keys -> HTTP " + r.status, await safeJson(r));
    refreshHealth();
    refreshTelemetry();
  }

  async function sendValidBinaryFrame() {
    if (!(await ensureBlueSession())) return;
    const frame = byId("bin-frame").value;
    const r = await fetch("/api/v1/telemetry/parse-binary", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + session.access_token,
        "X-Demo-Source-IP": "10.0.10.10"
      },
      body: JSON.stringify({ frame: frame })
    });
    setOut("blue-out", "POST /api/v1/telemetry/parse-binary -> HTTP " + r.status, await safeJson(r));
    refreshTelemetry();
  }

  async function compareBinaryFrame(customFrame, sourceIp, label) {
    const frame = customFrame || byId("bin-frame").value;
    const r = await fetch("/api/v1/demo/binary-compare", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "X-Demo-Source-IP": sourceIp || "10.0.10.10"
      },
      body: JSON.stringify({ frame: frame })
    });
    const d = await safeJson(r);
    byId("binary-cmp-container").classList.remove("hidden");
    byId("bin-vuln-out").textContent = pretty(d.vulnerable);
    byId("bin-hard-out").textContent = pretty(d.hardened);
    setOut("red-out", (label || "POST /api/v1/demo/binary-compare") + " -> HTTP " + r.status, d);
    refreshTelemetry();
  }

  async function probeT1() {
    const h = btoa('{"alg":"none","typ":"JWT"}').replace(/=+$/, "");
    const p = btoa('{"sub":"attacker","role":"admin"}').replace(/=+$/, "");
    const r = await fetch("/api/v1/ledger/records?classification=restricted", {
      headers: { "Authorization": "Bearer " + h + "." + p + "." }
    });
    setOut("red-out", "T1 JWT alg:none Forgery (MITRE T1550.001) -> HTTP " + r.status, await safeJson(r));
    refreshTelemetry();
  }

  async function probeT2() {
    const auth = await ensureToken("auditor", "AegisAudit!2026", null, "10.0.10.30");
    if (auth.status !== 200) {
      setOut("red-out", "T2 Auth Blocked (HTTP " + auth.status + ")", auth.data);
      return;
    }
    const r = await fetch("/api/v1/ledger/records?classification=confidential", {
      headers: {
        "Authorization": "Bearer " + auth.data.access_token,
        "X-Demo-Source-IP": "10.0.10.30"
      }
    });
    setOut("red-out", "T2 OPA Bell-LaPadula Escalation (MITRE T1078) -> HTTP " + r.status, await safeJson(r));
    refreshHealth();
    refreshTelemetry();
  }

  async function probeT3() {
    const auth = await ensureToken("shaharyar", "AegisAdmin!2026", "370037", "198.51.100.12");
    if (auth.status !== 200) {
      setOut("red-out", "T3 Auth Blocked (HTTP " + auth.status + ") — click Reset SOAR IP Quarantines to replay", auth.data);
      return;
    }
    const r = await fetch("/api/v1/ledger/records?classification=internal&search=" + encodeURIComponent("' OR 1=1 --"), {
      headers: {
        "Authorization": "Bearer " + auth.data.access_token,
        "X-Demo-Source-IP": "198.51.100.12"
      }
    });
    setOut("red-out", "T3 SQL Injection Search (MITRE T1190) -> HTTP " + r.status, await safeJson(r));
    refreshTelemetry();
  }

  async function probeT4() {
    const auth = await ensureToken("shaharyar", "AegisAdmin!2026", "370037", "198.51.100.13");
    if (auth.status !== 200) {
      setOut("red-out", "T4 Auth Blocked (HTTP " + auth.status + ") — click Reset SOAR IP Quarantines to replay", auth.data);
      return;
    }
    const xssPayload = "<scr" + "ipt>alert(1)</scr" + "ipt>";
    const r = await fetch("/api/v1/ledger/records", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + auth.data.access_token,
        "X-CSRF-Token": auth.data.csrf_token,
        "X-Demo-Source-IP": "198.51.100.13"
      },
      body: JSON.stringify({ title: xssPayload, payload: "xss-probe", classification: "internal" })
    });
    setOut("red-out", "T4 XSS Payload Create (MITRE T1189) -> HTTP " + r.status, await safeJson(r));
    refreshTelemetry();
  }

  async function probeT5() {
    const auth = await ensureToken("shaharyar", "AegisAdmin!2026", "370037", "198.51.100.14");
    if (auth.status !== 200) {
      setOut("red-out", "T5 Auth Blocked (HTTP " + auth.status + ")", auth.data);
      return;
    }
    const r = await fetch("/api/v1/admin/rotate-keys", {
      method: "POST",
      headers: {
        "Authorization": "Bearer " + auth.data.access_token,
        "X-Demo-Source-IP": "198.51.100.14"
      }
    });
    setOut("red-out", "T5 CSRF Key Rotation Bypass (MITRE T1552) -> HTTP " + r.status, await safeJson(r));
    refreshTelemetry();
  }

  async function probeT6() {
    const auth = await ensureToken("kamal", "AegisAnalyst!2026", "360036", "203.0.113.66");
    if (auth.status !== 200) {
      setOut("red-out", "T6 Blocked by Active SOAR Quarantine (HTTP " + auth.status + ") — click Reset SOAR IP Quarantines to replay", auth.data);
      refreshTelemetry();
      return;
    }
    const r = await fetch("/api/v1/webhooks/verify-endpoint", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + auth.data.access_token,
        "X-Demo-Source-IP": "203.0.113.66"
      },
      body: JSON.stringify({ target_url: "http://169.254.169.254/latest/meta-data/iam/security-credentials/" })
    });
    setOut("red-out", "T6 SSRF Cloud Metadata Probe (MITRE T1552.005) -> HTTP " + r.status, await safeJson(r));
    refreshTelemetry();
  }

  async function probeT7() {
    const codes = [];
    for (let i = 0; i < 6; i += 1) {
      const r = await fetch("/api/v1/auth/token", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Demo-Source-IP": "203.0.113.99"
        },
        body: JSON.stringify({ username: "shaharyar", password: "wrongpassword" })
      });
      codes.push(r.status);
    }
    setOut("red-out", "T7 Credential Stuffing (MITRE T1110.001)", {
      source_ip: "203.0.113.99",
      status_codes: codes,
      note: "5x 401 triggers SOAR IP quarantine -> 6th returns 403 (click Reset SOAR IP Quarantines to replay)"
    });
    refreshTelemetry();
  }

  async function probeT8() {
    await compareBinaryFrame(
      "AEGIS1|4|16|%08x.%08x.%08x.%08x|normaldata",
      "198.51.100.77",
      "T8 Web Binary Format String (MITRE T1203)"
    );
  }

  async function probeT9() {
    await compareBinaryFrame(
      "AEGIS1|4|16|tag1|" + "B".repeat(160),
      "198.51.100.78",
      "T9 Web Binary Stack Overflow (MITRE T1203)"
    );
  }

  async function probeT10() {
    const auth = await ensureToken("operator", "AegisOps!2026", null, "198.51.100.88");
    if (auth.status !== 200) {
      setOut("red-out", "T10 Blocked by Active SOAR Quarantine (HTTP " + auth.status + ") — click Reset SOAR IP Quarantines to replay", auth.data);
      refreshTelemetry();
      return;
    }
    const r = await fetch("/api/v1/ai/score", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "Authorization": "Bearer " + auth.data.access_token,
        "X-Demo-Source-IP": "198.51.100.88"
      },
      body: JSON.stringify({
        req_rate_per_min: 88,
        payload_size_bytes: 3200,
        payload_entropy: 7.4,
        auth_failures_60s: 2,
        unique_endpoints_60s: 3,
        special_char_ratio: 0.42,
        format_specifier_count: 8,
        binary_frame_ratio: 0.95,
        outbound_ip_is_internal: 0,
        error_4xx_5xx_ratio: 0.91,
        off_hours_indicator: 1.0,
        session_age_seconds: 15
      })
    });
    setOut("red-out", "T10 AI/ML High-Entropy Anomaly Vector (MITRE T1071) -> HTTP " + r.status, await safeJson(r));
    refreshTelemetry();
  }

  async function resetQuarantines() {
    const r = await fetch("/api/v1/demo/reset-quarantine", { method: "POST" });
    setOut("red-out", "POST /api/v1/demo/reset-quarantine -> HTTP " + r.status, await safeJson(r));
    refreshTelemetry();
  }

  function renderSuiteTable(scenarios) {
    const container = byId("suite-table-container");
    container.textContent = "";

    const table = document.createElement("table");
    const thead = document.createElement("thead");
    const hrow = document.createElement("tr");
    ["Scenario", "MITRE", "HTTP", "Result", "Expected Outcome"].forEach(function (label) {
      const th = document.createElement("th");
      th.textContent = label;
      hrow.appendChild(th);
    });
    thead.appendChild(hrow);
    table.appendChild(thead);

    const tbody = document.createElement("tbody");
    (scenarios || []).forEach(function (sc) {
      const tr = document.createElement("tr");

      const tdName = document.createElement("td");
      tdName.className = "mono";
      tdName.textContent = String(sc.scenario || "");
      tr.appendChild(tdName);

      const tdMitre = document.createElement("td");
      tdMitre.className = "mono";
      tdMitre.textContent = String(sc.mitre || "");
      tr.appendChild(tdMitre);

      const tdCode = document.createElement("td");
      tdCode.className = "mono";
      tdCode.textContent = String(sc.status_code ?? "");
      tr.appendChild(tdCode);

      const tdRes = document.createElement("td");
      const badge = document.createElement("span");
      badge.className = "tag " + (sc.blocked ? "tag-pass" : "tag-fail");
      badge.textContent = sc.blocked ? "PASS" : "FAIL";
      tdRes.appendChild(badge);
      tr.appendChild(tdRes);

      const tdExp = document.createElement("td");
      tdExp.className = "mono";
      tdExp.textContent = String(sc.expected || "");
      tr.appendChild(tdExp);

      tbody.appendChild(tr);
    });
    table.appendChild(tbody);
    container.appendChild(table);
  }

  async function runFullSuite() {
    const btn = byId("btn-run-suite");
    btn.disabled = true;
    btn.textContent = "Running 11 Scenarios...";
    try {
      const r = await fetch("/api/v1/demo/run-suite", { method: "POST" });
      const d = await safeJson(r);
      if (!r.ok) {
        setOut("red-out", "Suite failed -> HTTP " + r.status, d);
        return;
      }
      setOut("red-out", "Suite Complete: " + d.passed_scenarios + "/" + d.total_scenarios + " Passed in " + d.duration_seconds + "s (" + d.mode + ")", {
        siem_alerts_count: d.siem_alerts_count,
        soar_actions_count: d.soar_actions_count,
        runtime_health: d.runtime_health
      });
      renderSuiteTable(d.scenarios);
      refreshHealth();
      refreshTelemetry();
    } catch (e) {
      setOut("red-out", "Suite error", String(e));
    } finally {
      btn.disabled = false;
      btn.textContent = "Run All 11 Red vs. Blue Scenarios";
    }
  }

  function bind(id, fn) {
    const el = byId(id);
    if (el) el.addEventListener("click", fn);
  }

  document.addEventListener("DOMContentLoaded", function () {
    bind("btn-login-admin", function () { loginAs("shaharyar", "AegisAdmin!2026", "370037", "10.0.10.10"); });
    bind("btn-login-analyst", function () { loginAs("kamal", "AegisAnalyst!2026", "360036", "10.0.10.20"); });
    bind("btn-login-operator", function () { loginAs("operator", "AegisOps!2026", null, "10.0.10.25"); });
    bind("btn-login-auditor", function () { loginAs("auditor", "AegisAudit!2026", null, "10.0.10.30"); });
    bind("btn-rotate-key", rotateVaultKeys);
    bind("btn-write-rec", createLedgerRecord);
    bind("btn-read-rec", readLedgerRecords);
    bind("btn-valid-bin", sendValidBinaryFrame);
    bind("btn-cmp-bin", function () { compareBinaryFrame(null, "10.0.10.10", "Binary Hardening Comparison"); });

    bind("btn-run-suite", runFullSuite);
    bind("btn-reset-q", resetQuarantines);
    bind("btn-t1", probeT1);
    bind("btn-t2", probeT2);
    bind("btn-t3", probeT3);
    bind("btn-t4", probeT4);
    bind("btn-t5", probeT5);
    bind("btn-t6", probeT6);
    bind("btn-t7", probeT7);
    bind("btn-t8", probeT8);
    bind("btn-t9", probeT9);
    bind("btn-t10", probeT10);

    refreshHealth();
    refreshTelemetry();
    setInterval(refreshHealth, 4000);
    setInterval(refreshTelemetry, 2000);
  });
})();
"""
