# 💧 AquaVision: AI-Powered Enterprise Smart Water Grid

![Hackathon](https://img.shields.io/badge/Hackathon-Hacksagon_2026-blue.svg)
![Python](https://img.shields.io/badge/Backend-Python_Flask-green.svg)
![Database](https://img.shields.io/badge/Database-Aiven_MySQL-orange.svg)
![AI](https://img.shields.io/badge/AI-Predictive_Maintenance-red.svg)

> **Stop the leaks before they surface. Prevent contamination before it reaches homes.**
> AquaVision is an end-to-end Industrial IoT (IIoT) and AI ecosystem designed for Municipal Corporations to eliminate water grid blind spots, save millions of liters of water, and prevent bio-hazards.

---

## 🚧 The Problem: Operating in the Dark
1. **Massive Wastage:** 30-40% of municipal drinking water is lost to underground leaks that take 48+ hours to surface and detect.
2. **The "Silent Killer" (Sewage Contamination):** When pipe pressure drops below zero (Vacuum), it sucks in surrounding sewage water through micro-cracks. The ground remains completely dry, hiding a massive public health hazard (Cholera/Typhoid) from authorities.

## 🚀 The Solution: AquaVision
AquaVision replaces the reactive "wait-for-the-road-to-break" approach with a proactive, data-driven pipeline. By combining simulated Edge IoT sensors, Cloud Computing, and Machine Learning, we provide a zero-latency monitoring and predictive maintenance dashboard.

### 🔥 Key Enterprise Features
* **⚠️ Negative Pressure Detection (Sewage Logic):** Instantly detects vacuum states (`Pressure < 0`). By cross-referencing this with sudden pH drops, the system identifies hidden sewage contamination even when the ground is dry.
* **🧠 Predictive Pipe Health (AI):** A pre-trained ML model (`.pkl`) analyzes pressure and flow rate fluctuations to calculate a "Pipe Health Score" (0-100%), predicting bursts 7 days before they happen.
* **💰 Business Impact Engine:** A real-time ROI calculator that converts "Water Saved (Liters)" into "Taxpayer Money Saved (₹)" based on response time differences.
* **⚡ Zero-Latency Alerts:** Automated, asynchronous SMTP email alerts dispatched to local authorities the millisecond an anomaly is verified.
* **🌐 Human-as-a-Sensor (HaaS):** An optional, scalable Citizen Grievance Portal for crowdsourced reporting in un-sensored zones.

---

## 🛠️ System Architecture & Tech Stack

* **Hardware Layer (MVP Simulated):** Python-based IoT simulator generating real-time telemetry (Pressure, Flow Rate, pH). *Production: ESP32/SIM800L Edge Nodes.*
* **Backend Gateway:** Python Flask REST API.
* **Cloud Database:** Aiven Cloud MySQL with connection pooling for time-series data handling.
* **AI Engine:** Scikit-Learn (Pickle Model) for heuristic and predictive anomaly classification.
* **Frontend Dashboard:** React.js (Short-polling) & Tailwind CSS.

---

## ⚙️ How to Run Locally (For Judges)

### 1. Prerequisites
* Python 3.10+
* Node.js & npm (for Frontend)

### 2. Backend Setup
```bash
# Clone the repository
git clone [https://github.com/yourusername/AquaVision.git](https://github.com/yourusername/AquaVision.git)
cd AquaVision/backend

# Create and activate virtual environment
python -m venv env
source env/Scripts/activate  # (For Windows)
# source env/bin/activate    # (For Mac/Linux)

# Install dependencies
pip install -r requirements.txt

# Start the Flask Server
python -m flask run
