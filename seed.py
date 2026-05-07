import sqlite3
import random
import time
from datetime import datetime, timedelta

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


def is_occupied(hour, day_of_week):
    if day_of_week >= 5:
        return False
    if 9 <= hour < 12:
        return random.random() < 0.85
    if 14 <= hour < 17:
        return random.random() < 0.80
    if 20 <= hour < 23:
        return random.random() < 0.60
    return random.random() < 0.05


def seed():
    init_db()
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()

    now = datetime.now()
    rows = []

    for day_offset in range(30):
        base = now - timedelta(days=30 - day_offset)
        day_of_week = base.weekday()
        for hour in range(24):
            for _ in range(6):
                pir = 1 if is_occupied(hour, day_of_week) else 0
                lux = random.uniform(10, 80) if pir else random.uniform(200, 600)
                ts = int(base.replace(hour=hour, minute=random.randint(0, 59)).timestamp())
                rows.append((ts, hour, day_of_week, pir, lux))

    c.executemany(
        "INSERT INTO sensor_logs (timestamp, hour, day_of_week, pir, lux) VALUES (?,?,?,?,?)",
        rows
    )
    conn.commit()
    conn.close()
    print(f"[seed] Inserted {len(rows)} synthetic rows into {DB_FILE}")


if __name__ == "__main__":
    seed()