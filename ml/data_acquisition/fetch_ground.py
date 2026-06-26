import os
import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dotenv import load_dotenv

load_dotenv()

# Define stations
STATIONS = [
    {"name": "Anand Vihar", "lat": 28.6476, "lon": 77.3158, "base_aqi": 340},
    {"name": "RK Puram", "lat": 28.5648, "lon": 77.1887, "base_aqi": 290},
    {"name": "Punjabi Bagh", "lat": 28.6683, "lon": 77.1167, "base_aqi": 310},
    {"name": "Mandir Marg", "lat": 28.6341, "lon": 77.2005, "base_aqi": 260},
    {"name": "IGI Airport", "lat": 28.5620, "lon": 77.0940, "base_aqi": 240}
]

START_DATE = "2023-01-01"
END_DATE = "2023-03-31"
OUTPUT_FILE = "data/processed/ground_processed.csv"

def calculate_indian_aqi_pm25(pm25):
    """
    Calculates Indian CPCB AQI for PM2.5 concentration.
    """
    if pm25 <= 30:
        return pm25 * (50 / 30)
    elif pm25 <= 60:
        return 50 + (pm25 - 30) * (50 / 30)
    elif pm25 <= 90:
        return 100 + (pm25 - 60) * (100 / 30)
    elif pm25 <= 120:
        return 200 + (pm25 - 90) * (100 / 30)
    elif pm25 <= 250:
        return 300 + (pm25 - 120) * (100 / 130)
    else:
        aqi = 400 + (pm25 - 250) * (100 / 100)
        return min(500.0, aqi)

def generate_mock_ground_data():
    print("[INFO] Generating mock ground-station data...")
    start = datetime.strptime(START_DATE, "%Y-%m-%d")
    end = datetime.strptime(END_DATE, "%Y-%m-%d")
    days = (end - start).days + 1
    
    records = []
    
    # Random seed for reproducibility
    np.random.seed(24)
    
    for i in range(days):
        current_date = (start + timedelta(days=i)).strftime("%Y-%m-%d")
        # Global daily fluctuation factor representing meteorology (common to all stations)
        day_noise = np.random.normal(0, 30)
        # Seasonal trend (higher in Jan/Feb, lower in March)
        seasonal_offset = 50 * np.cos(2 * np.pi * i / 365.0)
        
        for station in STATIONS:
            # Station specific baseline + seasonal + noise
            pm25 = (station["base_aqi"] * 0.4) + (seasonal_offset * 0.3) + (day_noise * 0.5) + np.random.normal(0, 10)
            pm25 = max(10.0, pm25) # physical bound check
            
            # Calculate ground truth AQI
            aqi = calculate_indian_aqi_pm25(pm25)
            
            records.append({
                "date": current_date,
                "station_lat": station["lat"],
                "station_lon": station["lon"],
                "ground_truth_aqi": float(round(aqi, 2))
            })
            
    df = pd.DataFrame(records)
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)
    print(f"[SUCCESS] Mock ground data written to {OUTPUT_FILE}. Total rows: {len(df)}")


def fetch_real_ground_data():
    openaq_key = os.getenv("OPENAQ_API_KEY")
    
    # Attempt using OpenAQ API
    print("[INFO] Querying OpenAQ API for ground-station measurements...")
    headers = {}
    if openaq_key:
        headers["X-API-Key"] = openaq_key
        
    records = []
    
    # We query for each station separately to stay within API filters
    success = True
    for s in STATIONS:
        print(f"[INFO] Fetching ground data for station: {s['name']}...")
        # API URL for OpenAQ measurements (v2)
        # For simplicity, search in a 5km bounding box around the coordinates
        url = "https://api.openaq.org/v2/measurements"
        params = {
            "coordinates": f"{s['lat']},{s['lon']}",
            "radius": 5000,
            "date_from": f"{START_DATE}T00:00:00Z",
            "date_to": f"{END_DATE}T23:59:59Z",
            "parameter": "pm25",
            "limit": 1000,
            "order_by": "datetime"
        }
        
        try:
            response = requests.get(url, params=params, headers=headers, timeout=15)
            if response.status_code == 200:
                data = response.json()
                results = data.get("results", [])
                if not results:
                    print(f"[WARNING] No measurements returned for {s['name']}.")
                    success = False
                    break
                
                # Convert to dataframe and aggregate to daily averages
                temp_records = []
                for r in results:
                    utc_date = r["date"]["utc"]
                    date_only = utc_date.split("T")[0]
                    value = r["value"]
                    temp_records.append({"date": date_only, "value": value})
                    
                if temp_records:
                    temp_df = pd.DataFrame(temp_records)
                    daily_avg = temp_df.groupby("date")["value"].mean().reset_index()
                    for _, row in daily_avg.iterrows():
                        aqi_val = calculate_indian_aqi_pm25(row["value"])
                        records.append({
                            "date": row["date"],
                            "station_lat": s["lat"],
                            "station_lon": s["lon"],
                            "ground_truth_aqi": float(round(aqi_val, 2))
                        })
                else:
                    success = False
                    break
            else:
                print(f"[WARNING] OpenAQ request failed for {s['name']} (status {response.status_code}): {response.text}")
                success = False
                break
        except Exception as e:
            print(f"[WARNING] Network request failed for {s['name']}: {e}")
            success = False
            break
            
    if success and records:
        df = pd.DataFrame(records)
        # Check completeness (ensure 90 days are covered)
        expected_rows = len(STATIONS) * 90
        if len(df) < expected_rows * 0.7:  # More than 30% missing
            print("[WARNING] OpenAQ data coverage is too low. Falling back to mock generator.")
            generate_mock_ground_data()
        else:
            # Interpolate any tiny gaps
            df = df.sort_values(by=["station_lat", "station_lon", "date"])
            df["ground_truth_aqi"] = df.groupby(["station_lat", "station_lon"])["ground_truth_aqi"].transform(lambda x: x.interpolate().fillna(method='bfill').fillna(method='ffill'))
            os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
            df.to_csv(OUTPUT_FILE, index=False)
            print(f"[SUCCESS] Real ground data fetched and saved to {OUTPUT_FILE}. Total rows: {len(df)}")
    else:
        print("[INFO] OpenAQ query was unsuccessful or hit limits. Falling back to mock data.")
        generate_mock_ground_data()

if __name__ == "__main__":
    fetch_real_ground_data()
