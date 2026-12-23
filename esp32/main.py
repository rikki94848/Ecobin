import network
import ujson
import urequests
import time
from machine import Pin, time_pulse_us

# === PENGATURAN ===
WIFI_SSID = "ISI_NAMA_WIFI"  # Jika pakai Wokwi, ganti ke "Wokwi-GUEST"
WIFI_PASS = "ISI_PASSWORD"  # Jika pakai Wokwi, kosongkan ""
API_URL = "http://192.168.43.15:5000/api/sensor"  # Ganti ke IPv4 laptop (atau URL tunnel jika pakai Wokwi)

BATAS_PENUH = 10.0
INTERVAL_KIRIM_MS = 2000

# === PIN GPIO ESP32 ===
trig = Pin(18, Pin.OUT)
echo = Pin(19, Pin.IN)
led_hijau = Pin(25, Pin.OUT)
led_merah = Pin(26, Pin.OUT)
buzzer = Pin(27, Pin.OUT)

trig.value(0)
led_hijau.value(0)
led_merah.value(0)
buzzer.value(0)


def konek_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print("Menghubungkan ke Wi-Fi:", WIFI_SSID)
        wlan.connect(WIFI_SSID, WIFI_PASS)
        batas = 20
        while not wlan.isconnected() and batas > 0:
            time.sleep(0.5)
            batas -= 1
    if wlan.isconnected():
        print("Wi-Fi terhubung! IP:", wlan.ifconfig()[0])
    else:
        print("Wi-Fi gagal terhubung — tetap lanjut mode lokal.")
    return wlan


def ukur_jarak():
    trig.value(0)
    time.sleep_us(2)
    trig.value(1)
    time.sleep_us(10)
    trig.value(0)

    durasi = time_pulse_us(echo, 1, 30000)  # Timeout 30 ms (~5 m)
    if durasi < 0:
        return None
    return round((durasi * 0.0343) / 2, 2)


def kirim_ke_web(jarak, status):
    res = None
    try:
        payload = ujson.dumps(
            {
                "device": "ecobin-esp32",
                "jarak_cm": jarak,
                "status": status,
            }
        )
        res = urequests.post(
            API_URL,
            data=payload,
            headers={"Content-Type": "application/json"},
        )
        print("Kirim web:", res.status_code)
    except Exception as err:
        print("Gagal kirim ke web:", err)
    finally:
        if res is not None:
            res.close()


wlan = konek_wifi()
terakhir_kirim = time.ticks_add(time.ticks_ms(), -INTERVAL_KIRIM_MS)

print("EcoBin-ESP32 aktif...")
while True:
    jarak = ukur_jarak()
    if jarak is None:
        print("Sensor tidak terbaca")
        time.sleep(0.5)
        continue

    if jarak < BATAS_PENUH:
        status = "PENUH"
        led_hijau.value(0)
        led_merah.value(1)
        buzzer.value(1)
    else:
        status = "AMAN"
        led_hijau.value(1)
        led_merah.value(0)
        buzzer.value(0)

    print("Jarak:", jarak, "cm | Status:", status)

    sekarang = time.ticks_ms()
    if (
        wlan.isconnected()
        and time.ticks_diff(sekarang, terakhir_kirim) >= INTERVAL_KIRIM_MS
    ):
        kirim_ke_web(jarak, status)
        terakhir_kirim = sekarang

    time.sleep(0.4)
