import requests

# Endpoint API untuk METAR dengan parameter ICAO WARR dan format JSON
url = "https://aviationweather.gov/api/data/metar"
params = {
    "ids": "WARR",
    "format": "json"
}

try:
    response = requests.get(url, params=params, timeout=10)
    response.raise_for_status()
    
    # Memastikan ada data yang dikembalikan (API mengembalikan status 204 jika kosong)
    if response.status_code == 200:
        data = response.json()
        if data:
            metar_warr = data[0]
            print("Stasiun:", metar_warr.get("icaoId"))
            print("Waktu Observasi:", metar_warr.get("reportTime"))
            print("Suhu (°C):", metar_warr.get("temp"))
            print("Titik Embun (°C):", metar_warr.get("dewp"))
            print("Arah Angin (°):", metar_warr.get("wdir"))
            print("Kecepatan Angin (kt):", metar_warr.get("wspd"))
            print("Tekanan Udara (hPa):", metar_warr.get("altim"))
            print("Teks Mentah (Raw):", metar_warr.get("rawOb"))
        else:
            print("Data tidak ditemukan.")
    else:
        print(f"Tidak ada data tersedia (Status Code: {response.status_code})")

except requests.exceptions.RequestException as e:
    print(f"Terjadi kesalahan koneksi: {e}")
