import json
import socket
import time
import paho.mqtt.client as mqtt

# MQTT Broker Configuration
MQTT_BROKER = "broker.emqx.io"
MQTT_PORT = 1883
MQTT_TOPIC = "iot-2/suhucs1R/fmt/json"

# APRS-IS Configuration (if forwarding over internet)
APRS_SERVER = "rotate.aprs2.net"
APRS_PORT = 14580
CALLSIGN = "YD3CLA-11"
PASSCODE = "21924"

def send_to_aprs_is(packet_str):
    """Sends a raw APRS packet string to an APRS-IS server."""
    try:
        with socket.create_connection((APRS_SERVER, APRS_PORT), timeout=10) as s:
            s.recv(1024)  # Read initial server banner
            login = f"user {CALLSIGN} pass {PASSCODE} vers MQTT-APRS-Gateway 1.0\r\n"
            s.sendall(login.encode('utf-8'))
            time.sleep(0.5)
            # '>' marks this as an APRS Status packet so APRS-IS accepts it
            full_packet = f"{CALLSIGN}>APM01:>{packet_str}\r\n"
            s.sendall(full_packet.encode('utf-8'))
            print(f"Forwarded to APRS-IS: {full_packet.strip()}")
    except Exception as e:
        print(f"Error connecting to APRS-IS: {e}")

def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Connected to MQTT Broker with code {reason_code}")
    if not reason_code.is_failure:
        client.subscribe(MQTT_TOPIC)

def on_message(client, userdata, msg):
    """Triggered when an MQTT message is received on the subscribed topic."""
    try:
        payload = msg.payload.decode('utf-8')
        print(f"Received MQTT on [{msg.topic}]: {payload}")
        
        data = json.loads(payload)
        
        # Extract d.value (e.g., [-77] -> -77)
        values = data.get("d", {}).get("value", [])
        val = values[0] if values else None
        
        if val is not None:
            aprs_comment = f"MQTT Telemetry -> Value: {val}"
            send_to_aprs_is(aprs_comment)
        else:
            print("No value found in d.value")
        
    except json.JSONDecodeError:
        print("Received non-JSON payload, forwarding raw text...")
        send_to_aprs_is(msg.payload.decode('utf-8'))
    except Exception as e:
        print(f"Error processing message: {e}")

# Initialize MQTT Client with VERSION2
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message

client.connect(MQTT_BROKER, MQTT_PORT, 60)

# Start listening loop
client.loop_forever()
