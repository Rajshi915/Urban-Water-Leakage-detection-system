"""
Multi-Layer Verification Engine
Verifies anomalies using multiple data sources:
1. ML model predictions (Isolation Forest + LSTM + GNN)
2. Satellite soil moisture data
3. Weather/rainfall data
4. Hydraulic simulation residuals
"""

from typing import Dict, List, Optional


def verify_leak(
    anomaly: bool,
    soil_moisture: float = -15.0,
    rainfall: float = 0.0,
    confidence: float = 0.0,
    models_used: List[str] = None,
    gnn_locations: List[Dict] = None,
) -> str:
    """
    Multi-layer leak verification.
    
    Decision matrix:
    - High confidence + high moisture + no rain → LEAK_CONFIRMED
    - Anomaly + heavy rain → RAIN_EVENT (false positive)
    - Anomaly + moderate confidence → ANOMALY_UNCONFIRMED
    - Anomaly + GNN localization → LEAK_LOCALIZED
    - No anomaly → NORMAL
    """
    if not anomaly:
        return "NORMAL"

    # Multi-model consensus boosts confidence
    n_models = len(models_used) if models_used else 0

    # GNN localized the leak to a specific pipe
    if gnn_locations and len(gnn_locations) > 0:
        top_prob = gnn_locations[0].get("leak_probability", 0)
        if top_prob > 0.7 and soil_moisture > -10 and rainfall < 1:
            return "LEAK_LOCALIZED"

    # Satellite confirms wet ground + no rain → confirmed leak
    if soil_moisture > -10 and rainfall < 1:
        if confidence > 0.7 or n_models >= 2:
            return "LEAK_CONFIRMED"
        return "LEAK_PROBABLE"

    # Heavy rainfall could explain the anomaly
    if rainfall > 5:
        return "RAIN_EVENT"

    # Moderate rain — uncertain
    if rainfall > 1:
        return "WEATHER_RELATED"

    # Anomaly detected but not confirmed by external sources
    if confidence > 0.5:
        return "ANOMALY_DETECTED_UNCONFIRMED"

    return "MONITORING"


def get_verification_detail(
    anomaly: bool,
    soil_moisture: float,
    rainfall: float,
    confidence: float = 0.0,
    models_used: List[str] = None,
    gnn_locations: List[Dict] = None,
) -> Dict:
    """
    Returns detailed verification breakdown with reasoning.
    """
    status = verify_leak(
        anomaly, soil_moisture, rainfall,
        confidence, models_used, gnn_locations,
    )

    layers = []

    # Layer 1: ML Models
    ml_layer = {
        "layer": "ML Models",
        "status": "anomaly_detected" if anomaly else "normal",
        "confidence": confidence,
        "models": models_used or [],
    }
    layers.append(ml_layer)

    # Layer 2: Satellite
    moisture_status = "wet" if soil_moisture > -10 else "dry"
    sat_layer = {
        "layer": "Satellite (Sentinel-1)",
        "status": moisture_status,
        "soil_moisture_vv": soil_moisture,
        "supports_leak": moisture_status == "wet",
    }
    layers.append(sat_layer)

    # Layer 3: Weather
    weather_status = "dry" if rainfall < 1 else "rain" if rainfall < 5 else "heavy_rain"
    weather_layer = {
        "layer": "Weather (OpenWeatherMap)",
        "status": weather_status,
        "rainfall_mm": rainfall,
        "explains_anomaly": rainfall > 5,
    }
    layers.append(weather_layer)

    # Layer 4: Graph Localization
    if gnn_locations:
        gnn_layer = {
            "layer": "Graph Neural Network",
            "status": "localized" if gnn_locations[0].get("leak_probability", 0) > 0.5 else "uncertain",
            "top_location": gnn_locations[0] if gnn_locations else None,
        }
        layers.append(gnn_layer)

    return {
        "verdict": status,
        "anomaly_detected": anomaly,
        "verification_layers": layers,
        "reasoning": _get_reasoning(status),
    }


def _get_reasoning(status: str) -> str:
    """Human-readable explanation for the verdict."""
    reasons = {
        "LEAK_LOCALIZED": "ML models + satellite + GNN all confirm: leak detected and localized to specific pipe segment.",
        "LEAK_CONFIRMED": "Anomaly detected by ML models. Satellite shows wet ground with no rainfall — confirms real leak.",
        "LEAK_PROBABLE": "Anomaly detected. Ground conditions suggest leak but confidence is moderate. Recommend inspection.",
        "RAIN_EVENT": "Anomaly detected but heavy rainfall explains the reading. Likely a false positive.",
        "WEATHER_RELATED": "Anomaly may be weather-related. Continue monitoring after rain subsides.",
        "ANOMALY_DETECTED_UNCONFIRMED": "Models detect an anomaly but external data does not confirm a leak. Keep monitoring.",
        "MONITORING": "Low-confidence signal. Continue normal monitoring.",
        "NORMAL": "All readings within expected range. No anomaly detected.",
    }
    return reasons.get(status, "Unknown status")
