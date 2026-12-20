import aprslib
import time

# --- CONFIGURATION ---
CALLSIGN = "YC3ADM-4" # Your amateur radio callsign + SSID
PASSCODE = "23981"
#CALLSIGN = "YD3CLA-10"
#PASSCODE = "21924"     # Your 5-digit APRS-IS passcode
TOCALL = "AP9UAG"      # Destination callsign (APBPY = APRS Python)

# Beacon Details (Coordinates: 37°46.50' N, 122°25.12' W)
# Format for APRS requires exact DDMM.hh (degrees, minutes, hundredths)
# RANGKAH KIDUL
#LATITUDE = "0720.48S"       
#LONGITUDE = "11243.99E"
# UKDC
LATITUDE = "0717.53S"
LONGITUDE = "11246.90E"


SYMBOL = "\\"     # Primary symbol table "/", Secondary "\\"
SYMBOL_CODE = "j" # 's' is typically a house/station icon
#COURSE_SPEED = "000/000"
COMMENT = "Python Beacon Test"

def send_beacon():
    # Build a standard uncompressed position report packet
    # Format: =DDMM.hhD/DDDMM.hhD#Comment
    #payload = f"!{LATITUDE}{SYMBOL}{LONGITUDE}{SYMBOL_CODE}{COURSE_SPEED}{COMMENT}"
    payload = f"!{LATITUDE}{SYMBOL}{LONGITUDE}{SYMBOL_CODE}{COMMENT}"
  
    # Construct the full TNC2 formatted frame
    packet = f"{CALLSIGN}>{TOCALL}:{payload}"
    # Connect to the APRS-IS network rotation address
    # You can also use specific regional servers like 'noam.aprs2.net' or 'euro.aprs2.net'
    ais = aprslib.IS(CALLSIGN, passwd=PASSCODE, host="rotate.aprs2.net", port=14580)
    
    try:
        print("Connecting to APRS-IS...")
        ais.connect()       
        print(f"Sending packet: {packet}")
        ais.sendall(packet)
        
        print("Beacon sent successfully.")
    except Exception as e:
        print(f"Error sending beacon: {e}")
    finally:
        ais.close()

if __name__ == "__main__":
    send_beacon()
