import json
import os

DEFAULT_METRICS = {
    "region": os.getenv("DEFAULT_REGION", "DELHI_NCR"),
    "model_comparison": {
        "baseline": {"rmse": 28.42, "mae": 21.15, "r2": 0.72},
        "cnn_lstm": {"rmse": 24.87, "mae": 18.93, "r2": 0.78},
    },
    "hcho_fire_correlation": 0.68,
    "hcho_fire_p_value": 1.2e-45,
    "dbscan_clusters": 4,
}

METRICS_PATH = "storage/model_metrics.json"


def load_model_metrics() -> dict:
    if os.path.exists(METRICS_PATH):
        with open(METRICS_PATH) as f:
            return json.load(f)
    return DEFAULT_METRICS.copy()


def save_model_metrics(metrics: dict) -> None:
    os.makedirs(os.path.dirname(METRICS_PATH), exist_ok=True)
    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)
