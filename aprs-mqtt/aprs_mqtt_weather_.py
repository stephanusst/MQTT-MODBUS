import json
import socket
import time
from datetime import datetime, timezone
import paho.mqtt.client as mqtt

# MQTT Broker Configuration
MQTT_BROKER = "broker.emqx.io"
MQTT_PORT = 1883
MQTT_TOPIC = "iot-2/suhucs1R/fmt/json"

# APRS Position & Weather Symbol Configuration
LATITUDE = "0720.48S"
LONGITUDE = "11243.83E"
SYMBOL = "/"          # Primary symbol table "/"
SYMBOL_CODE = "_"     # MUST be "_" (underscore) for APRS weather stations
COMMENT = "Python Beacon Test"

# APRS-IS Configuration
APRS_SERVER = "rotate.aprs2.net"
APRS_PORT = 14580
CALLSIGN = "YD3CLA-13"   # -13 is the standard APRS SSID for weather stations
PASSCODE = "21924"

def format_aprs_weather(temp_c):
    """Builds a standard APRS Position Weather Report (@DDHHMMz)."""
    # 1. UTC timestamp in DDHHMMz format (Day, Hour, Minute + 'z')
    utc_now = datetime.now(timezone.utc).strftime("%d%H%Mz")
    
    # 2. Convert Celsius to Fahrenheit and format as 3 digits (e.g., 077 or -05)
    temp_f = int(round((temp_c * 9 / 5) + 32))
    temp_str = f"{temp_f:03d}" if temp_f >= 0 else f"-{abs(temp_f):02d}"
    
    # 3. Position Weather Packet: @DDHHMMz + Lat + Table + Lon + '_' + weather fields + Comment
    # Note: 'c...s...' takes the place of course/speed right after '_'
    return (
        f"@{utc_now}{LATITUDE}{SYMBOL}{LONGITUDE}{SYMBOL_CODE}"
        f"c...s...g...t{temp_str}r...p...P...h..b.....{COMMENT}"
    )

def send_to_aprs_is(wx_payload):
    """Sends a formatted APRS weather packet to an APRS-IS server."""
    try:
        with socket.create_connection((APRS_SERVER, APRS_PORT), timeout=10) as s:
            s.recv(1024)  # Read initial server banner
            login = f"user {CALLSIGN} pass {PASSCODE} vers MQTT-APRS-WX 1.0\r\n"
            s.sendall(login.encode('utf-8'))
            time.sleep(0.5)
            
            full_packet = f"{CALLSIGN}>AP9UAG:{wx_payload}\r\n"
            s.sendall(full_packet.encode('utf-8'))
            print(f"Forwarded WX to APRS-IS: {full_packet.strip()}")
    except Exception as e:
        print(f"Error connecting to APRS-IS: {e}")

def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Connected to MQTT Broker with code {reason_code}")
    if not reason_code.is_failure:
        client.subscribe(MQTT_TOPIC)

def on_message(client, userdata, msg):
    """Extracts d.value as temperature and sends an APRS weather packet."""
    try:
        payload = msg.payload.decode('utf-8')
        print(f"Received MQTT on [{msg.topic}]: {payload}")
        
        data = json.loads(payload)
        values = data.get("d", {}).get("value", [])
        
        if not values:
            print("Skipping: no value found in d.value")
            return
        
        temp_c = float(values[0]) / 10.0
        
        wx_packet = format_aprs_weather(temp_c)
        send_to_aprs_is(wx_packet)
        
    except json.JSONDecodeError:
        print("Skipping: received non-JSON payload")
    except Exception as e:
        print(f"Error processing message: {e}")

# Initialize MQTT Client with VERSION2
client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2)
client.on_connect = on_connect
client.on_message = on_message

client.connect(MQTT_BROKER, MQTT_PORT, 60)
client.loop_forever()
