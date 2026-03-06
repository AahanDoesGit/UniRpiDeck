# UniRpiDeck

A touchscreen dashboard for the **DFRobot UNIHIKER M10** that controls a **Raspberry Pi 500** over the local network.

## Features

- Live system stats (CPU, RAM, Temperature) polled every 3 s
- Keyboard backlight control — color, effect, brightness
- Reboot / Shutdown with confirmation dialog
- Lightweight Tkinter UI optimised for 240 × 320 px

## Project Structure

| File | Runs on | Purpose |
|---|---|---|
| `main.py` | UNIHIKER | App entry point, screen manager |
| `dashboard_screen.py` | UNIHIKER | Main stats + navigation screen |
| `keyboard_screen.py` | UNIHIKER | Backlight color / effect / brightness |
| `system_controls.py` | UNIHIKER | Reboot / Shutdown buttons & confirm dialog |
| `api_client.py` | UNIHIKER | HTTP client for the RPi server |
| `server.py` | Raspberry Pi | Flask API server |

## Setup

### Raspberry Pi (server)

```bash
pip install flask psutil
python3 server.py
```

Optional — run as a systemd service (see comments at the bottom of `server.py`).

### UNIHIKER (client)

Edit `api_client.py` and set `RPI_HOST` to your Pi's local IP:

```python
RPI_HOST = "http://192.xxx.xx.xx:5000"
```

Then:

```bash
python3 main.py
```

## Keyboard Effects

| Effect | Description |
|---|---|
| Static | Solid color |
| Rainbow | Full spectrum cycle |
| Wave | Hue wave using selected color |
| Breathing | Pulse using selected color |

Requires `rpi-keyboard-config` on the Pi (falls back to CLI if not available).
📖 Official LED command reference: [Raspberry Pi Keyboard — Advanced LED control](https://www.raspberrypi.com/documentation/computers/keyboard-computers.html#advanced-led)
