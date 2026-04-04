import os
import sys
import uvicorn


root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)


if __name__ == "__main__":
    print("🛰️  Launching AquaVision API with mission control DASHBOARD...")
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=True)
