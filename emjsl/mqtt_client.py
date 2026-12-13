# mqtt_client.py

import json
import logging
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

import config

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


class MQTTService:
    def __init__(self):
        self.client = mqtt.Client(
            callback_api_version=CallbackAPIVersion.VERSION2,
            client_id=config.CLIENT_ID
        )
        self._setup_callbacks()

    def _setup_callbacks(self):
        """Register client event callbacks."""
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect
        self.client.on_message = self._on_message

    def _on_connect(self, client, userdata, flags, rc, properties=None):
        if rc == 0:
            logging.info("Connected successfully to broker.")
            # Auto-subscribe upon initial connection or reconnection
            
            #for array type
            #subscriptions = [(topic, 0) for topic in config.SUBSCRIBE_TOPICS]
            #client.subscribe(subscriptions)
            
            client.subscribe(config.WILDCARD_TOPIC)
            logging.info(f"Subscribed to topic: '{config.SUBSCRIBE_TOPIC}'")
        else:
            logging.error(f"Connection failed with return code {rc}")

    def _on_disconnect(self, client, userdata, flags, rc, properties=None):
        if rc != 0:
            logging.warning(f"Unexpected disconnection from broker (rc: {rc}). Retrying automatically...")
        else:
            logging.info("Disconnected cleanly from broker.")

    def _on_message(self, client, userdata, msg):
        try:
            payload_raw = msg.payload.decode("utf-8")
            # Parse JSON if payload is in JSON format
            data = json.loads(payload_raw)
            logging.info(f"Received JSON payload on '{msg.topic}': {data}")
        except json.JSONDecodeError:
            logging.info(f"Received plain text on '{msg.topic}': {payload_raw}")
        except Exception as e:
            logging.error(f"Error processing message on '{msg.topic}': {e}")

    def start(self):
        """Connect to broker and start loop thread."""
        logging.info(f"Connecting to {config.BROKER_HOST}:{config.BROKER_PORT}...")
        self.client.connect(config.BROKER_HOST, config.BROKER_PORT, config.KEEPALIVE)
        self.client.loop_start()

    def stop(self):
        """Stop loop thread and disconnect gracefully."""
        logging.info("Stopping client loop and disconnecting...")
        self.client.loop_stop()
        self.client.disconnect()