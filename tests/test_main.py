from datetime import date

import pytest
from fastapi.testclient import TestClient

from backend.main import app
from backend.database import SessionLocal
from backend.models import Hotspot, Prediction, SatelliteData

client = TestClient(app)


@pytest.fixture(scope="module")
def db_session():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def test_get_today_endpoint(db_session):
    db_session.query(Prediction).delete()
    db_session.commit()

    p1 = Prediction(date=date(2026, 6, 25), lat=28.6, lon=77.2, predicted_aqi=150.0, confidence=0.85)
    p2 = Prediction(date=date(2026, 6, 24), lat=28.6, lon=77.2, predicted_aqi=180.0, confidence=0.90)
    p3 = Prediction(date=date(2026, 6, 25), lat=30.7, lon=76.8, predicted_aqi=120.0, confidence=0.80)
    db_session.add_all([p1, p2, p3])
    db_session.commit()

    response = client.get("/today")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2

    loc1 = next(item for item in data if item["lat"] == 28.6)
    assert loc1["predicted_aqi"] == 150.0

    db_session.query(Prediction).delete()
    db_session.commit()


def test_get_map_endpoint(db_session):
    db_session.query(Prediction).delete()
    db_session.commit()

    p1 = Prediction(date=date(2026, 6, 25), lat=28.6, lon=77.2, predicted_aqi=150.0, confidence=0.85)
    p2 = Prediction(date=date(2026, 6, 24), lat=28.6, lon=77.2, predicted_aqi=180.0, confidence=0.90)
    p3 = Prediction(date=date(2026, 6, 25), lat=30.7, lon=76.8, predicted_aqi=120.0, confidence=0.80)
    db_session.add_all([p1, p2, p3])
    db_session.commit()

    response = client.get("/map")
    assert response.status_code == 200
    assert len(response.json()) == 2

    response_date = client.get("/map?date=2026-06-24")
    assert response_date.status_code == 200
    assert len(response_date.json()) == 1

    db_session.query(Prediction).delete()
    db_session.commit()


def test_get_hotspots_endpoint(db_session):
    db_session.query(Hotspot).delete()
    db_session.commit()

    h1 = Hotspot(date=date(2023, 11, 4), lat=30.8, lon=75.1, severity=1.4, source="biomass_burning")
    h2 = Hotspot(date=date(2023, 11, 4), lat=29.5, lon=76.2, severity=1.1, source="hcho_anomaly")
    h3 = Hotspot(date=date(2023, 11, 3), lat=30.7, lon=75.0, severity=1.2, source="biomass_burning")
    db_session.add_all([h1, h2, h3])
    db_session.commit()

    response = client.get("/hotspots")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert all(item["date"] == "2023-11-04" for item in data)

    response_date = client.get("/hotspots?date=2023-11-03")
    assert response_date.status_code == 200
    assert len(response_date.json()) == 1

    db_session.query(Hotspot).delete()
    db_session.commit()


def test_get_history_endpoint(db_session):
    db_session.query(Prediction).delete()
    db_session.query(SatelliteData).delete()
    db_session.commit()

    p1 = Prediction(date=date(2026, 6, 24), lat=28.634, lon=77.200, predicted_aqi=160.0, confidence=0.85)
    p2 = Prediction(date=date(2026, 6, 25), lat=28.634, lon=77.200, predicted_aqi=140.0, confidence=0.85)
    s1 = SatelliteData(date=date(2026, 6, 25), lat=28.634, lon=77.200, no2=1.5e-4, hcho=2e-4)
    db_session.add_all([p1, p2, s1])
    db_session.commit()

    response = client.get("/history?lat=28.634&lon=77.200")
    assert response.status_code == 200
    data = response.json()
    assert len(data["points"]) == 2
    assert data["points"][-1]["predicted_aqi"] == 140.0
    assert data["points"][-1]["no2"] == 1.5e-4

    db_session.query(Prediction).delete()
    db_session.query(SatelliteData).delete()
    db_session.commit()


def test_post_predict_endpoint():
    response = client.post(
        "/predict",
        json={"lat": 28.6341, "lon": 77.2005, "date": "2023-03-15"},
    )
    assert response.status_code == 200
    data = response.json()
    assert "predicted_aqi" in data
    assert 0 <= data["predicted_aqi"] <= 500
    assert data["model"] == "baseline"


def test_get_analytics_endpoint(db_session):
    db_session.query(Prediction).delete()
    db_session.query(Hotspot).delete()
    db_session.commit()

    db_session.add(Prediction(date=date(2026, 6, 25), lat=28.6, lon=77.2, predicted_aqi=150.0, confidence=0.85))
    db_session.add(Hotspot(date=date(2023, 11, 4), lat=30.8, lon=75.1, severity=1.4, source="biomass_burning"))
    db_session.commit()

    response = client.get("/analytics")
    assert response.status_code == 200
    data = response.json()
    assert data["region"] == "DELHI_NCR"
    assert "baseline" in data["model_comparison"]
    assert data["total_predictions"] >= 1
    assert data["total_hotspots"] >= 1

    db_session.query(Prediction).delete()
    db_session.query(Hotspot).delete()
    db_session.commit()
