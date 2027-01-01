"""Measured operation counts against the analysed formulas, for the write-up."""
import math
import random

from . import a_max_min as a
from . import b_power as b
from . import c_inversions as c
from . import d_quicksort as d
from . import f_unimodal_peak as f
from . import h1_median_two_databases as h1
from . import h3_card_equivalence as h3
from .common import Counter

SEED = 302


def _table(title, columns, rows):
    print(f"\n{title}")
    widths = [max(len(str(col)), *(len(str(r[i])) for r in rows)) + 2
              for i, col in enumerate(columns)]
    print("".join(f"{col:>{w}}" for col, w in zip(columns, widths)))
    for row in rows:
        print("".join(f"{str(v):>{w}}" for v, w in zip(row, widths)))


def run():
    rng = random.Random(SEED)
    sizes = [16, 64, 256, 1024, 4096]

    rows = []
    for n in sorted(sizes + [10, 100, 1000]):
        A = [rng.random() for _ in range(n)]
        c1, c2 = Counter(), Counter()
        a.max_min_dc(A, c1)
        a.max_min_brute(A, c2)
        exact = a.closed_form_power_of_two(n) if n & (n - 1) == 0 else "-"
        rows.append((n, c1.count, exact, a.dc_comparisons(n), c2.count, 2 * (n - 1)))
    _table("(a) Max-min key comparisons",
           ["n", "D&C measured", "3n/2-2", "recurrence", "brute measured", "2(n-1)"], rows)

    rows = []
    for n in [10, 16, 100, 255, 256, 1000, 4096]:
        cb, cd, cf = Counter(), Counter(), Counter()
        b.power_brute(3, n, cb)
        b.power_dc(3, n, cd)
        b.power_fast(3, n, cf)
        rows.append((n, cb.count, cd.count, cf.count, b.fast_multiplications(n)))
    _table("(b) a^n multiplications",
           ["n", "brute", "D&C (2 calls)", "D&C (shared half)", "log2 n + popcount - 1"],
           rows)

    rows = []
    for n in sizes:
        A = [rng.random() for _ in range(n)]
        cc = Counter()
        inv = c.count_inversions(A, cc)
        rows.append((n, inv, cc.count, round(n * math.log2(n))))
    _table("(c) Inversion counting (mergesort)",
           ["n", "inversions", "comparisons", "n log2 n"], rows)

    rows = []
    for n in [16, 64, 256, 1024, 2048]:
        A = [rng.random() for _ in range(n)]
        cr, cs = Counter(), Counter()
        d.quicksort(A, cr)
        d.quicksort(sorted(A), cs)
        rows.append((n, cs.count, d.worst_case(n), cr.count,
                     round(d.average_case_estimate(n)), round(d.best_case_estimate(n))))
    _table("(d) Quicksort key comparisons",
           ["n", "sorted (worst)", "(n+1)(n+2)/2-3", "random", "2n ln n", "n log2 n (best)"],
           rows)

    rows = []
    for n in sizes + [1_000_000]:
        P = f.ProbeArray(f.random_unimodal(n, rng))
        f.find_peak(P)
        rows.append((n, P.probes, f.probe_bound(n), n))
    _table("(f) Unimodal peak: entries read",
           ["n", "D&C probes", "2 ceil(log2 n)", "linear scan"], rows)

    rows = []
    for n in sizes + [1_000_000]:
        A, B = map(h1.Database, h1.random_databases(n, rng))
        h1.median_of_two(A, B)
        rows.append((n, A.queries + B.queries, h1.query_bound(n), 2 * n))
    _table("(h1) Median of two databases: queries",
           ["n", "D&C queries", "2 ceil(log2 n)+2", "read all (2n)"], rows)

    rows = []
    for n in sizes:
        for plant in (True, False):
            T = h3.EquivalenceTester(h3.random_cards(n, rng, plant))
            found = h3.find_majority_card(T) is not None
            rows.append((n, "yes" if found else "no", T.tests,
                         round(2 * n * math.log2(n)), n * (n - 1)))
    _table("(h3) Bank cards: equivalence tests",
           ["n", "majority", "D&C tests", "2n log2 n", "brute worst n(n-1)"], rows)


if __name__ == "__main__":
    run()
