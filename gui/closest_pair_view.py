"""Closest-pair tab: plots the points and animates the divide-and-conquer trace."""
import math
import time
from types import SimpleNamespace
import tkinter as tk
from tkinter import ttk

from part2 import closest_pair as cp

from . import theme as T

BRUTE_LIMIT = 3000
PERSIST_DEPTH = 2     # dividing lines of the top levels stay on screen
ZOOM_FROM = 300       # show a magnified inset of the answer above this many points
MAX_ZOOM = 500.0      # mouse-wheel zoom limit on the point plot
LOG_LINES = 400


class ClosestPairView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(12, 10))
        self.app = app
        self.points = None
        self.result = None
        self.events = []
        self.pos = 0
        self.playing = False
        self.after_id = None
        self.photo = None
        self.view = {"zoom": 1.0, "center": None}   # center None = fit the whole data set
        self._build()
        self._reset_state()

    # ---- layout --------------------------------------------------------------
    def _build(self):
        bar = T.Card(self, padding=(12, 8))
        bar.pack(fill="x")
        top = ttk.Frame(bar, style="Panel.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text="Closest pair of points · divide and conquer, O(n log n)",
                  style="H2.TLabel").pack(side="left")
        self.file_var = tk.StringVar(value="Open a closest-pair file from the list on the left.")
        ttk.Label(top, textvariable=self.file_var, style="Muted.TLabel").pack(side="left",
                                                                             padx=12)
        self.panel_btn = ttk.Button(top, text="Hide side panel", style="Toggle.TButton",
                                    command=self.toggle_panel)
        self.panel_btn.pack(side="right", before=top.winfo_children()[0])

        controls = ttk.Frame(bar, style="Panel.TFrame")
        controls.pack(fill="x", pady=(8, 0))
        buttons = ttk.Frame(controls, style="Panel.TFrame")
        options = ttk.Frame(controls, style="Panel.TFrame")
        self.play_btn = ttk.Button(buttons, text="▶  Play", style="Accent.TButton",
                                   command=self.toggle_play, width=10)
        self.step_btn = ttk.Button(buttons, text="Step", command=self.step_once)
        self.finish_btn = ttk.Button(buttons, text="Show result", command=self.finish)
        self.reset_btn = ttk.Button(buttons, text="Restart", command=self.restart)
        for b in (self.play_btn, self.step_btn, self.finish_btn, self.reset_btn):
            b.pack(side="left", padx=3)
        ttk.Label(options, text="Speed (steps/s)", style="Muted.TLabel").pack(side="left")
        self.speed = tk.DoubleVar(value=20)
        ttk.Scale(options, from_=1, to=400, variable=self.speed, length=T.px(160)).pack(
            side="left", padx=(6, 18))
        self.show_compares = tk.BooleanVar(value=True)
        ttk.Checkbutton(options, text="Show strip comparisons", variable=self.show_compares,
                        command=self._redraw_overlay).pack(side="left")
        T.reflow(controls, buttons, options)

        body = ttk.PanedWindow(self, orient="horizontal")
        body.pack(fill="both", expand=True, pady=(10, 0))

        side = ttk.Frame(body, width=T.px(330))
        side.pack_propagate(False)

        stats = T.Card(side, "Result")
        stats.pack(fill="x")
        self.s_n = T.Stat(stats, "Points n")
        self.s_d = T.Stat(stats, "Closest distance")
        self.s_comp = T.Stat(stats, "Distance computations")
        self.s_brute = T.Stat(stats, "Brute-force pairs")
        self.s_calls = T.Stat(stats, "Recursive calls / depth")
        self.s_time = T.Stat(stats, "Time D&C / brute force")
        for w in (self.s_n, self.s_d, self.s_comp, self.s_brute, self.s_calls, self.s_time):
            w.pack(fill="x", pady=2)
        self.pair_var = tk.StringVar(value="")
        ttk.Label(stats, textvariable=self.pair_var, style="Panel.TLabel", wraplength=T.px(300),
                  justify="left").pack(anchor="w", pady=(6, 0))
        self.verify_var = tk.StringVar(value="")
        self.verify_lbl = ttk.Label(stats, textvariable=self.verify_var, style="Panel.TLabel",
                                    font=T.FONT_BOLD)
        self.verify_lbl.pack(anchor="w", pady=(4, 0))

        steps = T.Card(side, "Current step")
        steps.pack(fill="both", expand=True, pady=(10, 0))
        self.step_var = tk.StringVar(value="Press Play to watch the algorithm work.")
        ttk.Label(steps, textvariable=self.step_var, style="Panel.TLabel", wraplength=T.px(300),
                  justify="left", font=T.FONT_BOLD).pack(anchor="w")
        self.progress_var = tk.StringVar(value="")
        ttk.Label(steps, textvariable=self.progress_var, style="Muted.TLabel").pack(
            anchor="w", pady=(4, 6))
        log_frame = ttk.Frame(steps, style="Panel.TFrame")
        log_frame.pack(fill="both", expand=True)
        self.log = tk.Listbox(log_frame, font=T.FONT_SMALL, bd=0, highlightthickness=0,
                              activestyle="none", bg=T.PANEL, fg=T.TEXT,
                              selectbackground=T.ACCENT_SOFT, selectforeground=T.TEXT)
        sb = ttk.Scrollbar(log_frame, orient="vertical", command=self.log.yview)
        self.log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.log.pack(side="left", fill="both", expand=True)

        plot = T.Card(body, padding=8)
        body.add(plot, weight=1)
        body.add(side, weight=0)
        self.side_panel = T.Collapsible(body, side, "end", button=self.panel_btn,
                                        names=("side panel", "side panel"))
        self.canvas = tk.Canvas(plot, bg="white", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        self.canvas.bind("<Configure>", lambda e: self._schedule_full_redraw())
        self.canvas.bind("<Motion>", self._hover)
        self.canvas.bind("<MouseWheel>", self._wheel)            # Windows / macOS
        self.canvas.bind("<Button-4>", lambda e: self._wheel(e, +1))   # Linux
        self.canvas.bind("<Button-5>", lambda e: self._wheel(e, -1))
        self.canvas.bind("<ButtonPress-1>", self._press)
        self.canvas.bind("<B1-Motion>", self._pan)
        self.canvas.bind("<Double-Button-1>", lambda e: self.reset_view())
        legend = ttk.Frame(plot, style="Panel.TFrame")
        legend.pack(fill="x", pady=(6, 0))
        for colour, text, kind in ((T.ACCENT, "dividing line x*", "line"),
                                   (T.STRIP, "strip |x − x*| < δ", "box"),
                                   (T.MUTED, "strip comparison", "line"),
                                   (T.ORANGE, "best pair of current slab", "line"),
                                   (T.RED, "closest pair", "line")):
            c = tk.Canvas(legend, width=22, height=12, bg=T.PANEL, highlightthickness=0)
            if kind == "box":
                c.create_rectangle(2, 1, 20, 11, fill=colour, outline="#9fd8b4")
            else:
                c.create_line(2, 6, 20, 6, fill=colour, width=3)
            c.pack(side="left")
            ttk.Label(legend, text=text, style="Muted.TLabel").pack(side="left", padx=(2, 12))
        ttk.Button(legend, text="Reset view", style="Toggle.TButton",
                   command=self.reset_view).pack(side="right")
        ttk.Button(legend, text="+", width=3, style="Toggle.TButton",
                   command=lambda: self.zoom_step(+1)).pack(side="right", padx=(0, 4))
        ttk.Button(legend, text="−", width=3, style="Toggle.TButton",
                   command=lambda: self.zoom_step(-1)).pack(side="right", padx=(0, 4))
        self.zoom_var = tk.StringVar(value="")
        ttk.Label(legend, textvariable=self.zoom_var, style="Muted.TLabel").pack(side="right",
                                                                                padx=8)
        self.hover_var = tk.StringVar(value="")
        ttk.Label(legend, textvariable=self.hover_var, style="Muted.TLabel").pack(side="right")
        self._set_controls(False)

    def toggle_panel(self):
        self.side_panel.toggle()

    def _set_controls(self, enabled):
        state = "normal" if enabled else "disabled"
        for b in (self.play_btn, self.step_btn, self.finish_btn, self.reset_btn):
            b.configure(state=state)

    # ---- loading -------------------------------------------------------------
    def load(self, dataset):
        self.pause()
        self.points = dataset.data
        self.result = None
        self.events = []
        n = len(self.points)
        self.file_var.set(f"{dataset.name} · {n:,} points"
                          + (f" · {dataset.comments[1]}" if len(dataset.comments) > 1 else ""))
        for s in (self.s_d, self.s_comp, self.s_calls, self.s_time):
            s.set("…")
        self.s_n.set(f"{n:,}")
        self.s_brute.set(f"{n * (n - 1) // 2:,}")
        self.pair_var.set("")
        self.verify_var.set("")
        self.log.delete(0, "end")
        self._set_controls(False)
        self._reset_state()
        self.step_var.set("Computing…")
        self._update_progress()
        self.view = {"zoom": 1.0, "center": None}       # a new file starts un-zoomed
        self.zoom_var.set("")
        self._compute_bounds()
        self._full_redraw()
        trace = n <= cp.TRACE_LIMIT
        points = self.points

        def work():
            t0 = time.perf_counter()
            res = cp.closest_pair(points, trace=trace)
            return res, time.perf_counter() - t0

        self.app.worker.submit(work, lambda out: self._loaded(points, *out), self._failed)

    def _failed(self, exc):
        self.step_var.set(f"Could not run the algorithm: {exc}")

    def _loaded(self, points, res, seconds):
        if points is not self.points:
            return  # another file was opened meanwhile
        self.result = res
        self.events = res.events or []
        n = len(points)
        self.s_comp.set(f"{res.distance_computations:,}")
        self.s_calls.set(f"{res.calls:,} / {res.max_depth}")
        self.s_time.set(f"{seconds * 1000:.1f} ms / …")
        if self.events:
            self.s_d.set("press Play")
            self.step_var.set(f"Ready: {len(self.events):,} steps recorded. Press Play, "
                              "or Step to advance one at a time.")
            self._set_controls(True)
        else:
            self.step_var.set(f"Step-by-step animation is available for files with up to "
                              f"{cp.TRACE_LIMIT:,} points; this file shows its final answer.")
            self._show_final()
        self._update_progress()

        def check():
            if n <= BRUTE_LIMIT:
                t0 = time.perf_counter()
                d_bf, _, _ = cp.closest_pair_brute(points)
                return d_bf == res.distance, "matches brute force", time.perf_counter() - t0
            return cp.no_pair_closer_than(points, res.d2), "confirmed by grid check", None

        self.app.worker.submit(check, lambda out: self._verified(points, seconds, *out),
                               self._failed)

    def _verified(self, points, seconds, ok, how, brute_seconds):
        if points is not self.points:
            return
        brute = f"{brute_seconds * 1000:.0f} ms" if brute_seconds is not None else "skipped"
        self.s_time.set(f"{seconds * 1000:.1f} ms / {brute}")
        self.verify_var.set(("✔ Correct: " if ok else "✘ Mismatch: ") + how)
        self.verify_lbl.configure(foreground=T.GREEN if ok else T.RED)

    # ---- geometry --------------------------------------------------------------
    def _compute_bounds(self):
        xs = [p[0] for p in self.points]
        ys = [p[1] for p in self.points]
        self.bounds = (min(xs), max(xs), min(ys), max(ys))

    def _transform(self):
        w = max(self.canvas.winfo_width(), 50)
        h = max(self.canvas.winfo_height(), 50)
        x0, x1, y0, y1 = self.bounds
        pad = 22
        sx = (w - 2 * pad) / ((x1 - x0) or 1)
        sy = (h - 2 * pad) / ((y1 - y0) or 1)
        s = min(sx, sy) * self.view["zoom"]
        cx, cy = self.view["center"] or ((x0 + x1) / 2, (y0 + y1) / 2)
        # the world point (cx, cy) sits in the middle of the canvas; at zoom 1 with the
        # default center this is exactly the old fit-to-window layout
        ox = w / 2 - (cx - x0) * s
        oy = h / 2 - (y1 - cy) * s
        self.tf = (s, ox, oy, x0, y1, w, h)

    def X(self, x):
        s, ox, _, x0, _, _, _ = self.tf
        return ox + (x - x0) * s

    def Y(self, y):
        s, _, oy, _, y1, _, _ = self.tf
        return oy + (y1 - y) * s

    # ---- drawing -------------------------------------------------------------
    def _schedule_full_redraw(self, delay=80):
        if getattr(self, "_redraw_pending", False):
            return
        self._redraw_pending = True
        self.after(delay, self._full_redraw)

    # ---- zoom and pan ----------------------------------------------------------
    def _wheel(self, event, direction=None):
        if not self.points or not hasattr(self, "tf"):
            return
        up = direction > 0 if direction is not None else event.delta > 0
        zoom = min(max(self.view["zoom"] * (1.25 if up else 0.8), 1.0), MAX_ZOOM)
        if zoom == self.view["zoom"]:
            return
        s, ox, oy, x0, y1, w, h = self.tf
        wx, wy = x0 + (event.x - ox) / s, y1 - (event.y - oy) / s   # world point under cursor
        s_new = s / self.view["zoom"] * zoom
        self.view["zoom"] = zoom
        # keep that world point under the cursor
        self.view["center"] = None if zoom == 1.0 else (wx + (w / 2 - event.x) / s_new,
                                                         wy - (h / 2 - event.y) / s_new)
        self._zoom_label()
        self._schedule_full_redraw(15)

    def zoom_step(self, direction):
        """+ / − buttons: zoom around the centre of the plot (no mouse wheel needed)."""
        if hasattr(self, "tf"):
            _, _, _, _, _, w, h = self.tf
            self._wheel(SimpleNamespace(x=w / 2, y=h / 2), direction)

    def _press(self, event):
        self._drag_from = (event.x, event.y)

    def _pan(self, event):
        if self.view["zoom"] == 1.0 or not hasattr(self, "tf") or not self.points:
            return
        last = getattr(self, "_drag_from", (event.x, event.y))
        self._drag_from = (event.x, event.y)
        s, x0, x1, y0, y1 = self.tf[0], *self.bounds
        cx, cy = self.view["center"] or ((x0 + x1) / 2, (y0 + y1) / 2)
        self.view["center"] = (cx - (event.x - last[0]) / s, cy + (event.y - last[1]) / s)
        self._schedule_full_redraw(15)

    def reset_view(self):
        self.view = {"zoom": 1.0, "center": None}
        self._zoom_label()
        if self.points:
            self._full_redraw()

    def _zoom_label(self):
        z = self.view["zoom"]
        self.zoom_var.set("" if z == 1.0 else f"zoom ×{z:.1f} (drag to pan)")

    def _full_redraw(self):
        self._redraw_pending = False
        c = self.canvas
        c.delete("all")
        if not self.points:
            c.create_text(c.winfo_width() / 2, c.winfo_height() / 2, fill=T.MUTED,
                          font=T.FONT_H2, text="No file loaded")
            return
        self._transform()
        n = len(self.points)
        self.item_to_index = {}
        if n <= cp.TRACE_LIMIT:
            r = 3 if n <= 300 else 2.2 if n <= 1500 else 1.6
            _, _, _, _, _, w, h = self.tf
            for i, (x, y) in enumerate(self.points):
                sx, sy = self.X(x), self.Y(y)
                if not (-r <= sx <= w + r and -r <= sy <= h + r):
                    continue
                item = c.create_oval(sx - r, sy - r, sx + r, sy + r, fill=T.POINT,
                                     outline="", tags="pt")
                self.item_to_index[item] = i
        else:
            self._raster_points()
        for x_star, depth in self.div_lines:
            self._draw_div_line(x_star, depth)
        self._redraw_overlay()

    def _raster_points(self):
        from PIL import Image, ImageDraw, ImageTk
        _, _, _, _, _, w, h = self.tf
        img = Image.new("RGB", (int(w), int(h)), "white")
        draw = ImageDraw.Draw(img)
        X, Y = self.X, self.Y
        for x, y in self.points:
            px, py = X(x), Y(y)
            draw.rectangle((px - 0.6, py - 0.6, px + 0.6, py + 0.6), fill="#9aa2b3")
        self.photo = ImageTk.PhotoImage(img)
        self.canvas.create_image(0, 0, image=self.photo, anchor="nw", tags="pt")

    def _draw_div_line(self, x_star, depth):
        colour = T.DEPTH_COLOURS[min(depth, len(T.DEPTH_COLOURS) - 1)]
        width = 1
        _, _, _, _, _, _, h = self.tf
        x = self.X(x_star)
        self.canvas.create_line(x, 4, x, h - 4, fill=colour, width=width, dash=(6, 4),
                                tags="div")
        self.canvas.tag_lower("div")

    def _ring(self, i, colour, r=5, width=2):
        x, y = self.X(self.points[i][0]), self.Y(self.points[i][1])
        self.canvas.create_oval(x - r, y - r, x + r, y + r, outline=colour, width=width,
                                tags="ov")

    def _segment(self, i, j, colour, width):
        p, q = self.points[i], self.points[j]
        self.canvas.create_line(self.X(p[0]), self.Y(p[1]), self.X(q[0]), self.Y(q[1]),
                                fill=colour, width=width, tags="ov", capstyle="round")

    def _redraw_overlay(self):
        c = self.canvas
        if not self.points or not hasattr(self, "tf"):
            return
        c.delete("ov")
        c.delete("bg")
        st = self.state
        _, _, _, _, _, _, h = self.tf
        if st["region"] and not st["final"]:
            x_lo, x_hi, depth = st["region"]
            c.create_rectangle(self.X(x_lo) - 6, 2, self.X(x_hi) + 6, h - 2, fill="#f2f6ff",
                               outline="#c9d8f6", tags="bg")
        if st["strip"]:
            x_star, delta, ids, x_lo, x_hi = st["strip"]
            a = max(self.X(x_star - delta), self.X(x_lo) - 6)
            b = min(self.X(x_star + delta), self.X(x_hi) + 6)
            c.create_rectangle(a, 2, max(b, a + 2), h - 2, fill=T.STRIP, outline="#9fd8b4",
                               tags="bg")
            if len(ids) <= 600:
                for i in ids:
                    self._ring(i, T.GREEN, r=4, width=1)
        c.tag_lower("bg")
        if st["line"] is not None and not st["final"]:
            x = self.X(st["line"])
            c.create_line(x, 2, x, h - 2, fill=T.ACCENT, width=2, tags="ov")
        if st["base"]:
            ids = st["base"]
            for a in range(len(ids)):
                for b in range(a + 1, len(ids)):
                    self._segment(ids[a], ids[b], "#c4c9d4", 1)
            for i in ids:
                self._ring(i, T.ORANGE, r=5, width=2)
        if self.show_compares.get():
            for i, j, improved in st["compares"][-300:]:
                self._segment(i, j, T.RED if improved else "#a7adba", 1)
        if st["best"] and not st["final"]:
            i, j = st["best"]
            self._segment(i, j, T.ORANGE, 3)
        if st["final"] and self.result:
            i, j = self.result.i, self.result.j
            self._segment(i, j, T.RED, 4)
            self._ring(i, T.RED, r=8, width=3)
            self._ring(j, T.RED, r=8, width=3)
            p = self.points[i]
            c.create_text(self.X(p[0]) + 12, self.Y(p[1]) - 14, anchor="w", fill=T.RED,
                          font=T.FONT_BOLD, text=f"d = {self.result.distance:.6g}", tags="ov")
            if len(self.points) > ZOOM_FROM:
                self._draw_zoom()
        c.tag_raise("ov")

    def _draw_zoom(self):
        """Magnified inset around the closest pair, which is invisible in a dense plot."""
        c = self.canvas
        res = self.result
        p, q = self.points[res.i], self.points[res.j]
        cx, cy = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2
        x_lo, x_hi, y_lo, y_hi = self.bounds
        half = res.distance * 10 or max(x_hi - x_lo, y_hi - y_lo, 1) / 400
        cached = getattr(self, "_zoom_cache", None)
        if cached and cached[0] is res:       # one O(n) scan per result, not per redraw
            near = cached[1]
        else:
            near = [pt for pt in self.points
                    if abs(pt[0] - cx) <= half and abs(pt[1] - cy) <= half][:2000]
            self._zoom_cache = (res, near)
        size, pad = T.px(200), T.px(10)
        _, _, _, _, _, w, _ = self.tf
        x0, y0 = w - size - pad, pad
        zoom = size / (2 * half)

        def zx(x):
            return x0 + (x - (cx - half)) * zoom

        def zy(y):
            return y0 + ((cy + half) - y) * zoom

        # region on the main plot, and a leader line to the inset
        rx0, ry0 = self.X(cx - half), self.Y(cy + half)
        rx1, ry1 = self.X(cx + half), self.Y(cy - half)
        c.create_rectangle(rx0 - 3, ry0 - 3, rx1 + 3, ry1 + 3, outline=T.RED, width=2,
                           tags="ov")
        c.create_line(rx1 + 3, ry0 - 3, x0, y0 + size, fill=T.RED, dash=(4, 3), tags="ov")
        c.create_rectangle(x0, y0, x0 + size, y0 + size, fill="white", outline=T.RED,
                           width=2, tags="ov")
        for x, y in near:
            c.create_oval(zx(x) - 3, zy(y) - 3, zx(x) + 3, zy(y) + 3, fill=T.POINT,
                          outline="", tags="ov")
        c.create_line(zx(p[0]), zy(p[1]), zx(q[0]), zy(q[1]), fill=T.RED, width=3,
                      tags="ov")
        for pt in (p, q):
            c.create_oval(zx(pt[0]) - 7, zy(pt[1]) - 7, zx(pt[0]) + 7, zy(pt[1]) + 7,
                          outline=T.RED, width=2, tags="ov")
        scale = self.tf[0]
        c.create_text(x0 + 6, y0 + size - 6, anchor="sw", fill=T.MUTED, font=T.FONT_SMALL,
                      text=f"zoom ×{zoom / scale:,.0f}  ·  d = {res.distance:.6g}", tags="ov")

    # ---- animation -----------------------------------------------------------
    def _reset_state(self):
        self.pos = 0
        self.div_lines = []
        self.state = {"region": None, "strip": None, "base": None, "compares": [],
                      "best": None, "final": False, "line": None}

    def _apply(self, ev):
        """Update the drawing state for one event and describe it."""
        st = self.state
        kind = ev[0]
        if kind == "split":
            _, depth, x_lo, x_hi, x_star, size = ev
            st.update(region=(x_lo, x_hi, depth), strip=None, base=None, compares=[], best=None)
            if depth <= PERSIST_DEPTH:
                self.div_lines.append((x_star, depth))
                self._draw_div_line(x_star, depth)
            st["line"] = x_star
            return (f"Depth {depth}: divide {size} points at x* = {x_star:.5g} into "
                    f"{size // 2} left and {size - size // 2} right.")
        if kind == "base":
            _, depth, ids, best = ev
            xs = [self.points[i][0] for i in ids]
            st.update(region=(min(xs), max(xs), depth), strip=None, base=ids, compares=[],
                      best=(best[1], best[2]), line=None)
            return (f"Depth {depth}: base case of {len(ids)} points, solved by brute force: "
                    f"d = {math.sqrt(best[0]):.5g}.")
        if kind == "strip":
            _, depth, x_lo, x_hi, x_star, delta, ids = ev
            st.update(region=(x_lo, x_hi, depth), strip=(x_star, delta, ids, x_lo, x_hi),
                      base=None, compares=[], line=x_star)
            return (f"Depth {depth}: combine. δ = min(δL, δR) = {delta:.5g}. {len(ids)} points "
                    f"lie within δ of x* = {x_star:.5g}; check them in y order.")
        if kind == "compare":
            _, i, j, d2, improved = ev
            st["compares"].append((i, j, improved))
            if improved:
                st["best"] = (i, j)
            return (f"Strip check: point {i} vs point {j}, d = {math.sqrt(d2):.5g}"
                    + ("  → new best" if improved else ""))
        _, depth, x_lo, x_hi, best = ev
        st.update(region=(x_lo, x_hi, depth), strip=None, base=None, compares=[],
                  best=(best[1], best[2]))
        if depth == 0:
            st["final"] = True
            return (f"Done: the closest pair is points {best[1]} and {best[2]}, "
                    f"d = {math.sqrt(best[0]):.6g}.")
        return (f"Depth {depth}: best pair in this slab is {best[1]}–{best[2]}, "
                f"d = {math.sqrt(best[0]):.5g}.")

    def _advance(self, count, log=True):
        last = None
        lines = []
        while count > 0 and self.pos < len(self.events):
            last = self._apply(self.events[self.pos])
            self.pos += 1
            count -= 1
            if log:
                lines.append(last)
        if lines:
            self.log.insert("end", *lines)
            overflow = self.log.size() - LOG_LINES
            if overflow > 0:
                self.log.delete(0, overflow - 1)
            self.log.see("end")
        if last:
            self.step_var.set(last)
        self._redraw_overlay()
        self._update_progress()
        if self.pos >= len(self.events) and self.events:
            self._show_final()

    def _update_progress(self):
        if self.events:
            self.progress_var.set(f"Step {self.pos:,} of {len(self.events):,}")
        else:
            self.progress_var.set("")

    def _show_final(self):
        self.pause()
        self.state["final"] = True
        res = self.result
        if res is None:
            return
        p, q = self.points[res.i], self.points[res.j]
        self.s_d.set(f"{res.distance:.6g}", T.RED)
        self.pair_var.set(f"Point {res.i}: ({p[0]:.12g}, {p[1]:.12g})\n"
                          f"Point {res.j}: ({q[0]:.12g}, {q[1]:.12g})")
        self._redraw_overlay()

    def toggle_play(self):
        if self.playing:
            self.pause()
        else:
            if self.pos >= len(self.events):
                self.restart()
            self.playing = True
            self.play_btn.configure(text="⏸  Pause")
            self._tick()

    def pause(self):
        self.playing = False
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None
        self.play_btn.configure(text="▶  Play")

    def _tick(self):
        if not self.playing:
            return
        rate = self.speed.get()               # events per second
        interval = 30
        self._carry = getattr(self, "_carry", 0.0) + rate * interval / 1000
        count = int(self._carry)
        if count:
            self._carry -= count
            self._advance(count)
        if self.pos < len(self.events):
            self.after_id = self.after(interval, self._tick)

    def step_once(self):
        self.pause()
        self._advance(1)

    def finish(self):
        self.pause()
        self._advance(len(self.events), log=False)
        self.log.insert("end", "… jumped to the final result")
        self.log.see("end")

    def restart(self):
        self.pause()
        self._reset_state()
        self.log.delete(0, "end")
        self.s_d.set("press Play" if self.events else self.s_d.var.get())
        self.pair_var.set("")
        self.step_var.set("Press Play to watch the algorithm work.")
        self._full_redraw()
        self._update_progress()

    def _hover(self, event):
        if not self.points or not getattr(self, "item_to_index", None):
            return
        items = self.canvas.find_overlapping(event.x - 4, event.y - 4, event.x + 4, event.y + 4)
        for item in items:
            i = self.item_to_index.get(item)
            if i is not None:
                x, y = self.points[i]
                self.hover_var.set(f"point {i}: ({x:.12g}, {y:.12g})")
                return
        self.hover_var.set("")
