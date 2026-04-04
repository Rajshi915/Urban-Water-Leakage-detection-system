# 🚀 AquaVision: Final Hackathon Demo & API Guide

## 🎯 1-Line Pitch (Memorize This!)
> "AquaVision is a hybrid AI-powered smart water monitoring system that combines real-time IoT data, machine learning, and citizen feedback to detect leaks, theft, and contamination with high accuracy."

---

## 💻 API Testing Guide (Postman / cURL)

You can test the two main functions of your backend before the presentation to ensure everything is hooked up correctly. Make sure your ML Server is running on `port 8001`.

### 1. Test Prediction Engine
Run this to simulate a **LEAK** (High flow, low pressure):
```bash
curl -X POST http://localhost:8001/predict \
-H "Content-Type: application/json" \
-d '{
  "pressure": 15.5,
  "flow": 120.0,
  "ph": 7.2,
  "lat": 26.2494,
  "lon": 78.1738
}'
```
**Expected Output:**
```json
{
  "prediction": "Leak",
  "confidence": 0.89,
  "reason": ["Pressure dropped significantly", "Flow spiked"]
}
```

### 2. Test Citizen Feedback Loop
Show the judges how your AI adjusts to real-world input.
```bash
curl -X POST http://localhost:8001/feedback \
-H "Content-Type: application/json" \
-d '{
  "alert_id": "ALT-9921",
  "feedback": "No Leak"
}'
```

**Expected Output:**
```json
{
  "status": "success",
  "alert_id": "ALT-9921",
  "action_taken": "False positive registered. Adjusting pattern confidence (-40%).",
  "system_adapted": true,
  "message": "Feedback integrated. AI model is continuously learning."
}
```

---

## 🎤 Final Demo Script (Step-by-Step)

Follow this exact flow during your demo to wow the judges. 

### Step 1: The Normal Pipeline (The "Before" State)
* **Action:** Open your map dashboard. Show a stable zone (e.g., Zone B: Hostel Area).
* **Say:** *"Our system continuously processes real-time IoT metrics through a hybrid pipeline. Right now, flow and pressure are stable, and our Predictive Layer shows 98% pipe health. The system is operating normally."*

### Step 2: Triggering the Leak (The Anomaly)
* **Action:** Send the high-flow/low-pressure payload (via your simulator, UI, or Postman) to `Zone A`.
* **Say:** *"Now, let's look at what happens during a rupture. We simulate a sudden pressure drop and flow spike in Zone A. Our hybrid model (combining rules and Random Forest) catches this instantly."*
* **Action:** Point to the newly spawned Alert. 
* **Say:** *"Notice this alert. It didn't just say 'Anomaly' — it classified it specifically as a **Leak** with high confidence, and gives us the exact reasons why: 'Pressure dropped significantly'."*

### Step 3: The Golden Feature - Citizen Feedback Loop
* **Action:** Open the Citizen/Public Portal view, or trigger the `/feedback` endpoint in Postman. Submit **"No Leak"** for the alert.
* **Say:** *"But sensors can be wrong. Ground truth matters. A field engineer or citizen investigates and reports 'No Leak'. Watch our system react."*
* **Action:** Show the response from the API or the backend logs displaying the event written to `feedback_log.csv`. 
* **Say:** *"Our system logs this correction and immediately throttles its confidence for this specific anomaly pattern. **Our system learns from real-world corrections, reducing false positives over time.** This is true active learning."*

### Step 4: Closing Strong 
* **Action:** Go back to the main holistic dashboard showing `Money Saved` and `Water Saved`.
* **Say:** *"By bridging raw simulation, a hybrid Decision Engine, and a human-in-the-loop feedback mechanism, AquaVision doesn’t just predict failures — it adapts. Thank you."*
