import os
import numpy as np
import pandas as pd
import xarray as xr
import matplotlib.pyplot as plt
from sklearn.cluster import DBSCAN
import scipy.stats as stats

HCHO_FILE = "data/processed/hcho_grid.nc"
FIRE_FILE = "data/processed/fire_grid.nc"
OUTPUT_IMAGE_PATH = "docs/hcho_fire_overlay.png"

def run_hotspot_analysis():
    print("[INFO] Loading gridded HCHO and Fire datasets...")
    if not (os.path.exists(HCHO_FILE) and os.path.exists(FIRE_FILE)):
        print("[ERROR] Input gridded NetCDF files are missing. Make sure Stage 3 completed.")
        return
        
    hcho_ds = xr.open_dataset(HCHO_FILE)
    fire_ds = xr.open_dataset(FIRE_FILE)
    
    hcho_vals = hcho_ds.hcho.values
    fire_vals = fire_ds.fire_count.values
    
    lats = hcho_ds.lat.values
    lons = hcho_ds.lon.values
    times = hcho_ds.time.values
    
    print(f"  - HCHO data shape: {hcho_vals.shape}")
    print(f"  - Fire data shape: {fire_vals.shape}")
    
    # 1. Compute 95th percentile threshold
    overall_hcho_95th = np.percentile(hcho_vals, 95)
    print(f"[INFO] Overall HCHO 95th-percentile threshold: {overall_hcho_95th:.4e} mol/m2")
    
    # 2. Compute spatial mean and apply DBSCAN to spatial hotspots
    hcho_spatial_mean = hcho_ds.hcho.mean(dim='time')
    hcho_mean_vals = hcho_spatial_mean.values
    
    spatial_95th = np.percentile(hcho_mean_vals, 95)
    hotspot_indices = np.argwhere(hcho_mean_vals >= spatial_95th)
    
    hotspot_coords = []
    for r, c in hotspot_indices:
        hotspot_coords.append([lats[r], lons[c]])
    hotspot_coords = np.array(hotspot_coords)
    
    n_hotspots = len(hotspot_coords)
    print(f"[INFO] Found {n_hotspots} spatial grid cells exceeding the 95th percentile (mean HCHO).")
    
    # Run DBSCAN (eps=0.15 degrees (~15km), min_samples=3)
    db = DBSCAN(eps=0.15, min_samples=3)
    db_labels = db.fit_predict(hotspot_coords)
    
    n_clusters = len(set(db_labels)) - (1 if -1 in db_labels else 0)
    print(f"[INFO] DBSCAN clustering identified {n_clusters} distinct spatial hotspot clusters.")
    
    # 3. Compute Pearson correlation between HCHO and active fire density
    # Flatten both 3D matrices
    hcho_flat = hcho_vals.flatten()
    fire_flat = fire_vals.flatten()
    
    correlation, p_value = stats.pearsonr(hcho_flat, fire_flat)
    print("\n" + "="*50)
    print("HCHO-FIRE DENSITY SCADA CORRELATION RESULT")
    print("="*50)
    print(f"Pearson Correlation Coefficient (r): {correlation:.4f}")
    print(f"p-value:                             {p_value:.4e}")
    print("="*50 + "\n")
    
    # 4. Generate Plot
    print("[INFO] Constructing double-panel overlay figure...")
    fig, axes = plt.subplots(1, 2, figsize=(16, 7), dpi=150)
    
    # Setup consistent projection bounds
    extent = [lons.min(), lons.max(), lats.min(), lats.max()]
    
    # Panel 1: Seasonal Mean HCHO and DBSCAN clusters
    ax1 = axes[0]
    # Underlay mean HCHO field
    im1 = ax1.imshow(hcho_mean_vals, origin='lower', extent=extent, cmap='YlOrRd', aspect='equal')
    fig.colorbar(im1, ax=ax1, label="Mean HCHO ($\mathrm{mol/m^2}$)")
    
    # Overlay DBSCAN cluster assignments
    # Plot noise points as gray crosses, clusters as colored circles
    scatter_colors = ['gray' if label == -1 else f'C{label % 10}' for label in db_labels]
    markers = ['x' if label == -1 else 'o' for label in db_labels]
    
    # Plot noise points
    noise_mask = db_labels == -1
    if np.any(noise_mask):
        ax1.scatter(hotspot_coords[noise_mask, 1], hotspot_coords[noise_mask, 0], 
                    c='gray', marker='x', s=25, alpha=0.6, label='Noise / Outliers')
    
    # Plot clustered points
    clustered_mask = db_labels != -1
    if np.any(clustered_mask):
        sc = ax1.scatter(hotspot_coords[clustered_mask, 1], hotspot_coords[clustered_mask, 0], 
                    c=db_labels[clustered_mask], cmap='tab10', marker='o', s=40, edgecolors='black', 
                    linewidth=0.5, label='Hotspot Clusters')
        
    ax1.set_title("Seasonal Mean HCHO & DBSCAN Hotspots")
    ax1.set_xlabel("Longitude")
    ax1.set_ylabel("Latitude")
    ax1.legend(loc="upper left")
    ax1.grid(True, linestyle="--", alpha=0.5)
    
    # Panel 2: Peak Day (Nov 4th, index 34) HCHO and FIRMS Active Fire overlay
    ax2 = axes[1]
    peak_day_idx = 34
    peak_date_str = pd.to_datetime(times[peak_day_idx]).strftime("%Y-%m-%d")
    
    hcho_peak = hcho_vals[peak_day_idx, :, :]
    fire_peak = fire_vals[peak_day_idx, :, :]
    
    # Underlay peak day HCHO
    im2 = ax2.imshow(hcho_peak, origin='lower', extent=extent, cmap='viridis', aspect='equal')
    fig.colorbar(im2, ax=ax2, label="HCHO Column Density ($\mathrm{mol/m^2}$)")
    
    # Overlay FIRMS active fires where fire_count > 0
    fire_indices = np.argwhere(fire_peak > 0)
    if len(fire_indices) > 0:
        fire_lats = lats[fire_indices[:, 0]]
        fire_lons = lons[fire_indices[:, 1]]
        fire_counts = fire_peak[fire_indices[:, 0], fire_indices[:, 1]]
        
        # Plot fire points (size proportional to count)
        ax2.scatter(fire_lons, fire_lats, s=fire_counts*8, c='red', marker='^', 
                    edgecolors='white', linewidths=0.5, alpha=0.85, label='NASA FIRMS Fires')
        
    ax2.set_title(f"Peak Day Overlay ({peak_date_str})")
    ax2.set_xlabel("Longitude")
    ax2.set_ylabel("Latitude")
    ax2.legend(loc="upper left")
    ax2.grid(True, linestyle="--", alpha=0.5)
    
    plt.suptitle(f"HCHO & Fire Activity Analysis (Pearson r = {correlation:.4f})", fontsize=16, weight='bold')
    plt.tight_layout()
    
    os.makedirs(os.path.dirname(OUTPUT_IMAGE_PATH), exist_ok=True)
    plt.savefig(OUTPUT_IMAGE_PATH)
    plt.close()
    
    print(f"[SUCCESS] Overlay plot saved to: {OUTPUT_IMAGE_PATH}")

if __name__ == "__main__":
    run_hotspot_analysis()
