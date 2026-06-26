# AGENTS.md — Satellite AQI & HCHO Hotspot Platform

> Read this file before starting any task in this project. It defines scope, tech stack, conventions, and build order. Do not deviate from the stack choices below without flagging it to the user first.

## Project Goal
Two objectives, built in this order:
1. **Surface AQI estimation** — predict ground-level pollution from satellite + weather data using ML (CNN-LSTM, validated against a baseline).
2. **HCHO hotspot detection** — find formaldehyde hotspots from biomass burning, correlate with fire data and wind transport.

A full web platform (API + DB + dashboard) wraps these two ML objectives — but **only build the platform after the ML core in `/ml` is trained and validated.** Do not scaffold FastAPI/Next.js/Postgres before there's a working model to serve. If asked to jump ahead, push back and confirm with the user first.

## Repo structure (create on Stage 0, don't restructure later without asking)
```
project/
  ml/              # notebooks + training scripts + saved models (build first)
  pipeline/        # scheduled data-fetch jobs (build after ml/ works)
  backend/         # FastAPI + SQLAlchemy + Pydantic (build after ml/ works)
  frontend/        # Next.js + TypeScript + Tailwind + React Leaflet + Recharts
  data/raw/
  data/processed/
  storage/
  docker/
  docs/
  tests/
```

## Tech stack (do not substitute without asking)
- ML core: Python, Google Earth Engine Python API, NumPy, Pandas, xarray, netCDF4, rasterio, geopandas, scikit-learn, TensorFlow/Keras, matplotlib, folium/cartopy
- Baseline models before deep learning: RandomForest / XGBoost / LightGBM
- Platform DB: PostgreSQL + PostGIS
- Backend: FastAPI + SQLAlchemy + Pydantic
- Frontend: Next.js + TypeScript + Tailwind + React Leaflet + Recharts
- Scheduler: Airflow or Prefect
- Deployment: Docker Compose, GitHub Actions CI, Vercel (frontend) + Railway/Render (backend)

## Database schema (use exactly this once you reach the platform stage)
```sql
satellite_data(id, date, lat, lon, hcho, no2, so2, co, temp, humidity, wind)
hotspots(id, date, lat, lon, severity, source)
predictions(id, date, lat, lon, predicted_aqi, confidence)
users(id, name, email, role)
```

## API endpoints (build in this order, one at a time)
1. `GET /today`
2. `GET /map`
3. `GET /hotspots`
4. `GET /history`
5. `POST /predict`
6. `GET /forecast` (only after a forecasting model exists)
7. `GET /analytics`

## Conventions
- Time-based train/test splits for all pollution data — never random split (this is a time series).
- Always benchmark a simple baseline (RandomForest/XGBoost) before training a deep model. Report both numbers (RMSE/MAE/R²) side by side. Don't claim the deep model is better without that comparison.
- Region scope: start with ONE region (e.g. Delhi-NCR or Punjab/Haryana), not all of India, until the pipeline is proven end-to-end.
- Don't hardcode API keys/credentials — use `.env` + `python-dotenv` / `pydantic-settings`, and add `.env` to `.gitignore`.
- Every stage should end with a runnable artifact (a notebook cell output, a saved model file, a passing test, or a running endpoint) — not just code that "should work."
- When uncertain about a data source (e.g. CPCB portal access breaks), fall back to OpenAQ API rather than spending excessive time scraping — note the substitution in `docs/`.

## Definition of done per stage
Each stage in `TASKS.md` has an explicit exit criterion. Don't mark a stage complete or move to the next one until that exit criterion is actually demonstrated (e.g. a printed metric, a saved plot, a passing request) — not just "code written."
