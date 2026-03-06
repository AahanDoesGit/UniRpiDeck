import tkinter as tk
import threading
import api_client


class ConfirmDialog(tk.Toplevel):
    def __init__(self, parent, theme: dict, message: str, on_confirm):
        super().__init__(parent)
        self._theme      = theme
        self._on_confirm = on_confirm

        self.overrideredirect(True)
        self.configure(bg=theme["surface"])

        pw, ph = parent.winfo_width(), parent.winfo_height()
        px, py = parent.winfo_rootx(), parent.winfo_rooty()
        dw, dh = 200, 110
        self.geometry(f"{dw}x{dh}+{px + (pw - dw)//2}+{py + (ph - dh)//2}")
        self.grab_set()
        self._build(message)

    def _build(self, message: str):
        t = self._theme
        tk.Frame(self, bg=t["border"], height=1).pack(fill="x")
        tk.Label(self, text="Confirm", bg=t["surface"], fg=t["text"],
                 font=t["font_head"], pady=8).pack(fill="x")
        tk.Label(self, text=message, bg=t["surface"], fg=t["muted"],
                 font=t["font_small"], wraplength=180).pack(fill="x", padx=12)

        btn_row = tk.Frame(self, bg=t["surface"], pady=10)
        btn_row.pack(fill="x", padx=16)
        _make_btn(btn_row, t, "Yes", t["danger"], t["danger_dim"],
                  command=self._on_yes, width=7).pack(side="left", padx=(0, 6))
        _make_btn(btn_row, t, "Cancel", t["btn_bg"], t["btn_active"],
                  command=self.destroy, width=7).pack(side="left")

    def _on_yes(self):
        self.destroy()
        self._on_confirm()


def confirm_then_run(parent, theme: dict, message: str, action_fn):
    ConfirmDialog(parent, theme, message,
                  on_confirm=lambda: threading.Thread(target=action_fn, daemon=True).start())


def make_power_row(parent: tk.Frame, theme: dict, root_window: tk.Tk) -> tk.Frame:
    t   = theme
    row = tk.Frame(parent, bg=t["bg"])
    _make_btn(row, t, "Reboot", t["btn_bg"], t["btn_active"],
              command=lambda: confirm_then_run(root_window, t, "Reboot the Raspberry Pi?", api_client.reboot),
              width=10).pack(side="left", padx=5)
    _make_btn(row, t, "Shutdown", t["danger"], t["danger_dim"],
              command=lambda: confirm_then_run(root_window, t, "Shut down the Raspberry Pi?", api_client.shutdown),
              width=10).pack(side="left", padx=5)
    return row


def _make_btn(parent, theme: dict, text: str, bg: str, active_bg: str,
              command=None, width: int = 11) -> tk.Button:
    return tk.Button(
        parent, text=text,
        bg=bg, fg=theme["btn_fg"],
        activebackground=active_bg, activeforeground=theme["btn_fg"],
        highlightbackground=bg, highlightthickness=0,
        font=theme["font_btn"], relief="flat", bd=0,
        width=width, height=2, cursor="hand2", command=command,
    )
