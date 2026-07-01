#!/usr/bin/env python
"""Re-stamp all database records so the latest data is dated today.

The original seed data covers 2023-01-01 to 2023-03-31 (90 days of predictions/satellite)
and 2023-10-01 to 2023-11-30 (61 days of hotspots).

This script shifts all dates forward so that the most recent date in each table
becomes today's date, preserving the relative day offsets between records.
"""
import datetime
import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sqlalchemy import func, update
from sqlalchemy.orm import Session

from backend.database import SessionLocal
from backend.models import Hotspot, Prediction, SatelliteData


def restamp_table(db: Session, model_class, table_name: str, today: datetime.date):
    """Shift all dates in a table so the max date becomes today."""
    max_date = db.query(func.max(model_class.date)).scalar()
    if max_date is None:
        print(f"[SKIP] {table_name}: no records found.")
        return

    delta = today - max_date
    if delta.days == 0:
        print(f"[SKIP] {table_name}: already up to date (latest = {max_date}).")
        return

    print(f"[INFO] {table_name}: shifting dates by {delta.days} days (latest {max_date} → {today})")

    # Use SQL UPDATE to shift all dates at once
    db.execute(
        update(model_class).values(date=model_class.date + delta)
    )
    db.commit()

    new_max = db.query(func.max(model_class.date)).scalar()
    new_min = db.query(func.min(model_class.date)).scalar()
    count = db.query(func.count(model_class.id)).scalar()
    print(f"[SUCCESS] {table_name}: {count} records now span {new_min} → {new_max}")


def main():
    today = datetime.date.today()
    print(f"[INFO] Re-stamping all database dates to make latest = {today}")
    print("=" * 60)

    db = SessionLocal()
    try:
        restamp_table(db, Prediction, "predictions", today)
        restamp_table(db, SatelliteData, "satellite_data", today)
        restamp_table(db, Hotspot, "hotspots", today)
    finally:
        db.close()

    print("=" * 60)
    print("[DONE] All tables updated. Restart the backend to see current dates.")


if __name__ == "__main__":
    main()
