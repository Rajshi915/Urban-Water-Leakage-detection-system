# Running AquaVision-ML

This guide provides instructions on how to set up the environment and run the AquaVision-ML API.

## Prerequisites
- Python 3.8+
- [WNTR](https://wntr.readthedocs.io/) (for hydraulic simulations)

## Environment Setup

1. **Active the Virtual Environment**:
   If you have a `.venv` folder in the root, activate it:
   - **Windows (PowerShell)**:
     ```powershell
     .\.venv\Scripts\Activate.ps1
     ```
   - **Windows (CMD)**:
     ```cmd
     .venv\Scripts\activate.bat
     ```

2. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

## Running the API

The API is built with FastAPI. To run it, you should be in the `aquavision-ml` root directory.

### Option 1: Using Uvicorn (Recommended)
This is the standard way to run the API:
```bash
uvicorn api.main:app --reload
```
The `--reload` flag is useful for development as it restarts the server on code changes.

### Option 2: Using Python module execution
```bash
python -m api.main
```
This will run the server on `http://0.0.0.0:8000`.

## Testing the API

Once the server is running, you can access:
- **Interactive Documentation**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Health Check**: [http://localhost:8000/health](http://localhost:8000/health)

### Sample Prediction Request
You can test the `/predict` endpoint using `curl`:
```bash
curl -X POST "http://localhost:8000/predict" -H "Content-Type: application/json" -d "{\"flow\": 0.5, \"pressure\": 45.0, \"lat\": 23.25, \"lon\": 77.41}"
```
