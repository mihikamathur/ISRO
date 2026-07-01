# Satellite AQI & HCHO Hotspot Platform

An advanced environmental monitoring platform that estimates ground-level Air Quality Index (AQI) and detects Formaldehyde (HCHO) hotspots over the Punjab/Haryana/Delhi-NCR crop burning corridor using satellite observations, weather variables, and deep learning models (CNN-LSTM).

---

## Project Overview

Agricultural post-monsoon stubble burning in Punjab and Haryana is a major source of seasonal air pollution in Northern India. This platform delivers:
1. **Surface AQI Estimation:** A ConvLSTM2D (CNN-LSTM) deep learning model that predicts ground-level PM2.5-based AQI by combining satellite columns (NO2, SO2, CO, AOD) and ERA5 meteorological parameters (wind, temperature, relative humidity), validated against ground-truth CPCB stations.
2. **HCHO Hotspot Detection:** DBSCAN clustering applied to Sentinel-5P Formaldehyde (HCHO) observations, correlated with NASA FIRMS active fire datasets to analyze downwind transport offsets.

---

## Features

- **End-to-End ML Pipeline:** Integrates Google Earth Engine, Copernicus Climate Data Store, and NASA Earthdata with robust mock fallbacks when API keys are not supplied.
- **Deep Learning Inference:** Performs spatial-temporal prediction using a ConvLSTM2D model that processes local $3 \times 3$ grid sequences.
- **DBSCAN Hotspot Analysis:** Identifies formaldehyde anomalies, computes spatial clusters, and correlates plumes with active fire counts.
- **FastAPI REST API:** Serves daily predictions, historical station trends, spatial hotspot coordinates, and performance analytics.
- **Next.js Dashboard:** An interactive dark-mode dashboard with React Leaflet maps, Recharts visualizations, and filter controls.
- **Scheduled Automation:** Daily data acquisition, grid inference, and database loading managed by Prefect workflows.
- **Production-Ready Docker Stack:** Complete multi-container setup using Docker Compose.

---

## Tech Stack

- **ML Core:** Python, Google Earth Engine API (`ee`), `pandas`, `numpy`, `xarray`, `netCDF4`, `rasterio`, `geopandas`, `scikit-learn`, `tensorflow`, `matplotlib`
- **Database:** PostgreSQL + PostGIS (via Alembic migrations and SQLAlchemy ORM)
- **Backend:** FastAPI, Uvicorn, Pydantic
- **Frontend:** Next.js (TypeScript, TailwindCSS, React Leaflet, Recharts)
- **Scheduler:** Prefect v3
- **Deployment:** Docker, Docker Compose, GitHub Actions CI

---

## Project Structure

```
project/
  .github/workflows/   # CI/CD configurations (ci.yml)
  alembic/             # Alembic database migration scripts
  backend/             # FastAPI web API (main.py, models, schemas)
    services/          # Machine learning point inference service
  data/
    raw/               # Raw downloaded weather and active fire NetCDF files
    processed/         # Processed CSVs and compiled training tables
  docker/              # Dockerfiles for backend and frontend services
  docs/                # Visual maps, findings, and analysis plots
  frontend/            # Next.js web application (pages, components, styles)
    src/
      app/             # Pages: Live Map, Dashboard, Hotspots, Analytics
      components/      # Interactive chart and map components
  ml/                  # Machine learning models, pipelines, and scripts
    analysis/          # DBSCAN clustering and wind transport overlay analysis
    data_acquisition/  # Data downloaders for satellite, weather, and ground stations
    inference/         # Batch grid prediction and hotspot extraction
    models/            # Baseline models (RandomForest) and CNN-LSTM scripts
  pipeline/            # Scheduled runner (run_pipeline.py) using Prefect
  scripts/             # Database seeding scripts
  tests/               # API endpoint unit test suite
```

---

## Environment Variable Setup

Create a `.env` file in the root directory. You can use the provided `.env.example` as a template:

```env
# --- Database Configuration ---
DATABASE_URL="postgresql://localhost/aqi_db"

# --- Google Earth Engine Credentials (Optional - fallback to simulation if blank) ---
EARTHENGINE_SERVICE_ACCOUNT="your-service-account@your-project.iam.gserviceaccount.com"
EARTHENGINE_KEY_FILE="/absolute/path/to/service_account_key.json"

# --- NASA Earthdata Credentials (Optional) ---
NASA_EARTHDATA_USERNAME="your_username"
NASA_EARTHDATA_PASSWORD="your_password"

# --- Copernicus Climate Data Store Credentials (Optional) ---
CDSAPI_URL="https://cds.climate.copernicus.eu/api/v2"
CDSAPI_KEY="your_api_key"

# --- OpenAQ / CPCB API Configuration (Optional) ---
OPENAQ_API_KEY="your_openaq_api_key"
CPCB_API_KEY="your_cpcb_api_key"
CPCB_API_URL="https://api.cpcb.gov.in"

# --- General ---
DEFAULT_REGION="DELHI_NCR"
```

---

## Installation Steps

### Prerequisites
- Python 3.11+
- Node.js 20+
- PostgreSQL + PostGIS (running locally or via Docker)

### 1. Setup Python Virtual Environment & Backend
```bash
# Clone the repository and navigate to it
cd ISRO

# Create and activate virtual environment
python3 -m venv venv
source venv/bin/activate

# Install required packages
pip install -r requirements.txt
```

### 2. Setup Frontend Dependencies
```bash
cd frontend
npm install
cd ..
```

### 3. Initialize Database
Ensure PostgreSQL is running and you have created a database named `aqi_db`.
```bash
# Run database migrations
alembic upgrade head

# Seed database with predictions, hotspots, and satellite measurements
PYTHONPATH=. python scripts/seed_db.py
```

---

## Usage Instructions

### Running the Services Locally

1. **Start the FastAPI Backend:**
   ```bash
   uvicorn backend.main:app --reload --port 8000
   ```
   The backend API will be available at [http://localhost:8000](http://localhost:8000). You can explore the interactive API docs at [http://localhost:8000/docs](http://localhost:8000/docs).

2. **Start the Next.js Frontend:**
   ```bash
   cd frontend
   npm run dev
   ```
   The dashboard will run on [http://localhost:3000](http://localhost:3000).

3. **Running the Daily Prefect Pipeline:**
   ```bash
   # Run the pipeline once end-to-end:
   PYTHONPATH=. python pipeline/run_pipeline.py
   
   # Start the Prefect agent to run on a daily schedule:
   PYTHONPATH=. python pipeline/run_pipeline.py --schedule
   ```

### Running Unit Tests
```bash
pytest tests/
```

---

## Build and Deployment Steps

### Docker Compose Deployment
You can build and spin up the complete stack (PostGIS, FastAPI backend, Next.js frontend) using Docker Compose:

```bash
# Spin up services
docker compose up -d

# Verify services are running
docker compose ps

# Run migrations inside the docker container if needed
docker compose exec backend alembic upgrade head
```

---

## Troubleshooting

### 1. earthengine-api Initialization Failure
- **Symptom:** Warnings saying Earth Engine authorization failed.
- **Cause:** No credentials found for GEE.
- **Fix:** Run `earthengine authenticate` in your terminal, or register a service account and add the details to `.env`. The pipeline will automatically fallback to high-fidelity mock generators to populate datasets if left unconfigured.

### 2. Climate Data Store (CDS) API Errors
- **Symptom:** CDS API client returns endpoint not found or authorization issues.
- **Cause:** CDS upgraded its infrastructure and removed older API key endpoints or formats.
- **Fix:** Update your `cdsapi` python client package to the latest version. Verify your `.cdsapirc` or `.env` uses the new token format (without the `<UID>:` prefix).

### 3. Leaflet CSS or Marker Issues on Frontend
- **Symptom:** Map tiles render out of order or marker icons are missing.
- **Cause:** Next.js server-side compilation issues with Leaflet client-only code.
- **Fix:** The frontend uses `next/dynamic` with `ssr: false` to import Leaflet components. If marker icons are broken, make sure the `fixLeafletIcons` helper in [MapComponent.tsx](file:///Users/sakshamsontakke/Desktop/isro/ISRO/frontend/src/components/MapComponent.tsx) is executed.
