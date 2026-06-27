import os

import numpy as np
import pandas as pd
import xarray as xr

TRAINING_FILE = "data/processed/training_table.csv"
HCHO_FILE = "data/processed/hcho_grid.nc"


def _nearest_hcho(hcho_ds, lat: float, lon: float, date_str: str) -> float | None:
    if hcho_ds is None:
        return None
    times = pd.to_datetime(hcho_ds.time.values)
    target = pd.to_datetime(date_str).date()
    diffs = np.array([abs((t.date() - target).days) for t in times])
    time_idx = int(np.argmin(diffs))
    lats = hcho_ds.lat.values
    lons = hcho_ds.lon.values
    r = int(np.argmin(np.abs(lats - lat)))
    c = int(np.argmin(np.abs(lons - lon)))
    return float(hcho_ds.hcho.values[time_idx, r, c])


def load_satellite_records() -> list[dict]:
    """Build satellite_data rows from the training table + HCHO grid."""
    if not os.path.exists(TRAINING_FILE):
        print("[ERROR] Training table missing.")
        return []

    df = pd.read_csv(TRAINING_FILE)
    hcho_ds = xr.open_dataset(HCHO_FILE) if os.path.exists(HCHO_FILE) else None

    records = []
    for _, row in df.iterrows():
        hcho = _nearest_hcho(hcho_ds, row["station_lat"], row["station_lon"], row["date"])
        wind = row["wind_speed"] if not pd.isna(row.get("wind_speed")) else None
        records.append(
            {
                "date": pd.to_datetime(row["date"]).date(),
                "lat": float(row["station_lat"]),
                "lon": float(row["station_lon"]),
                "hcho": hcho,
                "no2": float(row["no2"]) if not pd.isna(row.get("no2")) else None,
                "so2": float(row["so2"]) if not pd.isna(row.get("so2")) else None,
                "co": float(row["co"]) if not pd.isna(row.get("co")) else None,
                "temp": float(row["temp"]) if not pd.isna(row.get("temp")) else None,
                "humidity": float(row["humidity"]) if not pd.isna(row.get("humidity")) else None,
                "wind": float(wind) if wind is not None else None,
            }
        )

    if hcho_ds is not None:
        hcho_ds.close()

    print(f"[INFO] Prepared {len(records)} satellite_data records.")
    return records
