"""Benchmarks tab: runs both algorithms over every dataset and charts the results."""
import csv
import math
import os
from types import SimpleNamespace
import tkinter as tk
from tkinter import ttk

from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk
from matplotlib.figure import Figure

from part2 import apply_algorithms as apply

from . import theme as T


def _slope(xs, ys):
    """Least-squares slope of log y against log x: the empirical growth exponent."""
    lx = [math.log(x) for x in xs]
    ly = [math.log(y) for y in ys]
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    num = sum((a - mx) * (b - my) for a, b in zip(lx, ly))
    den = sum((a - mx) ** 2 for a in lx)
    return num / den if den else float("nan")


def _read_csv(name):
    path = os.path.join(apply.RESULTS_DIR, name)
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def _num(v):
    return float(v) if v not in ("", "None", None) else None


class BenchmarkView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(12, 10))
        self.app = app
        self.running = False
        self._build()
        self.reload()

    def _build(self):
        bar = T.Card(self, padding=(12, 8))
        bar.pack(fill="x")
        left = ttk.Frame(bar, style="Panel.TFrame")
        left.pack(side="left")
        ttk.Label(left, text="Benchmarks across all 20 datasets", style="H2.TLabel").pack(
            anchor="w")
        self.status_var = tk.StringVar(value="")
        ttk.Label(left, textvariable=self.status_var, style="Muted.TLabel").pack(anchor="w")
        right = ttk.Frame(bar, style="Panel.TFrame")
        right.pack(side="right")
        self.progress = ttk.Progressbar(right, mode="indeterminate", length=T.px(160))
        self.run_btn = ttk.Button(right, text="Run all datasets", style="Accent.TButton",
                                  command=self.run_all)
        ttk.Button(right, text="−", width=3, style="Toggle.TButton",
                   command=lambda: self.zoom_step("down")).pack(side="left", padx=(0, 4))
        ttk.Button(right, text="+", width=3, style="Toggle.TButton",
                   command=lambda: self.zoom_step("up")).pack(side="left", padx=(0, 4))
        ttk.Button(right, text="Reset zoom", style="Toggle.TButton",
                   command=self.reset_zoom).pack(side="left", padx=(0, 8))
        self.run_btn.pack(side="left")

        split = ttk.PanedWindow(self, orient="vertical")
        split.pack(fill="both", expand=True, pady=(10, 0))
        charts = ttk.Frame(split, padding=(0, 0, 0, 6))
        split.add(charts, weight=3)
        self.figs = []
        self.toolbars = []
        self._home = []
        for col in range(2):
            card = T.Card(charts, padding=6)
            card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 5, 5 if col == 0 else 0))
            fig = Figure(figsize=(5, 3.2), dpi=100, facecolor=T.PANEL, layout="constrained")
            canvas = FigureCanvasTkAgg(fig, master=card)
            # matplotlib's toolbar: box zoom, pan, back/forward (packed first so it keeps
            # its space when the window shrinks)
            toolbar = NavigationToolbar2Tk(canvas, card, pack_toolbar=False)
            toolbar.update()
            toolbar.pack(side="bottom", fill="x")
            canvas.get_tk_widget().pack(fill="both", expand=True)
            canvas.mpl_connect("scroll_event", self._scroll)
            self.figs.append((fig, canvas))
            self.toolbars.append(toolbar)
            charts.columnconfigure(col, weight=1)
        charts.rowconfigure(0, weight=1)

        tables = ttk.Frame(split, padding=(0, 6, 0, 0))
        split.add(tables, weight=2)
        self.cp_table = self._table(tables, 0, "Closest pair",
                                    ("file", "n", "distance", "D&C ms", "brute ms", "verified"))
        self.im_table = self._table(tables, 1, "Integer multiplication",
                                    ("file", "digits", "Karatsuba ms", "school ms", "speed-up",
                                     "verified"))
        tables.rowconfigure(0, weight=1)

    def _scroll(self, event):
        """Mouse-wheel zoom around the cursor; log axes zoom in log space."""
        ax = event.inaxes
        if ax is None:
            return
        f = 0.8 if event.button == "up" else 1.25

        def zoom(lo, hi, c, log):
            if log:
                lo, hi, c = math.log10(lo), math.log10(hi), math.log10(c)
            lo, hi = c - (c - lo) * f, c + (hi - c) * f
            return (10 ** lo, 10 ** hi) if log else (lo, hi)

        ax.set_xlim(zoom(*ax.get_xlim(), event.xdata, ax.get_xscale() == "log"))
        ax.set_ylim(zoom(*ax.get_ylim(), event.ydata, ax.get_yscale() == "log"))
        ax.figure.canvas.draw_idle()

    def zoom_step(self, button):
        """+ / − buttons: zoom both charts around their centres."""
        for fig, _ in self.figs:
            for ax in fig.axes:
                def mid(lo, hi, log):
                    return (lo * hi) ** 0.5 if log else (lo + hi) / 2
                self._scroll(SimpleNamespace(
                    inaxes=ax, button=button,
                    xdata=mid(*ax.get_xlim(), ax.get_xscale() == "log"),
                    ydata=mid(*ax.get_ylim(), ax.get_yscale() == "log")))

    def reset_zoom(self):
        for ax, xlim, ylim in self._home:
            ax.set_xlim(xlim)
            ax.set_ylim(ylim)
        for (fig, canvas), toolbar in zip(self.figs, self.toolbars):
            canvas.draw_idle()
            toolbar.update()        # also clears the toolbar's back/forward history

    def _table(self, parent, col, title, cols):
        card = T.Card(parent, title, padding=8)
        card.grid(row=0, column=col, sticky="nsew", padx=(0 if col == 0 else 5, 5 if col == 0 else 0))
        parent.columnconfigure(col, weight=1)
        tv = ttk.Treeview(card, columns=cols, show="headings", height=10)
        for c in cols:
            tv.heading(c, text=c)
            tv.column(c, width=90, anchor="center")
        tv.tag_configure("bad", foreground=T.RED)
        tv.pack(fill="both", expand=True)
        return tv

    # ---- data ----------------------------------------------------------------
    def reload(self):
        cp_rows = _read_csv("closest_pair_results.csv")
        im_rows = _read_csv("integer_multiplication_results.csv")
        if not cp_rows or not im_rows:
            self.status_var.set("No saved results yet. Press 'Run all datasets'.")
            return
        self.status_var.set(f"Showing saved results from {apply.RESULTS_DIR}")
        self._fill_tables(cp_rows, im_rows)
        self._plot(cp_rows, im_rows)

    def _fill_tables(self, cp_rows, im_rows):
        for tv in (self.cp_table, self.im_table):
            tv.delete(*tv.get_children())
        for r in cp_rows:
            brute = _num(r["brute_seconds"])
            ok = r["verified"] == "True"
            self.cp_table.insert("", "end", tags=() if ok else ("bad",), values=(
                r["file"], r["n"], f"{float(r['distance']):.6g}",
                f"{float(r['dc_seconds']) * 1000:.1f}",
                "–" if brute is None else f"{brute * 1000:.1f}",
                "✔ " + r["verified_by"] if ok else "✘"))
        for r in im_rows:
            ok = r["verified"] == "True"
            self.im_table.insert("", "end", tags=() if ok else ("bad",), values=(
                r["file"], f"{r['digits_x']}×{r['digits_y']}",
                f"{float(r['karatsuba_seconds']) * 1000:.2f}",
                f"{float(r['schoolbook_seconds']) * 1000:.2f}",
                f"{float(r['speedup']):.2f}×", "✔" if ok else "✘"))

    def _style_axes(self, ax):
        ax.set_facecolor(T.PANEL)
        ax.grid(True, which="major", alpha=0.25)
        for side in ("top", "right"):
            ax.spines[side].set_visible(False)
        ax.tick_params(labelsize=8)

    def _plot(self, cp_rows, im_rows):
        (fig1, c1), (fig2, c2) = self.figs
        fig1.clear()
        ax = fig1.add_subplot(111)
        self._style_axes(ax)
        ns = [int(r["n"]) for r in cp_rows]
        dc = [float(r["dc_seconds"]) for r in cp_rows]
        bf = [(int(r["n"]), _num(r["brute_seconds"])) for r in cp_rows if _num(r["brute_seconds"])]
        ax.loglog(ns, dc, "o-", color=T.ACCENT, ms=4,
                  label=f"Divide & conquer (slope {_slope(ns, dc):.2f})")
        if len(bf) > 1:
            ax.loglog([a for a, _ in bf], [b for _, b in bf], "s-", color=T.ORANGE, ms=4,
                      label=f"Brute force (slope {_slope(*zip(*bf)):.2f})")
        ax.set_title("Closest pair: time vs n", fontsize=10)
        ax.set_xlabel("points n", fontsize=9)
        ax.set_ylabel("seconds", fontsize=9)
        ax.legend(fontsize=8, frameon=False)
        c1.draw()

        fig2.clear()
        ax = fig2.add_subplot(111)
        self._style_axes(ax)
        bal = [r for r in im_rows if r["digits_x"] == r["digits_y"]]
        ds = [int(r["digits_x"]) for r in bal]
        km = [int(r["karatsuba_limb_mults"]) for r in bal]
        sm = [int(r["schoolbook_limb_mults"]) for r in bal]
        ax.loglog(ds, km, "o-", color=T.ACCENT, ms=4,
                  label=f"Karatsuba (slope {_slope(ds, km):.2f})")
        ax.loglog(ds, sm, "s-", color=T.ORANGE, ms=4,
                  label=f"Grade school (slope {_slope(ds, sm):.2f})")
        ax.set_title("Integer multiplication: limb multiplications vs digits", fontsize=10)
        ax.set_xlabel("digits per operand", fontsize=9)
        ax.set_ylabel("limb multiplications", fontsize=9)
        ax.legend(fontsize=8, frameon=False)
        c2.draw()
        # the original view, for "Reset zoom"
        self._home = [(ax, ax.get_xlim(), ax.get_ylim()) for fig, _ in self.figs
                      for ax in fig.axes]
        for toolbar in self.toolbars:
            toolbar.update()

    # ---- running -------------------------------------------------------------
    def run_all(self):
        if self.running:
            return
        self.running = True
        self.run_btn.configure(state="disabled")
        self.progress.pack(side="left", padx=8, before=self.run_btn)
        self.progress.start(12)
        self.status_var.set("Running all 20 datasets (about 10 seconds)…")
        post = self.app.worker.post
        # the worker only computes; charts are drawn in _done on the Tk thread
        self.app.worker.submit(
            lambda: apply.run_all(progress=lambda m: post(self._progress, m), figures=False),
            self._done, self._failed)

    def _progress(self, message):
        self.status_var.set(message)
        self.app.set_status(message)

    def _finish(self):
        self.running = False
        self.run_btn.configure(state="normal")
        self.progress.stop()
        self.progress.pack_forget()

    def _done(self, rows):
        try:
            apply.make_figures(*rows)
        except Exception as exc:  # the results are saved even if a chart fails
            self._finish()
            self.status_var.set(f"Results saved, but the charts failed: {exc}")
            return
        self._finish()
        self.reload()
        self.status_var.set("Finished: all results, solutions and figures saved under results/")

    def _failed(self, exc):
        self._finish()
        self.status_var.set(f"Benchmark failed: {exc}")
