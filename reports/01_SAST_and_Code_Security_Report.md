# SAST and Code Security Audit Report

**Project:** Aegis Cloud-Native Zero-Trust DevSecOps Platform  
**Course:** CYC386 — Secure Software Design & Development (Fall 2026)  
**Institution:** Department of Computer Science, COMSATS University Islamabad  
**Instructor:** Mr. Ahmad Nawaz  
**Team Members:** Shaharyar Khan (`FA23-BCT-037`), Kamal Shah (`FA23-BCT-036`)  

---

## 1. Static Analysis Summary

| Tool | Scope | Critical | High | Medium | Low | Status |
|---|---|---|---|---|---|---|
| Bandit 1.9.4 | `src/security`, `src/services`, `src/ai_ml` (1,808 LOC) | 0 | 0 | 0 | 17 | Pass |
| Trivy FS 0.77.0 (vulns + secrets) | Repository & `docker/requirements.txt` (post-remediation) | 0 | 0 | 0 | 0 | Pass |
| GCC 11+ Security Diagnostics | `src/native/telemetry_parser.c` (`-Wall -Wextra -Wpedantic -Wconversion -Werror=format-security`) | 0 | 0 | 0 | 0 | Pass |
| CodeQL Config | `ci/codeql-config.yml` (`python`, `c-cpp`, `security-extended`) | Configured | — | — | — | CI Gate |
| SonarQube Config | `ci/sonar-project.properties` (quality gate wait enabled) | Configured | — | — | — | CI Gate |

## 2. Remediation Performed During Pipeline Execution

1. **Bandit Medium Finding (`B301` — `pickle.loads`):**
   - Replaced `pickle` serialization in `src/ai_ml/anomaly_detector.py` with `joblib` wrapped in `io.BytesIO`, strictly preceded by SHA-256 integrity validation (`aegis_detector.sha256`).
   - Replaced `assert` statements (`B101`) with explicit `RuntimeError` guards.
   - Result: Bandit dropped from **1 Medium, 20 Low** to **0 High, 0 Medium, 17 Low**.
2. **Trivy Dependency Vulnerabilities (Initial Scan -> Patched):**
   - Initial scan of `docker/requirements.txt` flagged **10 CVEs (1 Critical, 9 High)**:
     - `PyJWT 2.10.1` -> upgraded to `2.15.1` (remediating `CVE-2026-102268`, `CVE-2026-102267`, `CVE-2026-102271`, `CVE-2026-32597`, `CVE-2026-48526`, `GHSA-pxh4-856f-4h89`).
     - `cryptography 44.0.0` -> upgraded to `51.0.1` (remediating `CVE-2026-26007`, `CVE-2026-69247`, `CVE-2026-69249`, `GHSA-537c-gmf6-5ccf`).
   - Post-remediation `trivy fs` result: **0 Vulnerabilities, 0 Secrets**.

## 3. Residual Low-Severity Bandit Notes

The remaining 17 Low-severity informational findings consist of:
- `B404` / `B603`: Controlled, shell-less `subprocess.run([...])` invocations to `opa` and the hardened C binary (`telemetry_parser_hardened`) using explicit executable paths and stdin pipes with timeouts.
- `B105`: False-positive keyword matches on non-secret literals (`"/api/v1/auth/token"`, `"Bearer"`, demo MFA test strings, `None`).
- `B110`: Defensive fallback `try/except` blocks designed to degrade gracefully when optional external daemons are stopped in standalone mode.

Raw tool outputs: `reports/raw/bandit.txt`, `reports/raw/bandit.json`, `reports/raw/trivy_fs.txt`, `reports/raw/native_build.txt`.

## 4. Live Image Scanning

Hadolint completed with no diagnostics for the final API and worker Dockerfiles. Trivy assessed the resulting Debian 13.8 images for High and Critical advisories on December 25, 2026. Each image had 53 High findings and zero Critical findings. The database listed no fixed package versions for these findings. The file system scan above covers the earlier repository snapshot.

Evidence [Hadolint](raw/hadolint_images.txt), [API image](raw/trivy_api_image.json), [worker image](raw/trivy_worker_image.json).
