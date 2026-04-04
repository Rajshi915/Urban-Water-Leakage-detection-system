"""
Ensemble Prediction Engine for AquaVision
Combines predictions from:
1. Isolation Forest — fast anomaly detection
2. LSTM Autoencoder — temporal pattern anomaly
3. GNN Detector — spatial leak localization

Each model can run independently. Ensemble gives best results.
"""

import os
import numpy as np
import pandas as pd
import joblib

from config import MODEL_PKL, SCALER_PKL, FEATURE_LIST_PKL, LSTM_MODEL_PATH, GNN_MODEL_PATH

DEFAULT_FEATURES = ["flow", "pressure", "pressure_drop", "flow_change", "flow_pressure_ratio"]

# ─── Lazy-loaded models ────────────────────────────────
_if_model = None
_if_scaler = None
_if_features = None
_lstm_model = None
_lstm_seq_len = None
_gnn_model = None
_hybrid_model = None


def _load_isolation_forest():
    """Load classic Isolation Forest (Base Anomaly)."""
    global _if_model, _if_scaler, _if_features

    if not os.path.exists(MODEL_PKL):
        print(f"Warning: Isolation Forest model not found at {MODEL_PKL}.")
        return False

    try:
        _if_model = joblib.load(MODEL_PKL)
        _if_scaler = joblib.load(SCALER_PKL)
        _if_features = joblib.load(FEATURE_LIST_PKL) if os.path.exists(FEATURE_LIST_PKL) else DEFAULT_FEATURES
        return True
    except Exception as e:
        print(f"Error loading Isolation Forest: {e}")
        return False


def _load_hybrid():
    """Load Hybrid ML + Rules Classifier."""
    global _hybrid_model
    try:
        from model.hybrid_model import HybridModel
        _hybrid_model = HybridModel()
        _hybrid_model._load_models()
        return _hybrid_model.is_trained
    except Exception as e:
        print(f"Hybrid model load failed: {e}")
        return False

def _predict_if_direct(data: dict) -> tuple:
    """Internal Isolation Forest fallback."""
    global _if_model, _if_scaler, _if_features
    if _if_model is None:
        if not _load_isolation_forest():
            return 1, 0.0

    try:
        feature_values = [data.get(f, 0) for f in _if_features]
        features = np.array([feature_values])
        features_scaled = _if_scaler.transform(features)
        prediction = _if_model.predict(features_scaled)
        score = _if_model.decision_function(features_scaled)
        return prediction[0], score[0]
    except Exception:
        return 1, 0.0


def _load_lstm():
    """Load LSTM Autoencoder (Temporal)."""
    global _lstm_model, _lstm_seq_len


    if not os.path.exists(LSTM_MODEL_PATH):
        print(f"Warning: LSTM model not found at {LSTM_MODEL_PATH}. Temporal anomalies will be skipped.")
        return False

    try:
        from model.lstm_autoencoder import load_lstm_model
        _lstm_model, _lstm_seq_len = load_lstm_model()
        return True
    except Exception as e:
        print(f"LSTM load failed: {e}")
        return False


def _load_gnn():
    global _gnn_model

    if not os.path.exists(GNN_MODEL_PATH):
        print(f"Warning: GNN model not found at {GNN_MODEL_PATH}. Spatial localization will be skipped.")
        return False

    try:
        from model.gnn_detector import load_gnn_model
        _gnn_model = load_gnn_model()
        return True
    except Exception as e:
        print(f"GNN load failed: {e}")
        return False


def predict_leak(data: dict) -> dict:
    """
    Primary prediction function (hybrid-first).
    Returns the full hybrid model output dictionary.
    """
    global _hybrid_model

    if _hybrid_model is None:
        if not _load_hybrid():
            # Fallback to IF direct (convert to dict format)
            status, score = _predict_if_direct(data)
            return {
                "final_classification": "Normal" if status == 1 else "Anomaly",
                "anomaly_score": float(score),
                "is_anomaly": status == -1,
                "confidence": 0.5
            }

    try:
        df = pd.DataFrame([data])
        return _hybrid_model.predict(df)
    except Exception as e:
        print(f"Hybrid prediction failed: {e}")
        status, score = _predict_if_direct(data)
        return {
            "final_classification": "Normal" if status == 1 else "Anomaly",
            "anomaly_score": float(score),
            "is_anomaly": status == -1,
            "confidence": 0.5
        }


def predict_ensemble(data: dict, pressure_history: list = None, graph_data: dict = None) -> dict:
    """
    Full ensemble prediction using all available models.
    
    Args:
        data: current sensor reading (flow, pressure, etc.)
        pressure_history: list of recent pressure readings for LSTM (optional)
        graph_data: dict with node_features, edge_index, node_names for GNN (optional)
    
    Returns dict with:
        - anomaly: bool
        - confidence: float (0-1)
        - models_used: list of model names
        - isolation_forest: {prediction, score}
        - lstm: {reconstruction_error, is_anomaly} (if available)
        - gnn: {leak_locations} (if available)
    """
    result = {
        "anomaly": False,
        "confidence": 0.0,
        "models_used": [],
        "details": {},
    }

    scores = []

    # ─── 1. Hybrid/Isolation Forest ───────────────────
    try:
        hybrid_out = predict_leak(data)
        is_anomaly = hybrid_out["is_anomaly"]
        score = hybrid_out.get("anomaly_score", 0.0)

        # Normalize score to 0-1
        norm_score = max(0, min(1, 0.5 - score))

        result["details"]["hybrid"] = hybrid_out
        result["models_used"].append("hybrid_ensemble")
        scores.append(norm_score)
        
        # Pull up critical health metrics to top-level for API convenience
        result["health_metrics"] = {
            "health_score": hybrid_out.get("health_score", 100),
            "failure_probability": hybrid_out.get("failure_probability", 0),
            "risk_level": hybrid_out.get("risk_level", "LOW"),
            "estimated_failure_time": hybrid_out.get("estimated_failure_time", "Stable"),
            "reasons": hybrid_out.get("risk_reasons", [])
        }
    except Exception as e:
        result["details"]["hybrid"] = {"error": str(e)}

    # ─── 2. LSTM Autoencoder ───────────────────────────
    if pressure_history and len(pressure_history) > 5:
        try:
            global _lstm_model
            if _lstm_model is None:
                _load_lstm()

            if _lstm_model is not None:
                import torch
                from model.lstm_autoencoder import compute_reconstruction_error, create_sequences

                history_array = np.array(pressure_history, dtype=np.float32)
                if len(history_array.shape) == 1:
                    history_array = history_array.reshape(-1, 1)

                seq_len = min(_lstm_seq_len, len(history_array))
                sequences = create_sequences(history_array, seq_len)

                if len(sequences) > 0:
                    tensor_seqs = torch.FloatTensor(sequences)
                    errors = compute_reconstruction_error(_lstm_model, tensor_seqs)
                    max_error = float(errors.max())

                    # Threshold: anomaly if error > 2x mean
                    mean_error = float(errors.mean())
                    lstm_anomaly = max_error > 2 * mean_error if mean_error > 0 else False
                    lstm_score = min(1.0, max_error / (2 * mean_error + 1e-8))

                    result["details"]["lstm"] = {
                        "reconstruction_error": round(max_error, 6),
                        "mean_error": round(mean_error, 6),
                        "is_anomaly": lstm_anomaly,
                        "anomaly_probability": round(float(lstm_score), 4),
                    }
                    result["models_used"].append("lstm")
                    scores.append(lstm_score)
        except Exception as e:
            result["details"]["lstm"] = {"error": str(e)}

    # ─── 3. GNN Leak Detector ──────────────────────────
    if graph_data:
        try:
            global _gnn_model
            if _gnn_model is None:
                _load_gnn()

            if _gnn_model is not None:
                from model.gnn_detector import predict_leak_locations

                locations = predict_leak_locations(
                    _gnn_model,
                    graph_data["node_features"],
                    graph_data["edge_index"],
                    graph_data["node_names"],
                )

                top_locations = locations[:5]
                max_prob = top_locations[0]["leak_probability"] if top_locations else 0

                result["details"]["gnn"] = {
                    "top_leak_locations": top_locations,
                    "max_probability": round(float(max_prob), 4),
                }
                result["models_used"].append("gnn")
                scores.append(max_prob)
        except Exception as e:
            result["details"]["gnn"] = {"error": str(e)}

    # ─── Ensemble Decision ─────────────────────────────
    if scores:
        avg_score = sum(scores) / len(scores)
        result["confidence"] = round(avg_score, 4)
        result["anomaly"] = avg_score > 0.5
    else:
        result["confidence"] = 0.0
        result["anomaly"] = False

    return result