#Location Context & Reference:
#Prakiraan Cuaca Klampis Ngasem: https://www.bmkg.go.id/cuaca/prakiraan-cuaca/35.78.09.1003
#METAR Data Source: ICAO WARR (Juanda International Airport, Surabaya)

import time
import socket
import logging
import requests
from datetime import datetime, timezone
from pymodbus.client import ModbusTcpClient
from pymodbus.exceptions import ModbusException

# ==============================================================================
# --- Configuration (SI / Metric Units) ---
# Location: Klampis Ngasem, Surabaya (BMKG Ref: 35.78.09.1003)
# METAR Source: ICAO WARR METAR API
# ==============================================================================

# --- Modbus TCP Configuration ---
MODBUS_HOST = "11.10.0.100"    # IP Device / PLC Weather Sensor
MODBUS_PORT = 502
MODBUS_UNIT_ID = 1             # Device / Slave ID
START_REGISTER = 0             # Starting Holding Register address
REGISTER_COUNT = 9             # Reading 9 registers for weather metrics
POLL_INTERVAL = 120            # Seconds between reads (2 minutes)

# --- APRS-IS Configuration ---
APRS_SERVER = "rotate.aprs2.net"
APRS_PORT = 14580
CALLSIGN = "YC3ADM-3"
PASSCODE = "23981"
TOCALL = "AP9UAG"              # Destination callsign

# --- APRS Station Configuration (Klampis Ngasem) ---
LATITUDE = "0717.53S"
LONGITUDE = "11246.90E"
SYMBOL = "/"                   # Primary symbol table "/"
SYMBOL_CODE = "_"              # MUST be "_" (underscore) for APRS weather stations
COMMENT = "Klampis Ngasem WX Station (Modbus + WARR METAR)"

# --- Logging Setup ---
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


def fetch_icao_warr_metar():
    """
    Fetches live METAR data for ICAO WARR (Juanda Airport, Surabaya).
    Returns wind direction (°), wind speed (km/h), and pressure (hPa).
    """
    url = "https://aviationweather.gov/api/data/metar"
    params = {"ids": "WARR", "format": "json"}
    try:
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data:
                metar = data[0]
                wind_dir = metar.get("wdir")  # Degrees (0-360)
                wspd_kt = metar.get("wspd")   # Knots
                # Convert knots to km/h (1 knot = 1.852 km/h)
                wind_speed_kmh = (wspd_kt * 1.852) if wspd_kt is not None else None
                pressure_hpa = metar.get("altim")  # hPa / mbar

                logging.info(
                    f"Fetched ICAO WARR METAR -> Wind Dir: {wind_dir}°, "
                    f"Wind Speed: {wind_speed_kmh:.1f} km/h ({wspd_kt} kt), "
                    f"Pressure: {pressure_hpa} hPa"
                )
                return {
                    "wind_dir": wind_dir,
                    "wind_speed_kmh": wind_speed_kmh,
                    "pressure_hpa": pressure_hpa
                }
    except Exception as e:
        logging.error(f"Error fetching METAR from ICAO WARR: {e}")
    return {}


def format_aprs_weather(
    temp_c=None,
    humidity=None,
    wind_dir=None,
    wind_speed_kmh=None,
    wind_gust_kmh=None,
    pressure_hpa=None,
    rain_1h_mm=None,
    rain_24h_mm=None,
    rain_midnight_mm=None
):
    """
    Builds a standard APRS Position Weather Report (@DDHHMMz).

    Accepts inputs directly in SI / Metric units:
    • Temp: °C
    • Wind speed & gust: km/h
    • Rain: mm
    • Pressure: hPa
    • Humidity: %
    • Wind direction: 0-360°

    Performs transparent protocol conversion to APRS over-the-air requirements:
    • Temperature -> Fahrenheit (°F)
    • Wind speed -> Miles per hour (mph)
    • Rain -> Hundredths of an inch
    """
    # 1. UTC timestamp in DDHHMMz format
    utc_now = datetime.now(timezone.utc).strftime("%d%H%Mz")

    # 2. Wind Direction / Bearing (cDDD: 000-360 true degrees)
    if wind_dir is not None:
        wdir_str = f"{int(round(wind_dir)) % 360:03d}"
    else:
        wdir_str = "..."

    # 3. Sustained Wind Speed (sSSS: km/h -> mph)
    if wind_speed_kmh is not None:
        wind_speed_mph = wind_speed_kmh * 0.621371
        wspeed_str = f"{max(0, min(999, int(round(wind_speed_mph)))):03d}"
    else:
        wspeed_str = "..."

    # 4. Peak Wind Gust (gGGG: km/h -> mph)
    if wind_gust_kmh is not None:
        wind_gust_mph = wind_gust_kmh * 0.621371
        wgust_str = f"{max(0, min(999, int(round(wind_gust_mph)))):03d}"
    else:
        wgust_str = "..."

    # 5. Air Temperature (tTTT: °C -> °F)
    if temp_c is not None:
        temp_f = int(round((temp_c * 9 / 5) + 32))
        temp_str = f"{temp_f:03d}" if temp_f >= 0 else f"-{abs(temp_f):02d}"
    else:
        temp_str = "..."

    # 6. Rain 1 Hour (rRRR: mm -> hundredths of an inch)
    if rain_1h_mm is not None:
        rain_1h_in = rain_1h_mm * 0.0393701
        r1_str = f"{max(0, min(999, int(round(rain_1h_in * 100)))):03d}"
    else:
        r1_str = "..."

    # 7. Rain 24 Hours (pPPP: mm -> hundredths of an inch)
    if rain_24h_mm is not None:
        rain_24h_in = rain_24h_mm * 0.0393701
        r24_str = f"{max(0, min(999, int(round(rain_24h_in * 100)))):03d}"
    else:
        r24_str = "..."

    # 8. Rain since Midnight (PPPP: mm -> hundredths of an inch)
    if rain_midnight_mm is not None:
        rain_mid_in = rain_midnight_mm * 0.0393701
        rmid_str = f"{max(0, min(999, int(round(rain_mid_in * 100)))):03d}"
    else:
        rmid_str = "..."

    # 9. Relative Humidity (hHH: %)
    if humidity is not None:
        hum_int = max(0, min(100, int(round(humidity))))
        hum_str = "00" if hum_int == 100 else f"{hum_int:02d}"
    else:
        hum_str = ".."

    # 10. Barometric Pressure (bBBBBB: tenths of hPa/mbar)
    if pressure_hpa is not None:
        press_str = f"{max(0, min(99999, int(round(pressure_hpa * 10)))):05d}"
    else:
        press_str = "....."

    # Construct complete APRS Position Weather Packet string
    return (
        f"@{utc_now}{LATITUDE}{SYMBOL}{LONGITUDE}{SYMBOL_CODE}"
        f"c{wdir_str}s{wspeed_str}g{wgust_str}t{temp_str}"
        f"r{r1_str}p{r24_str}P{rmid_str}h{hum_str}b{press_str}{COMMENT}"
    )


def send_to_aprs_is(wx_payload):
    """Sends formatted APRS weather packet to APRS-IS server via TCP socket."""
    try:
        with socket.create_connection((APRS_SERVER, APRS_PORT), timeout=10) as s:
            s.recv(1024)  # Read initial server banner
            login_cmd = f"user {CALLSIGN} pass {PASSCODE} vers Modbus-WARR-APRS 4.0\r\n"
            s.sendall(login_cmd.encode('utf-8'))
            time.sleep(0.5)

            full_packet = f"{CALLSIGN}>{TOCALL}:{wx_payload}\r\n"
            s.sendall(full_packet.encode('utf-8'))
            logging.info(f"Forwarded WX directly to APRS-IS: {full_packet.strip()}")
    except Exception as e:
        logging.error(f"Error connecting/sending to APRS-IS: {e}")


def main():
    modbus_client = ModbusTcpClient(host=MODBUS_HOST, port=MODBUS_PORT)
    logging.info("Starting Gateway (Modbus TCP + ICAO WARR METAR -> APRS)...")

    try:
        while True:
            # 1. Fetch live METAR data from ICAO WARR (Aviation Weather)
            warr_data = fetch_icao_warr_metar()

            # Initialize variables with ICAO WARR values as fallback / primary source for wind & pressure
            wind_dir = warr_data.get("wind_dir")
            wind_speed_kmh = warr_data.get("wind_speed_kmh")
            pressure_hpa = warr_data.get("pressure_hpa")

            humidity = None
            temp_c = None
            wind_gust_kmh = None
            rain_1h_mm = None
            rain_24h_mm = None
            rain_midnight_mm = None

            # 2. Read local Modbus sensor data
            if not modbus_client.connected:
                logging.info(f"Connecting to Modbus device at {MODBUS_HOST}:{MODBUS_PORT}...")
                modbus_client.connect()

            if modbus_client.connected:
                try:
                    response = modbus_client.read_holding_registers(
                        address=START_REGISTER,
                        count=REGISTER_COUNT,
                        device_id=MODBUS_UNIT_ID
                    )

                    if not response.isError():
                        regs = response.registers
                        humidity = regs[0] / 10.0 if len(regs) > 0 else humidity
                        temp_c = regs[1] / 10.0 if len(regs) > 1 else temp_c

                        # Override with Modbus reading if available & non-zero
                        if len(regs) > 2 and regs[2] != 0:
                            wind_dir = regs[2]
                        if len(regs) > 3 and regs[3] != 0:
                            wind_speed_kmh = regs[3] / 10.0
                        if len(regs) > 4 and regs[4] != 0:
                            wind_gust_kmh = regs[4] / 10.0
                        if len(regs) > 5 and regs[5] != 0:
                            pressure_hpa = regs[5] / 10.0
                        if len(regs) > 6:
                            rain_1h_mm = regs[6] / 10.0
                        if len(regs) > 7:
                            rain_24h_mm = regs[7] / 10.0
                        if len(regs) > 8:
                            rain_midnight_mm = regs[8] / 10.0

                except ModbusException as exc:
                    logging.error(f"Modbus communication exception: {exc}")
                    modbus_client.close()

            logging.info(
                f"Combined WX Data -> Temp: {temp_c}°C, Hum: {humidity}%, "
                f"Wind Dir: {wind_dir}°, Wind Speed: {wind_speed_kmh} km/h, "
                f"Pressure: {pressure_hpa} hPa"
            )

            # Build APRS WX packet & send
            wx_packet = format_aprs_weather(
                temp_c=temp_c,
                humidity=humidity,
                wind_dir=wind_dir,
                wind_speed_kmh=wind_speed_kmh,
                wind_gust_kmh=wind_gust_kmh,
                pressure_hpa=pressure_hpa,
                rain_1h_mm=rain_1h_mm,
                rain_24h_mm=rain_24h_mm,
                rain_midnight_mm=rain_midnight_mm
            )

            send_to_aprs_is(wx_packet)

            time.sleep(POLL_INTERVAL)

    except KeyboardInterrupt:
        logging.info("Shutting down Gateway...")
    finally:
        modbus_client.close()


if __name__ == "__main__":
    main()

