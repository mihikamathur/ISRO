from datetime import date, timedelta
import pytest
from fastapi.testclient import TestClient
from backend.main import app
from backend.database import get_db, SessionLocal
from backend.models import Prediction

client = TestClient(app)

@pytest.fixture(scope="module")
def db_session():
    # Setup database connection for seeding/testing
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

def test_get_today_endpoint(db_session):
    # 1. Clean up any existing predictions to ensure exact matching
    db_session.query(Prediction).delete()
    db_session.commit()

    # 2. Seed mock prediction data
    # We will seed two locations. One location will have two predictions on different days.
    # We expect GET /today to return only the latest prediction for each location.
    p1 = Prediction(
        date=date(2026, 6, 25),
        lat=28.6,
        lon=77.2,
        predicted_aqi=150.0,
        confidence=0.85
    )
    p2 = Prediction(
        date=date(2026, 6, 24),  # Older prediction for same location
        lat=28.6,
        lon=77.2,
        predicted_aqi=180.0,
        confidence=0.90
    )
    p3 = Prediction(
        date=date(2026, 6, 25),  # Prediction for another location
        lat=30.7,
        lon=76.8,
        predicted_aqi=120.0,
        confidence=0.80
    )

    db_session.add_all([p1, p2, p3])
    db_session.commit()

    # 3. Make HTTP request to /today
    response = client.get("/today")
    assert response.status_code == 200
    
    data = response.json()
    assert len(data) == 2  # Should only have 2 unique locations

    # Find the records in JSON response
    loc1_data = next(item for item in data if item["lat"] == 28.6 and item["lon"] == 77.2)
    loc2_data = next(item for item in data if item["lat"] == 30.7 and item["lon"] == 76.8)

    # Validate that we got the latest (p1 with 150.0 AQI instead of p2 with 180.0)
    assert loc1_data["predicted_aqi"] == 150.0
    assert loc1_data["date"] == "2026-06-25"
    assert loc2_data["predicted_aqi"] == 120.0
    assert loc2_data["date"] == "2026-06-25"

    # 4. Clean up after test
    db_session.query(Prediction).delete()
    db_session.commit()

def test_get_map_endpoint(db_session):
    # 1. Clean up any existing predictions
    db_session.query(Prediction).delete()
    db_session.commit()

    # 2. Seed mock prediction data for different dates
    p1 = Prediction(
        date=date(2026, 6, 25),
        lat=28.6,
        lon=77.2,
        predicted_aqi=150.0,
        confidence=0.85
    )
    p2 = Prediction(
        date=date(2026, 6, 24),
        lat=28.6,
        lon=77.2,
        predicted_aqi=180.0,
        confidence=0.90
    )
    p3 = Prediction(
        date=date(2026, 6, 25),
        lat=30.7,
        lon=76.8,
        predicted_aqi=120.0,
        confidence=0.80
    )

    db_session.add_all([p1, p2, p3])
    db_session.commit()

    # 3. Request without date parameter (should return latest date, 2026-06-25, which has p1 & p3)
    response = client.get("/map")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 2
    assert all(item["date"] == "2026-06-25" for item in data)

    # 4. Request with specific date parameter (2026-06-24, should return p2)
    response_date = client.get("/map?date=2026-06-24")
    assert response_date.status_code == 200
    data_date = response_date.json()
    assert len(data_date) == 1
    assert data_date[0]["date"] == "2026-06-24"
    assert data_date[0]["predicted_aqi"] == 180.0

    # 5. Clean up after test
    db_session.query(Prediction).delete()
    db_session.commit()

