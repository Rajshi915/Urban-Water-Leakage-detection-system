import pandas as pd
import numpy as np
import os
import sys
sys.path.insert(0, os.getcwd())
from model.hybrid_model import HybridModel, prepare_features
from features.synthetic_data_generator import generate_synthetic_data
from features.enhanced_feature_engineering import engineer_enhanced_features

print("Loading model...")
model = HybridModel()
if not model.load() if hasattr(model, 'load') else model._load_models():
    print("Failed to load model")
    sys.exit(1)

print("Generating samples...")
df = generate_synthetic_data(n_samples=500, seed=123)
df = engineer_enhanced_features(df)
X, y = prepare_features(df)

print(f"Testing on {len(X)} processed samples...")
found_anomaly = False
for i in range(len(X)):
    if y[i] != 0:
        found_anomaly = True
        res = model.predict(X.iloc[i:i+1])
        print(f"Sample {i} | True: {y[i]} | Pred: {res['final_classification']} | ML: {res['ml_classification']} | Rules: {res['rule_classification']} | Score: {res['anomaly_score']:.4f}")
        if i > 50 and found_anomaly: # print a few
             break

if not found_anomaly:
    print("No anomalies found in processed samples (dropped?)")
