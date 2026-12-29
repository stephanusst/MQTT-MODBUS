#Location Context & Reference:
#Prakiraan Cuaca Klampis Ngasem: https://www.bmkg.go.id/cuaca/prakiraan-cuaca/35.78.09.1003
#Aviation METAR Data Source: ICAO WARR (aviation.py)
#Rain Data Source: APRS Station YB3RDW (aprs.fi API)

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
# Rain Source: APRS Station YB3RDW (aprs.fi)
# ==============================================================================

# --- Modbus TCP Configuration ---
MODBUS_HOST = "11.10.0.100"    # IP Device / PLC Weather Sensor
MODBUS_PORT = 502
MODBUS_UNIT_ID = 1             # Device / Slave ID
START_REGISTER = 0             # Starting Holding Register address
REGISTER_COUNT = 9             # Reading registers for weather metrics
POLL_INTERVAL = 120            # Seconds between reads (2 minutes)

# --- APRS-IS Configuration ---
APRS_SERVER = "rotate.aprs2.net"
APRS_PORT = 14580
CALLSIGN = "YC3ADM-3"
PASSCODE = "23981"
TOCALL = "APREST"               # Destination callsign

# --- APRS.FI API Configuration (for YB3RDW Rain Data) ---
APRS_FI_API_KEY = "204966.yF12UEd4MOTaTOu"           # Insert your aprs.fi API key here (free at https://aprs.fi/page/api)
YB3RDW_CALLSIGN = "YB3RDW-13"

# --- APRS Station Configuration (Klampis Ngasem) ---
LATITUDE = "0717.53S"
LONGITUDE = "11246.90E"
SYMBOL = "/"                   # Primary symbol table "/"
SYMBOL_CODE = "_"              # MUST be "_" (underscore) for APRS weather stations
COMMENT = "urabaya WX Station -- A collaborative project by UKDC and ORARI Lokal Surabaya. T/H: Rooftop| W/P: Juanda| Rain:YH3NPX-2"

# --- Logging Setup ---
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


def fetch_aviation_warr_metar():
    """
    Fetches live METAR data for ICAO WARR from aviationweather.gov.
    Extracts: Wind Direction (°), Wind Speed (converted to km/h), Pressure (hPa).
    """
    url = "https://aviationweather.gov/api/data/metar"
    params = {"ids": "WARR", "format": "json"}
    try:
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data:
                metar = data[0]
                wind_dir = metar.get("wdir")  # Degrees (0-360) or "VRB" for Variable
                wspd_kt = metar.get("wspd")   # Knots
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
        logging.error(f"Error fetching METAR from aviationweather.gov: {e}")
    return {}


def fetch_yb3rdw_rain(api_key=""):
    """
    Fetches rain data from APRS station YB3RDW via aprs.fi API.
    Returns rain_1h_mm, rain_24h_mm, rain_midnight_mm.
    """
    if not api_key:
        logging.warning("No aprs.fi API key set. Insert your API key in APRS_FI_API_KEY to fetch YB3RDW rain data.")
        return {}

    url = "https://api.aprs.fi/api/get"
    params = {
        "name": YB3RDW_CALLSIGN,
        "what": "wx",
        "apikey": api_key,
        "format": "json"
    }
    try:
        response = requests.get(url, params=params, timeout=10)
        if response.status_code == 200:
            res_data = response.json()
            entries = res_data.get("entries", [])
            if res_data.get("result") == "ok" and entries:
                latest_entry = entries[0]
                rain_1h = latest_entry.get("rain_1h")
                rain_24h = latest_entry.get("rain_24h")
                rain_mn = latest_entry.get("rain_mn")

                logging.info(
                    f"Fetched YB3RDW Rain Data -> 1h: {rain_1h} mm, "
                    f"24h: {rain_24h} mm, Midnight: {rain_mn} mm"
                )
                return {
                    "rain_1h_mm": float(rain_1h) if rain_1h is not None else None,
                    "rain_24h_mm": float(rain_24h) if rain_24h is not None else None,
                    "rain_midnight_mm": float(rain_mn) if rain_mn is not None else None
                }
            else:
                logging.warning(f"No weather entries found for callsign '{YB3RDW_CALLSIGN}'.")
    except Exception as e:
        logging.error(f"Error fetching rain info from YB3RDW via aprs.fi: {e}")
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
    """Builds a standard APRS Position Weather Report (@DDHHMMz)."""
    utc_now = datetime.now(timezone.utc).strftime("%d%H%Mz")

    # Safe wind_dir parsing: handles numbers (180, 180.0), strings ("180"), "VRB" / "VBFR" (variable), or None
    if wind_dir is not None:
        try:
            wdir_num = float(wind_dir)
            wdir_str = f"{int(round(wdir_num)) % 360:03d}"
        except (ValueError, TypeError):
            if str(wind_dir).strip().upper() in ("VRB", "VBFR"):
                wdir_str = "000"  # APRS standard for variable wind direction
            else:
                wdir_str = "..."
    else:
        wdir_str = "..."

    if wind_speed_kmh is not None:
        wind_speed_mph = wind_speed_kmh * 0.621371
        wspeed_str = f"{max(0, min(999, int(round(wind_speed_mph)))):03d}"
    else:
        wspeed_str = "..."

    if wind_gust_kmh is not None:
        wind_gust_mph = wind_gust_kmh * 0.621371
        wgust_str = f"{max(0, min(999, int(round(wind_gust_mph)))):03d}"
    else:
        wgust_str = "..."

    if temp_c is not None:
        temp_f = int(round((temp_c * 9 / 5) + 32))
        temp_str = f"{temp_f:03d}" if temp_f >= 0 else f"-{abs(temp_f):02d}"
    else:
        temp_str = "..."

    # Rain conversions (mm -> hundredths of an inch)
    r1_str = f"{max(0, min(999, int(round(rain_1h_mm * 0.0393701 * 100)))):03d}" if rain_1h_mm is not None else "..."
    r24_str = f"{max(0, min(999, int(round(rain_24h_mm * 0.0393701 * 100)))):03d}" if rain_24h_mm is not None else "..."
    rmid_str = f"{max(0, min(999, int(round(rain_midnight_mm * 0.0393701 * 100)))):03d}" if rain_midnight_mm is not None else "..."

    hum_str = "00" if humidity == 100 else f"{int(round(humidity)):02d}" if humidity is not None else ".."
    press_str = f"{max(0, min(99999, int(round(pressure_hpa * 10)))):05d}" if pressure_hpa is not None else "....."

    return (
        f"@{utc_now}{LATITUDE}{SYMBOL}{LONGITUDE}{SYMBOL_CODE}"
        f"c{wdir_str}s{wspeed_str}g{wgust_str}t{temp_str}"
        f"r{r1_str}p{r24_str}P{rmid_str}h{hum_str}b{press_str}{COMMENT}"
    )


def send_to_aprs_is(wx_payload):
    """Sends formatted APRS weather packet to APRS-IS server via TCP socket."""
    try:
        with socket.create_connection((APRS_SERVER, APRS_PORT), timeout=10) as s:
            s.recv(1024)
            login_cmd = f"user {CALLSIGN} pass {PASSCODE} vers Modbus-WARR-YB3RDW-APRS 7.0\r\n"
            s.sendall(login_cmd.encode('utf-8'))
            time.sleep(0.5)

            full_packet = f"{CALLSIGN}>{TOCALL}:{wx_payload}\r\n"
            s.sendall(full_packet.encode('utf-8'))
            logging.info(f"Forwarded WX directly to APRS-IS: {full_packet.strip()}")
    except Exception as e:
        logging.error(f"Error connecting/sending to APRS-IS: {e}")


def main():
    modbus_client = ModbusTcpClient(host=MODBUS_HOST, port=MODBUS_PORT)
    logging.info("Starting Gateway (Modbus TCP + WARR METAR + YB3RDW Rain -> APRS)...")

    try:
        while True:
            # 1. Fetch live METAR data (Wind & Pressure)
            metar_data = fetch_aviation_warr_metar()
            wind_dir = metar_data.get("wind_dir")
            wind_speed_kmh = metar_data.get("wind_speed_kmh")
            pressure_hpa = metar_data.get("pressure_hpa")

            # 2. Fetch live Rain data from YB3RDW (APRS.FI API)
            rain_data = fetch_yb3rdw_rain(api_key=APRS_FI_API_KEY)
            rain_1h_mm = rain_data.get("rain_1h_mm")
            rain_24h_mm = rain_data.get("rain_24h_mm")
            rain_midnight_mm = rain_data.get("rain_midnight_mm")

            humidity = None
            temp_c = None
            wind_gust_kmh = None

            # 3. Read local Modbus sensor data
            if not modbus_client.connected:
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

                        # Override with Modbus reading if physical sensors are active
                        if len(regs) > 2 and regs[2] != 0:
                            wind_dir = regs[2]
                        if len(regs) > 3 and regs[3] != 0:
                            wind_speed_kmh = regs[3] / 10.0
                        if len(regs) > 4 and regs[4] != 0:
                            wind_gust_kmh = regs[4] / 10.0
                        if len(regs) > 5 and regs[5] != 0:
                            pressure_hpa = regs[5] / 10.0
                        if len(regs) > 6 and regs[6] != 0:
                            rain_1h_mm = regs[6] / 10.0
                        if len(regs) > 7 and regs[7] != 0:
                            rain_24h_mm = regs[7] / 10.0
                        if len(regs) > 8 and regs[8] != 0:
                            rain_midnight_mm = regs[8] / 10.0

                except ModbusException as exc:
                    logging.error(f"Modbus communication exception: {exc}")
                    modbus_client.close()

            logging.info(
                f"Combined WX Data -> Temp: {temp_c}°C, Hum: {humidity}%, "
                f"Wind Dir: {wind_dir}°, Wind Speed: {wind_speed_kmh} km/h, "
                f"Pressure: {pressure_hpa} hPa, Rain 1h: {rain_1h_mm} mm"
            )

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

