import threading
from logger import start_logger, init_db
from predictor import start_predictor

if __name__ == "__main__":
    print("[main] Starting Smart Lamp AI...")

    init_db()

    predictor_thread = threading.Thread(target=start_predictor, daemon=True)
    predictor_thread.start()

    print("[main] Logger starting (blocking)...")
    start_logger()