import logging
import colorsys
import subprocess
import threading

import psutil
from flask import Flask, jsonify, request

HOST         = "0.0.0.0"
PORT         = 5000
VALID_EFFECTS = {"static", "rainbow", "wave", "breathing"}

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s  %(levelname)-7s  %(message)s",
                    datefmt="%H:%M:%S")
log = logging.getLogger("server")

app = Flask(__name__)

_light_state = {"r": 255, "g": 255, "b": 255, "effect": "static", "brightness": 50}
_light_lock  = threading.Lock()


@app.route("/stats", methods=["GET"])
def stats():
    cpu  = psutil.cpu_percent(interval=0.2)
    ram  = psutil.virtual_memory().percent
    temp = _read_cpu_temp()
    log.info("stats → cpu=%.1f%%  ram=%.1f%%  temp=%s°C", cpu, ram, temp)
    return jsonify({"cpu": cpu, "ram": ram, "temp": temp})


def _read_cpu_temp() -> float | None:
    try:
        temps = psutil.sensors_temperatures()
        for key in ("cpu_thermal", "coretemp", "k10temp"):
            if key in temps and temps[key]:
                return round(temps[key][0].current, 1)
    except (AttributeError, NotImplementedError):
        pass
    try:
        raw = subprocess.check_output(["vcgencmd", "measure_temp"],
                                      timeout=2, stderr=subprocess.DEVNULL).decode()
        return float(raw.strip().removeprefix("temp=").removesuffix("'C"))
    except Exception:
        return None


@app.route("/light/color", methods=["POST"])
def light_color():
    body = request.get_json(force=True, silent=True) or {}
    try:
        r = _clamp(int(body["r"]), 0, 255)
        g = _clamp(int(body["g"]), 0, 255)
        b = _clamp(int(body["b"]), 0, 255)
    except (KeyError, ValueError, TypeError):
        return jsonify({"error": "expected { r, g, b } integers (0–255)"}), 400
    with _light_lock:
        _light_state.update(r=r, g=g, b=b)
        _apply_lighting(_light_state)
    return jsonify({"ok": True})


@app.route("/light/effect", methods=["POST"])
def light_effect():
    body   = request.get_json(force=True, silent=True) or {}
    effect = str(body.get("effect", "")).lower()
    if effect not in VALID_EFFECTS:
        return jsonify({"error": f"effect must be one of {sorted(VALID_EFFECTS)}"}), 400
    with _light_lock:
        _light_state["effect"] = effect
        _apply_lighting(_light_state)
    return jsonify({"ok": True})


@app.route("/light/brightness", methods=["POST"])
def light_brightness():
    body = request.get_json(force=True, silent=True) or {}
    try:
        value = _clamp(int(body["value"]), 0, 100)
    except (KeyError, ValueError, TypeError):
        return jsonify({"error": "expected { value: int } (0–100)"}), 400
    with _light_lock:
        _light_state["brightness"] = value
        _apply_lighting(_light_state)
    return jsonify({"ok": True})


try:
    from rpi_keyboard_config import RPiKeyboardConfig
    _kb = RPiKeyboardConfig()
    HAS_KB_LIB = True
except ImportError:
    log.warning("rpi-keyboard-config not found, using CLI fallback.")
    HAS_KB_LIB = False


def _rgb_to_hue(r: int, g: int, b: int) -> int:
    h, _, _ = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
    return int(h * 255)


def _apply_lighting(state: dict) -> None:
    raw_brightness = int(state["brightness"] * 2.55)
    effect = state["effect"]
    r, g, b = state["r"], state["g"], state["b"]
    hue = _rgb_to_hue(r, g, b)

    if HAS_KB_LIB:
        try:
            _kb.set_brightness(raw_brightness)
            if effect == "static":
                _kb.set_mode(1); _kb.set_color(r, g, b)
            elif effect == "breathing":
                _kb.set_hue(hue); _kb.set_mode(6)
            elif effect == "wave":
                _kb.set_hue(hue); _kb.set_mode(28)
            elif effect == "rainbow":
                _kb.set_mode(22)
            return
        except Exception as e:
            log.error("Native lib failed, falling back to CLI: %s", e)

    try:
        subprocess.run(["rpi-keyboard-config", "brightness", str(raw_brightness)], check=False)
        if effect == "static":
            subprocess.run(["rpi-keyboard-config", "leds", "set", "--colour",
                            f"rgb({r},{g},{b})"], check=False)
        elif effect == "breathing":
            subprocess.run(["rpi-keyboard-config", "effect", "Breathing",
                            "--hue", str(hue)], check=False)
        elif effect == "wave":
            subprocess.run(["rpi-keyboard-config", "effect", "Hue Wave",
                            "--hue", str(hue)], check=False)
        elif effect == "rainbow":
            subprocess.run(["rpi-keyboard-config", "effect", "Rainbow Beacon"], check=False)
    except Exception as e:
        log.error("CLI fallback failed: %s", e)


@app.route("/reboot", methods=["POST"])
def reboot():
    log.warning("Reboot requested")
    threading.Timer(1.0, lambda: subprocess.run(["sudo", "reboot"])).start()
    return jsonify({"ok": True})


@app.route("/shutdown", methods=["POST"])
def shutdown():
    log.warning("Shutdown requested")
    threading.Timer(1.0, lambda: subprocess.run(["sudo", "shutdown", "-h", "now"])).start()
    return jsonify({"ok": True})


def _clamp(value: int, lo: int, hi: int) -> int:
    return max(lo, min(hi, value))


if __name__ == "__main__":
    log.info("Starting server on %s:%d", HOST, PORT)
    app.run(host=HOST, port=PORT, debug=False, threaded=True)


# Systemd unit (save to /etc/systemd/system/dashboard.service):
#
# [Unit]
# Description=UNIHIKER Dashboard Server
# After=network.target
#
# [Service]
# ExecStart=/usr/bin/python3 /home/pi/server.py
# WorkingDirectory=/home/pi
# Restart=always
# User=pi
#
# [Install]
# WantedBy=multi-user.target
#
# sudo systemctl daemon-reload && sudo systemctl enable dashboard && sudo systemctl start dashboard
