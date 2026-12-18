import json
import socket
import time
import paho.mqtt.client as mqtt

# MQTT Broker Configuration
MQTT_BROKER = "broker.emqx.io"
MQTT_PORT = 1883
MQTT_TOPIC = "iot-2/suhucs1R/fmt/json"
MQTT_TOPIC = "factory/line1/sensor_data"

# APRS Position & Symbol Configuration (sent periodically so aprs.fi places you on the map)
LATITUDE = "0717.48S"
LONGITUDE = "11246.83E"
SYMBOL = "\\"         # Primary "/", Secondary "\\"
SYMBOL_CODE = "j"     # 'j' on secondary table '\\' = Jeep, or use '/' + 's' for House
COMMENT = "UKDC MQTT Telemetry Gateway Trial"

# APRS-IS Configuration
APRS_SERVER = "rotate.aprs2.net"
APRS_PORT = 14580
CALLSIGN = "YC3ADM-3"
PASSCODE = "23981"

# Telemetry State
seq_num = 0
last_meta_time = 0
META_INTERVAL = 3600  # Send position + PARM/UNIT/EQNS every 60 minutes

def send_packets_to_aprs_is(packets):
    """Logs into APRS-IS and sends a list of raw APRS packet strings."""
    try:
        with socket.create_connection((APRS_SERVER, APRS_PORT), timeout=10) as s:
            s.recv(1024)  # Read initial server banner
            login = f"user {CALLSIGN} pass {PASSCODE} vers MQTT-APRS-TLM 1.0\r\n"
            s.sendall(login.encode('utf-8'))
            time.sleep(0.5)
            
            for pkt in packets:
                full_packet = f"{CALLSIGN}>AP9UAG:{pkt}\r\n"
                s.sendall(full_packet.encode('utf-8'))
                print(f"Forwarded to APRS-IS: {full_packet.strip()}")
                time.sleep(0.2)
    except Exception as e:
        print(f"Error connecting to APRS-IS: {e}")

def build_metadata_packets():
    """Builds position beacon + APRS telemetry PARM, UNIT, and EQNS definitions."""
    # Pad destination callsign to 9 characters for APRS message format (:CALLSIGN :)
    dest = f":{CALLSIGN:<9}:"
    
    # Position packet so the station appears on aprs.fi with your chosen symbol
    pos_pkt = f"!{LATITUDE}{SYMBOL}{LONGITUDE}{SYMBOL_CODE}{COMMENT}"
    
    # Telemetry definitions for Channel 1 (Temp) and Channels 2-5
    parm_pkt = f"{dest}PARM.Temp,Ch2,Ch3,Ch4,Ch5,B1,B2,B3,B4,B5,B6,B7,B8"
    unit_pkt = f"{dest}UNIT.degC,raw,raw,raw,raw,on,on,on,on,on,on,on,on"
    # Equation: a*v^2 + b*v + c -> 0*v^2 + 0.1*v + 0 (scales -77 to -7.7)
    eqns_pkt = f"{dest}EQNS.0,0.1,0,0,1,0,0,1,0,0,1,0,0,1,0"
    
    return [pos_pkt, parm_pkt, unit_pkt, eqns_pkt]

def format_aprs_telemetry(values):
    """Builds a standard APRS Telemetry packet (T#sss,aaa,bbb,ccc,ddd,eee,bbbbbbbb)."""
    global seq_num
    
    # Format up to 5 analog channels (pad missing channels with 000)
    # Note: Standard APRS telemetry supports integers; negative values like -77 work on aprs.fi,
    # or you can add an offset in EQNS if strictly targeting 0-255 TNC hardware.
    channels = []
    for i in range(5):
        if i < len(values):
            val = int(round(float(values[i])))
            channels.append(f"{val:03d}" if val >= 0 else f"-{abs(val):02d}")
        else:
            channels.append("000")
            
    bits = "00000000"  # 8 digital binary status bits
    tlm_pkt = f"T#{seq_num:03d},{','.join(channels)},{bits}"
    
    # Roll sequence number from 000 to 999
    seq_num = (seq_num + 1) % 1000
    return tlm_pkt

def on_connect(client, userdata, flags, reason_code, properties):
    print(f"Connected to MQTT Broker with code {reason_code}")
    if not reason_code.is_failure:
        client.subscribe(MQTT_TOPIC)

def on_message(client, userdata, msg):
    """Extracts d.value array and sends an APRS telemetry packet."""
    global last_meta_time
    try:
        payload = msg.payload.decode('utf-8')
        print(f"Received MQTT on [{msg.topic}]: {payload}")
        
        data = json.loads(payload)
        values = data.get("d", {}).get("temperature", [])
        
        if not values:
            print("Skipping: no value found in d.value")
            return
        
        packets_to_send = []
        
        # Periodically send position + telemetry labels/equations
        now = time.time()
        if now - last_meta_time >= META_INTERVAL:
            packets_to_send.extend(build_metadata_packets())
            last_meta_time = now
            
        packets_to_send.append(format_aprs_telemetry(values))
        send_packets_to_aprs_is(packets_to_send)
        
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
