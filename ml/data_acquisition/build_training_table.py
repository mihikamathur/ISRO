import os
import pandas as pd
import numpy as np

SATELLITE_FILE = "data/processed/satellite_processed.csv"
GROUND_FILE = "data/processed/ground_processed.csv"
WEATHER_FILE = "data/processed/weather_processed.csv"
OUTPUT_FILE = "data/processed/training_table.csv"

def build_training_table():
    print("[INFO] Starting compilation of the merged training table...")
    
    # 1. Load the CSVs
    if not (os.path.exists(SATELLITE_FILE) and os.path.exists(GROUND_FILE) and os.path.exists(WEATHER_FILE)):
        print("[ERROR] One or more input CSVs are missing:")
        print(f"  - Satellite: {os.path.exists(SATELLITE_FILE)} ({SATELLITE_FILE})")
        print(f"  - Ground Station: {os.path.exists(GROUND_FILE)} ({GROUND_FILE})")
        print(f"  - Weather: {os.path.exists(WEATHER_FILE)} ({WEATHER_FILE})")
        return
        
    sat_df = pd.read_csv(SATELLITE_FILE)
    ground_df = pd.read_csv(GROUND_FILE)
    weather_df = pd.read_csv(WEATHER_FILE)
    
    print(f"[INFO] Loaded raw datasets:")
    print(f"  - Satellite rows: {len(sat_df)}")
    print(f"  - Ground rows: {len(ground_df)}")
    print(f"  - Weather rows: {len(weather_df)}")
    
    # 2. Join datasets on date + nearest spatial lat/lon coordinates
    merged_rows = []
    
    # Group satellite and weather datasets by date for faster lookup
    sat_by_date = {date: group for date, group in sat_df.groupby("date")}
    weather_by_date = {date: group for date, group in weather_df.groupby("date")}
    
    for _, ground_row in ground_df.iterrows():
        date = ground_row["date"]
        station_lat = ground_row["station_lat"]
        station_lon = ground_row["station_lon"]
        aqi = ground_row["ground_truth_aqi"]
        
        # Initialize default None values
        no2 = so2 = co = aod = None
        temp = humidity = wind_speed = wind_dir = None
        
        # Find nearest satellite record for this date
        if date in sat_by_date:
            sat_candidates = sat_by_date[date]
            # Calculate Euclidean distance
            distances = np.sqrt(
                (sat_candidates["lat"] - station_lat) ** 2 + 
                (sat_candidates["lon"] - station_lon) ** 2
            )
            nearest_idx = distances.idxmin()
            nearest_sat = sat_candidates.loc[nearest_idx]
            
            no2 = nearest_sat["no2"]
            so2 = nearest_sat["so2"]
            co = nearest_sat["co"]
            aod = nearest_sat["aod"]
            
        # Find nearest weather record for this date
        if date in weather_by_date:
            weather_candidates = weather_by_date[date]
            # Calculate Euclidean distance
            distances = np.sqrt(
                (weather_candidates["lat"] - station_lat) ** 2 + 
                (weather_candidates["lon"] - station_lon) ** 2
            )
            nearest_idx = distances.idxmin()
            nearest_weather = weather_candidates.loc[nearest_idx]
            
            temp = nearest_weather["temp"]
            humidity = nearest_weather["humidity"]
            wind_speed = nearest_weather["wind_speed"]
            wind_dir = nearest_weather["wind_dir"]
            
        merged_rows.append({
            "date": date,
            "station_lat": station_lat,
            "station_lon": station_lon,
            "no2": no2,
            "so2": so2,
            "co": co,
            "aod": aod,
            "wind_speed": wind_speed,
            "wind_dir": wind_dir,
            "temp": temp,
            "humidity": humidity,
            "ground_truth_aqi": aqi
        })
        
    merged_df = pd.DataFrame(merged_rows)
    
    # 3. Print null-value report and row count
    print("----------------------------------------")
    print("NULL-VALUE REPORT:")
    null_report = merged_df.isnull().sum()
    for col, null_count in null_report.items():
        pct = (null_count / len(merged_df)) * 100
        print(f"  Column: {col:<18} | Nulls: {null_count:<5} | Pct: {pct:.1f}%")
    print("----------------------------------------")
    print(f"Row count: {len(merged_df)}")
    print("----------------------------------------")
    
    # 4. Save to CSV
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    merged_df.to_csv(OUTPUT_FILE, index=False)
    print(f"[SUCCESS] Merged training table saved to {OUTPUT_FILE}")

if __name__ == "__main__":
    build_training_table()
