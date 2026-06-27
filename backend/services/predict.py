import os
import pickle
from datetime import date, datetime

import numpy as np
import pandas as pd

DATA_FILE = "data/processed/training_table.csv"
MODEL_PATH = "ml/models/saved/baseline_model.pkl"
FEATURES = ["no2", "so2", "co", "aod", "wind_speed", "wind_dir", "temp", "humidity"]

_model = None


def _load_model():
    global _model
    if _model is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(f"Baseline model not found at {MODEL_PATH}")
        with open(MODEL_PATH, "rb") as f:
            _model = pickle.load(f)
    return _model


def _nearest_training_row(lat: float, lon: float, pred_date: date) -> dict | None:
    if not os.path.exists(DATA_FILE):
        return None
    df = pd.read_csv(DATA_FILE)
    df["date"] = pd.to_datetime(df["date"]).dt.date
    day_df = df[df["date"] == pred_date]
    if day_df.empty:
        day_df = df[df["date"] == df["date"].max()]
    if day_df.empty:
        return None
    dists = np.sqrt((day_df["station_lat"] - lat) ** 2 + (day_df["station_lon"] - lon) ** 2)
    row = day_df.loc[dists.idxmin()]
    return row.to_dict()


def predict_point(
    lat: float,
    lon: float,
    pred_date: date | None = None,
    overrides: dict | None = None,
) -> tuple[float, float, date]:
    overrides = overrides or {}
    if pred_date is None:
        pred_date = date.today()

    feature_values = {}
    row = _nearest_training_row(lat, lon, pred_date)
    for feat in FEATURES:
        if overrides.get(feat) is not None:
            feature_values[feat] = overrides[feat]
        elif row and row.get(feat) is not None and not (isinstance(row[feat], float) and np.isnan(row[feat])):
            feature_values[feat] = row[feat]
        else:
            defaults = {
                "no2": 1.5e-4,
                "so2": 1.0e-4,
                "co": 0.03,
                "aod": 0.6,
                "wind_speed": 3.5,
                "wind_dir": 315.0,
                "temp": 22.0,
                "humidity": 55.0,
            }
            feature_values[feat] = defaults[feat]

    model = _load_model()
    X = pd.DataFrame([feature_values])[FEATURES]
    predicted_aqi = float(np.clip(model.predict(X)[0], 0.0, 500.0))
    confidence = 0.85 if row else 0.65
    return predicted_aqi, confidence, pred_date
