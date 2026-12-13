# main.py

import time
from mqtt_client import MQTTService


def main():
    service = MQTTService()
    service.start()

    try:
        print("\n=== MQTT Client Running (Press Ctrl+C to stop) ===")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutdown signal received.")
    finally:
        service.stop()


if __name__ == "__main__":
    main()