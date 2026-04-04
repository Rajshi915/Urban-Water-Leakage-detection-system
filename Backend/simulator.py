import mysql.connector
import random
import time
from datetime import datetime
import os

try:
    from dotenv import load_dotenv
    load_dotenv(dotenv_path=os.path.join(os.path.dirname(__file__), '.env'))
except ImportError:
    pass

DB_HOST = os.getenv('DB_HOST', '139.59.58.237')
DB_PORT = int(os.getenv('DB_PORT', '28658'))
DB_USER = os.getenv('DB_USER', 'avnadmin')

# 👇 YAHAN APNA ASLI PASSWORD DAALO ANDAR (Bina space ke, single quotes ke andar)
DB_PASSWORD = os.getenv('DB_PASSWORD', 'TUMHARA_ASLI_PASSWORD_YAHAN_AAYEGA') 
DB_NAME = os.getenv('DB_NAME', 'defaultdb')

# 1. XAMPP/Cloud MySQL Database se connection setup karna
try:
    db = mysql.connector.connect(
        host=DB_HOST,
        port=DB_PORT,
        user=DB_USER,
        password=DB_PASSWORD,
        database=DB_NAME
    )
    cursor = db.cursor()
    # Nayi table banane ka code (Agar pehle se nahi hai toh)
    cursor.execute("""
            CREATE TABLE IF NOT EXISTS sensor_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                sensor_id VARCHAR(50),
                pressure FLOAT,
                flow_rate FLOAT,
                ph_level FLOAT,
                timestamp DATETIME
            )
        """)
    db.commit()
    print("[INFO] Table check/create done!")
    print("[INFO] Successfully connected to AquaVision Database!")

except Exception as e:
    # ❌ Emoji hata diya hai yahan se taaki Windows terminal crash na ho
    print(f"[ERROR] Database connection failed: {e}") 
    exit()

print("[INFO] Starting SCADA Sensor Simulator... Press Ctrl+C to stop.\n")

# 2. Infinite Loop: Har 3 second mein data generate aur push karega
while True:
    # Normal data generate ho raha hai
    pressure = round(random.uniform(40.0, 60.0), 2)  # Normal Pressure (PSI)
    flow_rate = round(random.uniform(100.0, 120.0), 2) # Normal Flow (Liters/min)
    ph_level = round(random.uniform(6.8, 7.5), 2)    # Normal pH
    
    # 💥 Hackathon Demo ke liye Anomaly Inject karna (10% chance)
    anomaly_chance = random.randint(1, 10)
    
    if anomaly_chance == 1:
        print("[WARNING] INJECTING LEAKAGE ANOMALY! (High Flow)")
        flow_rate = round(random.uniform(200.0, 300.0), 2) # Pipe burst ho gaya
        
    elif anomaly_chance == 2:
        print("[CRITICAL] INJECTING CONTAMINATION RISK! (Negative Pressure)")
        pressure = round(random.uniform(-5.0, -0.5), 2)    # Vacuum ban gaya
        ph_level = round(random.uniform(4.0, 5.5), 2)      # Paani acidic ho gaya
        
    # 3. MySQL Database mein data insert karna
    sql = "INSERT INTO sensor_logs (sensor_id, pressure, flow_rate, ph_level) VALUES (%s, %s, %s, %s)"
    values = ("Zone-1-Main", pressure, flow_rate, ph_level)
    
    try:
        cursor.execute(sql, values)
        db.commit()
        print(f"[{datetime.now().strftime('%H:%M:%S')}] Data Pushed -> Pressure: {pressure} PSI | Flow: {flow_rate} L/min | pH: {ph_level}")
    except Exception as e:
        print(f"[ERROR] Error inserting data: {e}")
        
    # Agli reading ke liye 3 seconds wait karo
    time.sleep(3)