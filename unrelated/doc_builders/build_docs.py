"""Build the three Word deliverables from the code and the saved results.

    python docs/build_docs.py

Part 1 tables are recomputed from the algorithms; Part 2-5 numbers come from
results/*.csv (written by python -m part2.apply_algorithms) and
datasets/manifest.csv, so the documents always match the code.
"""
import csv
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))   # unrelated/doc_builders -> project root
DOCS = os.path.join(ROOT, "docs")
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from docx.shared import Cm, Pt  # noqa: E402
from docx_kit import Doc  # noqa: E402

from part1 import a_max_min as A  # noqa: E402
from part1 import b_power as B  # noqa: E402
from part1 import c_inversions as C  # noqa: E402
from part1 import d_quicksort as D  # noqa: E402
from part1 import e_closest_pair_1d as E  # noqa: E402
from part1 import f_unimodal_peak as F  # noqa: E402
from part1 import h1_median_two_databases as H1  # noqa: E402
from part1 import h3_card_equivalence as H3  # noqa: E402
from part1.common import Counter  # noqa: E402

FIG = os.path.join(DOCS, "figures")
RES = os.path.join(ROOT, "results")
GROUP = [("Syed Mawahid", "24K-1041"), ("Naheel Muhammad Siddiqui", "24K-0830"),
         ("Muhammad Sohaib", "24K-0577")]
COURSE = "Design and Analysis of Algorithms · Fall 2026"
MACHINE = "Intel Core i5-13420H, 16 GB RAM, Windows 11, CPython 3.12.10"


def fmt_int(n):
    return f"{n:,}".replace(",", " ")


def read_csv(path):
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def slope(xs, ys):
    lx, ly = [math.log(x) for x in xs], [math.log(y) for y in ys]
    mx, my = sum(lx) / len(lx), sum(ly) / len(ly)
    return (sum((a - mx) * (b - my) for a, b in zip(lx, ly))
            / sum((a - mx) ** 2 for a in lx))


def pretty(text):
    """Typeset the ASCII parameter labels stored in the dataset headers."""
    for old, new in (("+-", "±"), ("2pi", "2π"), ("sigma = ", "σ = "), (" x ", " × ")):
        text = text.replace(old, new)
    return text


def cover(doc, title, subtitle, due):
    doc.p(COURSE, align="center", size=10, colour=doc_muted(), space_after=18)
    doc.p(title, align="center", size=20, bold=True, space_after=4)
    doc.p(subtitle, align="center", size=13, space_after=4)
    doc.p(due, align="center", size=10.5, colour=doc_muted(), space_after=14)
    doc.table(["Group member", "Roll number"], GROUP, [7.0, 4.0], size=10.5,
              align=["left", "center"])


def doc_muted():
    from docx_kit import MUTED
    return MUTED


# =============================================================================
# Submission 1: Part 1
# =============================================================================
def build_submission1(path):
    doc = Doc()
    cover(doc, "Project Submission 1", "Part 1: Divide-and-Conquer Algorithms",
          "Due 22 October 2026")
    doc.p("**Implementation.** Python 3.12. Every algorithm accepts a user-defined input size "
          "n ≥ 10, typed in or generated from a reproducible random seed. Run "
          "`python run_part1.py` and choose a problem from the menu; "
          "`python -m part1.benchmark` prints the measured operation counts and "
          "`python -m pytest` runs the automated checks.")
    doc.p("Each algorithm counts its basic operation (key comparisons, multiplications, array "
          "probes, database queries or equivalence tests). Counts that do not depend on the "
          "input values (Tables 2, 3 and 6, and the sorted-input column of Table 5) agree "
          "exactly with the formulas derived in each section. Random-input columns were "
          "measured on inputs drawn with seed 302 by `docs/build_docs.py`; "
          "`python -m part1.benchmark` prints the same kind of table for its own random inputs.")
    doc.table(["Item", "Problem", "Source file"], [
        ("(a)", "Largest and smallest element (Levitin 5.1.2)", "part1/a_max_min.py"),
        ("(b)", "Exponentiation a^{n} (Levitin 5.1.3)", "part1/b_power.py"),
        ("(c)", "Counting inversions (Levitin 5.1.9)", "part1/c_inversions.py"),
        ("(d)", "Quicksort best/worst case (Levitin 5.2)", "part1/d_quicksort.py"),
        ("(e)", "1-D closest pair (Levitin 5.5.1)", "part1/e_closest_pair_1d.py"),
        ("(f)", "Peak of a unimodal array (Kleinberg Solved Ex. 1)", "part1/f_unimodal_peak.py"),
        ("(g)", "Best days to buy and sell (Kleinberg Solved Ex. 2)", "part1/g_stock_trading.py"),
        ("(h1)", "Median of two databases (Kleinberg Ex. 1)", "part1/h1_median_two_databases.py"),
        ("(h2)", "Significant inversions (Kleinberg Ex. 2)",
         "part1/h2_significant_inversions.py"),
        ("(h3)", "Bank-card equivalence (Kleinberg Ex. 3)", "part1/h3_card_equivalence.py"),
    ], [1.2, 8.6, 6.4], align=["center", "left", "left"], caption="Problems and source files.")

    rng = random.Random(302)

    # (a) ---------------------------------------------------------------------
    doc.page_break()
    doc.h1("(a) Largest and smallest elements (Levitin, Ex. 5.1.2)")
    doc.h2("1. Pseudocode")
    doc.code("""
ALGORITHM MaxMin(A[l..r])
// Returns the largest and the smallest value of A[l..r]
if l = r  return (A[l], A[l])
if r = l + 1
    if A[l] < A[r]  return (A[r], A[l])
    else            return (A[l], A[r])
m ← ⌊(l + r) / 2⌋
(max1, min1) ← MaxMin(A[l..m])
(max2, min2) ← MaxMin(A[m+1..r])
return (max(max1, max2), min(min1, min2))      // 2 comparisons
""")
    doc.h2("2. Recurrence for the number of key comparisons (n = 2^{k})")
    doc.math("C(n) = 2C(n/2) + 2  for n > 2,     C(2) = 1,     C(1) = 0")
    doc.p("Backward substitution with n = 2^{k}:")
    doc.math("C(2^{k}) = 2C(2^{k−1}) + 2 = 2^{2}C(2^{k−2}) + 2^{2} + 2 = … "
             "= 2^{k−1}C(2) + (2^{k−1} + … + 2)")
    doc.math("= 2^{k−1} + (2^{k} − 2) = (3/2)·2^{k} − 2 = 3n/2 − 2")
    doc.h2("3. Comparison with the brute-force algorithm")
    doc.p("The brute-force algorithm scans the array once and compares every element with the "
          "current maximum and the current minimum, so C_{bf}(n) = 2(n − 1).", align="justify")
    rows = []
    for n in (16, 256, 4096):
        arr = [rng.random() for _ in range(n)]
        c1, c2 = Counter(), Counter()
        A.max_min_dc(arr, c1)
        A.max_min_brute(arr, c2)
        rows.append((fmt_int(n), fmt_int(c1.count), fmt_int(3 * n // 2 - 2), fmt_int(c2.count),
                     fmt_int(2 * (n - 1))))
    doc.table(["n", "D&C measured", "3n/2 − 2", "Brute force measured", "2(n − 1)"], rows,
              [2.2, 3.2, 2.8, 4.0, 2.8], caption="Key comparisons for max–min.")
    doc.p("Divide and conquer makes about 25% fewer comparisons, but both algorithms are in "
          "Θ(n). ⌈3n/2⌉ − 2 is also the lower bound for this problem [4], so the recursive "
          "algorithm is optimal when n is a power of 2. The same count is reached without "
          "recursion by taking elements in pairs: compare the two, then the larger with the "
          "maximum and the smaller with the minimum. That is three comparisons per two "
          "elements with no function-call overhead, so in practice the non-recursive pairwise "
          "scan is preferable. When n is not a power of 2, splitting at the midpoint can cost a "
          "few extra comparisons (18 instead of 16 for n = 12).", align="justify")

    # (b) ---------------------------------------------------------------------
    doc.h1("(b) Computing a^{n} (Levitin, Ex. 5.1.3)")
    doc.h2("1. Pseudocode")
    doc.code("""
ALGORITHM PowerDC(a, n)
// Computes a^n for a positive integer n by divide and conquer
if n = 1  return a
return PowerDC(a, ⌊n/2⌋) · PowerDC(a, ⌈n/2⌉)
""")
    doc.h2("2. Recurrence for the number of multiplications")
    doc.math("M(n) = M(⌊n/2⌋) + M(⌈n/2⌉) + 1  for n > 1,     M(1) = 0")
    doc.p("For n = 2^{k}: M(2^{k}) = 2M(2^{k−1}) + 1, so M(2^{k}) = 2^{k−1} + … + 2 + 1 = "
          "2^{k} − 1 = n − 1. For general n, strong induction gives M(n) = (⌊n/2⌋ − 1) + "
          "(⌈n/2⌉ − 1) + 1 = n − 1.", align="justify")
    doc.h2("3. Comparison with the brute-force algorithm")
    doc.p("Brute force (a · a · … · a) also makes exactly n − 1 multiplications. Splitting "
          "alone gains nothing: both are Θ(n), and the recursive version is slower in practice "
          "because it also makes 2n − 1 calls. The improvement comes from noticing that the two "
          "subproblems are (almost) identical, so a^{⌊n/2⌋} only has to be computed once:",
          align="justify")
    doc.code("""
ALGORITHM PowerFast(a, n)
if n = 1  return a
h ← PowerFast(a, ⌊n/2⌋)
if n is even  return h · h
else          return h · h · a
""")
    doc.math("M(n) = M(⌊n/2⌋) + 1 + (n mod 2),  M(1) = 0   ⇒   "
             "M(n) = ⌊log_{2} n⌋ + ν(n) − 1 ∈ Θ(log n)")
    doc.p("Here ν(n) is the number of 1-bits in n. Each bit after the leading one costs one "
          "squaring, and each 1-bit after the leading one costs one extra multiplication by a. "
          "Strictly, this is decrease-by-a-constant-factor, since only one subproblem is "
          "solved.", align="justify")
    rows = []
    for n in (100, 255, 4096):
        cb, cd, cf = Counter(), Counter(), Counter()
        B.power_brute(3, n, cb)
        B.power_dc(3, n, cd)
        B.power_fast(3, n, cf)
        rows.append((fmt_int(n), fmt_int(cb.count), fmt_int(cd.count), cf.count,
                     B.fast_multiplications(n)))
    doc.table(["n", "Brute force", "D&C (two calls)", "D&C (shared half)",
               "⌊log_{2} n⌋ + ν(n) − 1"], rows, [2.0, 2.8, 3.4, 3.6, 4.2],
              caption="Multiplications for a^{n} (measured).")

    # (c) ---------------------------------------------------------------------
    doc.h1("(c) Counting inversions in O(n log n) (Levitin, Ex. 5.1.9)")
    doc.p("Every inversion (i, j) lies inside the left half, inside the right half, or is a "
          "*split* inversion with i in the left half and j in the right half. Mergesort sorts "
          "both halves recursively. While merging, if the next element taken is R[j] from the "
          "right half, it is smaller than every element still waiting in L, so it forms "
          "exactly |L| − i split inversions, and each split inversion is counted once.",
          align="justify")
    doc.code("""
ALGORITHM SortCount(A[0..n−1])
// Sorts A and returns the number of inversions in it
if n ≤ 1  return 0
copy A[0..⌊n/2⌋−1] to L;  copy A[⌊n/2⌋..n−1] to R
c ← SortCount(L) + SortCount(R)
i ← 0;  j ← 0;  k ← 0
while i < |L| and j < |R|
    if R[j] < L[i]
        A[k] ← R[j];  j ← j + 1;  c ← c + (|L| − i)   // R[j] beats all of L[i..]
    else
        A[k] ← L[i];  i ← i + 1
    k ← k + 1
copy the remaining elements of L or R to A[k..n−1]
return c
""")
    doc.p("**Analysis.** T(n) = 2T(n/2) + Θ(n). By the Master Theorem (a = 2, b = 2, d = 1, "
          "a = b^{d}) T(n) ∈ Θ(n log n); at most n log_{2} n − n + 1 comparisons are made, as "
          "in mergesort. Brute force checks every pair and makes n(n − 1)/2 ∈ Θ(n^{2}) "
          "comparisons. Equal elements are taken from the left first, so they are never "
          "counted as inversions.", align="justify")
    rows = []
    for n in (256, 4096):
        arr = [rng.random() for _ in range(n)]
        cc = Counter()
        inv = C.count_inversions(arr, cc)
        rows.append((fmt_int(n), fmt_int(inv), fmt_int(cc.count),
                     fmt_int(round(n * math.log2(n))), fmt_int(n * (n - 1) // 2)))
    doc.table(["n", "Inversions", "Comparisons", "n log_{2} n", "Brute force n(n−1)/2"], rows,
              [2.0, 3.0, 3.0, 3.0, 4.0], caption="Mergesort-based inversion counting (random "
              "input).")

    # (d) ---------------------------------------------------------------------
    doc.h1("(d) Quicksort: best and worst case (Levitin, Sec. 5.2)")
    doc.p("The implementation follows Levitin's quicksort with Hoare partitioning around the "
          "pivot p = A[l]. Partitioning n elements makes n + 1 key comparisons if the scanning "
          "indices cross and n if they meet.", align="justify")
    doc.p("**Best case, Θ(n log n).** Every partition splits the array in the middle:")
    doc.math("C_{best}(n) = 2C_{best}(n/2) + n,   C_{best}(1) = 0   ⇒   "
             "C_{best}(n) = n log_{2} n  for n = 2^{k}")
    doc.p("**Worst case, Θ(n^{2}).** Every split is maximally unbalanced. With pivot A[l] this "
          "happens on an already sorted (strictly increasing) array: one subarray is empty and "
          "the other has n − 1 elements.")
    doc.math("C_{worst}(n) = (n + 1) + n + … + 3 = (n + 1)(n + 2)/2 − 3 ∈ Θ(n^{2})")
    doc.p("For reference, the average case is C_{avg}(n) ≈ 2n ln n ≈ 1.39 n log_{2} n.")
    rows = []
    for n in (64, 1024, 2048):
        arr = [rng.random() for _ in range(n)]
        cr, cs = Counter(), Counter()
        D.quicksort(arr, cr)
        D.quicksort(sorted(arr), cs)
        rows.append((fmt_int(n), fmt_int(cs.count), fmt_int(D.worst_case(n)), fmt_int(cr.count),
                     fmt_int(round(D.average_case_estimate(n))),
                     fmt_int(round(D.best_case_estimate(n)))))
    doc.table(["n", "Sorted (measured)", "(n+1)(n+2)/2 − 3", "Random (measured)", "2n ln n",
               "n log_{2} n"], rows, [1.6, 3.0, 3.2, 3.0, 2.4, 2.6],
              caption="Quicksort key comparisons.")
    doc.p("The code recurses into the smaller part and loops on the larger one. This keeps the "
          "call stack O(log n) deep even on the quadratic sorted input, without changing the "
          "partitions or the comparison count.", align="justify")

    # (e) ---------------------------------------------------------------------
    doc.h1("(e) One-dimensional closest pair (Levitin, Ex. 5.5.1)")
    doc.h2("1. Divide-and-conquer algorithm and its efficiency class")
    doc.code("""
ALGORITHM ClosestPair1D(P)          // P: a set of n ≥ 2 real numbers
// Returns the smallest distance between two numbers of P
if |P| ≤ 3  return the smallest difference, by brute force
m ← the ⌊n/2⌋-th smallest number of P   // linear-time selection
P_L ← the numbers of P ranked 1..⌊n/2⌋ (all ≤ m);  P_R ← the other ⌈n/2⌉
d_L ← ClosestPair1D(P_L);  d_R ← ClosestPair1D(P_R)
d_M ← min(P_R) − max(P_L)           // the only pair that straddles the split
return min(d_L, d_R, d_M)
""")
    doc.p("**Correctness.** On the real line, a pair with one number on each side of the split "
          "is at least as far apart as the two numbers nearest the split, so (max P_L, min P_R) "
          "is the only straddling pair that needs checking. Unlike the two-dimensional "
          "problem, there is no strip to search.", align="justify")
    doc.p("**Efficiency.** Selecting the median, partitioning, and finding max P_L and min P_R "
          "all take Θ(n) time, so")
    doc.math("T(n) = 2T(n/2) + Θ(n)   ⇒   T(n) ∈ Θ(n log n)   (Master Theorem, a = b^{d} = 2)")
    doc.p("The code uses randomised quickselect (expected linear time). The median-of-medians "
          "algorithm of Blum, Floyd, Pratt, Rivest and Tarjan makes the bound hold in the "
          "worst case too. A variant that sorts once and then recurses on index ranges has an "
          "O(1) combine step (d_M = S[m+1] − S[m]); its recursion is Θ(n), but the initial "
          "sort keeps the total at Θ(n log n).", align="justify")
    doc.h2("2. Is it a good algorithm for this problem?")
    pts = [rng.uniform(-1000, 1000) for _ in range(3000)]
    times = {}
    for name, fn in (("dc", E.closest_pair_dc), ("scan", E.closest_pair_sort_scan),
                     ("brute", E.closest_pair_brute)):
        best = math.inf
        for _ in range(3 if name != "brute" else 1):
            t0 = time.perf_counter()
            fn(pts)
            best = min(best, time.perf_counter() - t0)
        times[name] = best * 1000
    doc.p("**No.** It does reach the optimal class: the problem needs Ω(n log n) comparisons in "
          "the algebraic decision-tree model, because element uniqueness reduces to it. But a "
          "much simpler algorithm gets the same bound: sort the numbers and scan the n − 1 "
          "differences between neighbours. That is Θ(n log n) + Θ(n), with no recursion, no "
          "selection, and a far smaller constant factor. At n = 3000 the median-split "
          f"algorithm took {times['dc']:.1f} ms and sort-and-scan took {times['scan']:.1f} ms; "
          f"brute force over all pairs (Θ(n^{{2}})) took {times['brute']:.0f} ms.",
          align="justify")

    # (f) ---------------------------------------------------------------------
    doc.h1("(f) Kleinberg & Tardos, Solved Exercise 1 (p. 242): peak of a unimodal array")
    doc.p("**Problem.** A[0..n−1] holds distinct numbers that increase up to some position p and "
          "then decrease. Find p while reading only O(log n) entries.", align="justify")
    doc.p("**Explanation.** Read A[mid] and A[mid+1]. If A[mid] < A[mid+1] we are on the rising "
          "slope, so the peak lies to the right (p > mid). Otherwise we are on the falling "
          "slope or at the peak (p ≤ mid). Either way half of the range is discarded, and the "
          "invariant \"the peak lies in [lo, hi]\" is preserved.", align="justify")
    doc.code("""
ALGORITHM UnimodalPeak(A[0..n−1])
lo ← 0;  hi ← n − 1
while lo < hi
    mid ← ⌊(lo + hi)/2⌋
    if A[mid] < A[mid+1]  lo ← mid + 1
    else                  hi ← mid
return lo
""")
    rows = []
    for n in (1024, 1_000_000):
        P = F.ProbeArray(F.random_unimodal(n, rng))
        F.find_peak(P)
        rows.append((fmt_int(n), P.probes, F.probe_bound(n), fmt_int(n)))
    doc.p("**Analysis.** T(n) ≤ T(⌈n/2⌉) + 2 probes, so at most 2⌈log_{2} n⌉ ∈ O(log n) "
          "entries are read, against n for a linear scan.", align="justify")
    doc.table(["n", "Entries read (measured)", "2⌈log_{2} n⌉", "Linear scan"], rows,
              [3.0, 4.2, 3.2, 3.6], caption="Probes needed to find the peak.")

    # (g) ---------------------------------------------------------------------
    doc.h1("(g) Kleinberg & Tardos, Solved Exercise 2 (p. 244): best days to buy and sell")
    doc.p("**Problem.** Given prices p(1), …, p(n), find days i < j that maximise "
          "p(j) − p(i), or report that no trade makes money, in O(n log n) time.",
          align="justify")
    doc.p("**Explanation.** Split the days into halves S_{1} (days 1..n/2) and S_{2}. The "
          "optimal pair either (1) lies inside S_{1}, (2) lies inside S_{2}, or (3) buys in "
          "S_{1} and sells in S_{2}. Cases 1 and 2 are solved recursively. In case 3 the best "
          "choice is to buy at the minimum of S_{1} and sell at the maximum of S_{2}, both "
          "found by a linear scan.", align="justify")
    doc.code("""
ALGORITHM BestTrade(p[lo..hi])
// Returns the pair (i, j), i < j, with the largest p[j] − p[i]
if lo = hi  return none
mid ← ⌊(lo + hi)/2⌋
best ← better of BestTrade(p[lo..mid]) and BestTrade(p[mid+1..hi])
i ← argmin p[lo..mid];  j ← argmax p[mid+1..hi]
return the better of best and (i, j)        // profit p[j] − p[i]

ALGORITHM StockAdvice(p[1..n])
(i, j) ← BestTrade(p[1..n])
if p[j] − p[i] ≤ 0  report "no trade makes money"
else                report "buy on day i, sell on day j"
""")
    doc.p("**Analysis.** T(n) = 2T(n/2) + O(n) ⇒ O(n log n), against Θ(n^{2}) for brute force "
          "over all pairs. As Kleinberg & Tardos also note, the bound improves when each call "
          "returns its minimum and maximum together with its best pair. The combine step then "
          "takes O(1) and T(n) = 2T(n/2) + O(1) ⇒ O(n). Both versions are implemented and agree "
          "with brute force on every test input.", align="justify")

    # (h) ---------------------------------------------------------------------
    doc.h1("(h) Kleinberg & Tardos, Exercises 1–7 (pp. 246–249): three exercises")
    doc.h2("(h1) Exercise 1: median of two databases")
    doc.p("**Problem.** Two databases each hold n values, 2n distinct values in total. The only "
          "operation is *query(k)*, which returns the k-th smallest value of one database. Find "
          "the median (the n-th smallest of all 2n values) using O(log n) queries.",
          align="justify")
    doc.p("**Algorithm.** Query both databases at k = ⌈n/2⌉ and suppose A_{k} < B_{k}. Each of "
          "A_{1}..A_{⌊n/2⌋} has overall rank below n, because at most k values of A and fewer "
          "than k values of B are ≤ A_{k}, so all of them lie below the median. Each of "
          "B_{k+1}..B_{n} has rank at least (k + 1) + k > n, so they lie above it. Discard the "
          "bottom ⌊n/2⌋ of A and the top ⌊n/2⌋ of B. Equally many values were removed on "
          "each side of the median, so the median of what remains is the original median. "
          "The case A_{k} > B_{k} is symmetric.", align="justify")
    doc.code("""
ALGORITHM MedianTwoDB(A, B, n)       // window offsets a, b start at 0
while n > 1
    k ← ⌈n/2⌉
    if A.query(a + k) < B.query(b + k)  a ← a + ⌊n/2⌋
    else                                b ← b + ⌊n/2⌋
    n ← n − ⌊n/2⌋
return min(A.query(a + 1), B.query(b + 1))
""")
    a_vals, b_vals = H1.random_databases(1_000_000, rng)
    DA, DB = H1.Database(a_vals), H1.Database(b_vals)
    H1.median_of_two(DA, DB)
    doc.p(f"**Analysis.** Q(n) = Q(⌈n/2⌉) + 2 with Q(1) = 2, so Q(n) = 2⌈log_{{2}} n⌉ + 2 ∈ "
          f"O(log n). For n = 10^{{6}} the program made {DA.queries + DB.queries} queries; "
          f"reading every value would take 2 000 000.", align="justify")

    doc.h2("(h2) Exercise 2: significant inversions")
    doc.p("**Problem.** Count the pairs i < j with a_{i} > 2a_{j} in O(n log n) time.")
    doc.p("**Algorithm.** Use mergesort with an extra counting pass before each merge. With both "
          "halves sorted, walk the right half in increasing order. For each r_{j}, advance a "
          "pointer in the left half past every ℓ_{i} ≤ 2r_{j}; all of the remaining ℓ_{i} form "
          "significant inversions with r_{j}. As r_{j} grows, 2r_{j} grows, so the pointer "
          "only moves forward and the pass is linear. The ordinary merge follows. The pass is "
          "kept separate because the merge compares ℓ_{i} with r_{j}, not with 2r_{j}.",
          align="justify")
    doc.code("""
ALGORITHM SortCountSig(A[0..n−1])
if n ≤ 1  return 0
copy A[0..⌊n/2⌋−1] to L;  copy A[⌊n/2⌋..n−1] to R
c ← SortCountSig(L) + SortCountSig(R)       // L and R are now sorted
i ← 0
for j ← 0 to |R| − 1
    while i < |L| and L[i] ≤ 2·R[j]   i ← i + 1
    c ← c + (|L| − i)
merge L and R into A
return c
""")
    doc.p("**Analysis.** T(n) = 2T(n/2) + Θ(n) ⇒ Θ(n log n), against Θ(n^{2}) for brute force. "
          "Negative numbers are handled too, because the condition is still monotone in "
          "r_{j}.", align="justify")

    doc.h2("(h3) Exercise 3: bank-card equivalence (majority)")
    doc.p("**Problem.** Given n bank cards and an *equivalence tester* that says whether two "
          "cards belong to the same account, decide with O(n log n) tests whether more than "
          "n/2 of the cards belong to one account.", align="justify")
    doc.p("**Key lemma.** If a class X has more than n/2 members in S = S_{1} ∪ S_{2}, then it "
          "is a majority of S_{1} or of S_{2}; otherwise |X| ≤ |S_{1}|/2 + |S_{2}|/2 = n/2, a "
          "contradiction.", align="justify")
    doc.code("""
ALGORITHM Majority(S)                // a card of the majority class, or none
if |S| = 1  return its only card
c1 ← Majority(first half of S);  c2 ← Majority(second half of S)
for each candidate c in {c1, c2}, skipping none
    if c is equivalent to more than |S|/2 cards of S  return c
return none
""")
    n = 4096
    with_maj = H3.EquivalenceTester(H3.random_cards(n, rng, True))
    H3.find_majority_card(with_maj)
    without = H3.EquivalenceTester(H3.random_cards(n, rng, False))
    H3.find_majority_card(without)
    doc.p(f"**Analysis.** At each level of the recursion, each of the at most two candidates "
          f"is tested against every card in its range, so a level costs at most 2n tests and "
          f"T(n) = 2T(n/2) + O(n) ⇒ O(n log n) tests. Brute force, comparing every pair of "
          f"cards once, needs n(n − 1)/2 tests. At n\u00a0=\u00a04096 the program made "
          f"{fmt_int(with_maj.tests)} tests with a majority present and "
          f"{fmt_int(without.tests)} without, against {fmt_int(n * (n - 1) // 2)} for brute "
          f"force.", align="justify")

    doc.h1("References")
    doc.bullets([
        "A. Levitin, *Introduction to the Design and Analysis of Algorithms*, 3rd ed. Pearson, "
        "2012, ch. 5.",
        "J. Kleinberg and É. Tardos, *Algorithm Design*. Pearson/Addison-Wesley, 2006, ch. 5.",
        "T. H. Cormen, C. E. Leiserson, R. L. Rivest and C. Stein, *Introduction to "
        "Algorithms*, 3rd ed. MIT Press, 2009, ch. 4 and 9.",
        "I. Pohl, \"A sorting problem and its complexity,\" *Communications of the ACM*, "
        "vol. 15, no. 6, pp. 462–464, 1972.",
    ], numbered=True)
    doc.header_footer(COURSE, "Submission 1 · Part 1")
    doc.save(path)


# =============================================================================
# Submission 2: Parts 2, 3 and 4
# =============================================================================
def main_area_screenshots():
    """The tab content of each GUI screenshot, without the header and dataset sidebar."""
    from PIL import Image
    out = {}
    for name in ("gui_cp_mid", "gui_cp_done", "gui_cp_big", "gui_im", "gui_bench"):
        img = Image.open(os.path.join(FIG, name + ".png"))
        sx, sy = img.width / 1920, img.height / 991
        dst = os.path.join(FIG, name + "_main.png")
        img.crop((int(340 * sx), int(95 * sy), img.width, img.height)).save(dst)
        out[name] = dst
    return out


def build_submission2(path):
    global GUI_MAIN
    GUI_MAIN = main_area_screenshots()
    manifest = read_csv(os.path.join(ROOT, "datasets", "manifest.csv"))
    cp = read_csv(os.path.join(RES, "closest_pair_results.csv"))
    im = read_csv(os.path.join(RES, "integer_multiplication_results.csv"))
    doc = Doc()
    cover(doc, "Project Submission 2",
          "Parts 2, 3 and 4: Datasets, Application of the Algorithms and GUI",
          "Due 10 November 2026")
    doc.h1("Overview")
    doc.bullets([
        "**Part 2.** Ten random input files for the closest pair of points (128 to 100 000 "
        "points) and ten for integer multiplication (120 to 20 000 digits), in "
        "`datasets/closest_pair/` and `datasets/integer_multiplication/`. Every file is "
        "reproducible from the seed recorded in its header.",
        "**Part 3.** Both divide-and-conquer algorithms were run on all 20 files. Every answer "
        "was checked by an independent method, and all 20 are correct. The solutions are in "
        "`results/solutions/` and the measurements in `results/*.csv`.",
        "**Part 4.** A desktop GUI (`python gui/run_gui.py`) opens any input file and animates "
        "the algorithm working on it.",
    ])
    doc.p("**Commands.** `python -m part2.generate_datasets` recreates the 20 files; "
          "`python -m part2.apply_algorithms` runs both algorithms on every file and writes the "
          "results, solutions and charts; `python gui/run_gui.py` starts the interface; "
          "`python -m pytest` runs the test suite. The GUI also needs matplotlib and Pillow.")

    doc.h1("Part 2: Dataset generation")
    doc.h2("Random number generation")
    doc.p("All values come from Python's `random.Random`, a Mersenne Twister (MT19937) with "
          "period 2^{19937} − 1. Each file has its own fixed seed (1001–1010 for point sets, "
          "2001–2010 for multiplication). The generator, distribution, parameters and seed are "
          "written as `#` comment lines at the top of each file, and the same seed always "
          "regenerates the same file byte for byte. Coordinates are rounded to four decimal "
          "places before they are written, so the file is exactly the input the algorithm "
          "sees. Integers are drawn digit by digit, with a leading digit from 1–9 and the other "
          "digits from 0–9.", align="justify")
    doc.h2("File formats")
    doc.code("""
# comment lines (generator, distribution, seed)      # comment lines
n                                                    <first integer: decimal digits>
x1 y1                                                <second integer: decimal digits>
...
xn yn
""", size=8.5)
    doc.p("Closest-pair files (left) start with the point count n, followed by one `x y` pair "
          "per line. Multiplication files (right) hold two lines, each one non-negative decimal "
          "integer. The loader checks the structure, rejects non-finite numbers, and caps the "
          "sizes (10^{6} points, 200 000 digits, 64 MB per file) before any algorithm runs.",
          align="justify")
    doc.h2("The 20 datasets")
    rows = [(m["file"].split("/")[-1], fmt_int(int(m["size"])) + " " + m["size_unit"],
             pretty(m["distribution"]), pretty(m["parameters"]), m["seed"]) for m in manifest]
    doc.table(["File", "Size", "Distribution / kind", "Parameters", "Seed"], rows,
              [1.8, 2.6, 4.3, 6.0, 1.3], size=8.5, caption="Generated datasets.",
              align=["left", "right", "left", "left", "right"])
    doc.p("The files differ in the kind of difficulty they pose as well as in "
          "size. *cp_05* is an integer lattice with repeated points, so the answer is 0. "
          "*cp_07* is a narrow vertical band, where the δ-strip contains most of the points. "
          "*cp_08* is a thin ring, where every point has near neighbours at similar distances. "
          "*im_06* is all nines, which forces the maximum number of carries. *im_07* has "
          "unbalanced operand lengths, and *im_08* is mostly zeros.", align="justify")
    rows = [(m["file"].split("/")[-1], m["sample"]) for m in manifest]
    doc.table(["File", "First values generated"], rows, [2.0, 14.0], size=8.5,
              align=["left", "left"], caption="First values in each file.")

    doc.h2("Algorithms applied")
    doc.p("**Closest pair of points** (Kleinberg & Tardos §5.4). Sort the points once by x and "
          "once by y. Split at the median x into Q and R and solve both recursively; let "
          "δ = min(δ_{Q}, δ_{R}). A closer pair across the line x = x* must lie in the strip "
          "|x − x*| < δ. Walking that strip in y order, each point only needs the following "
          "points whose y differs by less than δ. A packing argument bounds how many of them "
          "can be examined by a constant (at most 15 positions in Kleinberg & Tardos' proof, "
          "7 with the tighter count in Cormen et al.), so the combine step is linear and T(n) = 2T(n/2) + O(n) ⇒ O(n log n). Squared distances are compared "
          "throughout, so no rounded square root can drop a pair from the strip.",
          align="justify")
    doc.p("**Karatsuba multiplication** (Kleinberg & Tardos §5.5). Write x = x_{1}B^{m} + x_{0} "
          "and y = y_{1}B^{m} + y_{0}. Then x·y = z_{2}B^{2m} + z_{1}B^{m} + z_{0} with "
          "z_{2} = x_{1}y_{1}, z_{0} = x_{0}y_{0} and z_{1} = (x_{1} + x_{0})(y_{1} + y_{0}) − "
          "z_{2} − z_{0}. That is three half-size products instead of four: T(n) = 3T(n/2) + "
          "O(n) ⇒ O(n^{log₂3}) = O(n^{1.585}). Numbers are stored as lists of 9-digit limbs "
          "(B = 10^{9}), and when an operand has 32 limbs or fewer the grade-school method takes "
          "over. Python's own "
          "big-integer multiplication is used only to check answers.", align="justify")

    doc.h1("Part 3: Applying the algorithms to the datasets")
    doc.p(f"Each closest-pair file was solved by divide and conquer on {MACHINE}; its time is "
          f"the best of three runs. Files of up to 5 000 points were also solved by brute force "
          f"(a single run) and the two distances compared. Multiplication times are the best of "
          f"15 runs up to 2 000 digits, of 5 runs up to 6 000 digits, and the best of 3 above "
          f"that. For larger files the answer was confirmed by an "
          f"independent grid check: the points are bucketed into cells of side d and "
          f"neighbouring cells are searched for any pair closer than d.", align="justify")
    rows = []
    for r in cp:
        brute = r["brute_seconds"]
        rows.append((r["file"].replace(".txt", ""), fmt_int(int(r["n"])),
                     f"{float(r['distance']):.6f}", f"{r['point_1']} – {r['point_2']}",
                     f"{float(r['dc_seconds']) * 1000:.1f}",
                     "–" if brute in ("", "None") else f"{float(brute) * 1000:.1f}",
                     "✓ " + r["verified_by"]))
    doc.table(["File", "n", "Distance", "Closest pair", "D&C ms", "Brute ms", "Verified"], rows,
              [1.4, 1.6, 2.0, 5.6, 1.6, 1.6, 2.2], size=8,
              align=["left", "right", "right", "left", "right", "right", "left"],
              caption="Closest-pair results.")
    rows = []
    for r in im:
        rows.append((r["file"].replace(".txt", ""), f"{r['digits_x']}×{r['digits_y']}",
                     fmt_int(int(r["product_digits"])),
                     f"{r['product_head'][:10]}…{r['product_tail'][-10:]}",
                     f"{float(r['karatsuba_seconds']) * 1000:.2f}",
                     f"{float(r['schoolbook_seconds']) * 1000:.2f}",
                     f"{float(r['speedup']):.2f}×", "✓"))
    doc.table(["File", "Digits", "Product digits", "Product (first…last 10)", "Karatsuba ms",
               "School ms", "Speed-up", "OK"], rows, [1.3, 2.3, 1.7, 4.6, 1.9, 1.7, 1.6, 0.9],
              size=8, align=["left", "right", "right", "left", "right", "right", "right",
                             "center"], caption="Integer-multiplication results (full products "
              "in results/solutions/).")
    doc.figure(os.path.join(RES, "figures", "cp_runtime.png"), 9.5,
               "Closest pair: running time against n on log–log axes.")
    doc.figure(os.path.join(RES, "figures", "im_mults.png"), 9.5,
               "Integer multiplication: single-limb multiplications against operand size.")
    doc.p(f"Fitting a line to the log–log data gives growth exponents of "
          f"{slope([int(r['n']) for r in cp], [float(r['dc_seconds']) for r in cp]):.2f} for "
          f"divide and conquer and "
          f"{slope(*zip(*[(int(r['n']), float(r['brute_seconds'])) for r in cp if r['brute_seconds'] not in ('', 'None')])):.2f} "
          f"for brute force: n log n against n^{{2}}. For multiplication, the basic-operation "
          f"counts grow with exponents "
          f"{_im_slope(im, 'karatsuba_limb_mults'):.2f} (Karatsuba) and "
          f"{_im_slope(im, 'schoolbook_limb_mults'):.2f} (grade school), against the "
          f"predicted 1.585 and 2; the unbalanced im_07 is left out of this fit.",
          align="justify")

    doc.h1("Part 4: Graphical user interface")
    doc.p("The interface is a Tkinter desktop application (`python gui/run_gui.py`). A sidebar "
          "lists the 20 datasets, and **Open file…** loads any other file. The file type is "
          "detected automatically and the matching tab opens. Invalid files are reported in a "
          "dialog with the line number and the reason. All computation runs on a background "
          "thread, so the window stays responsive even for the 100 000-point file.",
          align="justify")
    doc.h2("Closest-pair tab")
    doc.p("The points are plotted, and the recorded trace of the divide-and-conquer run can be "
          "played, paused, stepped one event at a time, or skipped to the end, at an adjustable "
          "speed. The current slab is shaded, the dividing line x* is drawn, the δ-strip is "
          "highlighted in green, and each strip comparison appears as a line. The best pair of "
          "the current subproblem is orange; the final closest pair is red. A step log "
          "explains each event in words. A results panel shows the distance, the pair, the "
          "number of distance computations against the n(n − 1)/2 brute-force pairs, the "
          "recursion depth, the timings, and the verification result.", align="justify")
    doc.figure(GUI_MAIN["gui_cp_mid"], 16.0,
               "Combine step on cp_02: shaded slab, dividing line and δ-strip.")
    doc.figure(GUI_MAIN["gui_cp_done"], 16.0,
               "Finished run on cp_02: closest pair in red, verified against brute force.")
    doc.p("Files with more than 4 000 points are drawn as an image and show the final answer "
          "directly; a magnified inset marks the closest pair, which would otherwise be "
          "invisible among 100 000 points.", align="justify")
    doc.figure(GUI_MAIN["gui_cp_big"], 16.0,
               "cp_10 (100 000 points) with the zoom inset around the answer. Timings shown in "
               "the GUI come from its own single run and vary from Table 3.")
    doc.h2("Integer-multiplication tab")
    doc.p("The operands and the full product are shown in a scrollable panel, and the product "
          "can be saved to a file. The Karatsuba recursion appears as a tree: each call shows "
          "its operand sizes, its split point and the size of its product. Selecting a call "
          "shows its arithmetic: x and y, the halves x_{1}, x_{0}, y_{1}, y_{0}, the three "
          "products z_{2}, z_{0}, z_{1}, the recombination, and a check against direct "
          "multiplication. **Walk through** visits the calls in order automatically. The "
          "limb size, base-case threshold and number of tree levels can be changed, so small "
          "examples can be followed digit by digit. A side panel compares Karatsuba with grade "
          "school on the loaded file in time and in single-limb multiplications.",
          align="justify")
    doc.figure(GUI_MAIN["gui_im"], 16.0,
               "Karatsuba recursion tree for im_01 (tree drawn with 1-digit limbs) and the "
               "arithmetic of one call. The side-panel timings are a separate single "
               "run with 9-digit limbs, so they differ slightly from Table 4.")
    doc.h2("Benchmarks tab")
    doc.p("This tab runs both algorithms on all 20 files and shows the results in two tables and "
          "two log–log charts, with the fitted growth exponent of each method in the legend.",
          align="justify")
    doc.figure(GUI_MAIN["gui_bench"], 16.0, "Benchmarks across all datasets (the tables "
               "scroll in the application).")

    doc.h1("Testing")
    doc.p(f"The automated test suite (`python -m pytest`, {_test_count()} tests) checks:",
          keep=True)
    doc.bullets([
        "closest pair against brute force on random sets, sets with duplicate points, and "
        "points on a single vertical or horizontal line;",
        "Karatsuba against Python's integers for many lengths, limb sizes and thresholds, "
        "including zeros, signs and all-nines operands;",
        "that the dataset loader rejects malformed, oversized and binary files;",
        "that the shipped datasets meet the specification (10 + 10 files, input size > 100);",
        "that the GUI loads, animates and verifies real files, and reports a malformed file "
        "instead of crashing.",
    ])
    doc.header_footer(COURSE, "Submission 2 · Parts 2–4")
    doc.save(path)


def _test_count():
    """Number of tests pytest collects, so the document never states a stale count."""
    import re
    import subprocess
    out = subprocess.run([sys.executable, "-m", "pytest", "--collect-only", "-q",
                          "-p", "no:asyncio"], cwd=ROOT, capture_output=True, text=True).stdout
    m = re.search(r"(\d+) tests? collected", out)
    return m.group(1) if m else "the"


def _im_slope(im, key):
    bal = [r for r in im if r["digits_x"] == r["digits_y"]]
    return slope([int(r["digits_x"]) for r in bal], [int(r[key]) for r in bal])


# =============================================================================
# Submission 3: the 3-page report
# =============================================================================
def system_diagram(path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    fig, ax = plt.subplots(figsize=(3.4, 3.55), dpi=300)
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 10.6)
    ax.axis("off")
    blue, green, orange, grey = "#dce6f7", "#dff3e6", "#fde8d7", "#eef0f4"

    def box(x, y, w, h, text, fill, bold=False):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.25",
                                    fc=fill, ec="#4a5568", lw=0.7))
        ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=5.6,
                fontweight="bold" if bold else "normal", linespacing=1.25)

    def arrow(x1, y1, x2, y2):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=6,
                                     lw=0.7, color="#4a5568"))

    box(1.5, 9.4, 7, 1.0, "Dataset generator\nseeded Mersenne Twister (MT19937)", grey, True)
    arrow(5, 9.4, 5, 8.95)
    box(1.5, 7.9, 7, 1.0, "20 text files\n10 point sets · 10 integer pairs", grey)
    arrow(5, 7.9, 5, 7.45)
    box(1.5, 6.4, 7, 1.0, "Parser and validator\nformat checks · size limits · type detection",
        grey)
    arrow(3.6, 6.4, 2.6, 5.95)
    arrow(6.4, 6.4, 7.4, 5.95)
    box(0.2, 4.6, 4.6, 1.3, "Closest-pair engine\npresort x, y · split at x*\nδ-strip scan · "
        "O(n log n)", blue, True)
    box(5.2, 4.6, 4.6, 1.3, "Karatsuba engine\n$10^9$ limbs · 3 half products\n$O(n^{1.585})$", blue,
        True)
    arrow(2.5, 4.6, 2.5, 4.15)
    arrow(7.5, 4.6, 7.5, 4.15)
    box(0.2, 2.9, 4.6, 1.2, "Verifier\nbrute force (n ≤ 5000)\nor grid check", green)
    box(5.2, 2.9, 4.6, 1.2, "Verifier\ngrade school and\nPython int", green)
    arrow(2.5, 2.9, 3.2, 2.35)
    arrow(7.5, 2.9, 6.8, 2.35)
    box(0.2, 0.25, 4.6, 2.05, "Tkinter GUI\nstep-by-step animation\nrecursion tree\nzoom · "
        "charts", orange, True)
    box(5.2, 0.25, 4.6, 2.05, "Benchmark runner\nresults CSV\nsolution files\nfigures",
        orange, True)
    fig.savefig(path, bbox_inches="tight", pad_inches=0.02)
    plt.close(fig)


def crop_screenshots():
    """Column-width crops of the GUI screenshots: the plot, and one Karatsuba call."""
    from PIL import Image
    crops = {"gui_cp_crop.png": ("gui_cp_mid.png", (585, 262, 1250, 940)),
             "gui_im_crop.png": ("gui_im.png", (865, 470, 1480, 975))}
    out = {}
    for name, (src, box) in crops.items():
        img = Image.open(os.path.join(FIG, src))
        sx, sy = img.width / 1920, img.height / 991     # boxes were measured at 1920x991
        img.crop((int(box[0] * sx), int(box[1] * sy), int(box[2] * sx),
                  int(box[3] * sy))).save(os.path.join(FIG, name))
        out[name] = os.path.join(FIG, name)
    return out


def build_report(path):
    crops = crop_screenshots()
    cp = read_csv(os.path.join(RES, "closest_pair_results.csv"))
    im = read_csv(os.path.join(RES, "integer_multiplication_results.csv"))
    manifest = read_csv(os.path.join(ROOT, "datasets", "manifest.csv"))
    diagram = os.path.join(FIG, "system_diagram.png")
    system_diagram(diagram)

    s_dc = slope([int(r["n"]) for r in cp], [float(r["dc_seconds"]) for r in cp])
    bf = [(int(r["n"]), float(r["brute_seconds"])) for r in cp
          if r["brute_seconds"] not in ("", "None")]
    s_bf = slope(*zip(*bf))
    s_k, s_s = _im_slope(im, "karatsuba_limb_mults"), _im_slope(im, "schoolbook_limb_mults")
    cp5 = next(r for r in cp if r["n"] == "5000")
    cp_big = cp[-1]
    brute_at_big = float(cp5["brute_seconds"]) * (int(cp_big["n"]) / 5000) ** 2
    im_big = im[-1]
    unbal = next(r for r in im if r["digits_x"] != r["digits_y"])
    mult_ratio = int(im_big["schoolbook_limb_mults"]) / int(im_big["karatsuba_limb_mults"])
    cp_gain = float(cp5["brute_seconds"]) / float(cp5["dc_seconds"])
    us = {r["file"][:5]: float(r["dc_seconds"]) / int(r["n"]) * 1e6 for r in cp}

    s_nlogn = slope([int(r["n"]) for r in cp], [int(r["n"]) * math.log2(int(r["n"])) for r in cp])

    doc = Doc(font="Times New Roman", size=10, margins_cm=(1.6, 1.6, 1.7, 1.7),
              heading_sizes=(10.5, 9.5, 9.5), math_font="Cambria Math", roman_tables=True)
    for st in ("Heading 1", "Heading 2"):
        doc.d.styles[st].paragraph_format.space_before = Pt(6)
    doc.p("Divide and Conquer in Practice: Closest-Pair Search and Karatsuba Multiplication on "
          "Reproducible Benchmarks", align="center", size=15, bold=True, space_after=3)
    doc.p(" · ".join(f"{n} ({r})" for n, r in GROUP), align="center", size=9.5, space_after=1)
    doc.p(COURSE + " · Project Report", align="center", size=9, italic=True, space_after=6)
    doc.two_columns(0.6)

    doc.p(f"**Abstract.** This report presents a system that implements, verifies, "
          f"visualises and benchmarks two classical divide-and-conquer algorithms: the "
          f"O(n log n) closest-pair-of-points algorithm and Karatsuba's O(n^{{1.585}}) integer "
          f"multiplication. Twenty inputs were produced with a seeded Mersenne Twister: ten "
          f"point sets of 128 to 100 000 points and ten operand pairs of 120 to 20 000 digits, "
          f"including clustered, duplicated, banded, carry-heavy and unbalanced cases. Each "
          f"answer was checked by an independent method, and all twenty were correct. The "
          f"running time of the closest-pair algorithm grew with exponent {s_dc:.2f} against "
          f"{s_bf:.2f} for brute force, and the basic-operation counts of Karatsuba and "
          f"grade-school multiplication grew with exponents {s_k:.2f} and {s_s:.2f}, in line "
          f"with the theory. A desktop interface lets a user open any input file and follow the "
          f"recursion step by step.", align="justify", size=9)

    doc.h1("I. Introduction")
    doc.p("Divide and conquer solves a problem by splitting it into smaller instances of the "
          "same problem, solving those recursively, and combining their answers. Its running "
          "time follows a recurrence T(n) = aT(n/b) + f(n), which the Master Theorem settles "
          "[1], [3]. The technique pays off most when a clever combine step lets it beat the "
          "obvious quadratic algorithm. This project studies two textbook cases [2]. The first "
          "is finding the closest pair among n points in the plane, where checking all pairs "
          "costs Θ(n^{2}) and the method of Shamos and Hoey [5] needs only O(n log n). The "
          "second is multiplying two n-digit integers, where the school method needs n^{2} "
          "digit products and Karatsuba's identity [4] needs only about n^{1.585}.",
          align="justify")
    doc.p("Our goals were to implement both algorithms correctly; to generate reproducible "
          "datasets of increasing size and difficulty; to measure whether the asymptotic gains "
          "show up at practical sizes in an interpreted language; and to build an interface "
          "that makes each recursive step visible.", align="justify")

    doc.h1("II. Proposed System")
    doc.p("Fig. 1 shows the pipeline. A *generator* writes each dataset as a text file. Its "
          "header records the distribution, parameters and seed, so every file can be "
          "regenerated exactly. A *parser* detects the file type, rejects malformed or "
          "non-finite values, and caps input sizes before any algorithm runs. The two "
          "*engines* are written from first principles in Python and count their basic "
          "operations. A *verifier* checks each answer by a different method, and the results "
          "go to a *benchmark runner* and to a *graphical interface*.", align="justify")
    doc.figure(diagram, 6.6, "System architecture.", size=8.5)
    doc.p("**Closest-pair engine.** The points are sorted once by x and once by y. Each call "
          "splits its x-sorted list at the median, x*, and splits the y-sorted list to match "
          "in linear time, so no level sorts again. With δ the smaller of the two recursive "
          "answers, any closer pair must straddle x* inside the strip |x − x*| < δ. Walking "
          "the strip in y order, the scan for each point stops at the first point whose "
          "vertical gap reaches δ. A packing argument bounds the number of points examined by "
          "a constant: at most 15 positions in the proof of [2], and 7 with the tighter count "
          "of [3]. Hence T(n) = 2T(n/2) + O(n) = O(n log n). Squared distances are compared "
          "throughout, so rounding a square root can never drop a valid pair from the strip.",
          align="justify")
    doc.p("**Karatsuba engine.** Operands are little-endian arrays of 9-digit limbs. "
          "Writing x = x_{1}B^{m} + x_{0} and y = y_{1}B^{m} + y_{0}, it forms z_{2} = "
          "x_{1}y_{1}, z_{0} = x_{0}y_{0} and z_{1} = (x_{1} + x_{0})(y_{1} + y_{0}) − z_{2} − "
          "z_{0}, and returns z_{2}B^{2m} + z_{1}B^{m} + z_{0}. Three half-size products "
          "replace four, giving T(n) = 3T(n/2) + O(n) = O(n^{log₂3}). When an operand has 32 "
          "limbs or fewer, the recursion overhead outweighs the saving, so the classical "
          "grade-school routine [7] takes over.", align="justify")
    doc.p("**Interface.** A Tkinter application animates the recorded trace of a closest-pair "
          "run (split lines, δ-strips, comparisons and sub-results) and shows the Karatsuba "
          "recursion as a navigable tree, with the arithmetic of every call. Work runs on a "
          "background thread so the window stays responsive. Fig. 2 shows a combine step on "
          "cp_02: the shaded slab, the active dividing line, and the green δ-strip in which "
          "candidates are compared. For multiplication, each node of the tree shows the split "
          "x_{1}, x_{0}, y_{1}, y_{0}, the three products and the recombination.",
          align="justify")
    doc.figure(crops["gui_cp_crop.png"], 3.8,
               "Closest-pair animation during a combine step.", size=8.5)

    doc.h1("III. Experimental Setup")
    doc.p(f"All runs used {MACHINE}, timed with `time.perf_counter`. Divide-and-conquer "
          f"closest-pair times are the best of three runs and brute-force times a single run. "
          f"Multiplication times are the best of 15 runs up to 2 000 digits, of 5 runs up to "
          f"6 000 digits, and the best of 3 above that. Random values came from Python's MT19937 "
          f"generator [6], with seeds 1001–1010 for point sets and 2001–2010 for integers. "
          f"Coordinates were rounded to four decimals before writing, so each file is exactly "
          f"the input used, and integer digits were drawn uniformly with a non-zero leading "
          f"digit. Table I lists every dataset with the first values generated for it. Besides "
          f"uniform inputs, the set includes gaussian clusters, an integer lattice whose "
          f"repeated points make the answer 0 (cp_05), a narrow band that puts nearly every "
          f"point in the strip (cp_07), a thin ring (cp_08), all-nines operands that maximise "
          f"carries (im_06), an unbalanced pair (im_07), and a sparse pair (im_08).",
          align="justify")
    doc.one_column()
    rows = []
    for m in manifest:
        unit = "points" if m["size_unit"] == "points" else "digits"
        first = m["sample"].split("; ")[:2] if m["problem"] == "closest pair" else [m["sample"]]
        rows.append((m["file"].split("/")[-1].replace(".txt", ""),
                     f"{fmt_int(int(m['size']))} {unit}", pretty(m["distribution"]),
                     pretty(m["parameters"]), m["seed"], "; ".join(first)))
    doc.table(["File", "Size", "Kind", "Parameters", "Seed", "First values generated"], rows,
              [1.2, 1.75, 3.25, 4.4, 1.0, 5.8], size=6.5,
              align=["left", "right", "left", "left", "right", "left"], cell_margin_cm=0.07,
              caption="Datasets. Each file also records these details in its header.")
    doc.two_columns(0.6)

    doc.h1("IV. Results and Discussion")
    doc.p(f"All 20 answers were verified. For closest pair, brute force agreed exactly on the "
          f"six files of up to 5 000 points; on the four larger files a grid of cell size d "
          f"found no pair closer than the reported d. Every product matched both the "
          f"grade-school result and Python's integers. Table II gives the closest pair found in "
          f"each file and Table III the product of each pair of operands, together with the "
          f"measurements; Figs. 3 and 4 plot them, and Table IV compares the fitted growth "
          f"exponents with theory.", align="justify")
    doc.one_column()
    rows = []
    for r in cp:
        brute = r["brute_seconds"]
        rows.append((r["file"].replace(".txt", ""), fmt_int(int(r["n"])),
                     f"{float(r['distance']):.6f}", f"{r['point_1']} – {r['point_2']}",
                     f"{float(r['dc_seconds']) * 1000:.1f}",
                     "–" if brute in ("", "None") else f"{float(brute) * 1000:.1f}",
                     fmt_int(int(r["distance_computations"])), r["verified_by"]))
    doc.table(["File", "n", "Distance d", "Closest pair (coordinates as in the file)", "D&C ms",
               "Brute ms", "Distance evaluations", "Verified by"], rows,
              [1.1, 1.4, 1.7, 6.1, 1.3, 1.3, 2.1, 2.4], size=7,
              align=["left", "right", "right", "left", "right", "right", "right", "left"],
              cell_margin_cm=0.07, caption="Closest-pair solutions and measurements.")
    rows = []
    for r in im:
        rows.append((r["file"].replace(".txt", ""), f"{r['digits_x']}×{r['digits_y']}",
                     fmt_int(int(r["product_digits"])),
                     f"{r['product_head'][:10]}…{r['product_tail'][-10:]}",
                     f"{float(r['karatsuba_seconds']) * 1000:.2f}",
                     f"{float(r['schoolbook_seconds']) * 1000:.2f}",
                     f"{float(r['speedup']):.2f}×", fmt_int(int(r["karatsuba_limb_mults"])),
                     fmt_int(int(r["schoolbook_limb_mults"]))))
    doc.table(["File", "Digits", "Product digits", "Product (first … last 10 digits)",
               "Karatsuba ms", "School ms", "Speed-up", "Karatsuba limb products",
               "School limb products"], rows, [1.1, 2.0, 1.4, 4.4, 1.5, 1.4, 1.3, 2.1, 2.2],
              size=7, align=["left", "right", "right", "left", "right", "right", "right",
                             "right", "right"], cell_margin_cm=0.07,
              caption="Integer-multiplication solutions and measurements (full products in "
                      "results/solutions/).")
    doc.two_columns(0.6)
    doc.table(["Algorithm", "Theory", "Predicted exponent", "Measured"], [
        ("Closest pair, D&C (time)", "Θ(n log n)", f"{s_nlogn:.2f} (n log n here)", f"{s_dc:.2f}"),
        ("Closest pair, brute force (time)", "Θ(n^{2})", "2", f"{s_bf:.2f}"),
        ("Karatsuba (limb products)", "Θ(n^{log₂3})", "1.585", f"{s_k:.2f}"),
        ("Grade school (limb products)", "Θ(n^{2})", "2", f"{s_s:.2f}"),
    ], [3.3, 1.5, 2.1, 1.3], size=7.5, align=["left", "center", "center", "center"],
        cell_margin_cm=0.07, caption="Predicted and measured growth exponents (least-squares "
                                     "slopes on log–log axes; im_07 excluded as unbalanced).")
    doc.figure(os.path.join(RES, "figures", "cp_runtime.png"), 6.6,
               "Closest pair: time against n (log–log).", size=8.5)
    doc.p(f"**Closest pair.** The divide-and-conquer times have a log–log slope of {s_dc:.2f}, "
          f"against {s_bf:.2f} for brute force. A pure n log n curve over the same sizes has "
          f"slope {s_nlogn:.2f}, so most of the excess over 1 is the log factor; the remainder, "
          f"like the deviation of brute force from 2, comes from memory and interpreter "
          f"effects as the inputs grow. At 5 000 points brute force took "
          f"{float(cp5['brute_seconds']) * 1000:.0f} ms and divide and conquer "
          f"{float(cp5['dc_seconds']) * 1000:.0f} ms. Extrapolating the quadratic trend, brute "
          f"force would need about {brute_at_big / 60:.0f} minutes for the 100 000-point file, "
          f"which the recursive algorithm solved in {float(cp_big['dc_seconds']):.2f} s with "
          f"{fmt_int(int(cp_big['distance_computations']))} distance evaluations instead of "
          f"{fmt_int(int(cp_big['brute_pairs']))}. The hard cases behaved as the analysis "
          f"predicts. On the lattice, δ becomes 0 early, so later strips are empty. On the "
          f"narrow band, almost every point is in the strip, but the y-ordered scan still "
          f"stops after a few neighbours: cp_07 cost {us['cp_07']:.1f} µs per point, between "
          f"the uniform files cp_04 ({us['cp_04']:.1f} µs) and cp_09 ({us['cp_09']:.1f} µs).",
          align="justify")
    doc.figure(os.path.join(RES, "figures", "im_mults.png"), 6.6,
               "Multiplication: limb products against digits.", size=8.5)
    doc.p(f"**Integer multiplication.** The operation counts grow with exponents {s_k:.2f} "
          f"(Karatsuba) and {s_s:.2f} (grade school), close to the predicted 1.585 and 2. Up to "
          f"288 digits (32 limbs) both methods do identical work, which is why the speed-up "
          f"starts near 1. It then climbs steadily to {float(im_big['speedup']):.1f}× at "
          f"20 000 digits, where Karatsuba performs {mult_ratio:.1f}× fewer limb products. The "
          f"time gain is smaller than the operation gain because every call also does linear "
          f"work: additions, subtractions and list allocation, which are costly in an "
          f"interpreter. Carries (im_06) and zeros (im_08) changed nothing, since neither "
          f"method skips digits. The unbalanced pair (im_07, {unbal['digits_x']}×"
          f"{unbal['digits_y']}) gained only {float(unbal['speedup']):.2f}×: splitting at half "
          f"the longer operand puts the short one entirely in the low half (y_{{1}} = 0), so the "
          f"first levels save nothing, and Karatsuba only starts to gain once the pieces of x "
          f"shrink to the length of y. It pays off most on operands of similar length.",
          align="justify")
    doc.p("**Limitations.** All timings come from one machine and an interpreted language, so "
          "absolute times include interpreter overhead that a compiled implementation would "
          "not have; the operation counts, which do not depend on the platform, are the more "
          "reliable evidence of growth. The brute-force time for the largest point set is an "
          "extrapolation from the measured trend, not a measurement.", align="justify")

    doc.h1("V. Conclusion")
    doc.p(f"Both algorithms produced correct answers on every generated input. Their measured "
          f"growth matched the recurrences, and the gains were large well before the inputs "
          f"became big: {cp_gain:.0f}× for closest pair at 5 000 points, and "
          f"{float(im_big['speedup']):.1f}× for multiplication at 20 000 digits, even in pure "
          f"Python. Reproducible seeded datasets, independent verification and operation "
          f"counting made these conclusions checkable, and the interface turns each recursive "
          f"step into something a student can watch. Natural extensions are FFT-based "
          f"multiplication, which runs in O(n log n log log n) [8], randomised closest-pair "
          f"search in expected linear time [9], and a compiled implementation to separate "
          f"algorithmic cost from interpreter overhead.", align="justify")

    doc.h1("References")
    refs = [
        "A. Levitin, *Introduction to the Design and Analysis of Algorithms*, 3rd ed. Boston: "
        "Pearson, 2012.",
        "J. Kleinberg and É. Tardos, *Algorithm Design*. Boston: Pearson/Addison-Wesley, 2006.",
        "T. H. Cormen, C. E. Leiserson, R. L. Rivest and C. Stein, *Introduction to "
        "Algorithms*, 3rd ed. Cambridge, MA: MIT Press, 2009.",
        "A. Karatsuba and Yu. Ofman, \"Multiplication of many-digital numbers by automatic "
        "computers,\" *Proc. USSR Academy of Sciences*, vol. 145, pp. 293–294, 1962.",
        "M. I. Shamos and D. Hoey, \"Closest-point problems,\" in *Proc. 16th IEEE Symp. "
        "Foundations of Computer Science*, 1975, pp. 151–162.",
        "M. Matsumoto and T. Nishimura, \"Mersenne Twister: a 623-dimensionally "
        "equidistributed uniform pseudo-random number generator,\" *ACM Trans. Modeling and "
        "Computer Simulation*, vol. 8, no. 1, pp. 3–30, 1998.",
        "D. E. Knuth, *The Art of Computer Programming, Vol. 2: Seminumerical Algorithms*, "
        "3rd ed. Reading, MA: Addison-Wesley, 1997.",
        "A. Schönhage and V. Strassen, \"Schnelle Multiplikation großer Zahlen,\" *Computing*, "
        "vol. 7, pp. 281–292, 1971.",
        "M. O. Rabin, \"Probabilistic algorithms,\" in *Algorithms and Complexity: New "
        "Directions and Recent Results*, J. F. Traub, Ed. New York: Academic Press, 1976, "
        "pp. 21–39.",
    ]
    for k, ref in enumerate(refs, 1):
        par = doc.p(f"[{k}] {ref}", size=7.5, space_after=0)
        par.paragraph_format.left_indent = Cm(0.5)
        par.paragraph_format.first_line_indent = Cm(-0.5)
    doc.end_columns()
    doc.header_footer(COURSE, "Project Report")
    doc.save(path)


if __name__ == "__main__":
    targets = {
        "DAA_part1_1041_0830_0577.docx": build_submission1,
        "DAA_part2_1041_0830_0577.docx": build_submission2,
        "DAA_part3_1041_0830_0577.docx": build_report,
    }
    only = sys.argv[1:]
    for name, fn in targets.items():
        if only and not any(o in name for o in only):
            continue
        out = os.path.join(DOCS, name)
        fn(out)
        print("wrote", os.path.relpath(out, ROOT))
