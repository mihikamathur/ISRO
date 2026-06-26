from datetime import date
from pydantic import BaseModel

class PredictionResponse(BaseModel):
    id: int
    date: date
    lat: float
    lon: float
    predicted_aqi: float | None = None
    confidence: float | None = None

    class Config:
        from_attributes = True
