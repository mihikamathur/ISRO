import os
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dotenv import load_dotenv

# Try to import cdsapi and xarray. We catch exceptions if initialization fails.
try:
    import cdsapi
    import xarray as xr
    CDS_AVAILABLE = True
except ImportError:
    CDS_AVAILABLE = False

load_dotenv()

# Define stations
STATIONS = [
    {"name": "Anand Vihar", "lat": 28.6476, "lon": 77.3158},
    {"name": "RK Puram", "lat": 28.5648, "lon": 77.1887},
    {"name": "Punjabi Bagh", "lat": 28.6683, "lon": 77.1167},
    {"name": "Mandir Marg", "lat": 28.6341, "lon": 77.2005},
    {"name": "IGI Airport", "lat": 28.5620, "lon": 77.0940}
]

START_DATE = "2023-01-01"
END_DATE = "2023-03-31"
OUTPUT_FILE = "data/processed/weather_processed.csv"
RAW_NETCDF = "data/raw/era5_weather.nc"

def calculate_relative_humidity(t_k, td_k):
    """
    Calculates Relative Humidity (%) from Temperature and Dewpoint Temperature in Kelvin.
    """
    t_c = t_k - 273.15
    td_c = td_k - 273.15
    
    # Magnus-Tetens formula parameters
    a = 17.625
    b = 243.04
    
    numerator = np.exp((a * td_c) / (b + td_c))
    denominator = np.exp((a * t_c) / (b + t_c))
    
    rh = 100.0 * (numerator / denominator)
    return np.clip(rh, 0.0, 100.0)

def generate_mock_weather_data():
    print("[INFO] Generating mock weather data...")
    start = datetime.strptime(START_DATE, "%Y-%m-%d")
    end = datetime.strptime(END_DATE, "%Y-%m-%d")
    days = (end - start).days + 1
    
    records = []
    
    # Random seed for reproducibility
    np.random.seed(88)
    
    for i in range(days):
        current_date = (start + timedelta(days=i)).strftime("%Y-%m-%d")
        
        # Core regional weather variables with seasonal trend
        # Temp: starts cold in Jan (~14C), warms to March (~26C)
        base_temp = 13.0 + 15.0 * (i / days)
        # Adding a multi-day weather wave
        weather_front = 4.0 * np.sin(2 * np.pi * i / 15.0)
        
        for station in STATIONS:
            temp = float(base_temp + weather_front + np.random.normal(0, 1.5))
            
            # Relative humidity: typically inverse to temperature
            humidity = float(75.0 - 25.0 * (i / days) - (weather_front * 2.0) + np.random.normal(0, 5.0))
            humidity = max(10.0, min(100.0, humidity))
            
            # Wind: random speeds between 1 and 6 m/s
            wind_speed = float(max(0.5, 2.5 + 1.0 * np.sin(2 * np.pi * i / 7.0) + np.random.normal(0, 0.8)))
            
            # Wind direction: prevailing wind from Northwest/West in Delhi winter (~270 to 315 deg)
            wind_dir = float((285.0 + np.random.normal(0, 30.0)) % 360.0)
            
            records.append({
                "date": current_date,
                "lat": station["lat"],
                "lon": station["lon"],
                "temp": round(temp, 2),
                "humidity": round(humidity, 2),
                "wind_speed": round(wind_speed, 2),
                "wind_dir": round(wind_dir, 2)
            })
            
    df = pd.DataFrame(records)
    os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
    df.to_csv(OUTPUT_FILE, index=False)
    print(f"[SUCCESS] Mock weather data written to {OUTPUT_FILE}. Total rows: {len(df)}")


def fetch_real_weather_data():
    cdsapi_url = os.getenv("CDSAPI_URL")
    cdsapi_key = os.getenv("CDSAPI_KEY")
    
    if not CDS_AVAILABLE:
        print("[WARNING] cdsapi or xarray not installed. Falling back to mock weather.")
        generate_mock_weather_data()
        return

    # Check if CDS API credentials are set either in environment or ~/.cdsapirc file
    has_rc_file = os.path.exists(os.path.expanduser("~/.cdsapirc"))
    if not (cdsapi_url and cdsapi_key) and not has_rc_file:
        print("[WARNING] CDS API credentials not found. Set CDSAPI_URL and CDSAPI_KEY in .env or configure ~/.cdsapirc.")
        print("[INFO] Falling back to mock data generator...")
        generate_mock_weather_data()
        return

    print("[INFO] Attempting to pull ERA5 data via CDS API...")
    try:
        # If credentials specified in environment, prioritize them
        if cdsapi_url and cdsapi_key:
            c = cdsapi.Client(url=cdsapi_url, key=cdsapi_key)
        else:
            c = cdsapi.Client()
            
        os.makedirs(os.path.dirname(RAW_NETCDF), exist_ok=True)
        
        # Bounding box for Delhi-NCR: North, West, South, East
        # Area format: [North, West, South, East]
        c.retrieve(
            'reanalysis-era5-single-levels',
            {
                'product_type': 'reanalysis',
                'format': 'netcdf',
                'variable': [
                    '2m_temperature',
                    '2m_dewpoint_temperature',
                    '10m_u_component_of_wind',
                    '10m_v_component_of_wind',
                ],
                'year': '2023',
                'month': ['01', '02', '03'],
                'day': [str(d).zfill(2) for d in range(1, 32)],
                'time': ['00:00', '06:00', '12:00', '18:00'],
                'area': [28.9, 76.8, 28.4, 77.4],
            },
            RAW_NETCDF
        )
        print(f"[INFO] NetCDF downloaded to {RAW_NETCDF}. Processing dataset...")
        
        # Process NetCDF with xarray
        ds = xr.open_dataset(RAW_NETCDF)
        
        # Aggregate to daily averages (from 6-hourly)
        ds_daily = ds.resample(time='1D').mean()
        
        records = []
        # Query values for each station
        for t in ds_daily.time.values:
            date_str = pd.to_datetime(t).strftime("%Y-%m-%d")
            ds_day = ds_daily.sel(time=t)
            
            for station in STATIONS:
                # Find nearest grid point in the NetCDF
                # Depending on ERA5 coord names (latitude/longitude or lat/lon)
                lat_name = 'latitude' if 'latitude' in ds_day.coords else 'lat'
                lon_name = 'longitude' if 'longitude' in ds_day.coords else 'lon'
                
                point_data = ds_day.sel(
                    {lat_name: station["lat"], lon_name: station["lon"]},
                    method='nearest'
                )
                
                # Fetch variables
                # Temperature is in Kelvin
                t2m = float(point_data['t2m'].values)
                d2m = float(point_data['d2m'].values)
                u10 = float(point_data['u10'].values)
                v10 = float(point_data['v10'].values)
                
                # Conversions
                temp_c = t2m - 273.15
                humidity = calculate_relative_humidity(t2m, d2m)
                
                # Wind speed
                wind_speed = np.sqrt(u10**2 + v10**2)
                
                # Wind direction in degrees (0 is North, clockwise)
                wind_dir = (np.arctan2(u10, v10) * 180.0 / np.pi + 180.0) % 360.0
                
                records.append({
                    "date": date_str,
                    "lat": station["lat"],
                    "lon": station["lon"],
                    "temp": float(round(temp_c, 2)),
                    "humidity": float(round(humidity, 2)),
                    "wind_speed": float(round(wind_speed, 2)),
                    "wind_dir": float(round(wind_dir, 2))
                })
                
        df = pd.DataFrame(records)
        os.makedirs(os.path.dirname(OUTPUT_FILE), exist_ok=True)
        df.to_csv(OUTPUT_FILE, index=False)
        print(f"[SUCCESS] Real weather data processed and saved to {OUTPUT_FILE}. Total rows: {len(df)}")
        
    except Exception as e:
        print(f"[ERROR] Failed to fetch weather from CDS API: {e}")
        print("[INFO] Falling back to mock weather data...")
        generate_mock_weather_data()

if __name__ == "__main__":
    fetch_real_weather_data()
