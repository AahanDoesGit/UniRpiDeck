import json
import urllib.request
import urllib.error
from typing import Any, Optional


RPI_HOST    = "http://192.xxx.xx.xx:5000"  # replace with your RPi's IP
API_TIMEOUT = 3


class APIError(Exception):
    """Raised when the RPi returns a non-2xx response or is unreachable."""


def _request(method: str, path: str, body: Optional[dict] = None) -> Any:
    """
    Low-level HTTP helper.
    Returns parsed JSON on success; raises APIError on failure.
    """
    url  = f"{RPI_HOST}{path}"
    data = json.dumps(body).encode() if body else None
    headers = {"Content-Type": "application/json"}

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=API_TIMEOUT) as resp:
            raw = resp.read().decode()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as exc:
        raise APIError(f"HTTP {exc.code} from {path}") from exc
    except Exception as exc:
        raise APIError(f"Connection failed: {exc}") from exc


# ── Public API functions ───────────────────────────────────────────────────────

def get_stats() -> dict:
    """
    Fetch current system statistics from the Raspberry Pi.

    Returns:
        { "cpu": 24.0, "ram": 41.0, "temp": 47.0 }
    On network error returns a sentinel dict so the UI can show "–" gracefully.
    """
    try:
        return _request("GET", "/stats")
    except APIError:
        return {"cpu": None, "ram": None, "temp": None}


def set_light_color(r: int, g: int, b: int) -> None:
    """Send an RGB color to the keyboard backlight."""
    _request("POST", "/light/color", {"r": r, "g": g, "b": b})


def set_light_effect(effect: str) -> None:
    """
    Activate a lighting effect.
    effect must be one of: "static", "rainbow", "wave", "breathing"
    """
    _request("POST", "/light/effect", {"effect": effect})


def set_brightness(value: int) -> None:
    """Set keyboard brightness (0–100)."""
    _request("POST", "/light/brightness", {"value": int(value)})


def reboot() -> None:
    """Send reboot command to the Raspberry Pi."""
    _request("POST", "/reboot")


def shutdown() -> None:
    """Send shutdown command to the Raspberry Pi."""
    _request("POST", "/shutdown")
