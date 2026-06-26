import os
import pickle
import numpy as np
import pandas as pd
import folium
import tensorflow as tf
from tensorflow.keras.models import load_model

DATA_FILE = "data/processed/training_table.csv"
MODEL_PATH = "ml/models/saved/cnn_lstm_model.h5"
FEAT_SCALER_PATH = "ml/models/saved/feat_scaler.pkl"
TARGET_SCALER_PATH = "ml/models/saved/target_scaler.pkl"
OUTPUT_MAP_PATH = "docs/aqi_map.html"

# Grid parameters (Punjab/Haryana/Delhi-NCR)
MIN_LAT, MAX_LAT = 28.0, 32.5
MIN_LON, MAX_LON = 73.5, 77.5
GRID_RES = 0.05

def idw_interpolate(station_coords, station_vals, grid_lats, grid_lons):
    """
    Perform Inverse Distance Weighting (IDW) interpolation.
    """
    n_lat = len(grid_lats)
    n_lon = len(grid_lons)
    n_features = station_vals.shape[1]
    
    interpolated_grid = np.zeros((n_lat, n_lon, n_features))
    
    # Pre-calculate coordinates grids
    lat_grid, lon_grid = np.meshgrid(grid_lats, grid_lons, indexing='ij')
    
    # Station coordinates arrays
    stat_lats = np.array([c[0] for c in station_coords])
    stat_lons = np.array([c[1] for c in station_coords])
    
    for r in range(n_lat):
        for c in range(n_lon):
            lat = lat_grid[r, c]
            lon = lon_grid[r, c]
            
            # Compute distances to all stations
            dists = np.sqrt((stat_lats - lat)**2 + (stat_lons - lon)**2)
            
            # Compute IDW weights (with small epsilon to avoid division by zero)
            weights = 1.0 / (dists**2 + 1e-6)
            weights /= np.sum(weights)
            
            # Compute weighted feature average
            interpolated_grid[r, c, :] = np.dot(weights, station_vals)
            
    return interpolated_grid

def get_aqi_color(aqi):
    if aqi <= 50:
        return "#00E400"  # Good (Green)
    elif aqi <= 100:
        return "#91FF47"  # Satisfactory (Light Green)
    elif aqi <= 200:
        return "#FFFF00"  # Moderate (Yellow)
    elif aqi <= 300:
        return "#FF7E00"  # Poor (Orange)
    elif aqi <= 400:
        return "#FF0000"  # Very Poor (Red)
    else:
        return "#7E0023"  # Severe (Maroon)

def generate_grid_predictions():
    print("[INFO] Loading CNN-LSTM model and scalers...")
    if not (os.path.exists(MODEL_PATH) and os.path.exists(FEAT_SCALER_PATH) and os.path.exists(TARGET_SCALER_PATH)):
        print("[ERROR] Model files or scalers are missing. Make sure Stage 5 completed.")
        return
        
    model = load_model(MODEL_PATH, compile=False)
    with open(FEAT_SCALER_PATH, "rb") as f:
        feat_scaler = pickle.load(f)
    with open(TARGET_SCALER_PATH, "rb") as f:
        target_scaler = pickle.load(f)
        
    print("[INFO] Loading training table...")
    df = pd.read_csv(DATA_FILE)
    df = df.sort_values(by="date")
    unique_dates = sorted(df["date"].unique())
    
    # We need the last 5 days of data to construct the input sequence for grid inference
    T = 5
    last_5_dates = unique_dates[-T:]
    print(f"[INFO] Using past {T} days for sequence construction: {last_5_dates}")
    
    features = ["no2", "so2", "co", "aod", "wind_speed", "wind_dir", "temp", "humidity"]
    
    # 1. Define grid coordinates
    grid_lats = np.round(np.arange(MIN_LAT, MAX_LAT + GRID_RES/2, GRID_RES), 3) # length 91
    grid_lons = np.round(np.arange(MIN_LON, MAX_LON + GRID_RES/2, GRID_RES), 3) # length 81
    
    n_lat = len(grid_lats)
    n_lon = len(grid_lons)
    
    print(f"[INFO] Interpolating station data onto {n_lat}x{n_lon} grid over the 5 days...")
    
    # 2. Build interpolated feature grids for the 5 days
    daily_grids = []
    
    for date in last_5_dates:
        day_df = df[df["date"] == date]
        
        station_coords = day_df[["station_lat", "station_lon"]].values
        station_vals = day_df[features].values
        
        # Interpolate variables to the spatial grid
        daily_grid = idw_interpolate(station_coords, station_vals, grid_lats, grid_lons)
        daily_grids.append(daily_grid)
        
    # Shape of daily_grids: (5, n_lat, n_lon, 8)
    daily_grids = np.array(daily_grids)
    
    # 3. Construct input sequence grids for all region cells
    # Input shape for prediction: (N, 5, 3, 3, 8) where N = n_lat * n_lon = 7,371
    print("[INFO] Constructing local 3x3 grid sequences for all cells...")
    
    X_batch = []
    
    for r in range(n_lat):
        for c in range(n_lon):
            # Construct sequence of T=5 grids centered around (r, c)
            cell_seq = np.zeros((T, 3, 3, 8))
            
            for t in range(T):
                day_grid = daily_grids[t]
                
                for dx in [-1, 0, 1]:
                    for dy in [-1, 0, 1]:
                        # Grid mapping coordinates
                        nr = np.clip(r + dx, 0, n_lat - 1)
                        nc = np.clip(c + dy, 0, n_lon - 1)
                        
                        cell_seq[t, dx+1, dy+1, :] = day_grid[nr, nc, :]
                        
            X_batch.append(cell_seq)
            
    X_batch = np.array(X_batch) # Shape: (7371, 5, 3, 3, 8)
    
    # 4. Scale inputs using feat_scaler
    print("[INFO] Normalizing inputs...")
    X_batch_flat = X_batch.reshape(-1, 8)
    X_batch_scaled_flat = feat_scaler.transform(X_batch_flat)
    X_batch_scaled = X_batch_scaled_flat.reshape(X_batch.shape)
    
    # 5. Run CNN-LSTM model predictions
    print("[INFO] Running CNN-LSTM batch inference...")
    preds_scaled = model.predict(X_batch_scaled, batch_size=256) # shape: (7371, 5)
    
    # 6. Inverse scale target predictions and extract center value (Mandir Marg, index 3)
    preds_raw = target_scaler.inverse_transform(preds_scaled) # shape: (7371, 5)
    predicted_aqi = np.clip(preds_raw[:, 3], 0.0, 500.0) # shape: (7371,)
    
    # 7. Generate Folium AQI Map
    print(f"[INFO] Generating Folium Map centered on Delhi...")
    
    # Center map on the middle of the bounding box
    m = folium.Map(location=[30.2, 75.5], zoom_start=7, tiles="CartoDB positron")
    
    # We step through the grids and add colored overlays
    for r in range(n_lat):
        for c in range(n_lon):
            lat = grid_lats[r]
            lon = grid_lons[c]
            aqi = float(predicted_aqi[r * n_lon + c])
            
            color = get_aqi_color(aqi)
            
            # Define cell bounding box coordinates (width/height is GRID_RES = 0.05)
            # Offset by GRID_RES/2 to center the rectangle on the coordinate point
            half_res = GRID_RES / 2
            bounds = [
                [lat - half_res, lon - half_res],
                [lat + half_res, lon + half_res]
            ]
            
            tooltip_txt = f"Lat: {lat:.3f}<br>Lon: {lon:.3f}<br>Predicted AQI: {aqi:.1f}"
            
            # Plot transparent rectangle
            folium.Rectangle(
                bounds=bounds,
                fill=True,
                fill_color=color,
                fill_opacity=0.45,
                color=color,
                stroke=False,  # removes boundaries to speed up rendering
                tooltip=tooltip_txt
            ).add_to(m)
            
    # Add station markers for reference
    for _, row in df[df["date"] == last_5_dates[-1]].iterrows():
        lat = row["station_lat"]
        lon = row["station_lon"]
        aqi_val = row["ground_truth_aqi"]
        
        folium.CircleMarker(
            location=[lat, lon],
            radius=6,
            color="black",
            fill=True,
            fill_color=get_aqi_color(aqi_val),
            fill_opacity=0.9,
            popup=f"Station CPCB<br>AQI: {aqi_val:.1f}"
        ).add_to(m)
        
    os.makedirs(os.path.dirname(OUTPUT_MAP_PATH), exist_ok=True)
    m.save(OUTPUT_MAP_PATH)
    print(f"[SUCCESS] Folium AQI Map saved to: {OUTPUT_MAP_PATH}")
    return grid_lats, grid_lons, predicted_aqi, last_5_dates[-1]

if __name__ == "__main__":
    generate_grid_predictions()
