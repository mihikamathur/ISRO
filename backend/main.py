import os
from datetime import datetime

import numpy as np
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from backend.analytics import load_model_metrics
from backend.database import get_db
from backend.models import Hotspot, Prediction, SatelliteData
from backend.schemas import (
    AnalyticsResponse,
    HistoryPoint,
    HistoryResponse,
    HotspotResponse,
    ModelMetrics,
    PredictRequest,
    PredictResponse,
    PredictionResponse,
)
from backend.services.predict import predict_point

app = FastAPI(title="Satellite AQI & HCHO Hotspot Platform API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

COORD_TOLERANCE = 0.06


def _parse_date(date_str: str, field_name: str = "date"):
    try:
        return datetime.strptime(date_str, "%Y-%m-%d").date()
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid {field_name} format. Use YYYY-MM-DD") from exc


@app.get("/today", response_model=list[PredictionResponse])
def get_today_predictions(db: Session = Depends(get_db)):
    stmt = (
        select(Prediction)
        .distinct(Prediction.lat, Prediction.lon)
        .order_by(Prediction.lat, Prediction.lon, desc(Prediction.date))
    )
    return db.execute(stmt).scalars().all()


@app.get("/map", response_model=list[PredictionResponse])
def get_map_predictions(date: str | None = None, db: Session = Depends(get_db)):
    if date:
        pred_date = _parse_date(date)
    else:
        latest_date = db.execute(select(Prediction.date).order_by(desc(Prediction.date)).limit(1)).scalar()
        if not latest_date:
            return []
        pred_date = latest_date

    stmt = select(Prediction).filter(Prediction.date == pred_date)
    return db.execute(stmt).scalars().all()


@app.get("/hotspots", response_model=list[HotspotResponse])
def get_hotspots(date: str | None = None, db: Session = Depends(get_db)):
    if date:
        hotspot_date = _parse_date(date)
        stmt = select(Hotspot).filter(Hotspot.date == hotspot_date)
    else:
        latest_date = db.execute(select(Hotspot.date).order_by(desc(Hotspot.date)).limit(1)).scalar()
        if not latest_date:
            return []
        stmt = select(Hotspot).filter(Hotspot.date == latest_date)
    return db.execute(stmt).scalars().all()


@app.get("/history", response_model=HistoryResponse)
def get_history(
    lat: float,
    lon: float,
    start_date: str | None = None,
    end_date: str | None = None,
    db: Session = Depends(get_db),
):
    pred_stmt = select(Prediction).filter(
        func.abs(Prediction.lat - lat) < COORD_TOLERANCE,
        func.abs(Prediction.lon - lon) < COORD_TOLERANCE,
    )
    if start_date:
        pred_stmt = pred_stmt.filter(Prediction.date >= _parse_date(start_date, "start_date"))
    if end_date:
        pred_stmt = pred_stmt.filter(Prediction.date <= _parse_date(end_date, "end_date"))
    pred_stmt = pred_stmt.order_by(Prediction.date)
    predictions = db.execute(pred_stmt).scalars().all()

    sat_stmt = select(SatelliteData).filter(
        func.abs(SatelliteData.lat - lat) < COORD_TOLERANCE,
        func.abs(SatelliteData.lon - lon) < COORD_TOLERANCE,
    )
    if start_date:
        sat_stmt = sat_stmt.filter(SatelliteData.date >= _parse_date(start_date, "start_date"))
    if end_date:
        sat_stmt = sat_stmt.filter(SatelliteData.date <= _parse_date(end_date, "end_date"))
    satellite_rows = {row.date: row for row in db.execute(sat_stmt).scalars().all()}

    import pandas as pd

    ground_truth: dict = {}
    training_file = "data/processed/training_table.csv"
    if os.path.exists(training_file):
        df = pd.read_csv(training_file)
        df["date"] = pd.to_datetime(df["date"]).dt.date
        nearby = df[
            (np.abs(df["station_lat"] - lat) < COORD_TOLERANCE)
            & (np.abs(df["station_lon"] - lon) < COORD_TOLERANCE)
        ]
        ground_truth = {row["date"]: row["ground_truth_aqi"] for _, row in nearby.iterrows()}

    if predictions:
        query_lat = predictions[0].lat
        query_lon = predictions[0].lon
    else:
        query_lat, query_lon = lat, lon

    points: list[HistoryPoint] = []
    if predictions:
        for pred in predictions:
            sat = satellite_rows.get(pred.date)
            points.append(
                HistoryPoint(
                    date=pred.date,
                    predicted_aqi=pred.predicted_aqi,
                    ground_truth_aqi=ground_truth.get(pred.date),
                    no2=sat.no2 if sat else None,
                    hcho=sat.hcho if sat else None,
                )
            )
    else:
        for sat_date, sat in sorted(satellite_rows.items()):
            points.append(
                HistoryPoint(
                    date=sat_date,
                    predicted_aqi=None,
                    ground_truth_aqi=ground_truth.get(sat_date),
                    no2=sat.no2,
                    hcho=sat.hcho,
                )
            )

    return HistoryResponse(lat=query_lat, lon=query_lon, points=points)


@app.post("/predict", response_model=PredictResponse)
def post_predict(body: PredictRequest):
    pred_date = _parse_date(body.date) if body.date else None
    overrides = {
        "no2": body.no2,
        "so2": body.so2,
        "co": body.co,
        "aod": body.aod,
        "wind_speed": body.wind_speed,
        "wind_dir": body.wind_dir,
        "temp": body.temp,
        "humidity": body.humidity,
    }
    try:
        predicted_aqi, confidence, resolved_date = predict_point(
            body.lat, body.lon, pred_date, overrides
        )
    except FileNotFoundError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return PredictResponse(
        lat=body.lat,
        lon=body.lon,
        date=resolved_date,
        predicted_aqi=predicted_aqi,
        confidence=confidence,
        model="baseline",
    )


@app.get("/analytics", response_model=AnalyticsResponse)
def get_analytics(db: Session = Depends(get_db)):
    metrics = load_model_metrics()
    total_predictions = db.execute(select(func.count(Prediction.id))).scalar() or 0
    total_hotspots = db.execute(select(func.count(Hotspot.id))).scalar() or 0
    latest_prediction_date = db.execute(select(Prediction.date).order_by(desc(Prediction.date)).limit(1)).scalar()
    latest_hotspot_date = db.execute(select(Hotspot.date).order_by(desc(Hotspot.date)).limit(1)).scalar()

    model_comparison = {
        name: ModelMetrics(**values)
        for name, values in metrics.get("model_comparison", {}).items()
    }

    return AnalyticsResponse(
        region=metrics.get("region", "DELHI_NCR"),
        model_comparison=model_comparison,
        hcho_fire_correlation=metrics.get("hcho_fire_correlation", 0.0),
        hcho_fire_p_value=metrics.get("hcho_fire_p_value", 0.0),
        total_predictions=total_predictions,
        total_hotspots=total_hotspots,
        latest_prediction_date=latest_prediction_date,
        latest_hotspot_date=latest_hotspot_date,
        dbscan_clusters=metrics.get("dbscan_clusters", 0),
    )
