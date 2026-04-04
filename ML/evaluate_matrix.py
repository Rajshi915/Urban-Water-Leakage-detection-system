import numpy as np
import pandas as pd
import joblib
from collections import Counter

from sklearn.metrics import (
    classification_report,
    confusion_matrix,
    accuracy_score,
    precision_recall_curve,
    auc
)

from features.feature_pipeline import FeaturePipeline
from model.hybrid_model import HybridModel
from model.predictive_model import PredictiveModel

# ================================
# CONFIG
# ================================
TEST_SIZE = 0.2  # last 20% as test
LABEL_MAP = {"Normal": 0, "Leak": 1, "Theft": 2, "Contamination": 3}
INV_LABEL_MAP = {v: k for k, v in LABEL_MAP.items()}


# ================================
# LOAD DATA
# ================================
def load_data(path):
    df = pd.read_csv(path)

    if "label" not in df.columns:
        raise ValueError("Dataset must contain 'label' column")

    return df


# ================================
# TIME SERIES SPLIT
# ================================
def split_data(df):
    split_idx = int(len(df) * (1 - TEST_SIZE))
    train = df.iloc[:split_idx]
    test = df.iloc[split_idx:]

    print(f"\nTrain size: {len(train)} | Test size: {len(test)}")
    return train, test


# ================================
# FEATURE PIPELINE
# ================================
def apply_features(df):
    fp = FeaturePipeline()
    df_feat = fp.transform(df)
    return df_feat


# ================================
# LOAD MODELS
# ================================
def load_models():
    hybrid = HybridModel()
    hybrid.load()  # assumes internal loading

    predictive = PredictiveModel()
    predictive.load("model/predictive_model.pkl")

    return hybrid, predictive


# ================================
# EVALUATION
# ================================
def evaluate(y_true, y_pred):
    print("\n================ CLASSIFICATION REPORT ================")
    print(classification_report(y_true, y_pred, target_names=LABEL_MAP.keys()))

    print("\n================ CONFUSION MATRIX ====================")
    cm = confusion_matrix(y_true, y_pred)
    print(cm)

    print("\n================ BASIC METRICS =======================")
    acc = accuracy_score(y_true, y_pred)
    print(f"Accuracy: {acc:.4f}")

    return cm


# ================================
# SANITY CHECKS (CRITICAL)
# ================================
def sanity_checks(y_pred):
    print("\n================ SANITY CHECKS =======================")
    counts = Counter(y_pred)
    print("Prediction Distribution:", counts)

    # Check model collapse
    if len(counts) == 1:
        print("❌ Model collapsed → predicting only ONE class")

    # Ensure anomalies exist
    assert (np.array(y_pred) != 0).sum() > 0, \
        "❌ Model predicts ONLY Normal (FAIL)"


# ================================
# RECALL CHECKS (YOUR KPI)
# ================================
def recall_targets(cm):
    print("\n================ RECALL TARGET CHECK =================")
    recalls = {}

    for i, label in INV_LABEL_MAP.items():
        tp = cm[i][i]
        fn = cm[i].sum() - tp
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0
        recalls[label] = recall
        print(f"{label} Recall: {recall:.3f}")

    # Targets
    assert recalls["Leak"] > 0.6, "❌ Leak recall too low"
    assert recalls["Contamination"] > 0.7, "❌ Contamination recall too low"
    assert recalls["Theft"] > 0.4, "❌ Theft recall too low"


# ================================
# PREDICTIVE MODEL CHECK
# ================================
def evaluate_predictive(predictive, X):
    print("\n================ PREDICTIVE MODEL ====================")
    preds = []

    for i in range(len(X)):
        out = predictive.predict(X.iloc[[i]])
        preds.append(out["failure_probability"])

    preds = np.array(preds)

    print(f"Failure Prob Mean: {preds.mean():.3f}")
    print(f"Failure Prob Std: {preds.std():.3f}")

    # Sanity: not constant
    assert preds.std() > 0, "❌ Predictive model outputs constant values"


# ================================
# MAIN
# ================================
def main():
    print("\n================ AquaVision Evaluation ================")

    # Load (Updated path back to 'data/processed' inside aquavision-ml context)
    df = load_data("data/processed/synthetic_training_data.csv")

    # Split
    train, test = split_data(df)

    # Extract labels before running feature pipeline
    y_test = list(test["label"].values)

    # Features
    test_feat = apply_features(test)

    # Extract
    if "label" in test_feat.columns:
        X_test = test_feat.drop(columns=["label"])
    else:
        X_test = test_feat
    
    y_test = np.array(y_test)

    # Load models
    hybrid, predictive = load_models()

    # Predict
    y_pred = []
    print("Starting Predictions...")
    for i in range(len(X_test)):
        result = hybrid.predict(X_test.iloc[[i]])
        y_pred.append(result["prediction"])

    y_pred = np.array(y_pred)

    # Evaluate
    cm = evaluate(y_test, y_pred)

    # Checks
    sanity_checks(y_pred)
    recall_targets(cm)
    evaluate_predictive(predictive, X_test)

    print("\n✅ Evaluation Passed. Model is behaving correctly.\n")


if __name__ == "__main__":
    main()
