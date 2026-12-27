import time
import socket
import logging
from datetime import datetime, timezone
from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ModbusException

# --- Modbus Configuration ---
MODBUS_HOST = "11.10.0.100"    # PLC or Sensor IP
MODBUS_PORT = 502
MODBUS_UNIT_ID = 1             # Device / Slave ID
START_REGISTER = 0             # Starting Holding Register address
REGISTER_COUNT = 2             # Register 0: Humidity, Register 1: Temperature
POLL_INTERVAL = 120            # Seconds between reads (2 minutes)

# --- APRS-IS Configuration ---
APRS_SERVER = "rotate.aprs2.net"
APRS_PORT = 14580
CALLSIGN = "YC3ADM-3"
PASSCODE = "23981"
TOCALL = "AP9UAG"              # Destination callsign

# --- APRS Position & Weather Symbol Configuration ---
LATITUDE = "0717.53S"
LONGITUDE = "11246.90E"
SYMBOL = "/"                   # Primary symbol table "/"
SYMBOL_CODE = "_"              # MUST be "_" (underscore) for APRS weather stations
COMMENT = "UKDC Python Weather Test"

# --- Logging Setup ---
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

def format_aprs_weather(temp_c, humidity=None):
    """Builds a standard APRS Position Weather Report (@DDHHMMz)."""
    # 1. UTC timestamp in DDHHMMz format
    utc_now = datetime.now(timezone.utc).strftime("%d%H%Mz")

    # 2. Convert Celsius to Fahrenheit and format as 3 digits (e.g., 087 or -05)
    temp_f = int(round((temp_c * 9 / 5) + 32))
    temp_str = f"{temp_f:03d}" if temp_f >= 0 else f"-{abs(temp_f):02d}"

    # 3. Format humidity as 2 digits ('00' for 100%, '..' if missing)
    if humidity is not None:
        hum_int = max(0, min(100, int(round(humidity))))
        hum_str = "00" if hum_int == 100 else f"{hum_int:02d}"
    else:
        hum_str = ".."

    # 4. Position Weather Packet
    return (
        f"@{utc_now}{LATITUDE}{SYMBOL}{LONGITUDE}{SYMBOL_CODE}"
        f"c...s...g...t{temp_str}r...p...P...h{hum_str}b.....{COMMENT}"
    )

def send_to_aprs_is(wx_payload):
    """Sends a formatted APRS weather packet directly to an APRS-IS server via TCP socket."""
    try:
        with socket.create_connection((APRS_SERVER, APRS_PORT), timeout=10) as s:
            s.recv(1024)  # Read initial server banner
            login = f"user {CALLSIGN} pass {PASSCODE} vers Modbus-APRS-WX 1.0\r\n"
            s.sendall(login.encode('utf-8'))
            time.sleep(0.5)

            full_packet = f"{CALLSIGN}>{TOCALL}:{wx_payload}\r\n"
            s.sendall(full_packet.encode('utf-8'))
            logging.info(f"Forwarded WX directly to APRS-IS: {full_packet.strip()}")
    except Exception as e:
        logging.error(f"Error connecting/sending to APRS-IS: {e}")

def main():
    modbus_client = ModbusTcpClient(host=MODBUS_HOST, port=MODBUS_PORT)
    logging.info("Starting Direct Modbus to APRS Gateway...")

    try:
        while True:
            if not modbus_client.connected:
                logging.info(f"Connecting to Modbus device at {MODBUS_HOST}:{MODBUS_PORT}...")
                if not modbus_client.connect():
                    logging.error("Could not connect to Modbus device. Retrying in next loop...")
                    time.sleep(POLL_INTERVAL)
                    continue

            try:
                # Read Holding Registers (Function Code 03)
                response = modbus_client.read_holding_registers(
                    address=START_REGISTER,
                    count=REGISTER_COUNT,
                    device_id=MODBUS_UNIT_ID
                )

                if response.isError():
                    logging.error(f"Modbus protocol error: {response}")
                else:
                    regs = response.registers
                    # Scaling: divide raw integer by 10.0 for float values
                    humidity = regs[0] / 10.0
                    temp_c = regs[1] / 10.0

                    logging.info(f"Read Modbus: Temp={temp_c}°C, Humidity={humidity}%")

                    # Format APRS weather packet and send directly to APRS-IS
                    wx_packet = format_aprs_weather(temp_c=temp_c, humidity=humidity)
                    send_to_aprs_is(wx_packet)

            except ModbusException as exc:
                logging.error(f"Modbus communication exception: {exc}")
                modbus_client.close()

            time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:
        logging.info("Shutting down Direct Modbus to APRS Gateway...")
    finally:
        modbus_client.close()

if __name__ == "__main__":
    main()

