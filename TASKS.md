# TASKS.md — Build Stages & Exit Criteria

> Follow stages in order. Do not mark a stage complete until its exit criterion is demonstrated.

## Stage 0 — Repo Scaffold
**Goal:** Directory structure, dependencies, smoke test.

**Exit criterion:** `python smoke_test.py` passes — all ML libraries import successfully.

---

## Stage 1 — Data Acquisition
**Goal:** Fetch satellite, weather, ground-truth, and HCHO/fire grids for Delhi-NCR / Punjab-Haryana.

**Scripts:**
- `ml/data_acquisition/fetch_satellite.py`
- `ml/data_acquisition/fetch_weather.py`
- `ml/data_acquisition/fetch_ground.py`
- `ml/data_acquisition/hcho_pipeline.py`
- `ml/data_acquisition/build_training_table.py`

**Exit criterion:** `data/processed/training_table.csv` exists with >0 rows and null report printed.

---

## Stage 2 — Baseline Model
**Goal:** Train RandomForest / XGBoost with time-based 80/20 split.

**Script:** `ml/models/baseline.py`

**Exit criterion:** Printed RMSE/MAE/R² comparison table; `ml/models/saved/baseline_model.pkl` saved.

---

## Stage 3 — HCHO Hotspot Analysis
**Goal:** DBSCAN clustering + HCHO–fire Pearson correlation.

**Scripts:**
- `ml/analysis/hotspots.py`
- `ml/analysis/wind_transport.py`

**Exit criterion:** `docs/hcho_fire_overlay.png` saved; Pearson r and p-value printed.

---

## Stage 4 — CNN-LSTM Model
**Goal:** ConvLSTM2D trained and compared side-by-side with baseline.

**Script:** `ml/models/cnn_lstm.py`

**Exit criterion:** Comparison table printed; `ml/models/saved/cnn_lstm_model.h5` + scalers saved.

---

## Stage 5 — Grid Inference
**Goal:** Region-wide AQI map from CNN-LSTM.

**Script:** `ml/inference/predict_grid.py`

**Exit criterion:** `docs/aqi_map.html` generated with colored grid cells.

---

## Stage 6 — Database & Migrations
**Goal:** PostgreSQL schema with 4 tables.

**Exit criterion:** `alembic upgrade head` succeeds; tables `satellite_data`, `hotspots`, `predictions`, `users` exist.

---

## Stage 7 — Backend API
**Goal:** FastAPI endpoints serving DB data and on-demand predictions.

**Endpoints (in order):**
1. `GET /today`
2. `GET /map`
3. `GET /hotspots`
4. `GET /history`
5. `POST /predict`
6. `GET /analytics`
7. `GET /forecast` — deferred until forecasting model exists

**Exit criterion:** `pytest tests/test_main.py` passes all endpoint tests.

---

## Stage 8 — Prefect Pipeline
**Goal:** Daily automated data fetch → inference → DB write.

**Script:** `pipeline/run_pipeline.py`

**Exit criterion:** Pipeline completes end-to-end; predictions, hotspots, and satellite_data rows appear in DB.

---

## Stage 9 — Frontend Dashboard
**Goal:** Next.js app with map, dashboard, hotspots, and analytics pages.

**Exit criterion:** `npm run build` succeeds; all nav links render without errors.

---

## Stage 10 — Deployment
**Goal:** Docker Compose full stack + GitHub Actions CI.

**Exit criterion:** `docker compose up` starts db + backend + frontend; CI workflow passes on push.

---

## Quick Start (after Stage 10)

```bash
# 1. Start database
docker compose up db -d

# 2. Run migrations
alembic upgrade head

# 3. Seed database from local artifacts
PYTHONPATH=. python scripts/seed_db.py

# 4. Start backend
uvicorn backend.main:app --reload --port 8000

# 5. Start frontend
cd frontend && npm run dev
```

Open http://localhost:3000
