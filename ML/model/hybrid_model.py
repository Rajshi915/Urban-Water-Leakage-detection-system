import os
import joblib
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest, RandomForestClassifier
from sklearn.preprocessing import StandardScaler
from typing import Dict, Tuple, Optional

from features.feature_pipeline import FeatureBuffer
from config import LABEL_MAP, INV_LABEL_MAP, MODEL_DIR
from model.predictive_model import PredictiveModel

# Model Paths (v2)
RF_MODEL_V2 = os.path.join(MODEL_DIR, "random_forest_v2.pkl")
ISO_MODEL_V2 = os.path.join(MODEL_DIR, "iso_forest_v2.pkl")
SCALER_MODEL_V2 = os.path.join(MODEL_DIR, "hybrid_scaler_v2.pkl")
FEATURES_PKL_V2 = os.path.join(MODEL_DIR, "feature_names_v2.pkl")
PREDICTIVE_MODEL_PKL = os.path.join(MODEL_DIR, "predictive_model.pkl")

class HybridModel:
    def __init__(self):
        self.iforest = None
        self.rf_classifier = None
        self.scaler = None
        self.predictive_model = PredictiveModel()
        self.feature_names = []
        self.buffer = FeatureBuffer(size=10)
        self.is_trained = False

    def predict(self, raw_data: Dict) -> Dict:
        """Full Prediction Pipeline: SCADA -> Features -> Anomaly -> Classify -> Predicting Failure."""
        if not self.is_trained:
            if not self._load_models():
                return {"error": "Models not trained/loaded"}

        # 1. Feature Engineering (Rolling Buffer)
        processed_df = self.buffer.update(raw_data)
        
        # 2. Anomaly Detection (Isolation Forest)
        # Scaler and IF were fit on base features (excluding anomaly_flag)
        base_features = [f for f in self.feature_names if f != "anomaly_flag"]
        X_basic = processed_df[base_features]
        X_scaled = self.scaler.transform(X_basic)

        iforest_score = self.iforest.decision_function(X_scaled)
        is_anomaly_if = self.iforest.predict(X_scaled)[0] == -1

        # 3. Classification (Random Forest)
        X_rf = X_basic.copy()
        X_rf["anomaly_flag"] = int(is_anomaly_if)
        X_rf = X_rf[self.feature_names] # Ensure correct order

        rf_proba = self.rf_classifier.predict_proba(X_rf)
        rf_label = self.rf_classifier.predict(X_rf)[0]
        
        ml_classification = INV_LABEL_MAP.get(rf_label, "Normal")
        confidence = float(np.max(rf_proba))

        # 4. Rule-Based Layer
        rule_classification = self._apply_rules(processed_df.iloc[0])

        # 5. Hybrid Decision Logic
        final_classification = self._combine_decisions(
            is_anomaly_if, ml_classification, rule_classification, iforest_score[0], confidence
        )

        # 6. Predictive Layer (Failure Risk)
        pred_result = self.predictive_model.predict(X_rf)
        failure_prob = pred_result["failure_probability"]
        health_score = pred_result["health_score"]
        
        # Advanced Rule Boost for Risk
        reasons = []
        if iforest_score[0] < -0.2:
            failure_prob += 0.1
            reasons.append("Anomaly score elevation detected")
            
        soil = processed_df.iloc[0].get("soil_moisture", 0)
        rain = processed_df.iloc[0].get("rain_last_hour", 0)
        if soil > -10 and rain < 5:
            failure_prob += 0.15
            reasons.append("High soil moisture without recent rainfall")
            
        trend = processed_df.iloc[0].get("pressure_trend", 0)
        if trend < -2.0:
            failure_prob += 0.1
            reasons.append("Significant negative pressure trend")
            
        # ETA and Risk Level
        failure_prob = min(failure_prob, 1.0)
        health_score = np.clip(100 - (failure_prob * 100), 0, 100)
        
        if failure_prob > 0.8:
            eta, risk = "6 hours", "CRITICAL"
        elif failure_prob > 0.6:
            eta, risk = "12 hours", "HIGH"
        elif failure_prob > 0.4:
            eta, risk = "24 hours", "MEDIUM"
        else:
            eta, risk = "Safe/Stable", "LOW"

        return {
            "is_anomaly": final_classification != "Normal",
            "final_classification": final_classification,
            "ml_classification": ml_classification,
            "rule_classification": rule_classification,
            "anomaly_score": round(float(iforest_score[0]), 3),
            "confidence": round(confidence, 3),
            "health_score": round(float(health_score), 1),
            "failure_probability": round(float(failure_prob), 3),
            "risk_level": risk,
            "estimated_failure_time": eta,
            "risk_reasons": reasons,
            "rf_probabilities": {
                INV_LABEL_MAP[i]: float(p) for i, p in enumerate(rf_proba[0])
            }
        }

    def _apply_rules(self, row: pd.Series) -> str:
        """Domain-logic fallback for classification."""
        pressure_drop = row.get("pressure_drop_rate", 0)
        flow_spike = row.get("flow_spike_ratio", 1)
        soil_moisture = row.get("soil_moisture", -15)
        rain = row.get("rain_last_hour", 0)
        ph = row.get("ph", 7)
        turbidity = row.get("turbidity", 1)

        if ph < 6.5 or ph > 8.5 or turbidity > 5:
            return "Contamination"
        
        if pressure_drop < -5 and flow_spike > 1.2:
            if soil_moisture > -10 and rain < 5:
                return "Leak"
            return "Theft" if flow_spike > 1.5 else "Leak"
            
        return "Normal"

    def _combine_decisions(self, is_anomaly, ml_class, rule_class, score, confidence) -> str:
        """Fusion logic: ML + Rules."""
        if ml_class != "Normal" and rule_class != "Normal":
            return ml_class
        
        if confidence < 0.45:
            return rule_class if rule_class != "Normal" else "Normal"
            
        if confidence > 0.8:
            return ml_class
            
        return ml_class if is_anomaly else "Normal"

    def _load_models(self) -> bool:
        """Loads all model components (v2)."""
        try:
            if os.path.exists(RF_MODEL_V2):
                self.rf_classifier = joblib.load(RF_MODEL_V2)
                self.iforest = joblib.load(ISO_MODEL_V2)
                self.scaler = joblib.load(SCALER_MODEL_V2)
                self.feature_names = joblib.load(FEATURES_PKL_V2)
                
                if os.path.exists(PREDICTIVE_MODEL_PKL):
                    self.predictive_model.load(PREDICTIVE_MODEL_PKL)
                
                self.is_trained = True
                print("Production models (v2) and Predictive Layer loaded.")
                return True
            return False
        except Exception as e:
            print(f"Error loading models: {e}")
            return False

    def load(self):
        return self._load_models()
