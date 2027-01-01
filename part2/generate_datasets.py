"""Part 2: generate the 10 + 10 random input files.

Every file is reproducible: it records its generator, distribution, parameters
and seed in its header, and the same seed always produces the same file.
Random numbers come from Python's random.Random (Mersenne Twister MT19937).

Run:  python -m part2.generate_datasets
"""
import csv
import math
import os
import random

from .dataset_io import write_integers, write_points

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATASET_DIR = os.path.join(ROOT, "datasets")
CP_DIR = os.path.join(DATASET_DIR, "closest_pair")
IM_DIR = os.path.join(DATASET_DIR, "integer_multiplication")
GENERATOR = "Python random.Random (Mersenne Twister MT19937)"


# ---- closest pair -----------------------------------------------------------
def _uniform(rng, n, lo, hi):
    return [(rng.uniform(lo, hi), rng.uniform(lo, hi)) for _ in range(n)]


def _clusters(rng, n, k, sigma, lo, hi):
    centres = [(rng.uniform(lo, hi), rng.uniform(lo, hi)) for _ in range(k)]
    out = []
    for _ in range(n):
        cx, cy = rng.choice(centres)
        out.append((rng.gauss(cx, sigma), rng.gauss(cy, sigma)))
    return out


def _lattice(rng, n, size):
    return [(float(rng.randint(0, size)), float(rng.randint(0, size))) for _ in range(n)]


def _band(rng, n, x_lo, x_hi, y_hi):
    return [(rng.uniform(x_lo, x_hi), rng.uniform(0, y_hi)) for _ in range(n)]


def _ring(rng, n, radius, noise):
    out = []
    for _ in range(n):
        t = rng.uniform(0, 2 * math.pi)
        r = radius + rng.uniform(-noise, noise)
        out.append((r * math.cos(t), r * math.sin(t)))
    return out


CP_SPECS = [
    # name, n, distribution label, parameters label, seed, generator(rng, n)
    ("cp_01", 128, "uniform", "x, y ~ U[0, 1000]", 1001,
     lambda r, n: _uniform(r, n, 0, 1000)),
    ("cp_02", 256, "uniform", "x, y ~ U[0, 1000]", 1002,
     lambda r, n: _uniform(r, n, 0, 1000)),
    ("cp_03", 500, "gaussian clusters", "5 centres ~ U[0, 1000], sigma = 30", 1003,
     lambda r, n: _clusters(r, n, 5, 30, 0, 1000)),
    ("cp_04", 1000, "uniform", "x, y ~ U[0, 10000]", 1004,
     lambda r, n: _uniform(r, n, 0, 10_000)),
    ("cp_05", 2000, "integer lattice (duplicates)", "x, y ~ integer U{0..100}", 1005,
     lambda r, n: _lattice(r, n, 100)),
    ("cp_06", 5000, "gaussian clusters", "12 centres ~ U[0, 10000], sigma = 50", 1006,
     lambda r, n: _clusters(r, n, 12, 50, 0, 10_000)),
    ("cp_07", 10000, "narrow vertical band", "x ~ U[4990, 5010], y ~ U[0, 10000]", 1007,
     lambda r, n: _band(r, n, 4990, 5010, 10_000)),
    ("cp_08", 20000, "ring", "radius 5000 +- U[-5, 5], angle ~ U[0, 2pi]", 1008,
     lambda r, n: _ring(r, n, 5000, 5)),
    ("cp_09", 50000, "uniform", "x, y ~ U[0, 100000]", 1009,
     lambda r, n: _uniform(r, n, 0, 100_000)),
    ("cp_10", 100000, "uniform", "x, y ~ U[-1000000, 1000000]", 1010,
     lambda r, n: _uniform(r, n, -1_000_000, 1_000_000)),
]


# ---- integer multiplication -------------------------------------------------
def _random_digits(rng, d):
    return str(rng.randint(1, 9)) + "".join(str(rng.randint(0, 9)) for _ in range(d - 1))


def _nines(rng, d):
    return "9" * d


def _sparse(rng, d, density=0.05):
    body = "".join(str(rng.randint(1, 9)) if rng.random() < density else "0"
                   for _ in range(d - 1))
    return str(rng.randint(1, 9)) + body


IM_SPECS = [
    # name, digits of x, digits of y, kind label, seed, digit generator
    ("im_01", 120, 120, "random digits", 2001, _random_digits),
    ("im_02", 256, 256, "random digits", 2002, _random_digits),
    ("im_03", 500, 500, "random digits", 2003, _random_digits),
    ("im_04", 1000, 1000, "random digits", 2004, _random_digits),
    ("im_05", 2000, 2000, "random digits", 2005, _random_digits),
    ("im_06", 3000, 3000, "all nines (maximum carries)", 2006, _nines),
    ("im_07", 5000, 800, "random digits, unbalanced", 2007, _random_digits),
    ("im_08", 6000, 6000, "sparse (about 5% non-zero digits)", 2008, _sparse),
    ("im_09", 10000, 10000, "random digits", 2009, _random_digits),
    ("im_10", 20000, 20000, "random digits", 2010, _random_digits),
]


def generate_closest_pair(spec):
    name, n, dist, params, seed, gen = spec
    rng = random.Random(seed)
    # round to the 4 decimals written to disk so the file is the exact input
    points = [(round(x, 4), round(y, 4)) for x, y in gen(rng, n)]
    comments = [f"DAA closest-pair dataset {name}",
                f"n = {n}; distribution: {dist}; {params}",
                f"generator: {GENERATOR}; seed = {seed}",
                "format: first data line n, then one 'x y' pair per line"]
    path = os.path.join(CP_DIR, f"{name}.txt")
    write_points(path, points, comments)
    return {"file": os.path.relpath(path, ROOT).replace(os.sep, "/"), "problem": "closest pair",
            "size": n, "size_unit": "points", "distribution": dist, "parameters": params,
            "seed": seed, "sample": "; ".join(f"({x!r}, {y!r})" for x, y in points[:3])}


def generate_integers(spec):
    name, dx, dy, kind, seed, gen = spec
    rng = random.Random(seed)
    x, y = gen(rng, dx), gen(rng, dy)
    seed_note = " (not used: every digit is 9)" if gen is _nines else ""
    comments = [f"DAA integer-multiplication dataset {name}",
                f"x: {dx} digits, y: {dy} digits; kind: {kind}",
                f"generator: {GENERATOR}; seed = {seed}{seed_note}",
                "format: two lines, each one non-negative decimal integer"]
    path = os.path.join(IM_DIR, f"{name}.txt")
    write_integers(path, x, y, comments)
    return {"file": os.path.relpath(path, ROOT).replace(os.sep, "/"),
            "problem": "integer multiplication", "size": max(dx, dy), "size_unit": "digits",
            "distribution": kind, "parameters": f"{dx} x {dy} digits", "seed": seed,
            "sample": f"x = {x[:12]}..., y = {y[:12]}..."}


def generate_all():
    os.makedirs(CP_DIR, exist_ok=True)
    os.makedirs(IM_DIR, exist_ok=True)
    rows = [generate_closest_pair(s) for s in CP_SPECS]
    rows += [generate_integers(s) for s in IM_SPECS]
    with open(os.path.join(DATASET_DIR, "manifest.csv"), "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    return rows


if __name__ == "__main__":
    for row in generate_all():
        print(f"{row['file']:45} {row['size']:>7} {row['size_unit']:7} {row['distribution']}")
