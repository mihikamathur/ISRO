# User Configuration & Setup Guide

To transition the platform from using mock data fallbacks to real-time satellite imagery, weather simulation, and scheduled automation, you need to configure API credentials on your system.

---

## 1. Google Earth Engine (GEE) Authentication

The pipeline uses GEE to fetch Sentinel-5P (NO2/SO2/CO/HCHO) and MODIS (AOD) data.

### Option A: Local User Authentication (Recommended for Local Dev)
1. Activate the virtual environment in your terminal:
   ```bash
   source venv/bin/activate
   ```
2. Run the authentication command and follow the browser instructions:
   ```bash
   earthengine authenticate
   ```

### Option B: Google Cloud Service Account (Recommended for Production/Servers)
1. Create a Service Account in your Google Cloud Console.
2. Grant it access to Google Earth Engine.
3. Download the JSON key file.
4. Update your [.env](file:///Users/mihikamathur/Desktop/ISRO/.env) file:
   ```env
   EARTHENGINE_SERVICE_ACCOUNT="your-service-account@your-project.iam.gserviceaccount.com"
   EARTHENGINE_KEY_FILE="/absolute/path/to/service_account_key.json"
   ```

---

## 2. Copernicus Climate Data Store (CDS) Credentials

Used to fetch ERA5 wind vector fields, temperature, and humidity.

1. Register for an account at [Copernicus Climate Data Store](https://cds.climate.copernicus.eu/).
2. Retrieve your **UID** and **API Key** from your profile page.
3. Update your [.env](file:///Users/mihikamathur/Desktop/ISRO/.env) file:
   ```env
   CDSAPI_URL="https://cds.climate.copernicus.eu/api/v2"
   CDSAPI_KEY="your_uid:your_api_key"
   ```

---

## 3. NASA Earthdata Credentials

Used to query FIRMS active fire coordinate indices.

1. Register at [NASA Earthdata Login](https://urs.earthdata.nasa.gov/).
2. Update your [.env](file:///Users/mihikamathur/Desktop/ISRO/.env) file:
   ```env
   NASA_EARTHDATA_USERNAME="your_username"
   NASA_EARTHDATA_PASSWORD="your_password"
   ```

---

## 4. OpenAQ API Configuration

Used to retrieve ground-truth PM2.5 monitoring station AQI scores (fallback).

1. Register and generate an API key at [OpenAQ Portal](https://openaq.org/).
2. Update your [.env](file:///Users/mihikamathur/Desktop/ISRO/.env) file:
   ```env
   OPENAQ_API_KEY="your_openaq_api_key"
   ```

---

## 5. Daily Pipeline Scheduling (Prefect Flow)

To run the pipeline and fetch daily updates automatically:

1. Keep the Prefect scheduling agent active on your local host:
   ```bash
   PYTHONPATH=. ./venv/bin/python pipeline/run_pipeline.py --schedule
   ```
2. The agent will listen and run the flow daily at **06:00 AM** local time.
