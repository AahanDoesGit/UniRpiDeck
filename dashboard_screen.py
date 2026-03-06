import tkinter as tk
import threading
import api_client
from system_controls import make_power_row

POLL_INTERVAL_MS = 3000


class DashboardScreen(tk.Frame):
    def __init__(self, master, theme: dict, navigate):
        super().__init__(master, bg=theme["bg"])
        self._t        = theme
        self._navigate = navigate
        self._poll_job = None

        self._cpu_var  = tk.StringVar(value="–")
        self._ram_var  = tk.StringVar(value="–")
        self._temp_var = tk.StringVar(value="–")
        self._bar_items: dict[str, int] = {}

        self._build()

    def _build(self):
        t = self._t

        title_bar = tk.Frame(self, bg=t["surface"], height=28)
        title_bar.pack(fill="x")
        title_bar.pack_propagate(False)
        tk.Label(title_bar, text="RPi Dashboard", bg=t["surface"], fg=t["text"],
                 font=t["font_head"], anchor="w", padx=12).pack(fill="both", expand=True)

        _sep(self, t)

        stats_frame = tk.Frame(self, bg=t["bg"])
        stats_frame.pack(fill="x", padx=14, pady=(12, 10))
        self._build_stats(stats_frame)

        _sep(self, t)
        self._build_section("keyboard", [
            ("Keyboard", t["btn_bg"], t["btn_active"], lambda: self._navigate("keyboard")),
        ])

        _sep(self, t)

        sys_hdr = tk.Frame(self, bg=t["bg"])
        sys_hdr.pack(fill="x", padx=14, pady=(10, 4))
        tk.Label(sys_hdr, text="system", bg=t["bg"], fg=t["muted"],
                 font=t["font_small"], anchor="w").pack(side="left")

        power_row = make_power_row(self, t, self.winfo_toplevel())
        power_row.configure(bg=t["bg"])
        power_row.pack(pady=(4, 10))

    def _build_stats(self, parent: tk.Frame):
        t = self._t
        BAR_W, BAR_H = 100, 8
        rows = [
            ("CPU", self._cpu_var,  t["accent"]),
            ("RAM", self._ram_var,  t["bar_neutral"]),
            ("TMP", self._temp_var, t["bar_neutral"]),
        ]
        for key, var, color in rows:
            row = tk.Frame(parent, bg=t["bg"])
            row.pack(fill="x", pady=5)
            tk.Label(row, text=f"{key:<3}", bg=t["bg"], fg=t["muted"],
                     font=t["font_label"], width=3, anchor="w").pack(side="left")
            canvas = tk.Canvas(row, width=BAR_W, height=BAR_H,
                               bg=t["surface"], bd=0, highlightthickness=0)
            canvas.pack(side="left", padx=(8, 8))
            canvas.create_rectangle(0, 0, BAR_W, BAR_H, fill=t["border"], outline="")
            bar_id = canvas.create_rectangle(0, 0, 0, BAR_H, fill=color, outline="")
            self._bar_items[key] = (canvas, bar_id, BAR_W, color)
            tk.Label(row, textvariable=var, bg=t["bg"], fg=t["text"],
                     font=t["font_stat"], width=7, anchor="w").pack(side="left")

    def _build_section(self, label: str, buttons: list):
        t = self._t
        hdr = tk.Frame(self, bg=t["bg"])
        hdr.pack(fill="x", padx=14, pady=(10, 4))
        tk.Label(hdr, text=label, bg=t["bg"], fg=t["muted"],
                 font=t["font_small"], anchor="w").pack(side="left")
        btn_row = tk.Frame(self, bg=t["bg"])
        btn_row.pack(pady=(2, 8))
        for text, bg, active_bg, cmd in buttons:
            tk.Button(btn_row, text=text, bg=bg, fg=t["btn_fg"],
                      activebackground=active_bg, activeforeground=t["btn_fg"],
                      highlightbackground=bg, highlightthickness=0,
                      font=t["font_btn"], relief="flat", bd=0,
                      width=14, height=2, cursor="hand2", command=cmd).pack(side="left", padx=5)

    def on_resume(self):
        self._poll_job = True
        self._poll_stats()

    def on_pause(self):
        if self._poll_job not in (None, True):
            self.after_cancel(self._poll_job)
        self._poll_job = None

    def _poll_stats(self):
        threading.Thread(target=self._fetch_stats, daemon=True).start()

    def _fetch_stats(self):
        data = api_client.get_stats()
        self.after(0, self._update_stats, data)

    def _update_stats(self, data: dict):
        cpu  = data.get("cpu")
        ram  = data.get("ram")
        temp = data.get("temp")

        self._cpu_var.set(f"{cpu:.0f}%"   if cpu  is not None else "–")
        self._ram_var.set(f"{ram:.0f}%"   if ram  is not None else "–")
        self._temp_var.set(f"{temp:.0f}°C" if temp is not None else "–")

        self._update_bar("CPU", cpu  or 0, 100)
        self._update_bar("RAM", ram  or 0, 100)
        self._update_bar("TMP", temp or 0, 100)

        if self._poll_job is None:
            return
        self._poll_job = self.after(POLL_INTERVAL_MS, self._poll_stats)

    def _update_bar(self, key: str, value: float, max_val: float):
        canvas, bar_id, bar_w, _ = self._bar_items[key]
        canvas.coords(bar_id, 0, 0, int((value / max_val) * bar_w), 8)


def _sep(parent: tk.Frame, theme: dict):
    tk.Frame(parent, bg=theme["border"], height=1).pack(fill="x")
