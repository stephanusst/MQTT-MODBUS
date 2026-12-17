import threading
import time
import aprslib

# --- CONFIGURATION ---
CALLSIGN = "YD3CLA-10"      # Your amateur radio callsign + SSID
PASSCODE = "21924"          # Your 5-digit APRS-IS passcode
TOCALL = "AP9UAG"           # Destination callsign

# Beacon Details
LATITUDE = "0720.48S"
LONGITUDE = "11243.83E"
SYMBOL = "\\"               # Alternate symbol table
SYMBOL_CODE = "j"
COURSE_SPEED = "000/000"
COMMENT = "Raspberry Pi APRS Bot. Send commands."

BEACON_INTERVAL = 300       # Interval kirim beacon dalam detik (mis. 300s = 5 menit)
APRS_HOST = "rotate.aprs2.net"
APRS_PORT = 14580


def build_beacon_packet():
    payload = f"!{LATITUDE}{SYMBOL}{LONGITUDE}{SYMBOL_CODE}{COURSE_SPEED} {COMMENT}"
    return f"{CALLSIGN}>{TOCALL}:{payload}"


def send_single_beacon(ais):
    packet = build_beacon_packet()
    print(f"[BEACON] Mengirim: {packet}")
    ais.sendall(packet)


def beacon_loop(ais):
    while True:
        try:
            send_single_beacon(ais)
        except Exception as e:
            print(f"[BEACON ERROR] {e}")
        time.sleep(BEACON_INTERVAL)


def handle_packet(packet):
    """Dipanggil setiap ada paket APRS yang masuk sesuai filter."""
    try:
        parsed = aprslib.parse(packet)
        msg_text = parsed.get("message_text", "").strip()
        src_call = parsed.get("from", "")
        addressee = parsed.get("addressee", "").strip()

        # Proses hanya jika paket berupa message yang ditujukan ke CALLSIGN ini
        if parsed.get("format") == "message" and addressee == CALLSIGN:
            print(f"[CMD MASUK] Dari {src_call}: {msg_text}")
            handle_command(src_call, msg_text)
    except aprslib.ParseError:
        pass
    except Exception as e:
        print(f"[PARSE ERROR] {e}")


def handle_command(sender, cmd):
    """Contoh penanganan perintah sederhana."""
    cmd_upper = cmd.upper()
    if cmd_upper == "PING":
        print(f"-> Balas PONG ke {sender}")
    elif cmd_upper == "STATUS":
        print(f"-> Kirim status bot ke {sender}")
    else:
        print(f"-> Perintah tidak dikenal dari {sender}: {cmd}")


def main():
    # Filter agar hanya menerima paket yang ditujukan ke CALLSIGN ini
    ais = aprslib.IS(
        CALLSIGN,
        passwd=PASSCODE,
        host=APRS_HOST,
        port=APRS_PORT,
    )
    ais.set_filter(f"g/{CALLSIGN}")

    try:
        print("Menghubungkan ke APRS-IS...")
        ais.connect()
        print("Terhubung.")

        # Kirim beacon pertama langsung saat startup, lalu jalankan loop di thread terpisah
        t = threading.Thread(target=beacon_loop, args=(ais,), daemon=True)
        t.start()

        # Mendengarkan paket masuk secara berkelanjutan
        print("Menunggu pesan/perintah masuk...")
        ais.consumer(handle_packet, raw=True)

    except KeyboardInterrupt:
        print("\nDihentikan oleh pengguna.")
    except Exception as e:
        print(f"Terjadi kesalahan: {e}")
    finally:
        ais.close()
        print("Koneksi ditutup.")


if __name__ == "__main__":
    main()