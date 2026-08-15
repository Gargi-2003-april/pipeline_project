"""
Run this once before starting the API for the first time (and any time you
want to retrain):

    python train_offline.py

It generates a large synthetic dataset of NORMAL pipeline behavior (no leaks)
using the same simulator logic that streams live data, then trains and saves
the Isolation Forest model to model.pkl.
"""

import pandas as pd

from config import STATIONS, MODEL_PATH
from simulator import generate_reading
from ml_model import to_features, train_and_save_model, FEATURE_NAMES


def build_training_set(samples_per_station: int = 2000) -> pd.DataFrame:
    rows = []
    for station in STATIONS:
        for _ in range(samples_per_station):
            reading = generate_reading(station, leak_info=None)
            features = to_features(station["id"], reading["pressure"], reading["flow"], reading["temperature"])
            rows.append(features)
    return pd.DataFrame(rows, columns=FEATURE_NAMES)


if __name__ == "__main__":
    print("Generating synthetic normal training data...")
    df = build_training_set()
    print(f"Training set shape: {df.shape}")

    print("Training Isolation Forest...")
    train_and_save_model(df, MODEL_PATH)
    print(f"Model saved to {MODEL_PATH}")
