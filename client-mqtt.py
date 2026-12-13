import time
import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

# Define what happens when the client connects to the broker
def on_connect(client, userdata, flags, rc, properties=None):
    if rc == 0:
        print("Connected successfully to broker!")
        # Subscribing in on_connect() means if we lose the connection and
        # reconnect, the subscriptions will be renewed automatically.
        client.subscribe("home/livingroom/temperature")
    else:
        print(f"Connection failed with code {rc}")

# Define what happens when a message is received
def on_message(client, userdata, msg):
    # The payload comes in as bytes; decode it to a string
    payload_str = msg.payload.decode("utf-8")
    print(f"Received message on topic '{msg.topic}': {payload_str}")

# 1. Initialize the client using the required VERSION2 API
client = mqtt.Client(callback_api_version=CallbackAPIVersion.VERSION2)

# 2. Assign the callback functions
client.on_connect = on_connect
client.on_message = on_message

# 3. Connect to the public test broker (or your local/cloud broker)
# Syntax: client.connect(host, port, keepalive)
print("Connecting to broker...")
client.connect("broker.emqx.io", 1883, 60)

# 4. Start the background network loop thread to handle traffic
client.loop_start()

# Keep the main script alive to listen for messages
try:
    print("Listening for messages... Press Ctrl+C to exit.")
    while True:
        time.sleep(1)
except KeyboardInterrupt:
    print("Disconnecting...")
finally:
    # Clean up the connection gracefully
    client.loop_stop()
    client.disconnect()
