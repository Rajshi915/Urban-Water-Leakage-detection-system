"""
Pydantic Schemas for AquaVision API
Request/response models for all endpoints.
"""

from pydantic import BaseModel, Field
from typing import List, Dict, Optional


# ─── Request Models ──────────────────────────────────

class SensorData(BaseModel):
    """Real-time sensor reading from SCADA system."""
    flow: float = Field(..., description="Flow rate (LPM)")
    pressure: float = Field(..., description="Pressure (PSI)")
    ph: float = Field(7.0, description="pH level")
    turbidity: float = Field(1.5, description="Turbidity (NTU)")
    dissolved_oxygen: Optional[float] = Field(8.0, description="Dissolved Oxygen (mg/L)")
    temperature: Optional[float] = Field(25.0, description="Temperature (°C)")
    humidity: Optional[float] = Field(60.0, description="Humidity (%)")
    lat: float = Field(23.2599, description="Latitude")
    lon: float = Field(77.4126, description="Longitude")
    timestamp: Optional[str] = Field(None, description="ISO timestamp")
    
    # Optional calculated features (can be provided by client or computed server-side)
    pressure_drop: float = Field(0, description="Pressure drop from previous reading")
    flow_change: float = Field(0, description="Flow change from previous reading")
    flow_pressure_ratio: float = Field(0, description="Flow/pressure ratio")


class SimulationRequest(BaseModel):
    """Request to run a hydraulic simulation."""
    duration_hrs: int = Field(48, description="Simulation duration in hours")


class LeakSimulationRequest(BaseModel):
    """Request to simulate a leak scenario."""
    junction_id: str = Field("J15", description="Junction where leak occurs")
    leak_area: float = Field(0.01, description="Leak area in m²")
    start_time_hrs: float = Field(2.0, description="Leak start time in hours")


class AlertAction(BaseModel):
    """Request to acknowledge or resolve an alert."""
    alert_id: str
    resolution: str = ""


class AlertStatusUpdate(BaseModel):
    """Request to update persisted alert lifecycle state."""
    status: str = Field(..., description="One of DETECTED, DISPATCHED, IN_PROGRESS, RESOLVED")
    resolution: str = Field("", description="Optional resolution notes when resolving")


class TriggerEventRequest(BaseModel):
    """Manual scenario trigger request for simulator control."""
    type: str = Field(..., description="Event type: LEAK, THEFT, CONTAMINATION, NORMAL")
    duration_seconds: int = Field(120, ge=5, le=3600, description="How long the event should remain active")

class FeedbackRequest(BaseModel):
    """Citizen feedback loop."""
    alert_id: str
    feedback: str = Field(..., description="E.g., 'No Leak', 'Verified Leak'")
    user_id: Optional[str] = "citizen_x"


# ─── Response Models ─────────────────────────────────

class PredictionResponse(BaseModel):
    """Detailed prediction response with health analytics."""
    anomaly: bool = Field(..., description="Whether an event was detected")
    anomaly_score: float = Field(..., description="Raw anomaly intensity (-0.5 to 0.5 typical)")
    status: str = Field(..., description="Final classification (Normal, Leak, etc.)")
    confidence: float = Field(..., description="ML classification confidence")
    health_score: float = Field(..., description="Pipe health score (0-100)")
    failure_probability: float = Field(..., description="Probability of imminent failure")
    risk_level: str = Field(..., description="Risk tier: LOW, MEDIUM, HIGH, CRITICAL")
    estimated_failure_time: str = Field(..., description="ETA for failure (e.g., '12 hours')")
    risk_reasons: List[str] = Field(default=[], description="Explainability: Why this risk level?")
    
    # Environmental context
    soil_moisture: float
    rain_last_hour: float
    temperature: float
    humidity: float


class EnsemblePredictionResponse(BaseModel):
    """Unified response from the complete predictive pipeline."""
    anomaly: bool
    confidence: float
    models_used: List[str]
    health_metrics: Dict = Field(..., description="Predictive layer details")
    classification: Dict = Field(..., description="ML and Rule details")
    reasons: List[str] = Field(default=[], description="Top risk factors")


class NetworkSummary(BaseModel):
    """Network graph summary."""
    total_nodes: int
    total_edges: int
    node_types: Dict[str, int]
    edge_types: Dict[str, int]
    is_connected: bool


class RiskScoreResponse(BaseModel):
    pipe_id: str
    risk_score: float
    risk_category: str
    failure_probability: float
    contributing_factors: Dict
    recommendation: str
