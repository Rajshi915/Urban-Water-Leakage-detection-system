

import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))


def evaluate():
    
    from features.synthetic_data_generator import generate_synthetic_data
    from features.feature_pipeline import FeaturePipeline
    from model.hybrid_model import HybridModel
    from config import LABEL_MAP, INV_LABEL_MAP
    from sklearn.metrics import accuracy_score, classification_report

    print("=" * 65)
    print("  AquaVision Production Model Evaluation")
    print("=" * 65)

    
    print("\n[1/3] Generating test dataset (seed=99)...")
    test_df = generate_synthetic_data(n_samples=3000, seed=99)
    test_df = test_df.sort_values("timestamp")

    print(f"   Test set size: {len(test_df)}")
    print(f"   Label distribution: {test_df['label'].value_counts().sort_index().to_dict()}")

   
    print("\n[2/3] Loading Production Hybrid Model (v2)...")
    model = HybridModel()
    if not model.load():
        print("   FAILED: No trained v2 model found. Run 'python model/train.py' first.")
        return

    
    pipeline = FeaturePipeline()
    _ = pipeline.transform(test_df)

   
    print("\n[3/3] Running streaming predictions...")
    y_true = []
    y_pred = []
    confidence_scores = []

    LABEL_NAMES = {v: k for k, v in LABEL_MAP.items()}

    for i in range(len(test_df)):
        row_dict = test_df.iloc[i].to_dict()
        true_label = row_dict["label"]

        try:
            result = model.predict(row_dict)
            pred_label = result["final_classification"]

            y_true.append(true_label)
            y_pred.append(LABEL_MAP.get(pred_label, 0))
            confidence_scores.append(result["confidence"])

            if i < 500 and true_label != 0 and (i % 100 == 0):
                print(f"   Sample {i:4d} | True: {LABEL_NAMES[true_label]:13s} | Pred: {pred_label:13s} | Conf: {result['confidence']:.2f}")

        except Exception as e:
            if i == 0:
                print(f"   Error during streaming prediction: {e}")
            continue

    y_true = np.array(y_true)
    y_pred = np.array(y_pred)

    
    print("\n" + "=" * 65)
    print("  FINAL PRODUCTION RESULTS")
    print("=" * 65)

    unique, counts = np.unique(y_pred, return_counts=True)
    dist = dict(zip([LABEL_NAMES[u] for u in unique], counts))
    print(f"\nPrediction Distribution: {dist}")

    accuracy = accuracy_score(y_true, y_pred)
    print(f"Overall Accuracy: {accuracy:.4f}")

    print(f"\n{'-' * 65}")
    print("  Detailed Classification Report")
    print(f"{'-' * 65}")
    target_names = [LABEL_NAMES[i] for i in sorted(LABEL_NAMES.keys())]
    print(classification_report(y_true, y_pred, target_names=target_names, digits=4, zero_division=0))

   
    report = classification_report(y_true, y_pred, target_names=target_names, output_dict=True, zero_division=0)

    targets = {
        "Leak": 0.6,
        "Contamination": 0.7,
        "Theft": 0.4
    }

    print(f"{'-' * 65}")
    print("  Target Verification")
    print(f"{'-' * 65}")
    all_passed = True
    for cls, target in targets.items():
        recall = report.get(cls, {}).get("recall", 0)
        status = "PASSED" if recall >= target else "FAILED"
        print(f"   {cls:15s} | Target Recall: >{target:.1f} | Actual: {recall:.4f} | {status}")
        if recall < target:
            all_passed = False

  
    pred_leaks = (y_pred == LABEL_MAP["Leak"])
    if pred_leaks.sum() > 0:
        false_leaks = ((y_pred == LABEL_MAP["Leak"]) & (y_true == LABEL_MAP["Normal"])).sum()
        fl_rate = false_leaks / pred_leaks.sum()
        print(f"\n   False Leak Alerts: {false_leaks} (Rate: {fl_rate:.2%})")
        if fl_rate < 0.15:
            print("   - Leak FP Target (<15%): PASSED")

    
    if (y_pred != 0).sum() == 0:
        print("\n   [CRITICAL] Model predicted ONLY 'Normal'. Evaluation failed.")
    elif all_passed:
        print("\n   [SUCCESS] All production targets met!")

    print(f"\n{'=' * 65}")
    print("  Evaluation Complete")
    print(f"{'=' * 65}")


if __name__ == "__main__":
    evaluate()
