import json
import paho.mqtt.client as mqtt
import socket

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
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((APRS_SERVER, APRS_PORT))
        # Login line
        login = f"user {CALLSIGN} pass {PASSCODE} vers MQTT-APRS-Gateway 1.0\n"
        s.sendall(login.encode('utf-8'))
        # Send packet (removed spaces around > and : so APRS-IS parses the header properly)
        full_packet = f"{CALLSIGN}>AP9UAG:{packet_str}\n"
        s.sendall(full_packet.encode('utf-8'))
        s.close()
        print(f"Forwarded to APRS-IS: {full_packet.strip()}")
    except Exception as e:
        print(f"Error connecting to APRS-IS: {e}")

# Updated for CallbackAPIVersion.VERSION2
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
        aprs_comment = f"MQTT Telemetry -> Temp: {data.get('temp')}C Batt: {data.get('battery')}V"
        send_to_aprs_is(aprs_comment)
        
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
