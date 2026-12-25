"""
AI/ML Threat & Anomaly Detection Pipeline (IsolationForest + RandomForest Ensemble).
Computes evaluation metrics, confusion matrix, and adversarial evasion resilience.
Persists model with SHA-256 integrity verification before load.
"""
from __future__ import annotations

import hashlib
import io
import json
import time
from pathlib import Path
from typing import Any, Dict, List, Tuple

import joblib
import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler

FEATURE_NAMES: List[str] = [
    "req_rate_per_min",
    "payload_size_bytes",
    "payload_entropy",
    "auth_failures_60s",
    "unique_endpoints_60s",
    "special_char_ratio",
    "format_specifier_count",
    "binary_frame_ratio",
    "outbound_ip_is_internal",
    "error_4xx_5xx_ratio",
    "off_hours_indicator",
    "session_age_seconds",
]

MODEL_DIR = Path(__file__).resolve().parent / "models"
MODEL_PATH = MODEL_DIR / "aegis_detector.pkl"
HASH_PATH = MODEL_DIR / "aegis_detector.sha256"
METRICS_PATH = Path(__file__).resolve().parents[2] / "reports" / "raw" / "ai_ml_metrics.json"


def generate_telemetry_dataset(seed: int = 42, n_normal: int = 4200, n_attack_each: int = 350) -> Tuple[np.ndarray, np.ndarray, List[str]]:
    """
    Synthesizes realistic microservice security telemetry across normal traffic
    and 6 attack classes: credential stuffing, injection fuzzing, binary overflow,
    SSRF probing, slow exfiltration, and adversarial evasion.
    """
    rng = np.random.default_rng(seed)
    X_parts: List[np.ndarray] = []
    y_parts: List[np.ndarray] = []
    classes: List[str] = []

    def sample(n: int, spec: Dict[str, Tuple[float, float]]) -> np.ndarray:
        cols = []
        for name in FEATURE_NAMES:
            lo, hi = spec[name]
            cols.append(rng.uniform(lo, hi, size=n))
        return np.column_stack(cols)

    # Normal microservice baseline
    normal_spec = {
        "req_rate_per_min": (5, 45),
        "payload_size_bytes": (80, 900),
        "payload_entropy": (3.2, 4.9),
        "auth_failures_60s": (0, 1.5),
        "unique_endpoints_60s": (1, 7),
        "special_char_ratio": (0.01, 0.08),
        "format_specifier_count": (0, 0.2),
        "binary_frame_ratio": (0.0, 0.3),
        "outbound_ip_is_internal": (0.0, 0.0),
        "error_4xx_5xx_ratio": (0.0, 0.06),
        "off_hours_indicator": (0.0, 0.3),
        "session_age_seconds": (30, 3600),
    }
    X_norm = sample(n_normal, normal_spec)
    X_parts.append(X_norm)
    y_parts.append(np.zeros(n_normal, dtype=int))
    classes.extend(["normal"] * n_normal)

    attack_specs: Dict[str, Dict[str, Tuple[float, float]]] = {
        "credential_stuffing": {
            "req_rate_per_min": (90, 260),
            "payload_size_bytes": (120, 320),
            "payload_entropy": (3.5, 4.6),
            "auth_failures_60s": (8, 55),
            "unique_endpoints_60s": (1, 3),
            "special_char_ratio": (0.03, 0.12),
            "format_specifier_count": (0, 0.2),
            "binary_frame_ratio": (0.0, 0.05),
            "outbound_ip_is_internal": (0.0, 0.0),
            "error_4xx_5xx_ratio": (0.65, 0.99),
            "off_hours_indicator": (0.3, 1.0),
            "session_age_seconds": (0, 25),
        },
        "sqli_xss_fuzzing": {
            "req_rate_per_min": (40, 140),
            "payload_size_bytes": (200, 1800),
            "payload_entropy": (4.4, 5.7),
            "auth_failures_60s": (0, 4),
            "unique_endpoints_60s": (6, 22),
            "special_char_ratio": (0.20, 0.55),
            "format_specifier_count": (0, 2.0),
            "binary_frame_ratio": (0.0, 0.1),
            "outbound_ip_is_internal": (0.0, 0.0),
            "error_4xx_5xx_ratio": (0.35, 0.85),
            "off_hours_indicator": (0.0, 1.0),
            "session_age_seconds": (5, 180),
        },
        "binary_overflow_probe": {
            "req_rate_per_min": (20, 95),
            "payload_size_bytes": (1024, 4200),
            "payload_entropy": (5.5, 7.9),
            "auth_failures_60s": (0, 3),
            "unique_endpoints_60s": (1, 4),
            "special_char_ratio": (0.18, 0.60),
            "format_specifier_count": (2.0, 14.0),
            "binary_frame_ratio": (0.75, 1.0),
            "outbound_ip_is_internal": (0.0, 0.0),
            "error_4xx_5xx_ratio": (0.45, 0.98),
            "off_hours_indicator": (0.2, 1.0),
            "session_age_seconds": (0, 120),
        },
        "ssrf_metadata_probe": {
            "req_rate_per_min": (15, 70),
            "payload_size_bytes": (120, 600),
            "payload_entropy": (3.8, 5.0),
            "auth_failures_60s": (0, 2),
            "unique_endpoints_60s": (2, 8),
            "special_char_ratio": (0.12, 0.28),
            "format_specifier_count": (0, 0.5),
            "binary_frame_ratio": (0.0, 0.1),
            "outbound_ip_is_internal": (1.0, 1.0),
            "error_4xx_5xx_ratio": (0.50, 0.95),
            "off_hours_indicator": (0.1, 1.0),
            "session_age_seconds": (10, 400),
        },
        "slow_exfiltration": {
            "req_rate_per_min": (10, 35),
            "payload_size_bytes": (1600, 4500),
            "payload_entropy": (5.4, 7.2),
            "auth_failures_60s": (0, 1),
            "unique_endpoints_60s": (1, 3),
            "special_char_ratio": (0.05, 0.15),
            "format_specifier_count": (0, 0.2),
            "binary_frame_ratio": (0.1, 0.4),
            "outbound_ip_is_internal": (0.0, 0.0),
            "error_4xx_5xx_ratio": (0.0, 0.12),
            "off_hours_indicator": (0.8, 1.0),
            "session_age_seconds": (2000, 14000),
        },
        "adversarial_evasion": {
            "req_rate_per_min": (28, 62),
            "payload_size_bytes": (650, 1500),
            "payload_entropy": (4.7, 5.9),
            "auth_failures_60s": (2, 8),
            "unique_endpoints_60s": (4, 11),
            "special_char_ratio": (0.12, 0.25),
            "format_specifier_count": (1.0, 4.0),
            "binary_frame_ratio": (0.35, 0.70),
            "outbound_ip_is_internal": (0.0, 0.0),
            "error_4xx_5xx_ratio": (0.20, 0.55),
            "off_hours_indicator": (0.4, 1.0),
            "session_age_seconds": (60, 600),
        },
    }

    for label, spec in attack_specs.items():
        X_att = sample(n_attack_each, spec)
        X_parts.append(X_att)
        y_parts.append(np.ones(n_attack_each, dtype=int))
        classes.extend([label] * n_attack_each)

    X = np.vstack(X_parts)
    y = np.concatenate(y_parts)

    # Inject small Gaussian telemetry noise to prevent trivial separability
    noise = rng.normal(0, 0.02, size=X.shape) * (np.std(X, axis=0) + 1e-6)
    X = np.maximum(X + noise, 0.0)
    return X, y, classes


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


class AegisAnomalyDetector:
    """Hybrid IsolationForest + RandomForest ensemble with SHA-256 integrity checks."""

    def __init__(self) -> None:
        self.scaler: StandardScaler | None = None
        self.iso: IsolationForest | None = None
        self.rf: RandomForestClassifier | None = None
        self.trained = False

    def train_and_evaluate(self, save: bool = True) -> Dict[str, Any]:
        t0 = time.perf_counter()
        X, y, classes = generate_telemetry_dataset()
        X_train, X_test, y_train, y_test, _, cls_test = train_test_split(
            X, y, classes, test_size=0.25, random_state=42, stratify=y
        )

        self.scaler = StandardScaler()
        X_train_s = self.scaler.fit_transform(X_train)
        X_test_s = self.scaler.transform(X_test)

        # Unsupervised detector trained strictly on normal baseline traffic
        X_normal_train = X_train_s[y_train == 0]
        self.iso = IsolationForest(
            n_estimators=150,
            contamination=0.03,
            random_state=42,
        )
        self.iso.fit(X_normal_train)

        # Supervised classifier
        self.rf = RandomForestClassifier(
            n_estimators=200,
            max_depth=12,
            class_weight="balanced",
            random_state=42,
        )
        self.rf.fit(X_train_s, y_train)
        self.trained = True

        # Ensemble scoring
        scores = self._score_scaled(X_test_s)
        y_pred = (scores >= 0.50).astype(int)

        cm = confusion_matrix(y_test, y_pred)
        tn, fp, fn, tp = cm.ravel()
        fpr = float(fp / (fp + tn)) if (fp + tn) else 0.0

        # Per-class recall
        per_class_recall: Dict[str, float] = {}
        cls_arr = np.array(cls_test)
        for cname in sorted(set(cls_test)):
            if cname == "normal":
                continue
            mask = cls_arr == cname
            per_class_recall[cname] = round(float(np.mean(y_pred[mask] == 1)), 4)

        # Adversarial evasion perturbation test (pull attack samples 15% toward normal mean)
        normal_centroid = np.mean(X_train_s[y_train == 0], axis=0)
        att_mask = y_test == 1
        X_adv = X_test_s[att_mask] * 0.85 + normal_centroid * 0.15
        adv_scores = self._score_scaled(X_adv)
        adv_recall = float(np.mean(adv_scores >= 0.50))

        # Feature importances
        importances = sorted(
            [
                {"feature": f, "importance": round(float(w), 4)}
                for f, w in zip(FEATURE_NAMES, self.rf.feature_importances_)
            ],
            key=lambda x: x["importance"],
            reverse=True,
        )

        metrics: Dict[str, Any] = {
            "dataset_total_samples": int(len(X)),
            "train_samples": int(len(X_train)),
            "test_samples": int(len(X_test)),
            "normal_samples": int(np.sum(y == 0)),
            "attack_samples": int(np.sum(y == 1)),
            "training_time_seconds": round(time.perf_counter() - t0, 3),
            "accuracy": round(float(accuracy_score(y_test, y_pred)), 4),
            "precision": round(float(precision_score(y_test, y_pred)), 4),
            "recall": round(float(recall_score(y_test, y_pred)), 4),
            "f1_score": round(float(f1_score(y_test, y_pred)), 4),
            "roc_auc": round(float(roc_auc_score(y_test, scores)), 4),
            "false_positive_rate": round(fpr, 4),
            "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
            "per_attack_class_recall": per_class_recall,
            "adversarial_15pct_perturbation_recall": round(adv_recall, 4),
            "top_features": importances[:8],
        }

        if save:
            self.save()
            METRICS_PATH.parent.mkdir(parents=True, exist_ok=True)
            METRICS_PATH.write_text(json.dumps(metrics, indent=2), encoding="utf-8")

        return metrics

    def _score_scaled(self, X_s: np.ndarray) -> np.ndarray:
        if self.iso is None or self.rf is None:
            raise RuntimeError("Model not initialized")
        rf_prob = self.rf.predict_proba(X_s)[:, 1]
        # Convert IsolationForest decision function (lower = more anomalous) to [0, 1]
        iso_raw = -self.iso.decision_function(X_s)
        iso_norm = 1.0 / (1.0 + np.exp(-3.5 * iso_raw))
        return 0.65 * rf_prob + 0.35 * iso_norm

    def score_features(self, features: Dict[str, float]) -> Dict[str, Any]:
        if not self.trained:
            if not self.load():
                self.train_and_evaluate(save=True)
        vec = np.array([[float(features.get(name, 0.0)) for name in FEATURE_NAMES]], dtype=float)
        if self.scaler is None or self.iso is None or self.rf is None:
            raise RuntimeError("Model not initialized")
        vec_s = self.scaler.transform(vec)
        rf_prob = float(self.rf.predict_proba(vec_s)[0, 1])
        iso_raw = float(-self.iso.decision_function(vec_s)[0])
        iso_norm = float(1.0 / (1.0 + np.exp(-3.5 * iso_raw)))
        ensemble = float(0.65 * rf_prob + 0.35 * iso_norm)
        severity = "critical" if ensemble >= 0.85 else "high" if ensemble >= 0.70 else "medium" if ensemble >= 0.45 else "low"
        return {
            "risk_score": round(ensemble, 4),
            "rf_attack_probability": round(rf_prob, 4),
            "isolation_forest_anomaly": round(iso_norm, 4),
            "is_anomalous": ensemble >= 0.50,
            "severity": severity,
        }

    def save(self) -> None:
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        buf = io.BytesIO()
        joblib.dump({"scaler": self.scaler, "iso": self.iso, "rf": self.rf}, buf)
        blob = buf.getvalue()
        MODEL_PATH.write_bytes(blob)
        HASH_PATH.write_text(_sha256_bytes(blob), encoding="utf-8")

    def load(self) -> bool:
        if not MODEL_PATH.exists() or not HASH_PATH.exists():
            return False
        blob = MODEL_PATH.read_bytes()
        expected = HASH_PATH.read_text(encoding="utf-8").strip()
        actual = _sha256_bytes(blob)
        if actual != expected:
            raise SecurityError(f"Model integrity check failed: {actual} != {expected}")
        obj = joblib.load(io.BytesIO(blob))
        self.scaler = obj["scaler"]
        self.iso = obj["iso"]
        self.rf = obj["rf"]
        self.trained = True
        return True


class SecurityError(RuntimeError):
    pass


if __name__ == "__main__":
    detector = AegisAnomalyDetector()
    result = detector.train_and_evaluate(save=True)
    print(json.dumps(result, indent=2))
