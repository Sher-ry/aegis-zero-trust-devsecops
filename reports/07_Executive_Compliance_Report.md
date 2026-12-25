# Executive Multi-Framework Compliance Report

**Project:** Aegis Cloud-Native Zero-Trust DevSecOps Platform  
**Course:** CYC386 — Secure Software Design & Development (Fall 2026)  
**Institution:** Department of Computer Science, COMSATS University Islamabad  
**Instructor:** Mr. Ahmad Nawaz  
**Team Members:** Shaharyar Khan (`FA23-BCT-037`), Kamal Shah (`FA23-BCT-036`)  
**Date:** December 26, 2026  

---

## 1. Executive Summary

Aegis maps the CYC386 requirements to application controls, signed event processing, workload hardening, and observability. On December 25, 2026, the lab verified the Compose data plane, kind admission, Terraform provisioning, Falco runtime monitoring, and a passive ZAP baseline.

## 2. Verification Scoreboard

| Domain | Measured result | Evidence |
|---|---|---|
| Access controls | Six Compose checks passed. OPA denied an auditor read of restricted data. | [Smoke results](raw/compose_smoke.json) |
| Container supply chain | Hadolint passed both Dockerfiles. Each image had 53 High, zero Critical findings and zero fixes listed. | [Container and IaC report](04_Container_K8s_IaC_Compliance_Report.md) |
| Kubernetes | Kubernetes v1.37.0 on kind, with PSS, Kyverno and Gatekeeper admission evidence. | [Workloads](raw/kind_live.txt), [denials](raw/kind_admission.txt) |
| Infrastructure-as-code | Terraform added 14 resources, changed one and destroyed zero. | [Apply evidence](raw/terraform_live_apply.txt) |
| Observability | Prometheus scraped the API, Loki received LEEF records and Falco generated a Critical shell canary alert. | [Compose services](raw/compose_live.txt), [Falco alert](raw/falco_live.txt) |
| DAST | ZAP passively checked five routes and reported one informational cache-control alert type. | [ZAP JSON report](raw/zap_passive.json) |

## 3. Framework Compliance Matrix

| Framework / Standard | Coverage Summary | Primary Evidence |
|---|---|---|
| **NIST CSF 2.0** | Govern, Identify, Protect, Detect, Respond mapped across SR-01..SR-13. | `docs/01_SRD_and_Framework_Mapping.md` |
| **NIST SP 800-207 (Zero Trust)** | PEP/PDP separation (FastAPI + OPA), short-lived Vault secrets, TLS 1.3, continuous risk checks. | `src/security/`, `docs/03_Secure_Architecture_Blueprint.md` |
| **OWASP ASVS v5.0** | Authentication, Session, Access Control, Input Validation, Cryptography, Memory Safety, Logging. | `src/tests/test_security_suite.py` |
| **SABSA** | Six-layer alignment from Contextual/Conceptual through Physical, Component, and Operational. | `docs/03_Secure_Architecture_Blueprint.md` |
| **ISO/IEC 27001 & 27034** | Annex A controls (`A.5.15`, `A.8.3`, `A.8.9`, `A.8.15`, `A.8.16`, `A.8.24`, `A.8.28`) + ASC verification. | `ci/run_local_pipeline.sh`, `reports/raw/` |
| **CSA CCM v4** | IAM, CEK, IVS, LOG, AIS, TVM, SEF, CCC controls satisfied declaratively and operationally. | `iac/`, `k8s/`, `monitor/` |
| **MITRE ATT&CK** | 12+ enterprise TTPs (`T1078`, `T1110`, `T1189`, `T1190`, `T1203`, `T1550`, `T1552`, `T1611`) mapped & tested. | `docs/02_Threat_Model_and_Risk_Matrix.md` |
| **CIS Docker & K8s Benchmarks** | Non-root `UID 10001`, RO rootfs, `cap_drop: ALL`, PSS `restricted`, default-deny NetworkPolicies, gVisor. | `docker/`, `k8s/`, `reports/04_*` |

## 4. Known Scope Boundaries

- **IBM QRadar Appliance:** Proprietary RAM/license requirements prevent running full QRadar locally. Real **LEEF 2.0** event emission, custom DSM XML parsing, AQL queries, and live local correlation + SOAR containment are implemented and verified.
