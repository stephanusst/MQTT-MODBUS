import json
import paho.mqtt.client as mqtt
import socket

# MQTT Broker Configuration
MQTT_BROKER = "broker.emqx.io"  # Replace with your local/remote broker
MQTT_PORT = 1883
MQTT_TOPIC = "raspberry_temperature#"    # Topic structure depending on your gateway

# APRS-IS Configuration (if forwarding over internet)
APRS_SERVER = "rotate.aprs2.net"
APRS_PORT = 14580
CALLSIGN = "YD3CLA-11"             # Replace with your callsign-SSID
PASSCODE = "21924"                 # Generate your APRS-IS passcode

def send_to_aprs_is(packet_str):
    """Sends a raw APRS packet string to an APRS-IS server."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.connect((APRS_SERVER, APRS_PORT))
        # Login line
        login = f"user {CALLSIGN} pass {PASSCODE} vers MQTT-APRS-Gateway 1.0\n"
        s.sendall(login.encode('utf-8'))
        # Send packet
        full_packet = f"{CALLSIGN} > APM01: {packet_str}\n"
        s.sendall(full_packet.encode('utf-8'))
        s.close()
        print(f"Forwarded to APRS-IS: {full_packet.strip()}")
    except Exception as e:
        print(f"Error connecting to APRS-IS: {e}")

def on_connect(client, userdata, flags, rc):
    print(f"Connected to MQTT Broker with code {rc}")
    client.subscribe(MQTT_TOPIC)

def on_message(client, userdata, msg):
    """Triggered when an MQTT message is received on the subscribed topic."""
    try:
        payload = msg.payload.decode('utf-8')
        print(f"Received MQTT on [{msg.topic}]: {payload}")
        
        # Parse JSON or raw string telemetry from MQTT
        # Example format assumption: {"temp": 25.5, "battery": 4.1}
        data = json.loads(payload)
        
        # Construct an APRS Telemetry or Comment string
        # Standard APRS telemetry format uses T#aaa,bbb,ccc,ddd,eee
        aprs_comment = f"MQTT Telemetry -> Temp: {data.get('temp')}C Batt: {data.get('battery')}V"
        
        # Trigger beacon function
        send_to_aprs_is(aprs_comment)
        
    except json.JSONDecodeError:
        print("Received non-JSON payload, forwarding raw text...")
        send_to_aprs_is(msg.payload.decode('utf-8'))
    except Exception as e:
        print(f"Error processing message: {e}")

# Initialize MQTT Client
client = mqtt.Client()
client.on_connect = on_connect
client.on_message = on_message

client.connect(MQTT_BROKER, MQTT_PORT, 60)

# Start listening loop
client.loop_forever()