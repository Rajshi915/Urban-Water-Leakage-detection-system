
import os
import sys
import pandas as pd
import joblib
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config import (
    MODEL_PKL, SCALER_PKL, FEATURE_LIST_PKL, MODEL_DIR,
    IF_N_ESTIMATORS, IF_CONTAMINATION, IF_RANDOM_STATE,
)
from features.synthetic_data_generator import generate_synthetic_data
from features.feature_pipeline import FeaturePipeline

def train_initial_model():
    print("🚀 Initializing AquaVision Training Pipeline...")
    
   
    print("Generating synthetic network data...")
    df = generate_synthetic_data(n_samples=2000)
    
    
    print("Engineering features...")
    pipeline = FeaturePipeline()
    X = pipeline.transform(df)
    
    
    print("Scaling features...")
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    
    print("Training Isolation Forest...")
    model = IsolationForest(
        n_estimators=IF_N_ESTIMATORS,
        contamination=IF_CONTAMINATION,
        random_state=IF_RANDOM_STATE,
    )
    model.fit(X_scaled)
    
   
    os.makedirs(MODEL_DIR, exist_ok=True)
    joblib.dump(model, MODEL_PKL)
    joblib.dump(scaler, SCALER_PKL)
    joblib.dump(list(X.columns), FEATURE_LIST_PKL)
    
    print(f"✅ Training complete. Artifacts saved to {MODEL_DIR}/")
    print(f"   - Model: {MODEL_PKL}")
    print(f"   - Scaler: {SCALER_PKL}")

if __name__ == "__main__":
    train_initial_model()
