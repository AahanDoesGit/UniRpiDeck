import tkinter as tk
import threading
import api_client

COLOR_PRESETS = [
    ("Red",    "#ff3333", 255,  51,  51),
    ("Orange", "#ff8c00", 255, 140,   0),
    ("Yellow", "#ffe033", 255, 224,  51),
    ("Green",  "#33ff7a",  51, 255, 122),
    ("Blue",   "#33aaff",  51, 170, 255),
    ("Purple", "#bb55ff", 187,  85, 255),
    ("White",  "#e8e8e8", 232, 232, 232),
]

EFFECTS    = ["Static", "Rainbow", "Wave", "Breathing"]
CIRCLE_R   = 13
CIRCLE_GAP = 5


class KeyboardScreen(tk.Frame):
    def __init__(self, master, theme: dict, navigate):
        super().__init__(master, bg=theme["bg"])
        self._t           = theme
        self._navigate    = navigate
        self._active_color: tuple | None = None
        self._active_effect: str | None  = None
        self._brightness_var  = tk.IntVar(value=50)
        self._last_brightness = 50
        self._palette_active  = True
        self._color_circles: list[dict] = []
        self._effect_btns: dict[str, tk.Button] = {}
        self._build()

    def _build(self):
        t = self._t

        hdr = tk.Frame(self, bg=t["surface"], height=28)
        hdr.pack(fill="x")
        hdr.pack_propagate(False)
        tk.Button(hdr, text="←", bg=t["surface"], fg=t["btn_fg"],
                  activebackground=t["btn_active"], activeforeground=t["btn_fg"],
                  highlightbackground=t["surface"], highlightthickness=0,
                  font=t["font_head"], relief="flat", bd=0, padx=10, cursor="hand2",
                  command=lambda: self._navigate("dashboard")).pack(side="left")
        tk.Label(hdr, text="Keyboard Lighting", bg=t["surface"], fg=t["text"],
                 font=t["font_head"]).pack(side="left")

        _sep(self, t)
        self._section_label("color")
        self._build_color_row()

        _sep(self, t)
        self._section_label("effects")
        self._build_effects_grid()

        _sep(self, t)
        self._section_label("brightness")
        self._build_brightness()

    def _section_label(self, text: str):
        t = self._t
        tk.Label(self, text=text, bg=t["bg"], fg=t["muted"],
                 font=t["font_small"], anchor="w", padx=14).pack(fill="x", pady=(8, 3))

    def _build_color_row(self):
        t = self._t
        n     = len(COLOR_PRESETS)
        total = n * (CIRCLE_R * 2) + (n - 1) * CIRCLE_GAP
        cw    = total + 10
        ch    = CIRCLE_R * 2 + 10

        canvas = tk.Canvas(self, width=cw, height=ch, bg=t["bg"], bd=0, highlightthickness=0)
        canvas.pack(pady=(4, 8))
        self._color_canvas = canvas

        for i, (_, hex_color, r, g, b) in enumerate(COLOR_PRESETS):
            cx = 5 + i * (CIRCLE_R * 2 + CIRCLE_GAP) + CIRCLE_R
            cy = ch // 2

            ring = canvas.create_oval(
                cx - CIRCLE_R - 3, cy - CIRCLE_R - 3,
                cx + CIRCLE_R + 3, cy + CIRCLE_R + 3,
                outline=t["accent"], width=2, state="hidden",
            )
            circle = canvas.create_oval(
                cx - CIRCLE_R, cy - CIRCLE_R,
                cx + CIRCLE_R, cy + CIRCLE_R,
                fill=hex_color, outline="",
            )
            hit = canvas.create_oval(
                cx - CIRCLE_R - 6, cy - CIRCLE_R - 6,
                cx + CIRCLE_R + 6, cy + CIRCLE_R + 6,
                fill="", outline="",
            )

            info = {"ring": ring, "circle": circle, "rgb": (r, g, b), "hex": hex_color}
            self._color_circles.append(info)

            for tag in (hit, circle):
                canvas.tag_bind(tag, "<ButtonRelease-1>",
                                lambda e, inf=info: self._on_color_tap(inf))

    def _build_effects_grid(self):
        t    = self._t
        grid = tk.Frame(self, bg=t["bg"])
        grid.pack(pady=(4, 10))
        for idx, effect in enumerate(EFFECTS):
            row_i, col = divmod(idx, 2)
            btn = tk.Button(grid, text=effect, bg=t["btn_bg"], fg=t["btn_fg"],
                            activebackground=t["btn_active"], activeforeground=t["btn_fg"],
                            highlightbackground=t["btn_bg"], highlightthickness=0,
                            font=t["font_btn"], relief="flat", bd=0,
                            width=9, height=2, cursor="hand2",
                            command=lambda e=effect: self._on_effect_tap(e))
            btn.grid(row=row_i, column=col, padx=6, pady=4)
            self._effect_btns[effect] = btn

    def _build_brightness(self):
        t     = self._t
        outer = tk.Frame(self, bg=t["bg"])
        outer.pack(fill="x", padx=16, pady=(4, 8))
        self._brightness_label = tk.Label(outer, text="50%", bg=t["bg"], fg=t["text"],
                                          font=t["font_stat"], anchor="e")
        self._brightness_label.pack(fill="x")
        tk.Scale(outer, from_=0, to=100, orient="horizontal",
                 variable=self._brightness_var, bg=t["bg"], fg=t["muted"],
                 troughcolor=t["bar_neutral"], highlightthickness=0,
                 activebackground=t["accent"], sliderrelief="flat", bd=0,
                 showvalue=False, sliderlength=24,
                 command=self._on_brightness_change, length=206, width=22).pack()

    def _on_color_tap(self, info: dict):
        if not self._palette_active:
            return
        for c in self._color_circles:
            self._color_canvas.itemconfigure(c["ring"], state="hidden")
        self._color_canvas.itemconfigure(info["ring"], state="normal")
        self._active_color = info["rgb"]
        r, g, b = info["rgb"]
        threading.Thread(target=api_client.set_light_color, args=(r, g, b), daemon=True).start()

    def _on_effect_tap(self, effect: str):
        t = self._t
        for name, btn in self._effect_btns.items():
            if name == effect:
                btn.configure(bg=t["accent_dim"], fg=t["bg"], highlightbackground=t["accent_dim"])
            else:
                btn.configure(bg=t["btn_bg"], fg=t["btn_fg"], highlightbackground=t["btn_bg"])
        self._set_palette_active(effect != "Rainbow")
        self._active_effect = effect
        threading.Thread(target=api_client.set_light_effect,
                         args=(effect.lower(),), daemon=True).start()

    def _set_palette_active(self, active: bool):
        self._palette_active = active
        for c in self._color_circles:
            fill = c["hex"] if active else self._t["bar_neutral"]
            self._color_canvas.itemconfigure(c["circle"], fill=fill)
            if not active:
                self._color_canvas.itemconfigure(c["ring"], state="hidden")

    def _on_brightness_change(self, value: str):
        val = int(float(value))
        self._brightness_label.configure(text=f"{val}%")
        if val == self._last_brightness:
            return
        self._last_brightness = val
        threading.Thread(target=api_client.set_brightness, args=(val,), daemon=True).start()

    def on_resume(self):
        pass

    def on_pause(self):
        pass


def _sep(parent: tk.Frame, theme: dict):
    tk.Frame(parent, bg=theme["border"], height=1).pack(fill="x")
