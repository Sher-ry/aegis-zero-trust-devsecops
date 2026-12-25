# Red Team vs. Blue Team Live Simulation Report

**Project:** Aegis Cloud-Native Zero-Trust DevSecOps Platform  
**Course:** CYC386 — Secure Software Design & Development (Fall 2026)  
**Team Members:** Shaharyar Khan (`FA23-BCT-037`), Kamal Shah (`FA23-BCT-036`)  

---

## 1. Live Compose Defense Run

The gateway reported live HashiCorp Vault, TLS 1.3 Redis, OPA, and Kafka modes. The defense run used normal authenticated and unauthenticated API traffic.

| Check | Result |
|---|---|
| API health with the lab CA and TLS 1.3 | HTTP 200 |
| OIDC discovery and JWKS | HTTP 200 |
| Anonymous ledger access | HTTP 401 |
| Demo auditor authentication | HTTP 200 |
| Auditor reads internal ledger data | HTTP 200 |
| Auditor requests restricted ledger data | OPA denied with HTTP 403 |

Evidence [Six Compose smoke checks](raw/compose_smoke.json), [Compose service checks](raw/compose_live.txt).

## 2. Detection and Telemetry

The policy denial generated the API LEEF event. Kafka delivered signed authentication and SIEM events to the AI worker, which emitted scoring results as LEEF 2.0 records. Promtail forwarded the API and worker logs into Loki. Prometheus scraped the API over HTTPS. Falco captured a Critical custom rule alert from a separate, authorized no-op shell canary.

Evidence [Kafka worker events](raw/kafka_worker_live.txt), [metrics and log delivery](raw/compose_live.txt), [Falco alert](raw/falco_live.txt).

## 3. Standalone Baseline

The repository retains the earlier standalone simulation results in [red_blue_simulation.json](raw/red_blue_simulation.json). The Compose run above provides current defensive access-control and telemetry evidence.
