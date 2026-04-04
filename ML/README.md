# AquaVision ML Service

This service provides a standardized prediction API for the backend team.

## API Contract

**Endpoint:** `POST /predict`  
**Content-Type:** `application/json`  
**Running URL:** (Deployed link or `http://localhost:8000/predict`)

### Input Format (STRICT)

```json
{
  "sensor_id": "pipe_101",
  "timestamp": "2026-03-17T14:00:00Z",
  "flow": 12.5,
  "pressure": 48.2,
  "ph": 7.1
}
```

**Rules:**
- `flow` → float (liters/sec)
- `pressure` → float (PSI, gauge pressure)
- `ph` → float (0–14)
- `timestamp` → ISO format ONLY
- `sensor_id` → string

### Output Format (CLEAN + JUDGE-READY)

```json
{
  "sensor_id": "pipe_101",
  "timestamp": "2026-03-17T14:00:00Z",
  "anomaly": true,
  "anomaly_score": -0.87,
  "confidence": 0.87,
  "contamination_risk": true,
  "risk_level": "HIGH",
  "recommended_action": "IMMEDIATE_INSPECTION"
}
```

## Running Locally

```bash
uvicorn app.main:app --reload
```

## Run Model + Dashboard (Windows PowerShell)

From the workspace root:

```powershell
Set-Location aquavision-ml
.\.venv\Scripts\Activate.ps1
python scripts/run_server.py
```

If activation is restricted, run the server directly with the venv Python:

```powershell
Set-Location aquavision-ml
c:/Users/91860/OneDrive/aquavision/.venv/Scripts/python.exe scripts/run_server.py
```

Access points:

- Model/API health: `http://127.0.0.1:8000/health`
- Dashboard UI: `http://127.0.0.1:8000/dashboard`

Quick check commands:

```powershell
Invoke-WebRequest -Uri "http://127.0.0.1:8000/health" -UseBasicParsing
Invoke-WebRequest -Uri "http://127.0.0.1:8000/dashboard" -UseBasicParsing
```
