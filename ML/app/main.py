from fastapi import FastAPI
from pydantic import BaseModel
import joblib
import numpy as np

app = FastAPI()

model = joblib.load("model.pkl")


class SensorData(BaseModel):
    sensor_id: str
    timestamp: str
    flow: float
    pressure: float
    ph: float

def contamination_risk(pressure, ph):
    return pressure < 0 or ph < 6 or ph > 8.5

def get_risk_level(anomaly, contamination):
    if contamination:
        return "HIGH"
    elif anomaly:
        return "MEDIUM"
    return "LOW"

def get_action(risk):
    if risk == "HIGH":
        return "SHUTDOWN_PIPELINE"
    elif risk == "MEDIUM":
        return "INSPECT_PIPE"
    return "NO_ACTION"


@app.post("/predict")
def predict(data: SensorData):
    X = np.array([[data.flow, data.pressure, data.ph]])

    prediction = model.predict(X)[0]
    score = model.decision_function(X)[0]

    anomaly = True if prediction == -1 else False
    confidence = float(min(1.0, abs(score)))

    contamination = contamination_risk(data.pressure, data.ph)
    risk = get_risk_level(anomaly, contamination)
    action = get_action(risk)

    return {
        "sensor_id": data.sensor_id,
        "timestamp": data.timestamp,
        "anomaly": anomaly,
        "anomaly_score": float(score),
        "confidence": confidence,
        "contamination_risk": contamination,
        "risk_level": risk,
        "recommended_action": action
    }
