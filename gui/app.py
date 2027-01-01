"""Main window: header, dataset browser, and the three tabs."""
import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from part2.dataset_io import CLOSEST_PAIR, DatasetError, read_dataset
from part2.generate_datasets import CP_DIR, DATASET_DIR, IM_DIR

from . import theme as T
from .benchmark_view import BenchmarkView
from .closest_pair_view import ClosestPairView
from .multiplication_view import MultiplicationView

GROUP = ("Syed Mawahid (24K-1041)\nNaheel Muhammad Siddiqui (24K-0830)\n"
         "Muhammad Sohaib (24K-0577)")
GROUP_SHORT = "24K-1041 · 24K-0830 · 24K-0577"


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Divide & Conquer Visualizer")
        T.apply_style(self)
        self.minsize(T.px(900), T.px(580))
        try:
            self.state("zoomed")         # maximised on Windows
        except tk.TclError:
            self.geometry(f"{T.px(1400)}x{T.px(860)}")
        self.worker = T.Worker(self)
        self._build()
        self._fill_browser()

    def _build(self):
        header = ttk.Frame(self, style="Header.TFrame", padding=(14, 10))
        header.pack(fill="x")
        self.sidebar_btn = ttk.Button(header, text="☰", width=3, style="Toggle.TButton",
                                      command=self.toggle_sidebar)
        self.sidebar_btn.pack(side="left", padx=(0, 10))
        logo = tk.Canvas(header, width=40, height=40, bg=T.PANEL, highlightthickness=0)
        logo.create_rectangle(2, 2, 38, 38, fill=T.ACCENT, outline="")
        logo.create_line(20, 6, 20, 34, fill="white", width=2, dash=(3, 2))
        for x, y in ((9, 12), (14, 27), (27, 15), (31, 30)):
            logo.create_oval(x - 3, y - 3, x + 3, y + 3, fill="white", outline="")
        logo.pack(side="left", padx=(0, 12))
        titles = ttk.Frame(header, style="Header.TFrame")
        titles.pack(side="left")
        ttk.Label(titles, text="Divide & Conquer Visualizer", style="Title.TLabel").pack(
            anchor="w")
        ttk.Label(titles, style="Muted.TLabel",
                  text="Design and Analysis of Algorithms · closest pair of points and "
                       "Karatsuba integer multiplication").pack(anchor="w")
        ttk.Button(header, text="Open file…", style="Accent.TButton",
                   command=self.open_dialog).pack(side="right")
        self.group_lbl = ttk.Label(header, text=GROUP, style="Muted.TLabel", justify="right")
        self.group_lbl.pack(side="right", padx=16)
        self.subtitle = titles.winfo_children()[1]
        header.bind("<Configure>", self._fit_header, add="+")
        tk.Frame(self, height=1, bg=T.BORDER).pack(fill="x")

        # the status bar is packed before the body so the body can never squeeze it out
        self.status_var = tk.StringVar(value="Ready  ·  Ctrl+B datasets  ·  Ctrl+J side "
                                            "panel  ·  F11 full screen")
        status = ttk.Frame(self, style="Header.TFrame", padding=(14, 4))
        status.pack(fill="x", side="bottom")
        ttk.Label(status, textvariable=self.status_var, style="Muted.TLabel").pack(side="left")

        body = ttk.PanedWindow(self, orient="horizontal")
        body.pack(fill="both", expand=True, padx=(12, 0))

        side = ttk.Frame(body, width=T.px(260), padding=(0, 12, 0, 12))
        side.pack_propagate(False)
        card = T.Card(side, "Datasets")
        card.pack(fill="both", expand=True)
        ttk.Label(card, text="Click a file to load it, or use Open file… for any file.",
                  style="Muted.TLabel", wraplength=T.px(230)).pack(anchor="w", pady=(0, 6))
        self.browser = ttk.Treeview(card, columns=("size",), show="tree headings",
                                    selectmode="browse")
        self.browser.heading("#0", text="file")
        self.browser.heading("size", text="size")
        self.browser.column("#0", width=T.px(140))
        self.browser.column("size", width=T.px(90), anchor="e")
        self.browser.pack(fill="both", expand=True)
        self.browser.bind("<<TreeviewSelect>>", self._browse_select)
        self.info_var = tk.StringVar(value="")
        ttk.Label(card, textvariable=self.info_var, style="Muted.TLabel", wraplength=T.px(230),
                  justify="left").pack(anchor="w", pady=(8, 0))

        self.tabs = ttk.Notebook(body)
        body.add(side, weight=0)
        body.add(self.tabs, weight=1)
        self.sidebar = T.Collapsible(body, side, 0)
        self.cp_view = ClosestPairView(self.tabs, self)
        self.im_view = MultiplicationView(self.tabs, self)
        self.bench_view = BenchmarkView(self.tabs, self)
        self.tabs.add(self.cp_view, text="Closest pair")
        self.tabs.add(self.im_view, text="Integer multiplication")
        self.tabs.add(self.bench_view, text="Benchmarks")

        self.bind_all("<Control-b>", lambda e: self.toggle_sidebar())
        self.bind_all("<Control-j>", lambda e: self.toggle_side_panel())
        self.bind_all("<F11>", lambda e: self.toggle_fullscreen())
        self.bind_all("<Escape>", lambda e: self.attributes("-fullscreen", False))

    def _fit_header(self, event):
        narrow = event.width < T.px(1250)
        self.group_lbl.configure(text=GROUP_SHORT if narrow else GROUP)
        if narrow and self.subtitle.winfo_ismapped():
            self.subtitle.pack_forget()
        elif not narrow and not self.subtitle.winfo_ismapped():
            self.subtitle.pack(anchor="w")

    def toggle_sidebar(self):
        self.sidebar.toggle()

    def toggle_side_panel(self):
        view = self.nametowidget(self.tabs.select())
        if hasattr(view, "toggle_panel"):
            view.toggle_panel()

    def toggle_fullscreen(self):
        self.attributes("-fullscreen", not self.attributes("-fullscreen"))

    def _fill_browser(self):
        self.paths = {}
        for title, folder, unit in (("Closest pair", CP_DIR, "pts"),
                                    ("Integer multiplication", IM_DIR, "digits")):
            parent = self.browser.insert("", "end", text=title, open=True)
            if not os.path.isdir(folder):
                continue
            for name in sorted(os.listdir(folder)):
                if not name.endswith(".txt"):
                    continue
                path = os.path.join(folder, name)
                size = self._quick_size(path, unit)
                iid = self.browser.insert(parent, "end", text=name, values=(size,))
                self.paths[iid] = path

    @staticmethod
    def _quick_size(path, unit):
        """Read just enough of a file to show its size in the browser."""
        try:
            with open(path, encoding="utf-8") as fh:
                for line in fh:
                    if line.startswith("#") and "n = " in line and unit == "pts":
                        return f"{int(line.split('n = ')[1].split(';')[0]):,} {unit}"
                    if line.startswith("# x: ") and unit == "digits":
                        return line.split("x: ")[1].split(" digits")[0] + " d"
        except (OSError, ValueError, IndexError):
            pass
        return ""

    def _browse_select(self, _event):
        sel = self.browser.selection()
        if sel and sel[0] in self.paths:
            self.open_path(self.paths[sel[0]])

    def open_dialog(self):
        path = filedialog.askopenfilename(title="Open a dataset file", initialdir=DATASET_DIR,
                                          filetypes=[("Text files", "*.txt"),
                                                     ("All files", "*.*")])
        if path:
            self.open_path(path)

    def open_path(self, path):
        self.set_status(f"Loading {os.path.basename(path)}…")
        self.worker.submit(lambda: read_dataset(path), self._opened,
                           lambda exc: self._open_failed(path, exc))

    def _open_failed(self, path, exc):
        self.set_status("Could not open the file")
        reason = str(exc) if isinstance(exc, (DatasetError, OSError)) else repr(exc)
        messagebox.showerror("Cannot open file", f"{os.path.basename(path)}\n\n{reason}")

    def _opened(self, ds):
        self.info_var.set("\n".join(ds.comments[:3]))
        if ds.kind == CLOSEST_PAIR:
            self.tabs.select(self.cp_view)
            self.cp_view.load(ds)
        else:
            self.tabs.select(self.im_view)
            self.im_view.load(ds)
        self.set_status(f"Loaded {ds.name}")

    def set_status(self, text):
        self.status_var.set(text)


def main(path=None):
    try:  # crisp text on high-DPI Windows displays
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except (AttributeError, OSError):
        pass
    app = App()
    if path:
        app.after(200, lambda: app.open_path(path))
    app.mainloop()
