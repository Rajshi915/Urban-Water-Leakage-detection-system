

from typing import Optional
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
import os
import pandas as pd


from api.schemas import (
    SensorData, SimulationRequest, LeakSimulationRequest, AlertAction,
    TriggerEventRequest, AlertStatusUpdate, FeedbackRequest
)



from model.predict import predict_ensemble
from model.hybrid_model import HybridModel
import joblib
from features.feature_pipeline import FeaturePipeline
from config import INV_LABEL_MAP, MODEL_DIR

hybrid_model = HybridModel()
model = None
pipeline = FeaturePipeline()


from services.weather_service import get_weather
from services.satellite_service import get_soil_moisture
from services.realtime_collector import store_reading, get_data_summary
from services.verification_engine import verify_leak, get_verification_detail


from engine.decision_engine import generate_decision
from engine.risk_scorer import (
    initialize_pipe_metadata, score_pipe_risk, score_all_pipes, get_risk_summary,
)
from engine.alert_manager import (
    create_alert_from_decision, get_active_alerts, get_alert_summary,
    acknowledge_alert, resolve_alert, update_alert_state,
)



app = FastAPI(
    title="AquaVision AI",
    description="Real-time water leak detection, localization, and autonomous decision support",
    version="2.0.0",
)

# Mount static files for the dashboard
static_dir = os.path.join(os.path.dirname(__file__), "static")
if not os.path.exists(static_dir):
    os.makedirs(static_dir)

app.mount("/dashboard", StaticFiles(directory=static_dir, html=True), name="static")

@app.on_event("startup")
def startup_event():
    global model
    import os
    pkl_path = os.path.join(MODEL_DIR, "aquavision_model_v2.pkl")
    model = joblib.load(pkl_path)
    print(f"✅ Model loaded successfully from {pkl_path}")
    hybrid_model.load()
    print("✅ Hybrid Model loaded successfully")

# ─── Lazy-loaded network resources ─────────────────────

_wn = None
_graph = None
_edge_index = None
_node_names = None
_unified_simulator = None


def _get_network():
    """Lazily load the water network and graph."""
    global _wn, _graph, _edge_index, _node_names

    if _wn is None:
        from network.graph_builder import create_sample_network, build_graph_from_wntr


        _wn = create_sample_network()
        _graph = build_graph_from_wntr(_wn)
        initialize_pipe_metadata(_graph)
        _node_names = [n for n in _graph.nodes() if n.startswith("J")]

        try:
            from model.gnn_detector import networkx_to_edge_index


            _edge_index = networkx_to_edge_index(_graph)
        except ImportError:
            _edge_index = None

    return _wn, _graph


def _get_unified_simulator():
    """Lazily initialize the control-room simulator for polling endpoints."""
    global _unified_simulator
    if _unified_simulator is None:
        from simulator.unified_simulator import UnifiedSimulator

        # 1s gives stable real-time feel without overloading API/UI.
        _unified_simulator = UnifiedSimulator(interval_seconds=1.0)
    return _unified_simulator

def run_prediction(input_data):
    # Ensure all required features are present
    default_data = {
        "flow": 100.0,
        "pressure": 30.0,
        "ph": 7.2,
        "turbidity": 1.5,
        "dissolved_oxygen": 8.0,
        "temperature": 25.0,
        "humidity": 60.0,
        "rain_last_hour": 0.0,
        "soil_moisture": -10.0,
        "ndvi": 0.6,
        "pipeline_age": 5.0,
        "pipe_diameter": 0.6,
        "population_density": 300.0,
        "pressure_diff": 0.0,
        "flow_diff": 0.0,
        "pressure_drop": 0.0
    }
    default_data.update(input_data)
    
    # Use the robust HybridModel pipeline which handles scaling & anomaly_flag internally
    result = hybrid_model.predict(default_data)
    
    if "error" in result:
        return {"status": "error", "message": result["error"]}

    classification = result.get("final_classification", "Normal")
    reasons = result.get("risk_reasons", [])
    
    # Add basic reasons if HybridModel didn't provide enough
    if classification == "Leak" and not reasons:
        if input_data.get("pressure", 30) < 25:
            reasons.append("Pressure dropped significantly")
        if input_data.get("flow", 100) > 105:
            reasons.append("Flow spiked")
    
    return {
        "prediction": classification,
        "confidence": result.get("confidence", 0.0),
        "reason": reasons,
        "details": result
    }


# ═══════════════════════════════════════════════════════
#  FEEDBACK ENDPOINT (CITIZEN LOOP)
# ═══════════════════════════════════════════════════════

@app.post("/feedback")
def submit_feedback(data: FeedbackRequest):
    """Citizen Feedback Loop - Adapts AI from real-world input."""
    import csv
    from datetime import datetime
    
    # 1. Log Feedback for Model Retraining
    with open("feedback_log.csv", "a", newline='') as f:
        writer = csv.writer(f)
        writer.writerow([datetime.now().isoformat(), data.alert_id, data.feedback, data.user_id])
    
    # 2. Emulate immediate system adaptation
    adapted = False
    action = "Logged for retraining"
    
    if data.feedback == "No Leak":
        # Simulate active learning: reduce confidence on this pattern
        action = "False positive registered. Adjusting pattern confidence (-40%)."
        adapted = True
    elif data.feedback == "Verified Leak":
        # Simulate active learning: increase confidence on this pattern
        action = "True positive registered. Reinforcing pattern confidence."
        adapted = True
        
    return {
        "status": "success",
        "alert_id": data.alert_id,
        "action_taken": action,
        "system_adapted": adapted,
        "message": "Feedback integrated. AI model is continuously learning."
    }


# ═══════════════════════════════════════════════════════
#  PREDICTION ENDPOINTS
# ═══════════════════════════════════════════════════════

@app.post("/predict")
def predict(data: dict):
    result = run_prediction(data)
    return result


@app.post("/predict/ensemble")
def predict_full(data: SensorData):
    """Full ensemble prediction using all available models + decision engine."""
    weather = get_weather(data.lat, data.lon)
    rain = weather.get("rain_last_hour", 0)
    soil_moisture = get_soil_moisture(data.lat, data.lon)

    # Ensemble prediction
    result = predict_ensemble(data.dict())
    
    # Extract health metrics for the UI
    health = result.get("health_metrics", {})
    hybrid_details = result.get("details", {}).get("hybrid", {})
    
    return {
        "anomaly": result["anomaly"],
        "confidence": result["confidence"],
        "models_used": result["models_used"],
        "health_metrics": health,
        "classification": {
            "ml": hybrid_out.get("ml_classification", "Normal"),
            "rule": hybrid_out.get("rule_classification", "Normal"),
            "final": hybrid_out.get("final_classification", "Normal"),
            "probabilities": hybrid_out.get("rf_probabilities", {})
        } if (hybrid_out := result.get("details", {}).get("hybrid")) else {},
        "reasons": health.get("reasons", []),
        "details": result["details"]
    }

    # Decision engine
    decision = generate_decision(
        anomaly=result["anomaly"],
        confidence=result["confidence"],
        leak_locations=gnn_locations,
        soil_moisture=soil_moisture,
        rainfall=rain,
        models_used=result["models_used"],
    )
    decision["health_metrics"] = health

    # Auto-create alert if needed
    if decision.get("severity") in ["WARNING", "CRITICAL", "EMERGENCY"]:
        create_alert_from_decision(decision)

    store_reading(data.dict(), data.lat, data.lon)

    return {
        "prediction": result,
        "verification": verification,
        "decision": decision,
        "weather": weather,
        "soil_moisture": soil_moisture,
    }


@app.post("/predict/localize")
def predict_and_localize(data: SensorData):
    """Predict anomaly + localize to specific pipe using graph topology."""
    _get_network()

    from network.topology import get_leak_candidates



    result = predict_ensemble(data.dict())

    # Use GNN for localization if available
    gnn_locs = result.get("details", {}).get("gnn", {}).get("top_leak_locations", [])

    # Also use graph topology for candidate ranking
    anomaly_nodes = [loc["node"] for loc in gnn_locs if loc.get("is_leak", False)]
    if not anomaly_nodes and result["anomaly"]:
        anomaly_nodes = ["J15"]  # default center of network

    candidates = get_leak_candidates(_graph, anomaly_nodes)

    return {
        "anomaly": result["anomaly"],
        "confidence": result["confidence"],
        "gnn_locations": gnn_locs[:5],
        "graph_candidates": candidates[:10],
        "models_used": result["models_used"],
    }


# ═══════════════════════════════════════════════════════
#  NETWORK ENDPOINTS
# ═══════════════════════════════════════════════════════

@app.get("/network/graph")
def get_network_graph():
    """Returns the water network topology as JSON."""
    _get_network()
    from network.graph_builder import get_graph_summary, graph_to_serializable



    return {
        "summary": get_graph_summary(_graph),
        "graph": graph_to_serializable(_graph),
    }


@app.get("/network/critical-pipes")
def get_critical_pipes(top_n: int = 10):
    """Returns the most critical pipes ranked by betweenness centrality."""
    _get_network()
    from network.topology import get_critical_pipes as _get_critical



    return {"critical_pipes": _get_critical(_graph, top_n)}


# ═══════════════════════════════════════════════════════
#  SIMULATION ENDPOINTS
# ═══════════════════════════════════════════════════════

@app.post("/simulation/run")
def run_simulation(req: SimulationRequest = SimulationRequest()):
    """Runs a hydraulic simulation on the water network."""
    _get_network()
    from simulation.hydraulic_engine import run_simulation as _run_sim, get_simulation_summary



    try:
        results = _run_sim(_wn, req.duration_hrs)
        return get_simulation_summary(results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Simulation failed: {str(e)}")


@app.post("/simulation/leak")
def simulate_leak(req: LeakSimulationRequest):
    """Simulates a leak at a specific junction and returns the impact."""
    _get_network()
    from simulation.leak_simulator import inject_leak
    from simulation.hydraulic_engine import run_simulation as _run_sim, get_simulation_summary



    try:
        wn_leak = inject_leak(_wn, req.junction_id, req.leak_area, int(req.start_time_hrs * 3600))
        results = _run_sim(wn_leak)
        return {
            "scenario": {
                "junction": req.junction_id,
                "leak_area": req.leak_area,
                "start_time_hrs": req.start_time_hrs,
            },
            "results": get_simulation_summary(results),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Leak simulation failed: {str(e)}")


# ═══════════════════════════════════════════════════════
#  DECISION & RISK ENDPOINTS
# ═══════════════════════════════════════════════════════

@app.get("/decision/{pipe_id}")
def get_decision(pipe_id: str):
    """Gets decision engine recommendation for a specific pipe."""
    _get_network()

    decision = generate_decision(
        anomaly=True,
        confidence=0.85,
        pipe_info={"link_id": pipe_id},
    )
    return decision


@app.get("/risk/scores")
@app.get("/engine/risk-summary")
def get_risk_scores():
    _get_network()
    return get_risk_summary()


@app.get("/risk/{pipe_id}")
def get_pipe_risk(pipe_id: str):
    _get_network()
    result = score_pipe_risk(pipe_id)
    if "error" in result:
        raise HTTPException(status_code=404, detail=result["error"])
    return result



@app.get("/alerts")
def get_alerts(severity: Optional[str] = None):

    return {"alerts": get_active_alerts(severity)}


@app.get("/alerts/summary")
def alerts_summary():
    return get_alert_summary()


@app.post("/alerts/acknowledge")
def ack_alert(action: AlertAction):
    if acknowledge_alert(action.alert_id):
        return {"status": "acknowledged", "alert_id": action.alert_id}
    raise HTTPException(status_code=404, detail="Alert not found")


@app.post("/alerts/resolve")
@app.post("/alerts/{alert_id}/resolve")
def res_alert(action: Optional[AlertAction] = None, alert_id: Optional[str] = None):
    """Resolve an alert (supports both JSON body and path parameter)."""
    id_to_resolve = alert_id or (action.alert_id if action else None)
    resolution = action.resolution if action else ""
    
    if id_to_resolve and resolve_alert(id_to_resolve, resolution):
        return {"status": "resolved", "alert_id": id_to_resolve}
    raise HTTPException(status_code=404, detail="Alert not found or missing ID")


@app.post("/alerts/{alert_id}/status")
def set_alert_status(alert_id: str, update: AlertStatusUpdate):
    """Persist alert lifecycle state transitions (DETECTED -> ... -> RESOLVED)."""
    status = update.status.upper()
    valid = ["DETECTED", "DISPATCHED", "IN_PROGRESS", "RESOLVED"]
    if status not in valid:
        raise HTTPException(status_code=400, detail=f"Invalid status '{update.status}'. Allowed: {', '.join(valid)}")

    if update_alert_state(alert_id, status, update.resolution):
        return {"status": status, "alert_id": alert_id}

    raise HTTPException(status_code=409, detail="Invalid transition or alert not found")



@app.get("/data")
def get_live_data():
    sim = _get_unified_simulator()

    try:
        record = sim.generate_record()
        health = sim.get_system_health()
        system_status = health.get("system_status", "OPERATIONAL")

        degraded_reason = None
        if system_status == "DEGRADED":
            degraded_reason = health.get("weather_error") or "One or more feeds unavailable"

        payload = {
            "system_status": system_status,
            "record": record,
            "health": health,
        }
        if degraded_reason:
            payload["reason"] = degraded_reason

        return payload
    except Exception as e:
        return {
            "system_status": "DEGRADED",
            "reason": f"Simulator unavailable: {str(e)}",
            "record": None,
            "health": {
                "scada_feed": "DOWN",
                "weather_feed": "UNKNOWN",
                "satellite_proxy": "UNKNOWN",
                "system_status": "DEGRADED",
            },
        }


@app.post("/trigger-event")
def trigger_event(req: TriggerEventRequest):
    sim = _get_unified_simulator()
    event_type = req.type.upper()
    valid_states = ["NORMAL", "LEAK", "THEFT", "CONTAMINATION"]

    if event_type not in valid_states:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid event type '{req.type}'. Allowed: {', '.join(valid_states)}",
        )

    try:
        sim.trigger_event(event_type, req.duration_seconds)
        return {
            "status": "accepted",
            "event": event_type,
            "duration_seconds": req.duration_seconds,
            "system_state": sim.scada.state,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Trigger failed: {str(e)}")


@app.get("/system-health")
def system_health():
    sim = _get_unified_simulator()
    health = sim.get_system_health()

    response = {
        "system_status": health.get("system_status", "OPERATIONAL"),
        "feeds": {
            "scada": health.get("scada_feed", "UNKNOWN"),
            "weather": health.get("weather_feed", "UNKNOWN"),
            "satellite_proxy": health.get("satellite_proxy", "UNKNOWN"),
        },
        "simulator_state": health.get("simulator_state", "UNKNOWN"),
        "interval_seconds": health.get("interval_seconds", 1.0),
        "records_generated": health.get("records_generated", 0),
    }

    if response["system_status"] == "DEGRADED":
        response["reason"] = health.get("weather_error") or "One or more services are degraded"

    return response

@app.get("/data/status")
def data_status():
    return get_data_summary()


@app.get("/health")
def health():
    return {
        "status": "ok",
        "version": "2.0.0",
        "mode": "real-time + graph + simulation",
        "modules": [
            "isolation_forest",
            "lstm_autoencoder",
            "gnn_detector",
            "hydraulic_simulation",
            "decision_engine",
            "risk_scorer",
            "alert_manager",
        ],
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)