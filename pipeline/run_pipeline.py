import logging
import os
import sys
import datetime
from sqlalchemy.orm import Session

# Add the project root to python path to allow absolute imports
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from ml.data_acquisition.fetch_satellite import fetch_real_satellite_data
from ml.data_acquisition.fetch_weather import fetch_real_weather_data
from ml.data_acquisition.fetch_ground import fetch_real_ground_data
from ml.data_acquisition.hcho_pipeline import fetch_real_grids
from ml.data_acquisition.build_training_table import build_training_table
from ml.inference.predict_grid import generate_grid_predictions

from backend.database import SessionLocal
from backend.models import Prediction

from prefect import flow, task

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("pipeline/pipeline.log", mode="a")
    ]
)
logger = logging.getLogger("PipelineLogger")

@task(name="Fetch Satellite Data")
def step_fetch_satellite():
    logger.info("Fetching Sentinel-5P / MODIS satellite data...")
    fetch_real_satellite_data()

@task(name="Fetch Active Fires")
def step_fetch_fires():
    logger.info("Fetching HCHO and NASA FIRMS active fire grids...")
    fetch_real_grids()

@task(name="Fetch Weather")
def step_fetch_weather():
    logger.info("Fetching ERA5 weather data...")
    fetch_real_weather_data()

@task(name="Fetch Ground Stations")
def step_fetch_ground():
    logger.info("Fetching CPCB ground-station data...")
    fetch_real_ground_data()

@task(name="Compile Training Table")
def step_build_table():
    logger.info("Building merged training table...")
    build_training_table()

@task(name="Run Grid Inference")
def step_run_inference():
    logger.info("Running CNN-LSTM grid inference...")
    return generate_grid_predictions()

@task(name="Save Predictions to Database")
def step_save_to_db(grid_lats, grid_lons, predicted_aqi, prediction_date_str):
    logger.info("Writing predictions to database...")
    db: Session = SessionLocal()
    try:
        pred_date = datetime.datetime.strptime(prediction_date_str, "%Y-%m-%d").date()
        db.query(Prediction).filter(Prediction.date == pred_date).delete()
        
        n_lon = len(grid_lons)
        prediction_objs = []
        for r in range(len(grid_lats)):
            for c in range(n_lon):
                lat = float(grid_lats[r])
                lon = float(grid_lons[c])
                aqi_val = float(predicted_aqi[r * n_lon + c])
                
                prediction_objs.append(Prediction(
                    date=pred_date,
                    lat=lat,
                    lon=lon,
                    predicted_aqi=aqi_val,
                    confidence=0.85
                ))
        
        db.add_all(prediction_objs)
        db.commit()
        logger.info(f"[SUCCESS] Wrote {len(prediction_objs)} predictions to database.")
    except Exception as db_err:
        db.rollback()
        logger.error(f"[ERROR] Database write failed: {db_err}")
        raise db_err
    finally:
        db.close()

@flow(name="AQI-Prediction-Pipeline")
def run_pipeline():
    logger.info("Starting Prefect AQI-Prediction-Pipeline...")
    
    # 1. Fetch satellite
    step_fetch_satellite()
    
    # 2. Fetch active fires
    step_fetch_fires()
    
    # 3. Fetch weather
    step_fetch_weather()
    
    # 4. Fetch ground-station
    step_fetch_ground()
    
    # 5. Compile table
    step_build_table()
    
    # 6. Run grid inference
    grid_lats, grid_lons, predicted_aqi, prediction_date_str = step_run_inference()
    
    # 7. Write to DB
    step_save_to_db(grid_lats, grid_lons, predicted_aqi, prediction_date_str)
    
    logger.info("Prefect AQI-Prediction-Pipeline completed successfully!")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--schedule":
        # Schedule the flow daily at 6:00 AM local time using Prefect's local serve mechanism
        logger.info("Serving the Prefect Flow on a daily schedule (06:00 AM)...")
        run_pipeline.serve(
            name="daily-aqi-pipeline",
            cron="0 6 * * *"
        )
    else:
        run_pipeline()
