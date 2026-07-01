# Pending Configuration & Integration Tasks

All primary development stages (Stage 0 to Stage 10) are completed. The application builds, runs, tests pass, and utilizes fallback mock data where API credentials are not provided. The following tasks are required to transition the application to full real-time production data sources.

## Priority 1: Google Earth Engine Authentication
- **Task:** Configure Google Earth Engine credentials.
- **Details:** GEE queries are currently running with a mock data fallback. For real satellite measurements (Sentinel-5P and MODIS):
  1. Run `earthengine authenticate` on your local host, or
  2. Create a GEE-enabled Google Cloud Service Account and download the JSON key.
  3. Set `EARTHENGINE_SERVICE_ACCOUNT` and `EARTHENGINE_KEY_FILE` in your `.env`.

## Priority 2: Copernicus CDS API Client Update
- **Task:** Setup CDS API credentials and fix client endpoint.
- **Details:** Weather fetches fall back to simulation because the Copernicus Climate Data Store API endpoints have changed.
  1. Register at [Copernicus Climate Data Store](https://cds.climate.copernicus.eu/).
  2. Update your `.cdsapirc` or `.env` using your API key without the deprecated `<UID>:` prefix.
  3. Ensure `cdsapi` python client library is updated to the latest version.

## Priority 3: Migrate Ground Truth Fetcher to OpenAQ V3
- **Task:** Update `fetch_ground.py` to use OpenAQ v3 API.
- **Details:** OpenAQ retired its v1 and v2 endpoints (resulting in 410 errors). The ground data fetching pipeline falls back to mock simulations.
  - Update the API request paths and parameter schema in [fetch_ground.py](file:///Users/sakshamsontakke/Desktop/isro/ISRO/ml/data_acquisition/fetch_ground.py) to target the new OpenAQ v3 `/v3/measurements` endpoints.

## Priority 4: Production Deployment
- **Task:** Deploy stack to staging/production hosting.
- **Details:** Deploy the database and FastAPI backend using Docker Compose on Render/Railway, and the Next.js frontend on Vercel, pointing to the backend's production URL.
