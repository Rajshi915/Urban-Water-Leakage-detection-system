@echo off
echo =======================================================
echo 🚀 Launching AquaVision Complete Architecture...
echo =======================================================

echo [1/4] Starting Machine Learning API (Port 8001)...
start "AquaVision ML API" cmd /k "cd ML && .\venv\Scripts\activate && uvicorn api.main:app --host 0.0.0.0 --port 8001"

timeout /t 3 /nobreak > NUL

echo [2/4] Starting Flask Data Backend (Port 5000)...
start "AquaVision Backend" cmd /k "cd Backend && python app.py"

timeout /t 2 /nobreak > NUL

echo [3/4] Starting SCADA Data Simulator...
start "AquaVision DB Simulator" cmd /k "cd Backend && python simulator.py"

timeout /t 2 /nobreak > NUL

echo [4/4] Starting React Frontend Dashboard (Port 5173)...
start "AquaVision React UI" cmd /k "cd Frontend && npm run dev"

echo.
echo ✅ All systems launched simultaneously! 
echo ✅ 4 terminal windows should now be running in the background.
echo ✅ Dashboard is available at: http://localhost:5173/
echo =======================================================
