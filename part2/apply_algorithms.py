"""Part 3: apply both algorithms to every dataset file and record the results.

Outputs (under results/):
  closest_pair_results.csv, integer_multiplication_results.csv
  solutions/<file>.solution.txt      the answer for each input file
  figures/*.png                      runtime and operation-count charts

Run:  python -m part2.apply_algorithms
"""
import csv
import glob
import math
import os
import time

from . import closest_pair as cp
from . import karatsuba as ka
from .dataset_io import CLOSEST_PAIR, INTEGER_MULTIPLICATION, read_dataset
from .generate_datasets import CP_DIR, IM_DIR, ROOT

RESULTS_DIR = os.path.join(ROOT, "results")
SOLUTIONS_DIR = os.path.join(RESULTS_DIR, "solutions")
FIGURES_DIR = os.path.join(RESULTS_DIR, "figures")
CP_BRUTE_LIMIT = 5000


def _best_time(fn, repeats):
    best, out = math.inf, None
    for _ in range(repeats):
        t0 = time.perf_counter()
        out = fn()
        best = min(best, time.perf_counter() - t0)
    return best, out


def run_closest_pair(path):
    ds = read_dataset(path, CLOSEST_PAIR)
    pts = ds.data
    n = len(pts)
    t_dc, res = _best_time(lambda: cp.closest_pair(pts), 3)
    if n <= CP_BRUTE_LIMIT:
        t_bf, (d_bf, _, _) = _best_time(lambda: cp.closest_pair_brute(pts), 1)
        verified, method = d_bf == res.distance, "brute force"
    else:
        t_bf = None
        verified, method = cp.no_pair_closer_than(pts, res.d2), "grid check"
    p, q = pts[res.i], pts[res.j]
    return {
        "file": ds.name, "n": n, "distance": res.distance,
        # repr: the shortest text that reads back as the exact value in the file
        "point_1": f"({p[0]!r}, {p[1]!r})", "point_2": f"({q[0]!r}, {q[1]!r})",
        "index_1": res.i, "index_2": res.j,
        "distance_computations": res.distance_computations,
        "brute_pairs": n * (n - 1) // 2, "recursive_calls": res.calls,
        "depth": res.max_depth, "dc_seconds": t_dc,
        "brute_seconds": t_bf, "verified": verified, "verified_by": method,
    }


def run_integer_multiplication(path):
    ds = read_dataset(path, INTEGER_MULTIPLICATION)
    x, y = ds.data
    # millisecond-scale runs are noisy, so small inputs take the best of more repeats
    repeats = 15 if ds.size <= 2000 else 5 if ds.size <= 6000 else 3
    t_k, kres = _best_time(lambda: ka.multiply(x, y, "karatsuba"), repeats)
    t_s, sres = _best_time(lambda: ka.multiply(x, y, "schoolbook"), repeats)
    t_b, ref = _best_time(lambda: ka.builtin_product(x, y), 1)
    return {
        "file": ds.name, "digits_x": len(x), "digits_y": len(y),
        "product_digits": len(kres.product.lstrip("-")),
        "product_head": kres.product[:20], "product_tail": kres.product[-20:],
        "karatsuba_limb_mults": kres.stats.limb_mults,
        "schoolbook_limb_mults": sres.stats.limb_mults,
        "karatsuba_calls": kres.stats.calls, "karatsuba_depth": kres.stats.max_depth,
        "karatsuba_seconds": t_k, "schoolbook_seconds": t_s, "builtin_seconds": t_b,
        "speedup": t_s / t_k if t_k else None,
        "verified": kres.product == sres.product == ref,
        "_product": kres.product,
    }


def _write_csv(path, rows):
    rows = [{k: v for k, v in r.items() if not k.startswith("_")} for r in rows]
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def _write_solutions(cp_rows, im_rows):
    for r in cp_rows:
        with open(os.path.join(SOLUTIONS_DIR, r["file"].replace(".txt", ".solution.txt")),
                  "w", encoding="utf-8", newline="\n") as fh:
            fh.write(f"# closest pair for {r['file']} (n = {r['n']})\n")
            fh.write(f"distance {r['distance']:.10f}\n")
            fh.write(f"point {r['index_1']} {r['point_1']}\n")
            fh.write(f"point {r['index_2']} {r['point_2']}\n")
            fh.write(f"verified {r['verified']} ({r['verified_by']})\n")
    for r in im_rows:
        with open(os.path.join(SOLUTIONS_DIR, r["file"].replace(".txt", ".solution.txt")),
                  "w", encoding="utf-8", newline="\n") as fh:
            fh.write(f"# product for {r['file']} ({r['digits_x']} x {r['digits_y']} digits, "
                     f"{r['product_digits']} digits in the product)\n")
            fh.write(f"verified {r['verified']} (schoolbook and Python int agree)\n")
            fh.write(r["_product"] + "\n")


FIGURE_STYLE = {"font.size": 9, "axes.grid": True, "grid.alpha": 0.3,
                "axes.spines.top": False, "axes.spines.right": False}


def make_figures(cp_rows, im_rows):
    """Write the three result charts.

    Uses matplotlib's object API (no pyplot, no backend switch). matplotlib is not
    thread-safe, so the GUI calls this on its main thread, never from a worker.
    """
    import matplotlib
    from matplotlib.figure import Figure

    def new_fig():
        fig = Figure(figsize=(3.4, 2.4), dpi=200)
        return fig, fig.add_subplot(111)

    with matplotlib.rc_context(FIGURE_STYLE):
        _draw_figures(cp_rows, im_rows, new_fig)


def _draw_figures(cp_rows, im_rows, new_fig):
    blue, orange, grey = "#2f6fdf", "#e07b28", "#8a8f98"

    fig, ax = new_fig()
    ns = [r["n"] for r in cp_rows]
    ax.loglog(ns, [r["dc_seconds"] for r in cp_rows], "o-", color=blue, ms=3,
              label="Divide & conquer")
    bf = [(r["n"], r["brute_seconds"]) for r in cp_rows if r["brute_seconds"]]
    ax.loglog([a for a, _ in bf], [b for _, b in bf], "s-", color=orange, ms=3,
              label="Brute force")
    ref = cp_rows[-1]["dc_seconds"] / (ns[-1] * math.log2(ns[-1]))
    ax.loglog(ns, [ref * n * math.log2(n) for n in ns], "--", color=grey, lw=1,
              label=r"$c\,n \log n$")
    ax.set_xlabel("points n")
    ax.set_ylabel("time (s)")
    ax.set_title("Closest pair: running time")
    ax.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGURES_DIR, "cp_runtime.png"))

    balanced = [r for r in im_rows if r["digits_x"] == r["digits_y"]]
    fig, ax = new_fig()
    ds = [r["digits_x"] for r in balanced]
    ax.loglog(ds, [r["karatsuba_limb_mults"] for r in balanced], "o-", color=blue, ms=3,
              label="Karatsuba")
    ax.loglog(ds, [r["schoolbook_limb_mults"] for r in balanced], "s-", color=orange, ms=3,
              label="Grade school")
    k0 = balanced[-1]["karatsuba_limb_mults"] / ds[-1] ** math.log2(3)
    ax.loglog(ds, [k0 * d ** math.log2(3) for d in ds], "--", color=grey, lw=1,
              label=r"$c\,n^{1.585}$")
    ax.set_xlabel("digits per operand n")
    ax.set_ylabel("limb multiplications")
    ax.set_title("Integer multiplication: basic operations")
    ax.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGURES_DIR, "im_mults.png"))

    fig, ax = new_fig()
    ax.loglog(ds, [r["karatsuba_seconds"] for r in balanced], "o-", color=blue, ms=3,
              label="Karatsuba")
    ax.loglog(ds, [r["schoolbook_seconds"] for r in balanced], "s-", color=orange, ms=3,
              label="Grade school")
    ax.set_xlabel("digits per operand n")
    ax.set_ylabel("time (s)")
    ax.set_title("Integer multiplication: running time")
    ax.legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(FIGURES_DIR, "im_runtime.png"))


def run_all(progress=print, figures=True):
    for d in (RESULTS_DIR, SOLUTIONS_DIR, FIGURES_DIR):
        os.makedirs(d, exist_ok=True)
    cp_rows, im_rows = [], []
    for path in sorted(glob.glob(os.path.join(CP_DIR, "*.txt"))):
        r = run_closest_pair(path)
        cp_rows.append(r)
        brute = "-" if r["brute_seconds"] is None else f"{r['brute_seconds']:.3f}s"
        progress(f"{r['file']:10} n={r['n']:>6}  d={r['distance']:.6f}  "
                 f"D&C {r['dc_seconds']:.3f}s  brute {brute}  "
                 f"verified={r['verified']} ({r['verified_by']})")
    for path in sorted(glob.glob(os.path.join(IM_DIR, "*.txt"))):
        r = run_integer_multiplication(path)
        im_rows.append(r)
        progress(f"{r['file']:10} {r['digits_x']:>5}x{r['digits_y']:<5}  "
                 f"Karatsuba {r['karatsuba_seconds']:.3f}s  "
                 f"school {r['schoolbook_seconds']:.3f}s  "
                 f"speedup {r['speedup']:.2f}x  verified={r['verified']}")
    _write_csv(os.path.join(RESULTS_DIR, "closest_pair_results.csv"), cp_rows)
    _write_csv(os.path.join(RESULTS_DIR, "integer_multiplication_results.csv"), im_rows)
    _write_solutions(cp_rows, im_rows)
    if figures:
        make_figures(cp_rows, im_rows)
    return cp_rows, im_rows


if __name__ == "__main__":
    run_all()
