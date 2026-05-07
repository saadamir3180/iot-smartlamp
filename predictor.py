import sqlite3
import json
import ssl
import time
import threading
from datetime import datetime
import paho.mqtt.client as mqtt
from sklearn.linear_model import LogisticRegression
import pandas as pd

BROKER = "9f61f9172dc041969707a62df5d0c6cb.s1.eu.hivemq.cloud"
PORT = 8883
USERNAME = "demoo"
PASSWORD = "Demo12345"
TOPIC_PREDICTION = "lamp/prediction"
TOPIC_CONTROL = "lamp/control"
DB_FILE = "lamp_data.db"
THRESHOLD = 0.75
PREDICT_INTERVAL = 60

model = None
mqtt_client = None


def load_and_train():
    global model
    conn = sqlite3.connect(DB_FILE)
    df = pd.read_sql_query("SELECT hour, day_of_week, pir FROM sensor_logs", conn)
    conn.close()

    if len(df) < 10:
        print("[predictor] Not enough data to train yet")
        return False

    X = df[["hour", "day_of_week"]]
    y = df["pir"]

    if y.nunique() < 2:
        print("[predictor] Only one class in data, skipping training")
        return False

    model = LogisticRegression()
    model.fit(X, y)
    print(f"[predictor] Model trained on {len(df)} rows")
    return True


def predict_and_publish():
    global model, mqtt_client
    while True:
        time.sleep(PREDICT_INTERVAL)
        try:
            if load_and_train() and model is not None:
                now = datetime.now()
                hour = now.hour
                day = now.weekday()
                
                # Create a DataFrame to match the training feature names
                X_input = pd.DataFrame([[hour, day]], columns=["hour", "day_of_week"])
                prob = model.predict_proba(X_input)[0][1]
                command = "ON" if prob >= THRESHOLD else "OFF"

                payload = json.dumps({
                    "probability": round(prob, 3),
                    "command": command,
                    "hour": hour,
                    "day_of_week": day
                })
                mqtt_client.publish(TOPIC_PREDICTION, payload)
                print(f"[predictor] Published prediction: prob={prob:.2f} command={command}")

                if command == "ON":
                    mqtt_client.publish(TOPIC_CONTROL, "ON")
                    print("[predictor] Proactive ON command sent to lamp/control")
        except Exception as e:
            print(f"[predictor] Error: {e}")


def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("[predictor] MQTT connected")
    else:
        print(f"[predictor] MQTT connection failed: {rc}")


def start_predictor():
    global mqtt_client
    mqtt_client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
    mqtt_client.username_pw_set(USERNAME, PASSWORD)
    mqtt_client.tls_set(cert_reqs=ssl.CERT_REQUIRED, tls_version=ssl.PROTOCOL_TLS)
    mqtt_client.on_connect = on_connect
    mqtt_client.connect(BROKER, PORT, keepalive=60)
    mqtt_client.loop_start()

    thread = threading.Thread(target=predict_and_publish, daemon=True)
    thread.start()
    print("[predictor] Prediction loop started")