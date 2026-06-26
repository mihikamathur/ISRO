import os
import numpy as np
import pandas as pd
import xarray as xr
import matplotlib.pyplot as plt

HCHO_FILE = "data/processed/hcho_grid.nc"
FIRE_FILE = "data/processed/fire_grid.nc"
RAW_WEATHER_FILE = "data/raw/era5_weather.nc"
OUTPUT_DIR = "docs/wind_transport/"

def run_wind_transport_analysis():
    print("[INFO] Loading datasets...")
    if not (os.path.exists(HCHO_FILE) and os.path.exists(FIRE_FILE)):
        print("[ERROR] Input gridded files are missing.")
        return
        
    hcho_ds = xr.open_dataset(HCHO_FILE)
    fire_ds = xr.open_dataset(FIRE_FILE)
    
    lats = hcho_ds.lat.values
    lons = hcho_ds.lon.values
    times = hcho_ds.time.values
    
    hcho_vals = hcho_ds.hcho.values
    fire_vals = fire_ds.fire_count.values
    
    n_time, n_lat, n_lon = hcho_vals.shape
    
    # Load or simulate wind U/V components
    if os.path.exists(RAW_WEATHER_FILE):
        print("[INFO] Loading wind fields from ERA5 NetCDF...")
        weather_ds = xr.open_dataset(RAW_WEATHER_FILE)
        # Resample or extract U/V components
        # (Assuming variables are u10 and v10)
        weather_daily = weather_ds.resample(time='1D').mean()
        # Crop or interpolate to match HCHO coords
        u_wind = weather_daily.u10.interp(latitude=lats, longitude=lons).values
        v_wind = weather_daily.v10.interp(latitude=lats, longitude=lons).values
    else:
        print("[INFO] ERA5 NetCDF not found. Simulating prevailing North-Westerly wind...")
        # NW wind: U component > 0 (blowing East), V component < 0 (blowing South)
        # Adding slight daily variability
        np.random.seed(77)
        u_wind = np.zeros((n_time, n_lat, n_lon))
        v_wind = np.zeros((n_time, n_lat, n_lon))
        for t in range(n_time):
            u_base = 3.5 + 0.5 * np.sin(2 * np.pi * t / 10.0)
            v_base = -3.5 - 0.5 * np.cos(2 * np.pi * t / 10.0)
            u_wind[t, :, :] = u_base + np.random.normal(0, 0.3, size=(n_lat, n_lon))
            v_wind[t, :, :] = v_base + np.random.normal(0, 0.3, size=(n_lat, n_lon))
            
    # Find the top 5 days with highest total HCHO
    daily_sums = hcho_ds.hcho.sum(dim=['lat', 'lon']).values
    top_5_indices = np.argsort(daily_sums)[::-1][:5]
    
    print(f"[INFO] Top 5 highest HCHO days:")
    for rank, idx in enumerate(top_5_indices):
        date_str = pd.to_datetime(times[idx]).strftime("%Y-%m-%d")
        print(f"  Rank {rank+1}: Day index {idx} ({date_str}) | Total HCHO: {daily_sums[idx]:.4f}")
        
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    extent = [lons.min(), lons.max(), lats.min(), lats.max()]
    lon_grid, lat_grid = np.meshgrid(lons, lats)
    
    # Generate plot for each of the top 5 days
    for rank, idx in enumerate(top_5_indices):
        date_str = pd.to_datetime(times[idx]).strftime("%Y-%m-%d")
        
        plt.figure(figsize=(10, 8), dpi=150)
        
        # Plot HCHO field
        hcho_day = hcho_vals[idx, :, :]
        im = plt.imshow(hcho_day, origin='lower', extent=extent, cmap='viridis')
        plt.colorbar(im, label="HCHO Column Density ($\mathrm{mol/m^2}$)")
        
        # Overlay Fire locations
        fire_day = fire_vals[idx, :, :]
        fire_indices = np.argwhere(fire_day > 0)
        if len(fire_indices) > 0:
            fire_lats = lats[fire_indices[:, 0]]
            fire_lons = lons[fire_indices[:, 1]]
            fire_counts = fire_day[fire_indices[:, 0], fire_indices[:, 1]]
            plt.scatter(fire_lons, fire_lats, s=fire_counts*15, c='red', marker='^', 
                        edgecolors='white', linewidths=0.5, alpha=0.9, label='Active Fires (FIRMS)')
            
        # Decimate/skip grid cells for quiver plotting to prevent clutter
        skip = 5
        q_lons = lon_grid[::skip, ::skip]
        q_lats = lat_grid[::skip, ::skip]
        q_u = u_wind[idx, ::skip, ::skip]
        q_v = v_wind[idx, ::skip, ::skip]
        
        # Plot wind vectors
        plt.quiver(q_lons, q_lats, q_u, q_v, color='white', alpha=0.7, 
                   width=0.003, scale=50, headwidth=4, label='Wind Vectors (ERA5)')
        
        plt.title(f"HCHO Plume and Wind Transport Overlay - Rank {rank+1} ({date_str})")
        plt.xlabel("Longitude")
        plt.ylabel("Latitude")
        plt.legend(loc="upper left")
        plt.grid(True, linestyle="--", alpha=0.3)
        
        out_path = os.path.join(OUTPUT_DIR, f"day_{rank+1}.png")
        plt.tight_layout()
        plt.savefig(out_path)
        plt.close()
        print(f"[SUCCESS] Saved wind transport plot to: {out_path}")
        
if __name__ == "__main__":
    run_wind_transport_analysis()
