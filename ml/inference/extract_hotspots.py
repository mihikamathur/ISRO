import os
from datetime import date

import numpy as np
import pandas as pd
import xarray as xr
from sklearn.cluster import DBSCAN

HCHO_FILE = "data/processed/hcho_grid.nc"
FIRE_FILE = "data/processed/fire_grid.nc"


def extract_hotspots() -> list[dict]:
    """Extract HCHO hotspot records from gridded NetCDF files."""
    if not (os.path.exists(HCHO_FILE) and os.path.exists(FIRE_FILE)):
        print("[ERROR] HCHO or fire grid files missing.")
        return []

    hcho_ds = xr.open_dataset(HCHO_FILE)
    fire_ds = xr.open_dataset(FIRE_FILE)

    hcho_vals = hcho_ds.hcho.values
    fire_vals = fire_ds.fire_count.values
    lats = hcho_ds.lat.values
    lons = hcho_ds.lon.values
    times = hcho_ds.time.values

    hcho_spatial_mean = hcho_ds.hcho.mean(dim="time").values
    spatial_95th = np.percentile(hcho_spatial_mean, 95)
    hotspot_indices = np.argwhere(hcho_spatial_mean >= spatial_95th)

    hotspot_coords = np.array([[lats[r], lons[c]] for r, c in hotspot_indices])
    if len(hotspot_coords) == 0:
        return []

    db = DBSCAN(eps=0.15, min_samples=3)
    db_labels = db.fit_predict(hotspot_coords)

    records: list[dict] = []
    for t_idx, t in enumerate(times):
        day_date = pd.to_datetime(t).date()
        hcho_day = hcho_vals[t_idx]
        fire_day = fire_vals[t_idx]

        for i, (r, c) in enumerate(hotspot_indices):
            if db_labels[i] == -1:
                continue
            lat = float(lats[r])
            lon = float(lons[c])
            hcho_val = float(hcho_day[r, c])
            fire_count = float(fire_day[r, c])
            severity = float(round(hcho_val / spatial_95th, 4))
            source = "biomass_burning" if fire_count > 0 else "hcho_anomaly"
            records.append(
                {
                    "date": day_date,
                    "lat": float(lat),
                    "lon": float(lon),
                    "severity": severity,
                    "source": source,
                }
            )

    print(f"[INFO] Extracted {len(records)} hotspot records from grids.")
    return records
