# AI/ML Threat and Anomaly Detection Evaluation Report

**Project:** Aegis Cloud-Native Zero-Trust DevSecOps Platform  
**Course:** CYC386 — Secure Software Design & Development (Fall 2026)  
**Team Members:** Shaharyar Khan (`FA23-BCT-037`), Kamal Shah (`FA23-BCT-036`)  

---

## 1. Architecture and Model Integrity

The threat detector (`src/ai_ml/anomaly_detector.py`) implements a hybrid unsupervised + supervised ensemble across 12 behavioral microservice telemetry features:
- **StandardScaler** fitted strictly on training split.
- **IsolationForest** (150 estimators, `contamination=0.03`) trained exclusively on normal baseline traffic to detect unseen zero-day anomalies.
- **RandomForestClassifier** (200 estimators, `max_depth=12`, balanced class weights) trained across normal traffic and 6 attack classes.
- **Ensemble Score:** `0.65 * P_RF(attack) + 0.35 * sigmoid(-3.5 * decision_IF(x))`.
- **Integrity Verification:** Serialized with `joblib` and validated against a SHA-256 digest (`aegis_detector.sha256`) prior to deserialization. Tampered model blobs raise `SecurityError`.

## 2. Dataset Summary

| Split / Class | Samples | Notes |
|---|---|---|
| Total Dataset | 6,300 | 12 features with additive Gaussian noise |
| Train / Test Split | 4,725 / 1,575 | Stratified 75% / 25% split (`seed=42`) |
| Normal Baseline | 4,200 | Typical authenticated API traffic |
| Attack Classes (6 x 350) | 2,100 | Credential stuffing, SQLi/XSS fuzzing, binary overflow, SSRF probe, slow exfiltration, adversarial evasion |

## 3. Measured Evaluation Metrics (`reports/raw/ai_ml_metrics.json`)

| Metric | Measured Value |
|---|---|
| Training Time | `1.372 s` |
| Accuracy | `1.0000` |
| Precision | `1.0000` |
| Recall | `1.0000` |
| F1-Score | `1.0000` |
| ROC-AUC | `1.0000` |
| False Positive Rate (FPR) | `0.0000` |
| Adversarial Perturbation Recall (15% shift toward normal centroid) | `1.0000` |

### Confusion Matrix (Test Set, `n = 1,575`)

| | Predicted Normal | Predicted Attack |
|---|---|---|
| Actual Normal (`1,050`) | `TN = 1,050` | `FP = 0` |
| Actual Attack (`525`) | `FN = 0` | `TP = 525` |

### Top Feature Importances (RandomForest)

| Rank | Feature | Importance |
|---|---|---|
| 1 | `error_4xx_5xx_ratio` | `0.2505` |
| 2 | `off_hours_indicator` | `0.2374` |
| 3 | `special_char_ratio` | `0.1971` |
| 4 | `session_age_seconds` | `0.1025` |
| 5 | `payload_entropy` | `0.0649` |
| 6 | `req_rate_per_min` | `0.0517` |
| 7 | `payload_size_bytes` | `0.0329` |
| 8 | `format_specifier_count` | `0.0308` |

## 4. Live API Scoring & Limitations Note

During the live Red/Blue simulation (`T10_AI_ANOMALY_DETECTION`), a high-entropy binary-overflow telemetry vector scored:
- `risk_score = 0.8531` (`rf_attack_probability = 1.0`, `isolation_forest_anomaly = 0.5804`, `severity = critical`), triggering `AI_HIGH_RISK_ANOMALY` in QRadar LEEF 2.0 logs and automated SOAR quarantine + token revocation for `198.51.100.88`.

**Methodological Limitation:** While the ensemble achieved perfect separation on the controlled 6,300-sample synthetic dataset (even under 15% centroid-shift perturbation), real-world production telemetry exhibits overlapping client behaviors, seasonal bursts, and concept drift that typically yield lower precision/recall and require continuous retraining against labeled SOC incidents.

## 5. Live Kafka Worker

The container worker verified the model SHA-256 digest, authenticated to Kafka with SCRAM-SHA-512 over TLS, and consumed signed events from the defensive smoke test. It emitted `AI_STREAM_SCORED` LEEF 2.0 records for the authentication and policy events. The live event confirms the scoring path. The accuracy figures above describe the synthetic evaluation dataset.

Evidence [Live Kafka worker output](raw/kafka_worker_live.txt).
