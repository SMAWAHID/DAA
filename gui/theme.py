"""Colours, fonts, ttk styles and small shared widgets."""
import queue
import threading
import tkinter as tk
from tkinter import ttk

BG = "#f4f6fb"
PANEL = "#ffffff"
BORDER = "#e1e6ef"
TEXT = "#1c2333"
MUTED = "#6b7385"
ACCENT = "#2f6fdf"
ACCENT_DARK = "#2457b5"
ACCENT_SOFT = "#e8f0fe"
RED = "#e5484d"
GREEN = "#1f9d55"
ORANGE = "#e07b28"
PURPLE = "#8e4ec6"
STRIP = "#dff3e6"
POINT = "#3b4252"
DEPTH_COLOURS = ["#2f6fdf", "#8e4ec6", "#0e9f9a", "#e07b28", "#d6409f", "#6b7385"]

FONT = ("Segoe UI", 10)
FONT_SMALL = ("Segoe UI", 9)
FONT_BOLD = ("Segoe UI Semibold", 10)
FONT_TITLE = ("Segoe UI Semibold", 15)
FONT_H2 = ("Segoe UI Semibold", 11)
FONT_STAT = ("Segoe UI Semibold", 13)
FONT_MONO = ("Consolas", 10)

SCALE = 1.0   # screen DPI / 96, set by apply_style


def px(n):
    """Scale a 96-DPI pixel size to the current display."""
    return int(n * SCALE)


def apply_style(root):
    global SCALE
    SCALE = max(1.0, root.winfo_fpixels("1i") / 96)
    root.configure(bg=BG)
    style = ttk.Style(root)
    style.theme_use("clam")
    style.configure(".", background=BG, foreground=TEXT, font=FONT, bordercolor=BORDER,
                    lightcolor=BORDER, darkcolor=BORDER, troughcolor=BORDER)
    style.configure("TFrame", background=BG)
    style.configure("Panel.TFrame", background=PANEL)
    style.configure("Header.TFrame", background=PANEL)
    style.configure("TLabel", background=BG, foreground=TEXT)
    style.configure("Panel.TLabel", background=PANEL)
    style.configure("Muted.TLabel", background=PANEL, foreground=MUTED, font=FONT_SMALL)
    style.configure("Title.TLabel", background=PANEL, font=FONT_TITLE)
    style.configure("H2.TLabel", background=PANEL, font=FONT_H2)
    style.configure("StatValue.TLabel", background=PANEL, font=FONT_BOLD)
    style.configure("StatLabel.TLabel", background=PANEL, foreground=MUTED)
    style.configure("TButton", padding=(12, 6), background="#eef1f7", relief="flat")
    style.map("TButton", background=[("active", ACCENT_SOFT), ("disabled", BG)],
              foreground=[("disabled", MUTED)])
    style.configure("Accent.TButton", background=ACCENT, foreground="white",
                    font=FONT_BOLD, bordercolor=ACCENT)
    style.map("Accent.TButton", background=[("active", ACCENT_DARK), ("disabled", BORDER)],
              foreground=[("disabled", MUTED)])
    style.configure("TNotebook", background=BG, borderwidth=0, tabmargins=(0, 6, 0, 0))
    style.configure("TNotebook.Tab", padding=(18, 8), font=FONT_BOLD, background=BG,
                    foreground=MUTED, borderwidth=0)
    style.map("TNotebook.Tab", background=[("selected", PANEL)],
              foreground=[("selected", ACCENT)])
    style.configure("Treeview", background=PANEL, fieldbackground=PANEL, rowheight=px(26),
                    borderwidth=0)
    style.configure("Treeview.Heading", font=FONT_BOLD, background=BG, relief="flat")
    style.map("Treeview", background=[("selected", ACCENT_SOFT)],
              foreground=[("selected", TEXT)])
    style.configure("TCheckbutton", background=PANEL)
    style.configure("TScale", background=PANEL)
    style.configure("TSpinbox", arrowsize=12)
    style.configure("TPanedwindow", background=BG)
    style.configure("Sash", sashthickness=px(8), gripcount=0, background=BG,
                    lightcolor=BG, bordercolor=BG)
    style.configure("Toggle.TButton", padding=(10, 3), font=FONT_SMALL, background="#eef1f7")
    style.map("Toggle.TButton", background=[("active", ACCENT_SOFT)])
    style.configure("Horizontal.TProgressbar", background=ACCENT, troughcolor=BORDER,
                    thickness=4)
    return style


class Card(ttk.Frame):
    """White rounded-looking panel with an optional title."""

    def __init__(self, parent, title=None, padding=12):
        super().__init__(parent, style="Panel.TFrame", padding=padding)
        if title:
            ttk.Label(self, text=title, style="H2.TLabel").pack(anchor="w", pady=(0, 6))


class Stat(ttk.Frame):
    """One 'label ........ value' row in a statistics panel."""

    def __init__(self, parent, label, value="-"):
        super().__init__(parent, style="Panel.TFrame")
        ttk.Label(self, text=label, style="StatLabel.TLabel").pack(side="left")
        self.var = tk.StringVar(value=value)
        self.value = ttk.Label(self, textvariable=self.var, style="StatValue.TLabel")
        self.value.pack(side="right")

    def set(self, value, colour=TEXT):
        self.var.set(value)
        self.value.configure(foreground=colour)


class Collapsible:
    """One child of a PanedWindow that can be hidden and brought back in place.

    The user can also drag the divider to resize it; hiding gives its space to
    the other panes, which redraw themselves through their <Configure> events.
    """

    def __init__(self, paned, child, index, weight=0, button=None, names=("panel", "panel")):
        self.paned, self.child, self.index, self.weight = paned, child, index, weight
        self.button, self.names = button, names
        self.shown = True

    def toggle(self):
        if self.shown:
            self.paned.forget(self.child)
        elif self.index == "end":
            self.paned.add(self.child, weight=self.weight)
        else:
            self.paned.insert(self.index, self.child, weight=self.weight)
        self.shown = not self.shown
        if self.button is not None:
            self.button.configure(text=("Hide " if self.shown else "Show ") + self.names[0])


def reflow(row, left, right):
    """Grid two groups side by side, or stack them when the row is too narrow.

    Re-grids only when the layout actually changes, so the <Configure> it
    triggers cannot loop.
    """
    row.columnconfigure(1, weight=1)
    left.grid(row=0, column=0, sticky="w")
    right.grid(row=0, column=1, sticky="e")
    state = {"stacked": False}

    def check(_event=None):
        need = left.winfo_reqwidth() + right.winfo_reqwidth() + 24
        stacked = row.winfo_width() < need
        if stacked != state["stacked"]:
            state["stacked"] = stacked
            if stacked:
                right.grid(row=1, column=0, columnspan=2, sticky="w", pady=(6, 0))
            else:
                right.grid(row=0, column=1, columnspan=1, sticky="e", pady=0)

    row.bind("<Configure>", check, add="+")


class Worker:
    """Runs a function off the Tk thread and delivers its result back on it.

    Tk widgets may only be touched from the main thread, so results travel
    through a queue that the main loop polls.
    """

    def __init__(self, root):
        self.root = root
        self.queue = queue.Queue()
        self.root.after(50, self._poll)

    def submit(self, fn, on_done, on_error=None):
        def run():
            try:
                self.queue.put((on_done, fn(), None))
            except Exception as exc:  # reported in the UI instead of lost in a thread
                self.queue.put((on_error, None, exc))
        threading.Thread(target=run, daemon=True).start()

    def post(self, callback, value):
        """Thread-safe: schedule callback(value) on the Tk thread."""
        self.queue.put((callback, value, None))

    def _poll(self):
        try:
            while True:
                callback, value, exc = self.queue.get_nowait()
                if exc is not None:
                    if callback:
                        callback(exc)
                elif callback:
                    callback(value)
        except queue.Empty:
            pass
        self.root.after(50, self._poll)


def shorten(digits, keep=24):
    """'123...789 (n digits)' for long decimal strings."""
    sign = "-" if digits.startswith("-") else ""
    d = digits.lstrip("-")
    if len(d) <= 2 * keep + 3:
        return digits
    return f"{sign}{d[:keep]}…{d[-keep:]}  ({len(d):,} digits)"
