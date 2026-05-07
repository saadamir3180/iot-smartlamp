import sqlite3
import json
import ssl
import time
from datetime import datetime
import paho.mqtt.client as mqtt

BROKER = "9f61f9172dc041969707a62df5d0c6cb.s1.eu.hivemq.cloud"
PORT = 8883
USERNAME = "demoo"
PASSWORD = "Demo12345"
TOPIC_SENSORS = "lamp/sensors"
DB_FILE = "lamp_data.db"


def init_db():
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS sensor_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp INTEGER,
            hour INTEGER,
            day_of_week INTEGER,
            pir INTEGER,
            lux REAL
        )
    """)
    conn.commit()
    conn.close()


def insert_reading(timestamp, pir, lux):
    try:
        # Handle timestamps in milliseconds if necessary
        if timestamp > 1e11: 
            timestamp /= 1000
            
        dt = datetime.fromtimestamp(timestamp)
        conn = sqlite3.connect(DB_FILE)
        c = conn.cursor()
        c.execute(
            "INSERT INTO sensor_logs (timestamp, hour, day_of_week, pir, lux) VALUES (?,?,?,?,?)",
            (int(timestamp), dt.hour, dt.weekday(), pir, lux)
        )
        conn.commit()
        conn.close()
        print(f"[logger] Saved: hour={dt.hour} day={dt.weekday()} pir={pir} lux={lux:.1f}")
    except Exception as e:
        print(f"[logger] Database/Timestamp error: {e} (timestamp={timestamp})")


def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("[logger] Connected to HiveMQ")
        client.subscribe(TOPIC_SENSORS)
        print(f"[logger] Subscribed to {TOPIC_SENSORS}")
    else:
        print(f"[logger] Connection failed with code {rc}")


def on_message(client, userdata, msg):
    payload_str = msg.payload.decode()
    try:
        payload = json.loads(payload_str)
        pir = int(payload.get("pir", 0))
        lux = float(payload.get("lux", 0))
        timestamp = payload.get("timestamp", time.time())
        insert_reading(timestamp, pir, lux)
    except Exception as e:
        print(f"[logger] Error parsing message: {e} | Payload: {payload_str}")


def start_logger():
    init_db()
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    client.username_pw_set(USERNAME, PASSWORD)
    client.tls_set(cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS)
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, PORT, keepalive=60)
    client.loop_forever()


if __name__ == "__main__":
    start_logger()