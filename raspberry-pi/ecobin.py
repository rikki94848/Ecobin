import time
import requests
import RPi.GPIO as GPIO

# === PENGATURAN ===
API_URL = "http://192.168.43.15:5000/api/sensor"  # Ganti ke IPv4 laptop, atau http://127.0.0.1:5000/api/sensor jika Flask jalan di Pi
BATAS_PENUH = 10.0
INTERVAL_KIRIM = 2.0  # detik

# === PIN GPIO RASPBERRY PI 4 (BCM) ===
TRIG_PIN = 23  # Pin fisik 16
ECHO_PIN = 24  # Pin fisik 18 (wajib pembagi tegangan 1kΩ + 2kΩ jika sensor HC-SR04 5V)
LED_HIJAU_PIN = 17  # Pin fisik 11
LED_MERAH_PIN = 27  # Pin fisik 13
BUZZER_PIN = 22  # Pin fisik 15

GPIO.setmode(GPIO.BCM)
GPIO.setwarnings(False)

GPIO.setup(TRIG_PIN, GPIO.OUT)
GPIO.setup(ECHO_PIN, GPIO.IN)
GPIO.setup(LED_HIJAU_PIN, GPIO.OUT)
GPIO.setup(LED_MERAH_PIN, GPIO.OUT)
GPIO.setup(BUZZER_PIN, GPIO.OUT)

GPIO.output(TRIG_PIN, False)
GPIO.output(LED_HIJAU_PIN, False)
GPIO.output(LED_MERAH_PIN, False)
GPIO.output(BUZZER_PIN, False)


def ukur_jarak(timeout=0.04):
    GPIO.output(TRIG_PIN, False)
    time.sleep(0.000002)
    GPIO.output(TRIG_PIN, True)
    time.sleep(0.00001)
    GPIO.output(TRIG_PIN, False)

    batas_mulai = time.time() + timeout
    waktu_mulai = time.time()
    while GPIO.input(ECHO_PIN) == 0:
        waktu_mulai = time.time()
        if waktu_mulai > batas_mulai:
            return None

    batas_akhir = time.time() + timeout
    waktu_akhir = time.time()
    while GPIO.input(ECHO_PIN) == 1:
        waktu_akhir = time.time()
        if waktu_akhir > batas_akhir:
            return None

    durasi = waktu_akhir - waktu_mulai
    return round((durasi * 34300) / 2, 2)


def kirim_ke_web(jarak, status):
    try:
        res = requests.post(
            API_URL,
            json={
                "device": "ecobin-rpi4",
                "jarak_cm": jarak,
                "status": status,
            },
            timeout=2,
        )
        print("Kirim web:", res.status_code)
    except requests.RequestException as err:
        print("Gagal kirim ke web:", err)


terakhir_kirim = 0.0
time.sleep(0.2)
print("EcoBin-Pi aktif... (tekan Ctrl+C untuk berhenti)")

try:
    while True:
        jarak = ukur_jarak()
        if jarak is None:
            print("Sensor tidak terbaca")
            time.sleep(0.5)
            continue

        if jarak < BATAS_PENUH:
            status = "PENUH"
            GPIO.output(LED_HIJAU_PIN, False)
            GPIO.output(LED_MERAH_PIN, True)
            GPIO.output(BUZZER_PIN, True)
        else:
            status = "AMAN"
            GPIO.output(LED_HIJAU_PIN, True)
            GPIO.output(LED_MERAH_PIN, False)
            GPIO.output(BUZZER_PIN, False)

        print(f"Jarak: {jarak} cm | Status: {status}")

        sekarang = time.time()
        if sekarang - terakhir_kirim >= INTERVAL_KIRIM:
            kirim_ke_web(jarak, status)
            terakhir_kirim = sekarang

        time.sleep(0.4)
except KeyboardInterrupt:
    print("\nProgram dihentikan.")
finally:
    GPIO.cleanup()
