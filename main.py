import tkinter as tk
from dashboard_screen import DashboardScreen
from keyboard_screen import KeyboardScreen

SCREEN_W = 240
SCREEN_H = 320
APP_TITLE = "RPi Dashboard"

THEME = {
    "bg":          "#0f0f0f",
    "surface":     "#181818",
    "border":      "#1e1e1e",
    "text":        "#e6e6e6",
    "muted":       "#5a5a5a",
    "accent":      "#3ddc97",
    "accent_dim":  "#2aad72",
    "danger":      "#ff5c5c",
    "danger_dim":  "#cc4444",
    "btn_bg":      "#1f1f1f",
    "btn_fg":      "#e6e6e6",
    "btn_active":  "#2a2a2a",
    "bar_neutral": "#3a3a3a",
    "font_head":   ("Courier", 10, "bold"),
    "font_label":  ("Courier",  9),
    "font_stat":   ("Courier", 13, "bold"),
    "font_btn":    ("Courier",  9, "bold"),
    "font_small":  ("Courier",  8),
}


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_TITLE)
        self.geometry(f"{SCREEN_W}x{SCREEN_H}")
        self.resizable(False, False)
        self.configure(bg=THEME["bg"])
        # self.overrideredirect(True)  # uncomment for kiosk mode

        self._screens: dict[str, tk.Frame] = {}
        self._current: str | None = None

        self._build_screens()
        self.show("dashboard")

    def _build_screens(self):
        dashboard = DashboardScreen(self, THEME, navigate=self.show)
        keyboard  = KeyboardScreen(self, THEME, navigate=self.show)
        for name, screen in [("dashboard", dashboard), ("keyboard", keyboard)]:
            screen.place(x=0, y=0, width=SCREEN_W, height=SCREEN_H)
            self._screens[name] = screen

    def show(self, name: str):
        if self._current == name:
            return
        if self._current and hasattr(self._screens[self._current], "on_pause"):
            self._screens[self._current].on_pause()
        self._screens[name].tkraise()
        self._current = name
        if hasattr(self._screens[name], "on_resume"):
            self._screens[name].on_resume()


if __name__ == "__main__":
    app = App()
    app.mainloop()
