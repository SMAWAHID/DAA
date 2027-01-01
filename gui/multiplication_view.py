"""Integer-multiplication tab: Karatsuba recursion tree, step details and benchmarks."""
import math
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from part2 import karatsuba as ka

from . import theme as T

MAX_TREE_CALLS = 400_000   # refuse tree settings that would take too long in pure Python
SCHOOL_LIMIT = 30_000      # digits; above this the GUI skips the quadratic grade-school run
ROLE = {0: "z2 = x1 · y1", 1: "z0 = x0 · y0", 2: "z1' = (x1 + x0)(y1 + y0)"}


def estimated_calls(n_limbs, threshold):
    if n_limbs <= threshold:
        return 1
    levels = math.ceil(math.log2(n_limbs / threshold))
    return (3 ** (levels + 1) - 1) // 2


class MultiplicationView(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent, padding=(12, 10))
        self.app = app
        self.dataset = None
        self.tree_result = None
        self.node_of = {}
        self.walk_ids = []
        self.walking = False
        self.after_id = None
        self._build()

    # ---- layout --------------------------------------------------------------
    def _build(self):
        bar = T.Card(self, padding=(12, 8))
        bar.pack(fill="x")
        top = ttk.Frame(bar, style="Panel.TFrame")
        top.pack(fill="x")
        ttk.Label(top, text="Integer multiplication · Karatsuba, O(n^1.585)",
                  style="H2.TLabel").pack(side="left")
        self.file_var = tk.StringVar(value="Open an integer-multiplication file from the list.")
        ttk.Label(top, textvariable=self.file_var, style="Muted.TLabel").pack(side="left",
                                                                             padx=12)
        self.panel_btn = ttk.Button(top, text="Hide side panel", style="Toggle.TButton",
                                    command=self.toggle_panel)
        self.panel_btn.pack(side="right", before=top.winfo_children()[0])
        self.ops_btn = ttk.Button(top, text="Hide operands", style="Toggle.TButton",
                                  command=lambda: self.ops_panel.toggle())
        self.ops_btn.pack(side="right", padx=6, before=top.winfo_children()[0])

        controls = ttk.Frame(bar, style="Panel.TFrame")
        controls.pack(fill="x", pady=(8, 0))
        settings = ttk.Frame(controls, style="Panel.TFrame")
        actions = ttk.Frame(controls, style="Panel.TFrame")
        self.limb = tk.IntVar(value=1)
        self.threshold = tk.IntVar(value=1)
        self.depth = tk.IntVar(value=5)
        for label, var, lo, hi in (("Digits per limb", self.limb, 1, 9),
                                   ("Base case ≤ limbs", self.threshold, 1, 64),
                                   ("Tree levels shown", self.depth, 1, 7)):
            ttk.Label(settings, text=label, style="Muted.TLabel").pack(side="left", padx=(0, 4))
            ttk.Spinbox(settings, from_=lo, to=hi, textvariable=var, width=4).pack(
                side="left", padx=(0, 14))
        self.build_btn = ttk.Button(settings, text="Rebuild tree", command=self.build_tree)
        self.build_btn.pack(side="left")
        self.walk_btn = ttk.Button(actions, text="▶  Walk through", style="Accent.TButton",
                                   command=self.toggle_walk, width=16)
        self.walk_btn.pack(side="left", padx=3)
        self.save_btn = ttk.Button(actions, text="Save product…", command=self.save_product)
        self.save_btn.pack(side="left", padx=3)
        T.reflow(controls, settings, actions)

        body = ttk.PanedWindow(self, orient="horizontal")
        body.pack(fill="both", expand=True, pady=(10, 0))

        side = ttk.Frame(body, width=T.px(330))
        side.pack_propagate(False)
        stats = T.Card(side, "Benchmark on this file")
        stats.pack(fill="x")
        self.s_digits = T.Stat(stats, "Digits x × y")
        self.s_prod = T.Stat(stats, "Product digits")
        self.s_kt = T.Stat(stats, "Karatsuba time")
        self.s_st = T.Stat(stats, "Grade-school time")
        self.s_speed = T.Stat(stats, "Speed-up")
        self.s_km = T.Stat(stats, "Karatsuba limb multiplications")
        self.s_sm = T.Stat(stats, "Grade-school limb multiplications")
        self.s_calls = T.Stat(stats, "Recursive calls / depth")
        for w in (self.s_digits, self.s_prod, self.s_kt, self.s_st, self.s_speed, self.s_km,
                  self.s_sm, self.s_calls):
            w.pack(fill="x", pady=2)
        ttk.Label(stats, text="Limb multiplications (9-digit limbs, base case ≤ 32 limbs)",
                  style="Muted.TLabel").pack(anchor="w", pady=(8, 2))
        self.bars = tk.Canvas(stats, height=T.px(64), bg=T.PANEL, highlightthickness=0)
        self.bars.pack(fill="x")
        self.verify_var = tk.StringVar(value="")
        self.verify_lbl = ttk.Label(stats, textvariable=self.verify_var, style="Panel.TLabel",
                                    font=T.FONT_BOLD, wraplength=T.px(300))
        self.verify_lbl.pack(anchor="w", pady=(6, 0))

        idea = T.Card(side, "How Karatsuba works")
        idea.pack(fill="both", expand=True, pady=(10, 0))
        ttk.Label(idea, style="Panel.TLabel", wraplength=T.px(300), justify="left", text=(
            "Split each number in half: x = x1·B^m + x0, y = y1·B^m + y0.\n\n"
            "Grade school needs four half-size products. Karatsuba needs three:\n"
            "  z2 = x1·y1\n  z0 = x0·y0\n  z1 = (x1+x0)(y1+y0) − z2 − z0\n\n"
            "x·y = z2·B^2m + z1·B^m + z0\n\n"
            "T(n) = 3T(n/2) + O(n)  ⇒  O(n^1.585)\ninstead of O(n²).")).pack(anchor="w")

        main = ttk.PanedWindow(body, orient="vertical")   # operands above, tree below
        body.add(main, weight=1)
        body.add(side, weight=0)
        self.side_panel = T.Collapsible(body, side, "end", button=self.panel_btn,
                                        names=("side panel", "side panel"))
        ops = T.Card(main, "Operands and product", padding=10)
        ops_frame = ttk.Frame(ops, style="Panel.TFrame")
        ops_frame.pack(fill="x")
        self.ops = tk.Text(ops_frame, height=7, wrap="char", font=T.FONT_MONO, bd=0,
                           bg=T.PANEL, fg=T.TEXT, highlightthickness=0)
        sb = ttk.Scrollbar(ops_frame, orient="vertical", command=self.ops.yview)
        self.ops.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.ops.pack(side="left", fill="x", expand=True)
        self.ops.tag_configure("label", foreground=T.ACCENT, font=("Consolas", 10, "bold"))
        self.ops.tag_configure("muted", foreground=T.MUTED)
        self.ops.configure(state="disabled")

        pane = ttk.PanedWindow(main, orient="horizontal")
        main.add(ops, weight=0)
        main.add(pane, weight=1)
        self.ops_panel = T.Collapsible(main, ops, 0, button=self.ops_btn,
                                       names=("operands", "operands"))
        tree_card = T.Card(pane, "Recursion tree (click a call)", padding=8)
        cols = ("digits", "split", "product")
        self.tree = ttk.Treeview(tree_card, columns=cols, show="tree headings",
                                 selectmode="browse")
        self.tree.heading("#0", text="call")
        self.tree.heading("digits", text="operand digits")
        self.tree.heading("split", text="split m")
        self.tree.heading("product", text="product digits")
        self.tree.column("#0", width=T.px(210), minwidth=T.px(150))
        for c, w in zip(cols, (100, 60, 90)):
            self.tree.column(c, width=T.px(w), minwidth=T.px(50), anchor="center")
        tsb = ttk.Scrollbar(tree_card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=tsb.set)
        tsb.pack(side="right", fill="y")
        self.tree.pack(fill="both", expand=True)
        self.tree.tag_configure("leaf", foreground=T.ORANGE)
        self.tree.tag_configure("more", foreground=T.MUTED)
        self.tree.bind("<<TreeviewSelect>>", self._on_select)
        pane.add(tree_card, weight=3)

        detail_card = T.Card(pane, "What this call does", padding=8)
        self.detail = tk.Text(detail_card, wrap="char", font=T.FONT_MONO, bd=0, bg=T.PANEL,
                              fg=T.TEXT, highlightthickness=0, padx=4)
        dsb = ttk.Scrollbar(detail_card, orient="vertical", command=self.detail.yview)
        self.detail.configure(yscrollcommand=dsb.set)
        dsb.pack(side="right", fill="y")
        self.detail.pack(fill="both", expand=True)
        self.detail.tag_configure("h", font=("Segoe UI Semibold", 11), foreground=T.TEXT,
                                  spacing3=4)
        self.detail.tag_configure("k", foreground=T.ACCENT, font=("Consolas", 10, "bold"))
        self.detail.tag_configure("muted", foreground=T.MUTED)
        self.detail.tag_configure("ok", foreground=T.GREEN, font=("Consolas", 10, "bold"))
        self.detail.tag_configure("bad", foreground=T.RED, font=("Consolas", 10, "bold"))
        self.detail.configure(state="disabled")
        pane.add(detail_card, weight=4)
        self._set_controls(False)

    def toggle_panel(self):
        self.side_panel.toggle()

    def _set_controls(self, enabled):
        for b in (self.build_btn, self.walk_btn, self.save_btn):
            b.configure(state="normal" if enabled else "disabled")

    # ---- loading -------------------------------------------------------------
    def load(self, dataset):
        self.stop_walk()
        self.dataset = dataset
        self.product = None
        self.tree_result = None
        x, y = dataset.data
        dx, dy = len(x.lstrip("-")), len(y.lstrip("-"))
        self.file_var.set(f"{dataset.name} · {dx:,} × {dy:,} digits"
                          + (f" · {dataset.comments[1]}" if len(dataset.comments) > 1 else ""))
        self.s_digits.set(f"{dx:,} × {dy:,}")
        for s in (self.s_prod, self.s_kt, self.s_st, self.s_km, self.s_sm, self.s_calls,
                  self.s_speed):
            s.set("…")
        self.verify_var.set("Running…")
        self.verify_lbl.configure(foreground=T.MUTED)
        self.bars.delete("all")
        self._show_operands(x, y, None)
        self._set_controls(False)

        # pick tree settings that keep the recursion tree readable and quick
        n = max(dx, dy)
        limb = 1 if n <= 400 else 3 if n <= 3000 else 9
        n_limbs = math.ceil(n / limb)
        threshold = max(1, math.ceil(n_limbs / 128))
        self.limb.set(limb)
        self.threshold.set(threshold)
        self.depth.set(5)

        def bench():
            k = ka.multiply(x, y, "karatsuba")
            # grade school is quadratic in pure Python: minutes above this size
            s = ka.multiply(x, y, "schoolbook") if n <= SCHOOL_LIMIT else None
            ref = ka.builtin_product(x, y)
            return k, s, ref

        self.app.worker.submit(bench, lambda out: self._benchmarked(dataset, *out),
                               self._failed)
        self.build_tree()

    def _failed(self, exc):
        self.verify_var.set(f"Error: {exc}")
        self.verify_lbl.configure(foreground=T.RED)

    def _benchmarked(self, dataset, k, s, ref):
        if dataset is not self.dataset:
            return
        x, y = dataset.data
        self.product = k.product
        self._show_operands(x, y, k.product)
        self.s_prod.set(f"{len(k.product.lstrip('-')):,}")
        self.s_kt.set(f"{k.seconds * 1000:.2f} ms")
        self.s_km.set(f"{k.stats.limb_mults:,}", T.ACCENT)
        self.s_calls.set(f"{k.stats.calls:,} / {k.stats.max_depth}")
        if s is not None:
            school_mults = s.stats.limb_mults
            self.s_st.set(f"{s.seconds * 1000:.2f} ms")
            self.s_sm.set(f"{school_mults:,}", T.ORANGE)
            speed = s.seconds / k.seconds if k.seconds else float("inf")
            self.s_speed.set(f"{speed:.2f}×", T.GREEN if speed > 1 else T.TEXT)
            ok = k.product == s.product == ref
            message = "Karatsuba, grade school and Python's int all agree"
        else:
            # grade school's count is exact without running it: one product per limb pair
            school_mults = (math.ceil(len(x.lstrip("-")) / ka.DEFAULT_LIMB_DIGITS)
                            * math.ceil(len(y.lstrip("-")) / ka.DEFAULT_LIMB_DIGITS))
            self.s_st.set(f"not run (> {SCHOOL_LIMIT:,} digits)")
            self.s_sm.set(f"{school_mults:,} (counted)", T.ORANGE)
            self.s_speed.set("–")
            ok = k.product == ref
            message = ("Karatsuba and Python's int agree (grade school not run: it would "
                       "take minutes at this size)")
        self.verify_var.set(("✔ Correct: " + message) if ok else "✘ Mismatch between methods")
        self.verify_lbl.configure(foreground=T.GREEN if ok else T.RED)
        self._draw_bars(k.stats.limb_mults, school_mults)
        if self.tree_result is not None:
            self.save_btn.configure(state="normal")

    def _draw_bars(self, km, sm):
        c = self.bars
        c.delete("all")
        c.update_idletasks()
        left = T.px(92)
        w = max(c.winfo_width(), T.px(260)) - left - T.px(80)
        top = max(km, sm, 1)
        for row, (label, val, colour) in enumerate((("Karatsuba", km, T.ACCENT),
                                                    ("Grade school", sm, T.ORANGE))):
            y = T.px(6 + row * 28)
            mid = y + T.px(8)
            c.create_text(0, mid, anchor="w", text=label, font=T.FONT_SMALL, fill=T.MUTED)
            length = max(2, w * val / top)
            c.create_rectangle(left, y, left + length, y + T.px(16), fill=colour, outline="")
            c.create_text(left + length + 4, mid, anchor="w", text=f"{val:,}",
                          font=T.FONT_SMALL, fill=T.TEXT)

    def _show_operands(self, x, y, product):
        t = self.ops
        t.configure(state="normal")
        t.delete("1.0", "end")
        t.insert("end", "x   = ", "label")
        t.insert("end", x + "\n")
        t.insert("end", "y   = ", "label")
        t.insert("end", y + "\n")
        t.insert("end", "x·y = ", "label")
        t.insert("end", (product if product else "computing…") + "\n",
                 () if product else "muted")
        t.configure(state="disabled")

    # ---- recursion tree ------------------------------------------------------
    def build_tree(self):
        if not self.dataset:
            return
        self.stop_walk()
        try:
            limb, thr, depth = self.limb.get(), self.threshold.get(), self.depth.get()
        except tk.TclError:
            messagebox.showerror("Invalid setting", "Tree settings must be whole numbers.")
            return
        if not (1 <= limb <= 9 and 1 <= thr <= 64 and 1 <= depth <= 7):
            messagebox.showerror("Invalid setting", "Digits per limb 1–9, base case 1–64, "
                                 "tree levels 1–7.")
            return
        x, y = self.dataset.data
        n_limbs = math.ceil(max(len(x), len(y)) / limb)
        calls = estimated_calls(n_limbs, thr)
        if calls > MAX_TREE_CALLS:
            messagebox.showwarning(
                "Too many recursive calls",
                f"These settings need about {calls:,} recursive calls. Use more digits per "
                f"limb or a larger base case.")
            return
        self.tree.delete(*self.tree.get_children())
        self._set_detail([("Building the recursion tree…", "muted")])
        dataset = self.dataset

        def work():
            return ka.multiply(x, y, "karatsuba", limb, thr, trace_depth=depth)

        self.app.worker.submit(work, lambda res: self._tree_built(dataset, res, depth),
                               self._failed)

    def _tree_built(self, dataset, res, depth):
        if dataset is not self.dataset:
            return
        self.tree_result = res
        self.node_of = {}
        self.walk_ids = []
        k = res.limb_digits

        def add(parent, node, role):
            dx = len(ka.from_limbs(node.x, k)) if node.x else 1
            dy = len(ka.from_limbs(node.y, k)) if node.y else 1
            text = role + ("   [base case]" if node.leaf else "")
            iid = self.tree.insert(parent, "end", text=text, open=node.depth < 2,
                                   values=(f"{dx} × {dy}", f"{node.m * k}" if node.m else "–",
                                           len(ka.from_limbs(node.result, k))),
                                   tags=("leaf",) if node.leaf else ())
            self.node_of[iid] = node
            self.walk_ids.append(iid)
            for idx, child in enumerate(node.children):
                add(iid, child, ROLE[idx])
            if not node.leaf and not node.children:
                self.tree.insert(iid, "end", text="… deeper calls (raise 'Tree levels')",
                                 tags=("more",))

        add("", res.tree, "x · y")
        root = self.tree.get_children()[0]
        self.tree.selection_set(root)
        self.tree.focus(root)
        self._set_controls(True)
        if not self.product:   # enabled by _benchmarked once the product is verified
            self.save_btn.configure(state="disabled")

    def _on_select(self, _event=None):
        sel = self.tree.selection()
        if not sel or sel[0] not in self.node_of:
            return
        self._describe(self.node_of[sel[0]], self.tree.item(sel[0], "text"))

    def _set_detail(self, chunks):
        d = self.detail
        d.configure(state="normal")
        d.delete("1.0", "end")
        for text, tag in chunks:
            d.insert("end", text, tag)
        d.configure(state="disabled")

    def _describe(self, node, role):
        k = self.tree_result.limb_digits
        s = lambda limbs: T.shorten(ka.from_limbs(limbs, k), 30)  # noqa: E731
        val = lambda limbs: int(ka.from_limbs(limbs, k)) if len(limbs) * k < 4000 else None  # noqa: E731,E501
        chunks = [(f"{role.split('   ')[0]}   (depth {node.depth})\n", "h"),
                  ("x = ", "k"), (s(node.x) + "\n", ""),
                  ("y = ", "k"), (s(node.y) + "\n\n", "")]
        if node.leaf:
            chunks += [(f"Base case: an operand has at most {self.threshold.get()} limb(s) of "
                        f"{k} digit(s), so grade-school multiplication is used directly.\n\n",
                        "muted"),
                       ("x·y = ", "k"), (s(node.result) + "\n", "")]
        else:
            m_digits = node.m * k
            chunks += [(f"Split at m = {m_digits} digits:  x = x1·10^{m_digits} + x0,  "
                        f"y = y1·10^{m_digits} + y0\n", "muted"),
                       ("x1 = ", "k"), (s(node.x1) + "\n", ""),
                       ("x0 = ", "k"), (s(node.x0) + "\n", ""),
                       ("y1 = ", "k"), (s(node.y1) + "\n", ""),
                       ("y0 = ", "k"), (s(node.y0) + "\n\n", ""),
                       ("Three recursive products instead of four:\n", "h"),
                       ("z2 = x1·y1                    = ", "k"), (s(node.z2) + "\n", ""),
                       ("z0 = x0·y0                    = ", "k"), (s(node.z0) + "\n", ""),
                       ("z1 = (x1+x0)(y1+y0) − z2 − z0 = ", "k"), (s(node.z1) + "\n\n", ""),
                       ("Combine:\n", "h"),
                       (f"x·y = z2·10^{2 * m_digits} + z1·10^{m_digits} + z0\n", "muted"),
                       ("    = ", "k"), (s(node.result) + "\n", "")]
        vx, vy, vr = val(node.x), val(node.y), val(node.result)
        if vx is not None and vy is not None and vr is not None:
            ok = vx * vy == vr
            chunks.append(("\n✔ checked against direct multiplication\n" if ok else
                           "\n✘ does not match direct multiplication\n", "ok" if ok else "bad"))
        self._set_detail(chunks)

    # ---- walk-through ----------------------------------------------------------
    def toggle_walk(self):
        if self.walking:
            self.stop_walk()
            return
        if not self.walk_ids:
            return
        self.walking = True
        self.walk_btn.configure(text="⏸  Pause")
        sel = self.tree.selection()
        self.walk_pos = self.walk_ids.index(sel[0]) if sel and sel[0] in self.walk_ids else 0
        self._walk_tick()

    def stop_walk(self):
        self.walking = False
        if self.after_id:
            self.after_cancel(self.after_id)
            self.after_id = None
        self.walk_btn.configure(text="▶  Walk through")

    def _walk_tick(self):
        if not self.walking:
            return
        if self.walk_pos >= len(self.walk_ids):
            self.stop_walk()
            return
        iid = self.walk_ids[self.walk_pos]
        parent = self.tree.parent(iid)
        while parent:
            self.tree.item(parent, open=True)
            parent = self.tree.parent(parent)
        self.tree.selection_set(iid)
        self.tree.see(iid)
        self.walk_pos += 1
        self.after_id = self.after(1100, self._walk_tick)

    def save_product(self):
        if not getattr(self, "product", None):
            return
        default = self.dataset.name.replace(".txt", "") + "_product.txt"
        path = filedialog.asksaveasfilename(title="Save product", initialfile=default,
                                            defaultextension=".txt",
                                            filetypes=[("Text files", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(self.product + "\n")
            self.app.set_status(f"Product saved to {path}")
