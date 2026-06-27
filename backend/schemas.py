from datetime import date
from pydantic import BaseModel, ConfigDict, Field


class PredictionResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    date: date
    lat: float
    lon: float
    predicted_aqi: float | None = None
    confidence: float | None = None


class HotspotResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    date: date
    lat: float
    lon: float
    severity: float | None = None
    source: str | None = None


class HistoryPoint(BaseModel):
    date: date
    predicted_aqi: float | None = None
    ground_truth_aqi: float | None = None
    no2: float | None = None
    hcho: float | None = None


class HistoryResponse(BaseModel):
    lat: float
    lon: float
    points: list[HistoryPoint]


class PredictRequest(BaseModel):
    lat: float = Field(..., ge=-90, le=90)
    lon: float = Field(..., ge=-180, le=180)
    date: str | None = None
    no2: float | None = None
    so2: float | None = None
    co: float | None = None
    aod: float | None = None
    wind_speed: float | None = None
    wind_dir: float | None = None
    temp: float | None = None
    humidity: float | None = None


class PredictResponse(BaseModel):
    lat: float
    lon: float
    date: date
    predicted_aqi: float
    confidence: float
    model: str


class ModelMetrics(BaseModel):
    rmse: float
    mae: float
    r2: float


class AnalyticsResponse(BaseModel):
    region: str
    model_comparison: dict[str, ModelMetrics]
    hcho_fire_correlation: float
    hcho_fire_p_value: float
    total_predictions: int
    total_hotspots: int
    latest_prediction_date: date | None
    latest_hotspot_date: date | None
    dbscan_clusters: int
