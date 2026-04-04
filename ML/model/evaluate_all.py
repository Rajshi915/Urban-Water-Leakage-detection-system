import os
import sys
import pandas as pd
import numpy as np
import joblib
from sklearn.metrics import (
    classification_report, confusion_matrix, accuracy_score, 
    mean_squared_error, r2_score, mean_absolute_error
)

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from config import (
    PROCESSED_DATA_DIR, MODEL_DIR, LABEL_MAP, INV_LABEL_MAP
)
from features.feature_pipeline import FeaturePipeline
from model.predictive_model import PredictiveModel

def evaluate_all():
    print("=" * 60)
    print("AquaVision ML Pipeline Evaluation")
    print("=" * 60)

    # 1. Load Data
    blended_path = os.path.join(PROCESSED_DATA_DIR, "blended_training_data.csv")
    synth_path = os.path.join(PROCESSED_DATA_DIR, "synthetic_training_data.csv")
    source = blended_path if os.path.exists(blended_path) else synth_path
    
    if not os.path.exists(source):
        print(f"Error: Data source not found at {source}")
        return

    print(f"Loading data from: {source}")
    df = pd.read_csv(source)
    pipeline = FeaturePipeline()
    X_full = pipeline.transform(df)
    y_full = df["label"] if "label" in df.columns else pd.Series([0] * len(df))

    # Test Split (matching train.py)
    split_idx = int(len(X_full) * 0.8)
    X_test_raw = X_full.iloc[split_idx:].copy()
    y_test = y_full.iloc[split_idx:].copy()

    # 2. Load Models
    rf_path = os.path.join(MODEL_DIR, "random_forest_v2.pkl")
    iso_path = os.path.join(MODEL_DIR, "iso_forest_v2.pkl")
    scaler_path = os.path.join(MODEL_DIR, "hybrid_scaler_v2.pkl")
    predictive_path = os.path.join(MODEL_DIR, "predictive_model.pkl")

    if not all(os.path.exists(p) for p in [rf_path, iso_path, scaler_path, predictive_path]):
        print("Error: One or more model files are missing. Run train.py first.")
        return

    rf = joblib.load(rf_path)
    iso = joblib.load(iso_path)
    scaler = joblib.load(scaler_path)
    
    pred_model = PredictiveModel()
    pred_model.load(predictive_path)

    # 3. Hybrid Model Evaluation (Classification)
    print("\n--- [1] Hybrid Classification Performance ---")
    
    base_features = [f for f in X_full.columns if f != "anomaly_flag"]
    X_test_base = X_test_raw[base_features]
    X_test_scaled = scaler.transform(X_test_base)

    # Re-inject anomaly flag from IF
    X_test_raw["anomaly_flag"] = (iso.predict(X_test_scaled) == -1).astype(int)
    
    y_pred_probs = rf.predict_proba(X_test_raw)
    y_pred = rf.predict(X_test_raw)

    print("\nClassification Report:")
    report = classification_report(
        y_test, 
        y_pred, 
        labels=list(LABEL_MAP.values()), 
        target_names=list(LABEL_MAP.keys()), 
        zero_division=0
    )
    print(report)

    print("\nConfusion Matrix:")
    cm = confusion_matrix(y_test, y_pred, labels=list(LABEL_MAP.values()))
    cm_df = pd.DataFrame(cm, index=list(LABEL_MAP.keys()), columns=list(LABEL_MAP.keys()))
    print(cm_df)

    acc = accuracy_score(y_test, y_pred)
    print(f"\nOverall Accuracy: {acc:.4f}")

    # 4. Predictive Model Evaluation (Regression)
    print("\n--- [2] Predictive Health Metric Performance ---")

    # Use X_test_raw directly as it's already feature-engineered
    X_pred_input = X_test_raw
    
    # Generate Proxy Target (Same logic as train.py)
    y_target = (
        (X_pred_input["pressure_variance"] > 2.0).astype(int) * 0.35 +
        (X_pred_input["anomaly_count_rolling"] > 3).astype(int) * 0.35 +
        (X_pred_input["stress_index"] > 10).astype(int) * 0.2 +
        (X_pred_input["pressure_trend"] < -2.0).astype(int) * 0.1
    )
    y_target = np.clip(y_target, 0, 1)

    features = [
        "pressure", "flow", "pressure_variance", "flow_variance", 
        "stress_index", "anomaly_flag", "anomaly_count_rolling", "pressure_trend",
        "rolling_flow_mean", "pressure_min_last_window", "time_since_last_anomaly"
    ]
    X_pred_test = X_pred_input[features]
    
    # Run prediction
    pred_res = pred_model.predict(X_pred_test)
    y_pred_fail = pred_res["failure_probability"]

    mse = mean_squared_error(y_target, y_pred_fail)
    mae = mean_absolute_error(y_target, y_pred_fail)
    r2 = r2_score(y_target, y_pred_fail)

    print(f"Mean Squared Error (MSE): {mse:.6f}")
    print(f"Mean Absolute Error (MAE): {mae:.6f}")
    print(f"R-Squared (Explained Variance): {r2:.4f}")

    print("\n" + "=" * 60)
    print("Evaluation Complete.")

if __name__ == "__main__":
    evaluate_all()
