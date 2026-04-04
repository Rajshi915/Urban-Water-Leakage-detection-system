from flask import Flask, jsonify, make_response, request
from flask_cors import CORS
import mysql.connector
import random
import smtplib
from email.message import EmailMessage
import csv
import io
import os

try:
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '.env'))
except ImportError:
    pass

app = Flask(__name__)
CORS(app)

# ==========================================
# 📧 EMAIL CONFIGURATION (Professional Alerts)
# ==========================================
SENDER_EMAIL = os.getenv('SENDER_EMAIL', 'rajshisuryawanshi5@gmail.com')
APP_PASSWORD = os.getenv('APP_PASSWORD', '')
RECEIVER_EMAIL = os.getenv('RECEIVER_EMAIL', 'rajshisuryawanshi5@gmail.com')

def send_email_alert(alert_subject, alert_body):
    """Yeh function emergency mein real Email bhejega!"""
    try:
        msg = EmailMessage()
        msg.set_content(alert_body)
        msg['Subject'] = alert_subject
        msg['From'] = SENDER_EMAIL
        msg['To'] = RECEIVER_EMAIL

        server = smtplib.SMTP_SSL('smtp.gmail.com', 465)
        server.login(SENDER_EMAIL, APP_PASSWORD)
        server.send_message(msg)
        server.quit()
        print("✅ Professional Email Alert Phone Par Bhej Diya Gaya!")
    except Exception as e:
        print(f"❌ Email Fail: {e}")

# ==========================================
# ☁️ DATABASE CONNECTION (AIVEN CLOUD)
# ==========================================
DB_HOST = os.getenv('DB_HOST', 'mysql-1c218fa5-riyabarmaiya26-ab2e.f.aivencloud.com')
DB_PORT = int(os.getenv('DB_PORT', '28658'))
DB_USER = os.getenv('DB_USER', 'avnadmin')
DB_PASSWORD = os.getenv('DB_PASSWORD', '')
DB_NAME = os.getenv('DB_NAME', 'defaultdb')

def get_db_connection():
    return mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME
    )

# ==========================================
# 🛰️ SATELLITE MOCK API (False Alarm Killer)
# ==========================================
def check_satellite_data():
    return random.choice(["HIGH_MOISTURE", "HIGH_MOISTURE", "LOW_MOISTURE"])

# ==========================================
# 🚀 ROUTE 1: MAIN API (Frontend Connection & AI)
# ==========================================
@app.route('/api/live-data', methods=['GET'])
def get_live_data():
    try:
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)
        cursor.execute("SELECT * FROM sensor_logs ORDER BY id DESC LIMIT 1")
        latest_data = cursor.fetchone()
        
        if not latest_data:
            return jsonify({"status": "error", "message": "Database is empty!"})

        # Default Readings
        alert_status = "SAFE"
        pressure = latest_data.get('pressure', 0)
        flow_rate = latest_data.get('flow_rate', 0)
        ph_level = latest_data.get('ph_level', 7.2) 

        # --------------------------------------------------
        # 🧠 THE CORE LOGIC (Hybrid Architecture)
        # --------------------------------------------------
        import requests

        ml_api_url = "http://localhost:8001/predict"
        sensor_payload = {
            "pressure": float(pressure),
            "flow": float(flow_rate),
            "ph": float(ph_level),
            "lat": 26.2494,
            "lon": 78.1738
        }
        
        maintenance_prediction = "✅ Healthy: No immediate maintenance required."
        health_score = 100

        try:
            ml_response = requests.post(ml_api_url, json=sensor_payload, timeout=5)
            if ml_response.status_code == 200:
                ml_data = ml_response.json()
                classification = ml_data.get("prediction", "Unknown")
                confidence = ml_data.get("confidence", 0.0)
                reasons = ml_data.get("reason", [])
                details = ml_data.get("details", {})
                
                if classification != "Normal":
                    alert_status = f"CRITICAL: {classification} ({confidence*100:.0f}% confidence)"
                    if reasons:
                        alert_status += f" - {', '.join(reasons)}"
                    print(f"🚨 ML ALERT TRIGGERED: {alert_status}")
                    
                    # Optional: send email for critical AI alerts
                    if classification in ["Leak", "Contamination", "Theft"]:
                        subject = f"🚨 AquaVision AI Alert: {classification} Detected"
                        body = f"Alert! {classification} detected at Zone-A (Academic Block).\nConfidence: {confidence*100:.0f}%\nReasons: {', '.join(reasons)}\nPressure: {pressure}, Flow: {flow_rate}"
                        # send_email_alert(subject, body) # Enable if needed
                else:
                    alert_status = "SAFE"
                    
                # Update health and predictive Maintenance based on ML
                if details and "health_score" in details:
                    health_score = int(details["health_score"])
                    eta = details.get("estimated_failure_time", "Safe/Stable")
                    if health_score < 50 or eta not in ["Safe/Stable", "Stable"]:
                        maintenance_prediction = f"⚠️ Warning: Pipe weakening. Issue expected in {eta}."
            else:
                alert_status = "WARNING: ML API Error"
                print(f"ML API returned status {ml_response.status_code}")
        except Exception as e:
            print(f"ML API Connection Error: {e}")
            alert_status = "WARNING: ML API Unreachable (Check Port 8001)"

        # ==========================================
        # 🗺️ MULTI-ZONE DASHBOARD ARRAY
        # ==========================================
        dashboard_data = [] 

        # 📍 Zone 1: Academic Block (LIVE Simulator Data)
        zone1 = latest_data.copy()
        zone1['location_name'] = "Zone-A: Academic Block"
        zone1['latitude'] = 26.2494
        zone1['longitude'] = 78.1738
        zone1['alert_status'] = alert_status

        # 🔥 Predictive AI Health Score (Using ML Output)
        zone1['pipe_health_score'] = f"{health_score}%"
        zone1['maintenance_prediction'] = maintenance_prediction

        dashboard_data.append(zone1)

        # 📍 Zone 2: Hostel Area (Hamesha SAFE, Contrast ke liye)
        zone2 = {
            "id": latest_data["id"] + 1000, 
            "location_name": "Zone-B: Hostel Area",
            "latitude": 26.2450,
            "longitude": 78.2000,
            "pressure": 32.5,   
            "flow_rate": 45.0,  
            "ph_level": 7.2,    
            "alert_status": "SAFE",
            "pipe_health_score": "98%", 
            "maintenance_prediction": "✅ Healthy"
        }
        dashboard_data.append(zone2)

        # 🔥 MASTERSTROKE 1: Business Impact (Paani aur Paisa)
        business_impact = {
            "water_saved_liters": random.randint(15000, 15500),
            "taxpayer_money_saved_inr": random.randint(3500, 4000)
        }

        return jsonify({
            "status": "success", 
            "business_impact": business_impact,
            "data": dashboard_data
        })
        
    except Exception as e:
        return jsonify({"status": "error", "message": str(e)})
    finally:
        if 'db' in locals() and db.is_connected():
            cursor.close()
            db.close()

# ==========================================

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)