import os
import pickle
import numpy as np
import pandas as pd
import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import ConvLSTM2D, Flatten, Dense, Dropout
from sklearn.preprocessing import MinMaxScaler
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

DATA_FILE = "data/processed/training_table.csv"
BASELINE_MODEL_PATH = "ml/models/saved/baseline_model.pkl"
CNN_LSTM_MODEL_PATH = "ml/models/saved/cnn_lstm_model.h5"

# Define stations and order
STATIONS_ORDER = [
    (28.6476, 77.3158),  # Anand Vihar
    (28.5648, 77.1887),  # RK Puram
    (28.6683, 77.1167),  # Punjabi Bagh
    (28.6341, 77.2005),  # Mandir Marg
    (28.5620, 77.0940)   # IGI Airport
]

# Coordinate map to a 3x3 grid:
# Row 0: [Punjabi Bagh (0,0), empty (0,1), Anand Vihar (0,2)]
# Row 1: [empty (1,0), Mandir Marg (1,1), empty (1,2)]
# Row 2: [IGI Airport (2,0), RK Puram (2,1), empty (2,2)]
STATION_GRID_MAP = {
    (28.6683, 77.1167): (0, 0),  # Punjabi Bagh
    (28.6476, 77.3158): (0, 2),  # Anand Vihar
    (28.6341, 77.2005): (1, 1),  # Mandir Marg
    (28.5620, 77.0940): (2, 0),  # IGI Airport
    (28.5648, 77.1887): (2, 1)   # RK Puram
}

def get_grid_coords(lat, lon):
    for (slat, slon), (r, c) in STATION_GRID_MAP.items():
        if abs(lat - slat) < 1e-3 and abs(lon - slon) < 1e-3:
            return r, c
    return None

def train_cnn_lstm():
    print("[INFO] Loading training dataset...")
    if not os.path.exists(DATA_FILE):
        print(f"[ERROR] Dataset file not found: {DATA_FILE}")
        return
        
    df = pd.read_csv(DATA_FILE)
    print(f"[INFO] Loaded training table with {len(df)} rows.")
    
    # 1. Sort chronologically by date
    df = df.sort_values(by="date")
    unique_dates = sorted(df["date"].unique())
    n_dates = len(unique_dates)
    
    features = ["no2", "so2", "co", "aod", "wind_speed", "wind_dir", "temp", "humidity"]
    
    # Fit scalers on all data
    feat_scaler = MinMaxScaler()
    df[features] = feat_scaler.fit_transform(df[features])
    
    # Construct daily 3x3x8 grids and target 5-vectors
    grids = []
    targets = []
    
    for date in unique_dates:
        day_df = df[df["date"] == date]
        
        # Grid initialized to 0.0
        grid = np.zeros((3, 3, 8))
        # Target vector initialized to 0.0
        target_vec = np.zeros(5)
        
        # Populate grid and target vector
        for _, row in day_df.iterrows():
            coords = get_grid_coords(row["station_lat"], row["station_lon"])
            if coords:
                r, c = coords
                grid[r, c, :] = row[features].values
                
            # Populate target vector in consistent order
            for i, (slat, slon) in enumerate(STATIONS_ORDER):
                if abs(row["station_lat"] - slat) < 1e-3 and abs(row["station_lon"] - slon) < 1e-3:
                    target_vec[i] = row["ground_truth_aqi"]
                    
        grids.append(grid)
        targets.append(target_vec)
        
    grids = np.array(grids)       # shape: (90, 3, 3, 8)
    targets = np.array(targets)   # shape: (90, 5)
    
    # Fit target scaler to get inverse transform on predictions
    target_scaler = MinMaxScaler()
    targets_scaled = target_scaler.fit_transform(targets)
    
    # Create temporal sequences of past T = 5 days to predict next day's AQI
    T = 5
    X_seq = []
    y_seq = []
    
    for i in range(T, n_dates):
        # input: grids from day i-5 to i-1
        X_seq.append(grids[i-T:i])
        # target: scaled targets for day i
        y_seq.append(targets_scaled[i])
        
    X_seq = np.array(X_seq)  # shape: (85, 5, 3, 3, 8)
    y_seq = np.array(y_seq)  # shape: (85, 5)
    
    # Target raw values corresponding to sequences
    y_seq_raw = targets[T:]  # shape: (85, 5)
    
    # Chronological Split (same 80% train / 20% test split based on dates)
    # The split idx on unique dates was 72. With sequence offset T=5, we split relative to sequence count.
    # The date of sequence i is unique_dates[i]. So train indices are for dates < unique_dates[72].
    train_mask = [unique_dates[i] < unique_dates[72] for i in range(T, n_dates)]
    test_mask = [unique_dates[i] >= unique_dates[72] for i in range(T, n_dates)]
    
    X_train, y_train = X_seq[train_mask], y_seq[train_mask]
    X_test, y_test = X_seq[test_mask], y_seq[test_mask]
    
    y_test_raw = y_seq_raw[test_mask] # Raw unscaled targets for evaluation
    
    print(f"[INFO] Dataset split:")
    print(f"  - X_train shape: {X_train.shape}")
    print(f"  - X_test shape:  {X_test.shape}")
    print(f"  - y_train shape: {y_train.shape}")
    print(f"  - y_test shape:  {y_test.shape}")
    
    # 2. Build ConvLSTM2D Model
    print("[INFO] Building ConvLSTM2D model...")
    model = Sequential([
        ConvLSTM2D(filters=16, kernel_size=(2, 2), padding="same", activation="relu", input_shape=(T, 3, 3, 8)),
        Flatten(),
        Dense(32, activation="relu"),
        Dropout(0.1),
        Dense(5)
    ])
    
    model.compile(optimizer="adam", loss="mse")
    model.summary()
    
    # 3. Train Model
    print("[INFO] Training ConvLSTM2D model...")
    model.fit(
        X_train, y_train,
        epochs=50,
        batch_size=8,
        validation_split=0.1,
        verbose=1
    )
    
    # 4. Predict and Inverse Scale
    preds_scaled = model.predict(X_test)
    preds_raw = target_scaler.inverse_transform(preds_scaled)
    
    # Flatten predictions and targets to shape (90,) to compute overall metrics across all 5 stations
    # (18 test dates * 5 stations = 90 observations)
    y_test_flat = y_test_raw.flatten()
    preds_flat = preds_raw.flatten()
    
    cnn_lstm_rmse = np.sqrt(mean_squared_error(y_test_flat, preds_flat))
    cnn_lstm_mae = mean_absolute_error(y_test_flat, preds_flat)
    cnn_lstm_r2 = r2_score(y_test_flat, preds_flat)
    
    # 5. Load and Evaluate Baseline Model
    print("[INFO] Loading baseline model for comparison...")
    if not os.path.exists(BASELINE_MODEL_PATH):
        print(f"[ERROR] Baseline model pkl not found at {BASELINE_MODEL_PATH}")
        return
        
    with open(BASELINE_MODEL_PATH, "rb") as f:
        baseline_model = pickle.load(f)
        
    # Get the test set dataframe in flat format
    test_dates_set = unique_dates[72:]
    test_df = df[df["date"].isin(test_dates_set)].sort_values(by=["date", "station_lat", "station_lon"])
    
    X_baseline = test_df[features]
    y_baseline = test_df["ground_truth_aqi"].values
    
    # Evaluate baseline model
    base_preds = baseline_model.predict(X_baseline)
    
    base_rmse = np.sqrt(mean_squared_error(y_baseline, base_preds))
    base_mae = mean_absolute_error(y_baseline, base_preds)
    base_r2 = r2_score(y_baseline, base_preds)
    
    # 6. Print Side-by-Side Comparison
    print("\n" + "="*70)
    print("MODEL COMPARISON ON TEST SET (Out-of-Time Validation)")
    print("="*70)
    print(f"{'Metric':<12} | {'Baseline (Saved)':<25} | {'CNN-LSTM (ConvLSTM2D)':<25}")
    print("-"*70)
    print(f"{'RMSE':<12} | {base_rmse:<25.4f} | {cnn_lstm_rmse:<25.4f}")
    print(f"{'MAE':<12} | {base_mae:<25.4f} | {cnn_lstm_mae:<25.4f}")
    print(f"{'R²':<12} | {base_r2:<25.4f} | {cnn_lstm_r2:<25.4f}")
    print("="*70)
    
    # 7. Save CNN-LSTM model and scalers
    os.makedirs(os.path.dirname(CNN_LSTM_MODEL_PATH), exist_ok=True)
    model.save(CNN_LSTM_MODEL_PATH)
    print(f"[SUCCESS] CNN-LSTM model saved to: {CNN_LSTM_MODEL_PATH}")
    
    feat_scaler_path = "ml/models/saved/feat_scaler.pkl"
    target_scaler_path = "ml/models/saved/target_scaler.pkl"
    with open(feat_scaler_path, "wb") as f:
        pickle.dump(feat_scaler, f)
    with open(target_scaler_path, "wb") as f:
        pickle.dump(target_scaler, f)
    print(f"[SUCCESS] Scalers saved to {feat_scaler_path} and {target_scaler_path}")

if __name__ == "__main__":
    train_cnn_lstm()
