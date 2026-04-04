"""
AquaVision Configuration
Centralized settings for all modules.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# ─── API Keys ───────────────────────────────────────────
OPENWEATHER_API_KEY = os.getenv("OPENWEATHER_API_KEY", "YOUR_API_KEY")
EARTHENGINE_PROJECT = os.getenv("EARTHENGINE_PROJECT", "")

# ─── Default Location (Bhopal, MP) ─────────────────────
DEFAULT_LAT = 23.2599
DEFAULT_LON = 77.4126

# ─── File Paths ─────────────────────────────────────────
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
RAW_DATA_DIR = os.path.join(DATA_DIR, "raw")
PROCESSED_DATA_DIR = os.path.join(DATA_DIR, "processed")
MODEL_DIR = os.path.join(BASE_DIR, "model")
NETWORK_DIR = os.path.join(BASE_DIR, "network")

REALTIME_CSV = os.path.join(RAW_DATA_DIR, "realtime_readings.csv")
TRAINING_CSV = os.path.join(PROCESSED_DATA_DIR, "training_data.csv")
MODEL_PKL = os.path.join(MODEL_DIR, "aquavision_model.pkl")
SCALER_PKL = os.path.join(MODEL_DIR, "scaler.pkl")
FEATURE_LIST_PKL = os.path.join(MODEL_DIR, "feature_list.pkl")
LSTM_MODEL_PATH = os.path.join(MODEL_DIR, "lstm_autoencoder.pt")
GNN_MODEL_PATH = os.path.join(MODEL_DIR, "gnn_detector.pt")

# ─── Model Hyperparameters ──────────────────────────────
# Isolation Forest
IF_N_ESTIMATORS = 200
IF_CONTAMINATION = 0.03
IF_RANDOM_STATE = 42

# LSTM Autoencoder
LSTM_HIDDEN_DIM = 64
LSTM_NUM_LAYERS = 2
LSTM_SEQUENCE_LEN = 20
LSTM_EPOCHS = 50
LSTM_LEARNING_RATE = 1e-3
LSTM_BATCH_SIZE = 32

# GNN Detector
GNN_HIDDEN_DIM = 32
GNN_EPOCHS = 100
GNN_LEARNING_RATE = 1e-3

# ─── Water Network ─────────────────────────────────────
SIMULATION_DURATION_HRS = 48
HYDRAULIC_TIMESTEP_SEC = 3600  # 1 hour
NUM_LEAK_SCENARIOS = 50
LEAK_AREA_RANGE = (0.001, 0.05)  # m^2

# ─── Decision Engine ───────────────────────────────────
CONFIDENCE_THRESHOLD_HIGH = 0.85
CONFIDENCE_THRESHOLD_MEDIUM = 0.60
ESTIMATED_WATER_COST_PER_M3 = 1.50  # USD

# ─── Alert Levels ──────────────────────────────────────
ALERT_LEVELS = {
    "INFO": {"priority": 0, "color": "blue"},
    "WARNING": {"priority": 1, "color": "yellow"},
    "CRITICAL": {"priority": 2, "color": "orange"},
    "EMERGENCY": {"priority": 3, "color": "red"},
}

# ─── ML Label Mapping ─────────────────────────────────
LABEL_MAP = {
    "Normal": 0,
    "Leak": 1,
    "Theft": 2,
    "Contamination": 3
}

INV_LABEL_MAP = {v: k for k, v in LABEL_MAP.items()}
