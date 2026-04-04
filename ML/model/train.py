"""
Multi-Model Training Orchestrator for AquaVision
Trains models using REAL + synthetic blended data:
1. Hybrid Model (Isolation Forest + Random Forest) — main classifier
2. Predictive Model — pipe failure risk
3. LSTM Autoencoder — temporal anomaly detection
"""

import os
import sys
import pandas as pd
import numpy as np
import joblib
from typing import Optional

# Add project root to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from imblearn.over_sampling import SMOTE
from sklearn.metrics import classification_report

from config import (
    MODEL_PKL, SCALER_PKL, FEATURE_LIST_PKL,
    IF_N_ESTIMATORS, IF_CONTAMINATION, IF_RANDOM_STATE,
    TRAINING_CSV, PROCESSED_DATA_DIR, MODEL_DIR,
    LABEL_MAP, INV_LABEL_MAP
)
from model.predictive_model import PredictiveModel
from features.feature_pipeline import FeaturePipeline

def train_hybrid_model(data_path: Optional[str] = None) -> bool:
    """Trains the main Hybrid classifier (Isolation Forest -> Random Forest)."""
    blended_path = os.path.join(PROCESSED_DATA_DIR, "blended_training_data.csv")
    synth_path = os.path.join(PROCESSED_DATA_DIR, "synthetic_training_data.csv")
    source = data_path or (blended_path if os.path.exists(blended_path) else synth_path)
    
    if not os.path.exists(source):
        print(f"[Hybrid] No data found at {source}")
        return False

    df = pd.read_csv(source)
    pipeline = FeaturePipeline()
    X_full = pipeline.transform(df)
    y_full = df["label"] if "label" in df.columns else pd.Series([0] * len(df))

    split_idx = int(len(X_full) * 0.8)
    X_train_raw = X_full.iloc[:split_idx].copy()
    y_train = y_full.iloc[:split_idx].copy()
    X_test_raw = X_full.iloc[split_idx:].copy()
    y_test = y_full.iloc[split_idx:].copy()

    # 1. Scaling + IF (Base features ONLY)
    base_features = [f for f in X_full.columns if f != "anomaly_flag"]
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train_raw[base_features])
    X_test_scaled = scaler.transform(X_test_raw[base_features])

    print("[Hybrid] Fitting Isolation Forest for anomaly features...")
    iso = IsolationForest(contamination=0.1, random_state=42, n_jobs=-1)
    iso.fit(X_train_scaled)

    # 2. Inject Anomaly Flag
    X_train_raw["anomaly_flag"] = (iso.predict(X_train_scaled) == -1).astype(int)
    X_test_raw["anomaly_flag"] = (iso.predict(X_test_scaled) == -1).astype(int)

    # 3. SMOTE
    print("[Hybrid] Applying SMOTE to training set...")
    smote = SMOTE(sampling_strategy="not majority", k_neighbors=3, random_state=42)
    X_train_res, y_train_res = smote.fit_resample(X_train_raw, y_train)

    # 4. Train Random Forest
    print("[Hybrid] Training RandomForest classifier...")
    rf = RandomForestClassifier(n_estimators=150, max_depth=12, class_weight="balanced", random_state=42, n_jobs=-1)
    rf.fit(X_train_res, y_train_res)

    # 5. Evaluate
    y_pred = rf.predict(X_test_raw)
    print("\n[Hybrid] Validation Results:")
    print(classification_report(y_test, y_pred, labels=list(LABEL_MAP.values()), target_names=list(LABEL_MAP.keys()), zero_division=0))

    # 6. Save
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(rf, os.path.join(MODEL_DIR, "random_forest_v2.pkl"))
    joblib.dump(iso, os.path.join(MODEL_DIR, "iso_forest_v2.pkl"))
    joblib.dump(scaler, os.path.join(MODEL_DIR, "hybrid_scaler_v2.pkl"))
    joblib.dump(list(X_train_raw.columns), os.path.join(MODEL_DIR, "feature_names_v2.pkl"))
    
    return True

def train_predictive_model(data_path: Optional[str] = None) -> bool:
    """Trains the Predictive Layer regressor."""
    blended_path = os.path.join(PROCESSED_DATA_DIR, "blended_training_data.csv")
    synth_path = os.path.join(PROCESSED_DATA_DIR, "synthetic_training_data.csv")
    source = data_path or (blended_path if os.path.exists(blended_path) else synth_path)
    
    if not os.path.exists(source):
        print(f"[Predictive] No data found at {source}")
        return False

    df = pd.read_csv(source)
    pipeline = FeaturePipeline()
    X_raw = pipeline.transform(df)
    
    # Use existing components if available
    iso_path = os.path.join(MODEL_DIR, "iso_forest_v2.pkl")
    scaler_path = os.path.join(MODEL_DIR, "hybrid_scaler_v2.pkl")
    
    if os.path.exists(iso_path) and os.path.exists(scaler_path):
        iso = joblib.load(iso_path)
        scaler = joblib.load(scaler_path)
        base_features = [f for f in X_raw.columns if f != "anomaly_flag"]
        X_scaled = scaler.transform(X_raw[base_features])
        X_raw["anomaly_flag"] = (iso.predict(X_scaled) == -1).astype(int)
    else:
        temp_iso = IsolationForest(contamination=0.1, random_state=42)
        X_raw["anomaly_flag"] = (temp_iso.fit_predict(X_raw) == -1).astype(int)

    # RE-TRANSFORM to update rolling anomaly stats
    X = pipeline.transform(X_raw)

    # Failure Proxy logic
    y = (
        (X["pressure_variance"] > 2.0).astype(int) * 0.35 +
        (X["anomaly_count_rolling"] > 3).astype(int) * 0.35 +
        (X["stress_index"] > 10).astype(int) * 0.2 +
        (X["pressure_trend"] < -2.0).astype(int) * 0.1
    )
    y = np.clip(y + np.random.normal(0, 0.05, size=len(y)), 0, 1)

    features = [
        "pressure", "flow", "pressure_variance", "flow_variance", 
        "stress_index", "anomaly_flag", "anomaly_count_rolling", "pressure_trend",
        "rolling_flow_mean", "pressure_min_last_window", "time_since_last_anomaly"
    ]
    X_train = X[features]

    model = PredictiveModel()
    model.train(X_train, y)
    model.save(os.path.join(MODEL_DIR, "predictive_model.pkl"))
    print(f"[Predictive] Model trained and saved to {MODEL_DIR}")
    return True

def train_all():
    print("=" * 60)
    print("AquaVision Predictive Layer training")
    print("=" * 60)
    
    if train_hybrid_model():
        train_predictive_model()
    
    print("\nTraining Complete.")

if __name__ == "__main__":
    train_all()