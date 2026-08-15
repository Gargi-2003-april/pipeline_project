"""
AI leak detection engine.

Approach: an Isolation Forest trained ONLY on normal pipeline behavior.
Readings are normalized against each station's baseline first, so one global
model can cover every station. Anything that looks like a strong outlier
relative to normal operating patterns gets flagged.

This mirrors real-world practice: leaks are rare, so you rarely have enough
labeled "leak" examples to train a classifier. Anomaly detection on normal
data is the standard approach.
"""

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

from config import STATION_LOOKUP, MODEL_PATH

FEATURE_NAMES = ["pressure_dev", "flow_dev", "temperature_dev"]


def to_features(station_id: str, pressure: float, flow: float, temperature: float) -> list[float]:
    """Convert a raw reading into baseline-normalized features."""
    station = STATION_LOOKUP[station_id]
    pressure_dev = pressure - station["baseline_pressure"]
    flow_dev = flow - station["baseline_flow"]
    temperature_dev = temperature - 25.0
    return [pressure_dev, flow_dev, temperature_dev]


def train_and_save_model(training_df: pd.DataFrame, path: str = MODEL_PATH) -> IsolationForest:
    X = training_df[FEATURE_NAMES].values
    model = IsolationForest(
        n_estimators=200,
        contamination=0.02,  # expect ~2% of normal-data noise to look borderline
        random_state=42,
    )
    model.fit(X)
    joblib.dump(model, path)
    return model


def load_model(path: str = MODEL_PATH) -> IsolationForest:
    return joblib.load(path)


def predict(model: IsolationForest, station_id: str, pressure: float, flow: float, temperature: float):
    """
    Returns (anomaly_score, is_anomaly).
    anomaly_score: lower = more anomalous (raw Isolation Forest decision_function output).
    is_anomaly: True if the model's own predict() calls it an outlier (-1).
    """
    features = np.array([to_features(station_id, pressure, flow, temperature)])
    raw_pred = model.predict(features)[0]      # 1 = normal, -1 = anomaly
    score = float(model.decision_function(features)[0])
    return score, raw_pred == -1
