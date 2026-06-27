#!/usr/bin/env python
"""Seed the database with predictions, hotspots, and satellite data from local artifacts."""
import datetime
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models import Hotspot, Prediction, SatelliteData
from ml.inference.extract_hotspots import extract_hotspots
from ml.inference.load_satellite_records import load_satellite_records
from ml.inference.predict_grid import generate_grid_predictions


def seed_predictions(db: Session):
    result = generate_grid_predictions()
    if result is None:
        print("[WARNING] Grid inference returned nothing.")
        return
    grid_lats, grid_lons, predicted_aqi, prediction_date_str = result
    pred_date = datetime.datetime.strptime(prediction_date_str, "%Y-%m-%d").date()
    db.query(Prediction).filter(Prediction.date == pred_date).delete()

    n_lon = len(grid_lons)
    objs = []
    for r in range(len(grid_lats)):
        for c in range(n_lon):
            objs.append(
                Prediction(
                    date=pred_date,
                    lat=float(grid_lats[r]),
                    lon=float(grid_lons[c]),
                    predicted_aqi=float(predicted_aqi[r * n_lon + c]),
                    confidence=0.85,
                )
            )
    db.add_all(objs)
    db.commit()
    print(f"[SUCCESS] Seeded {len(objs)} predictions for {pred_date}.")


def seed_hotspots(db: Session):
    records = extract_hotspots()
    if not records:
        return
    dates = {r["date"] for r in records}
    for d in dates:
        db.query(Hotspot).filter(Hotspot.date == d).delete()
    objs = [Hotspot(**r) for r in records]
    db.add_all(objs)
    db.commit()
    print(f"[SUCCESS] Seeded {len(objs)} hotspot records.")


def seed_satellite_data(db: Session):
    records = load_satellite_records()
    if not records:
        return
    dates = {r["date"] for r in records}
    for d in dates:
        db.query(SatelliteData).filter(SatelliteData.date == d).delete()
    objs = [SatelliteData(**r) for r in records]
    db.add_all(objs)
    db.commit()
    print(f"[SUCCESS] Seeded {len(objs)} satellite_data records.")


def main():
    db = SessionLocal()
    try:
        seed_satellite_data(db)
        seed_hotspots(db)
        seed_predictions(db)
    finally:
        db.close()


if __name__ == "__main__":
    main()
