import os
import pickle
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

# Try to import and instantiate XGBoost. If it fails due to missing shared libraries (like OpenMP/libomp on Mac),
# we fall back to scikit-learn's GradientBoostingRegressor.
try:
    from xgboost import XGBRegressor
    XGB_AVAILABLE = True
    # Test instantiation to catch dynamic link library load errors early
    _test = XGBRegressor()
except (ImportError, OSError, Exception) as e:
    XGB_AVAILABLE = False
    XGB_ERROR_MSG = str(e)

DATA_FILE = "data/processed/training_table.csv"
SAVED_MODEL_DIR = "ml/models/saved"
MODEL_PATH = os.path.join(SAVED_MODEL_DIR, "baseline_model.pkl")

def train_baselines():
    print("[INFO] Loading training dataset...")
    if not os.path.exists(DATA_FILE):
        print(f"[ERROR] Dataset file not found: {DATA_FILE}")
        return
        
    df = pd.read_csv(DATA_FILE)
    print(f"[INFO] Loaded training table with {len(df)} rows.")
    
    # 1. Sort by date and perform time-based 80/20 train/test split
    df = df.sort_values(by="date")
    unique_dates = sorted(df["date"].unique())
    n_dates = len(unique_dates)
    
    split_idx = int(n_dates * 0.8)
    train_dates = unique_dates[:split_idx]
    test_dates = unique_dates[split_idx:]
    
    print(f"[INFO] Split details:")
    print(f"  - Total dates: {n_dates} ({unique_dates[0]} to {unique_dates[-1]})")
    print(f"  - Train dates: {len(train_dates)} ({train_dates[0]} to {train_dates[-1]})")
    print(f"  - Test dates:  {len(test_dates)} ({test_dates[0]} to {test_dates[-1]})")
    
    train_df = df[df["date"].isin(train_dates)]
    test_df = df[df["date"].isin(test_dates)]
    
    features = ["no2", "so2", "co", "aod", "wind_speed", "wind_dir", "temp", "humidity"]
    target = "ground_truth_aqi"
    
    X_train = train_df[features]
    y_train = train_df[target]
    X_test = test_df[features]
    y_test = test_df[target]
    
    print(f"  - Training sample count: {len(train_df)}")
    print(f"  - Testing sample count:  {len(test_df)}")
    
    # 2. Train RandomForest Regressor
    print("[INFO] Training RandomForestRegressor...")
    rf_model = RandomForestRegressor(n_estimators=100, random_state=42, n_jobs=-1)
    rf_model.fit(X_train, y_train)
    rf_preds = rf_model.predict(X_test)
    
    # 3. Train XGBoost or fallback Gradient Boosting Regressor
    model2_name = "XGBoost"
    if XGB_AVAILABLE:
        print("[INFO] Training XGBRegressor...")
        xgb_model = XGBRegressor(n_estimators=100, random_state=42, n_jobs=-1)
        xgb_model.fit(X_train, y_train)
        xgb_preds = xgb_model.predict(X_test)
        model2 = xgb_model
    else:
        model2_name = "GradientBoosting (scikit-learn fallback)"
        print(f"[WARNING] XGBoost is unavailable or failed to load: {XGB_ERROR_MSG}")
        print(f"[INFO] Falling back to training scikit-learn's GradientBoostingRegressor...")
        gbr_model = GradientBoostingRegressor(n_estimators=100, random_state=42)
        gbr_model.fit(X_train, y_train)
        xgb_preds = gbr_model.predict(X_test)
        model2 = gbr_model
    
    # 4. Evaluate metrics
    rf_rmse = np.sqrt(mean_squared_error(y_test, rf_preds))
    rf_mae = mean_absolute_error(y_test, rf_preds)
    rf_r2 = r2_score(y_test, rf_preds)
    
    xgb_rmse = np.sqrt(mean_squared_error(y_test, xgb_preds))
    xgb_mae = mean_absolute_error(y_test, xgb_preds)
    xgb_r2 = r2_score(y_test, xgb_preds)
    
    print("\n" + "="*60)
    print("BASELINE PERFORMANCE COMPARISON (TEST SET)")
    print("="*60)
    print(f"{'Metric':<10} | {'RandomForest':<18} | {model2_name:<30}")
    print("-"*60)
    print(f"{'RMSE':<10} | {rf_rmse:<18.4f} | {xgb_rmse:<30.4f}")
    print(f"{'MAE':<10} | {rf_mae:<18.4f} | {xgb_mae:<30.4f}")
    print(f"{'R²':<10} | {rf_r2:<18.4f} | {xgb_r2:<30.4f}")
    print("="*60)
    
    # 5. Save the better model
    os.makedirs(SAVED_MODEL_DIR, exist_ok=True)
    if rf_rmse < xgb_rmse:
        better_model = rf_model
        better_name = "RandomForest"
        print(f"[INFO] RandomForest performed better (RMSE {rf_rmse:.4f} < {xgb_rmse:.4f}).")
    else:
        better_model = model2
        better_name = model2_name
        print(f"[INFO] {model2_name} performed better (RMSE {xgb_rmse:.4f} <= {rf_rmse:.4f}).")
        
    with open(MODEL_PATH, "wb") as f:
        pickle.dump(better_model, f)
        
    print(f"[SUCCESS] Best baseline model ({better_name}) saved to: {MODEL_PATH}")

if __name__ == "__main__":
    train_baselines()
