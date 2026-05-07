# 💡 Smart Lamp AI

A proactive, machine-learning-powered smart lighting system that predicts room occupancy and controls a lamp automatically via MQTT.

## 🏗️ Architecture

The system consists of three main components working in parallel:

1.  **Logger (`logger.py`)**: Subscribes to sensor data (PIR motion and LUX light levels) from an MQTT broker and saves it to a local SQLite database.
2.  **Predictor (`predictor.py`)**: Periodically trains a Logistic Regression model on historical data and publishes a "proactive" ON/OFF command based on the probability of occupancy for the current hour and day.
3.  **Main Entry (`main.py`)**: Orchestrates the system by initializing the database and starting the logger and predictor threads.

---

## 🛠️ Components

### 1. Data Collection (`logger.py`)
- **MQTT Integration**: Connects to HiveMQ Cloud using TLS.
- **Topic**: Listens to `lamp/sensors`.
- **Payload**: Expects JSON containing `pir` (0/1), `lux` (numeric), and optionally a `timestamp`.
- **Persistence**: Automatically calculates the `hour` and `day_of_week` and stores everything in `lamp_data.db`.

### 2. Machine Learning (`predictor.py`)
- **Model**: Uses `scikit-learn` Logistic Regression.
- **Features**: Learns patterns based on `hour` and `day_of_week`.
- **Logic**: 
    - Loads the last 30 days of data from SQLite.
    - Trains a model to find the probability of someone being in the room.
    - If probability > 75%, it sends an **"ON"** command to `lamp/control`.
    - Publishes its prediction confidence to `lamp/prediction`.

### 3. Database Seeding (`seed.py`)
- Generates 30 days of synthetic "typical" user behavior data.
- Simulates high occupancy during work hours and low occupancy at night/weekends.
- Essential for the ML model to have enough data to start making smart decisions immediately.

---

## 🚀 How to Run

### 1. Prerequisites
Ensure you have the dependencies installed:
```bash
pip install paho-mqtt scikit-learn pandas
```

### 2. Initial Setup (Seeding)
Before running the AI, you need data. Generate synthetic history:
```bash
python seed.py
```

### 3. Start the AI
Run the main application:
```bash
python main.py
```

---

## 📡 MQTT Interface

| Topic | Direction | Description |
| :--- | :--- | :--- |
| `lamp/sensors` | **IN** | Raw sensor data (`{"pir": 1, "lux": 350}`) |
| `lamp/control` | **OUT** | Commands sent to the physical lamp (`ON` / `OFF`) |
| `lamp/prediction` | **OUT** | AI confidence data (`{"probability": 0.89, "command": "ON"}`) |

---

## 🔧 Technical Notes
- **Database**: SQLite (`lamp_data.db`).
- **Broker**: HiveMQ Cloud (Port 8883 / TLS).
- **Automation**: The predictor runs every 60 seconds (default) to update its model and commands.
