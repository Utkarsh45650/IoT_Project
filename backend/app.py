import atexit
import os
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory, session

from serial_reader import SerialVitalsReader
from database import (
    add_reading,
    authenticate_user,
    create_user_account,
    get_user,
    get_user_dashboard_data,
)

BASE_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = BASE_DIR.parent / "frontend"

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET", "dev_secret_key_change_in_production")

SERIAL_PORT = os.getenv("SERIAL_PORT", "COM10")
SERIAL_BAUD = int(os.getenv("SERIAL_BAUD", "115200"))

reader = SerialVitalsReader(port=SERIAL_PORT, baudrate=SERIAL_BAUD)
reader.start()
atexit.register(reader.stop)


@app.get("/api/health")
def api_health():
    data = reader.get_data()
    return jsonify(
        {
            "ok": True,
            "serial_connected": data["serial_connected"],
            "port": data["port"],
            "configured_port": SERIAL_PORT,
            "error": data["error"],
        }
    )


@app.get("/api/vitals")
def api_vitals():
    return jsonify(reader.get_data())


@app.get("/api/dashboard/data")
def api_dashboard_data():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"ok": False, "error": "Not logged in"}), 401

    dashboard_data = get_user_dashboard_data(user_id)
    if not dashboard_data:
        session.clear()
        return jsonify({"ok": False, "error": "Session expired"}), 401

    return jsonify(
        {
            "ok": True,
            "profile": {
                "user_id": dashboard_data["user_id"],
                "username": dashboard_data["username"],
                "created_at": dashboard_data["created_at"],
            },
            "summary": dashboard_data["summary"],
            "readings": dashboard_data["readings"],
            "live": reader.get_data(),
        }
    )


@app.post("/api/auth/signup")
def auth_signup():
    payload = request.get_json(silent=True) or {}
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", ""))

    ok, result = create_user_account(username, password)
    if not ok:
        return jsonify({"ok": False, "error": result}), 400

    user_id = result
    session["user_id"] = user_id

    return jsonify({"ok": True, "user_id": user_id, "username": username})


@app.post("/api/auth/login")
def auth_login():
    payload = request.get_json(silent=True) or {}
    username = str(payload.get("username", "")).strip()
    password = str(payload.get("password", ""))

    ok, result = authenticate_user(username, password)
    if not ok:
        return jsonify({"ok": False, "error": result}), 401

    user_id = result
    user_data = get_user(user_id)
    session["user_id"] = user_id

    return jsonify(
        {
            "ok": True,
            "user_id": user_id,
            "username": user_data.get("username", username),
            "readings_count": len(user_data.get("readings", {}).get("vitals", [])),
        }
    )


@app.get("/api/auth/current")
def auth_current():
    user_id = session.get("user_id")

    if not user_id:
        return jsonify({
            "ok": True,
            "user_id": None,
            "username": None,
            "logged_in": False
        })

    user_data = get_user(user_id)
    if not user_data:
        session.clear()
        return jsonify({
            "ok": True,
            "user_id": None,
            "username": None,
            "logged_in": False
        })

    return jsonify({
        "ok": True,
        "user_id": user_id,
        "username": user_data.get("username"),
        "logged_in": True,
        "readings_count": len(user_data.get("readings", {}).get("vitals", []))
    })


@app.get("/api/user/current")
def get_current_user_legacy():
    return auth_current()


@app.post("/api/reading/save")
def save_reading():
    user_id = session.get("user_id")
    if not user_id:
        return jsonify({"ok": False, "error": "Not logged in"}), 401

    payload = request.get_json(silent=True) or {}
    hr = payload.get("heart_rate")
    spo2 = payload.get("spo2")
    temperature_c = payload.get("temperature_c")

    if hr is None or spo2 is None:
        return jsonify({"ok": False, "error": "heart_rate and spo2 required"}), 400

    temp_value = float(temperature_c) if temperature_c is not None else None
    ok = add_reading(user_id, int(hr), int(spo2), temp_value)
    if not ok:
        return jsonify({"ok": False, "error": "Failed to save"}), 500

    return jsonify({"ok": True, "saved": True})


@app.post("/api/auth/logout")
def auth_logout():
    session.clear()
    return jsonify({"ok": True})


@app.post("/api/user/logout")
def logout_legacy():
    return auth_logout()


@app.post("/api/serial/write")
def api_serial_write():
    payload = request.get_json(silent=True) or {}
    message = str(payload.get("message", "")).strip()

    if not message:
        return jsonify({"ok": False, "error": "message is required"}), 400

    ok, error = reader.write_line(message)
    if not ok:
        return jsonify({"ok": False, "error": error}), 503

    upper = message.upper()
    if upper in ("RETAKE", "TAKE_ANOTHER", "NEW_READING"):
        reader.set_manual_status("calculating")
    elif upper in ("SENSOR_ON", "ON", "START"):
        reader.set_manual_status("waiting_for_finger")
    elif upper in ("SENSOR_OFF", "OFF", "STOP"):
        reader.set_manual_status("off")

    return jsonify({"ok": True, "sent": message})


@app.get("/")
def index():
    return send_from_directory(FRONTEND_DIR, "login.html")


@app.get("/login")
def login_page():
    return send_from_directory(FRONTEND_DIR, "login.html")


@app.get("/signup")
def signup_page():
    return send_from_directory(FRONTEND_DIR, "signup.html")


@app.get("/dashboard")
def dashboard_page():
    return send_from_directory(FRONTEND_DIR, "index.html")


@app.get("/history")
def history_page():
    return send_from_directory(FRONTEND_DIR, "history.html")


@app.get("/<path:filename>")
def frontend_assets(filename):
    return send_from_directory(FRONTEND_DIR, filename)


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False, use_reloader=False)
