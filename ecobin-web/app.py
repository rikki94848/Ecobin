from collections import deque
from datetime import datetime
from flask import Flask, jsonify, render_template, request

app = Flask(__name__)

BATAS_PENUH_CM = 10.0   # Jarak <= atau < 10 cm dianggap penuh
TINGGI_TONG_CM = 40.0   # Sesuaikan dengan tinggi tong sampah aslimu (cm)

data_terbaru = {
    "device": "-",
    "jarak_cm": None,
    "status": "MENUNGGU",
    "persen": 0,
    "waktu": "-",
}
riwayat = deque(maxlen=20)


def hitung_persen(jarak):
    persen = ((TINGGI_TONG_CM - jarak) / (TINGGI_TONG_CM - BATAS_PENUH_CM)) * 100
    return max(0, min(100, round(persen)))


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/sensor", methods=["POST"])
def terima_data():
    payload = request.get_json(silent=True)
    if not payload or "jarak_cm" not in payload:
        return jsonify({"error": "Field 'jarak_cm' wajib dikirim"}), 400

    try:
        jarak = round(float(payload["jarak_cm"]), 2)
    except (TypeError, ValueError):
        return jsonify({"error": "'jarak_cm' harus berupa angka"}), 400

    if jarak < 0:
        return jsonify({"error": "'jarak_cm' tidak boleh negatif"}), 400

    status = payload.get("status")
    if status not in ("PENUH", "AMAN"):
        status = "PENUH" if jarak < BATAS_PENUH_CM else "AMAN"

    entri = {
        "device": str(payload.get("device", "unknown")),
        "jarak_cm": jarak,
        "status": status,
        "persen": hitung_persen(jarak),
        "waktu": datetime.now().strftime("%H:%M:%S"),
    }

    data_terbaru.update(entri)
    riwayat.appendleft(entri)
    return jsonify({"ok": True, "data": entri}), 200


@app.route("/api/sensor", methods=["GET"])
def ambil_data():
    return jsonify({
        "terbaru": data_terbaru,
        "riwayat": list(riwayat),
        "batas_penuh_cm": BATAS_PENUH_CM,
        "tinggi_tong_cm": TINGGI_TONG_CM,
    })


if __name__ == "__main__":
    # host="0.0.0.0" wajib agar ESP32 / RPi di Wi-Fi yang sama bisa mengakses laptop
    app.run(host="0.0.0.0", port=5000, debug=True)