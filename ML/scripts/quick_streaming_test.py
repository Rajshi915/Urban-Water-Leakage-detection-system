import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import pandas as pd
import numpy as np
from model.hybrid_model import HybridModel
from features.synthetic_data_generator import generate_synthetic_data
from config import LABEL_MAP, INV_LABEL_MAP

def quick_test():
    print("Running quick streaming test (100 samples)...")
    model = HybridModel()
    if not model.load():
        print("Model load failed!")
        return
        
    test_df = generate_synthetic_data(n_samples=100, seed=123)
    results = []
    
    for i in range(len(test_df)):
        raw_row = test_df.iloc[i].to_dict()
        pred = model.predict(raw_row)
        results.append(pred["final_classification"])
        if i % 20 == 0:
            print(f"Sample {i}: True={INV_LABEL_MAP.get(raw_row['label'])}, Pred={pred['final_classification']}, Conf={pred['confidence']:.2f}")
            
    print("\nQuick Test Complete.")
    print(f"Prediction distribution: {pd.Series(results).value_counts().to_dict()}")

if __name__ == "__main__":
    quick_test()
