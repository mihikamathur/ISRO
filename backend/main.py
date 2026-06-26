from fastapi import FastAPI, Depends
from sqlalchemy.orm import Session
from sqlalchemy import select, desc
from typing import List

from backend.database import get_db
from backend.models import Prediction
from backend.schemas import PredictionResponse

from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime

app = FastAPI(title="Satellite AQI & HCHO Hotspot Platform API")

# Add CORS Middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/today", response_model=List[PredictionResponse])
def get_today_predictions(db: Session = Depends(get_db)):
    """
    Get the latest predictions per location (lat, lon) from the database.
    Uses PostgreSQL DISTINCT ON for performance.
    """
    # Using DISTINCT ON (lat, lon) in PostgreSQL
    stmt = (
        select(Prediction)
        .distinct(Prediction.lat, Prediction.lon)
        .order_by(Prediction.lat, Prediction.lon, desc(Prediction.date))
    )
    result = db.execute(stmt)
    predictions = result.scalars().all()
    return predictions

@app.get("/map", response_model=List[PredictionResponse])
def get_map_predictions(date: str | None = None, db: Session = Depends(get_db)):
    """
    Get predictions for the map.
    If date is not specified, returns the predictions for the latest date available in the database.
    """
    if date:
        try:
            pred_date = datetime.strptime(date, "%Y-%m-%d").date()
        except ValueError:
            from fastapi import HTTPException
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD")
    else:
        # Get the latest date from predictions
        latest_date_stmt = select(Prediction.date).order_by(desc(Prediction.date)).limit(1)
        latest_date_res = db.execute(latest_date_stmt).scalar()
        if not latest_date_res:
            return []
        pred_date = latest_date_res

    stmt = select(Prediction).filter(Prediction.date == pred_date)
    result = db.execute(stmt)
    predictions = result.scalars().all()
    return predictions

