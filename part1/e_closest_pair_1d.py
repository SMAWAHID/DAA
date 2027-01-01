"""Part 1(e) - Levitin Ex 5.5.1: one-dimensional closest pair.

Direct divide and conquer: split the set at its median into the n/2 smallest
(left) and n/2 largest (right). The closest pair is in left, in right, or is
(max(left), min(right)).
    T(n) = 2T(n/2) + Theta(n)   (median split + max + min)   =>   Theta(n log n)

With the points sorted once up front the combine step becomes O(1), so the
recursion itself is Theta(n), but the sort keeps the total at Theta(n log n).
Sort-then-scan-neighbours reaches the same Theta(n log n) with no recursion,
so the divide-and-conquer algorithm is correct but not a good choice here.
"""
import random
import time

from .common import fmt, get_array, get_size, header, preview, random_reals

_rng = random.Random()


def _split_at_rank(P, k):
    """Split P into (k smallest, the rest) in expected linear time (quickselect)."""
    items, k_left, left_acc, right_acc = P, k, [], []
    while True:
        pivot = items[_rng.randrange(len(items))]
        less = [x for x in items if x < pivot]
        equal = [x for x in items if x == pivot]
        greater = [x for x in items if x > pivot]
        if k_left < len(less):
            right_acc.extend(equal)
            right_acc.extend(greater)
            items = less
        elif k_left <= len(less) + len(equal):
            take = k_left - len(less)
            left_acc.extend(less)
            left_acc.extend(equal[:take])
            right_acc.extend(equal[take:])
            right_acc.extend(greater)
            return left_acc, right_acc
        else:
            left_acc.extend(less)
            left_acc.extend(equal)
            k_left -= len(less) + len(equal)
            items = greater


def _brute_small(P):
    best = None
    for i in range(len(P) - 1):
        for j in range(i + 1, len(P)):
            d = abs(P[i] - P[j])
            if best is None or d < best[0]:
                best = (d, min(P[i], P[j]), max(P[i], P[j]))
    return best


def closest_pair_dc(points):
    """Direct divide and conquer, no presorting. Returns (distance, x, y), x <= y."""
    if len(points) < 2:
        raise ValueError("need at least two numbers")

    def solve(P):
        if len(P) <= 3:
            return _brute_small(P)
        left, right = _split_at_rank(P, len(P) // 2)
        best = min(solve(left), solve(right))
        lmax, rmin = max(left), min(right)
        cross = (rmin - lmax, lmax, rmin)
        return cross if cross < best else best

    return solve(list(points))


def closest_pair_presorted_dc(points):
    """Sort once, then divide and conquer with an O(1) combine step."""
    if len(points) < 2:
        raise ValueError("need at least two numbers")
    S = sorted(points)

    def solve(lo, hi):  # inclusive, at least two points
        if hi - lo == 1:
            return (S[hi] - S[lo], S[lo], S[hi])
        if hi - lo == 2:
            return min((S[lo + 1] - S[lo], S[lo], S[lo + 1]),
                       (S[hi] - S[lo + 1], S[lo + 1], S[hi]))
        mid = (lo + hi) // 2
        best = min(solve(lo, mid), solve(mid + 1, hi))
        cross = (S[mid + 1] - S[mid], S[mid], S[mid + 1])
        return cross if cross < best else best

    return solve(0, len(S) - 1)


def closest_pair_sort_scan(points):
    """The simpler alternative: sort, then check adjacent neighbours."""
    if len(points) < 2:
        raise ValueError("need at least two numbers")
    S = sorted(points)
    return min((S[i + 1] - S[i], S[i], S[i + 1]) for i in range(len(S) - 1))


def closest_pair_brute(points):
    if len(points) < 2:
        raise ValueError("need at least two numbers")
    return _brute_small(list(points))


BRUTE_LIMIT = 3_000


def demo():
    header("Part 1(e): One-dimensional closest pair",
           "Levitin, 3rd Ed., Exercise 5.5.1, p. 197")
    n = get_size(max_n=1_000_000)
    pts = get_array(n, random_reals)
    print(f"\nPoints = {preview(pts)}")

    methods = [
        ("Divide and conquer (median split)", closest_pair_dc, "Theta(n log n)"),
        ("Presort + divide and conquer", closest_pair_presorted_dc, "Theta(n log n)"),
        ("Sort + scan neighbours", closest_pair_sort_scan, "Theta(n log n)"),
    ]
    if n <= BRUTE_LIMIT:
        methods.append(("Brute force (all pairs)", closest_pair_brute, "Theta(n^2)"))
    print(f"\n{'Method':36}{'distance':>12}  {'pair':24}{'time (ms)':>10}  class")
    for name, fn, cls in methods:
        t0 = time.perf_counter()
        d, x, y = fn(pts)
        ms = (time.perf_counter() - t0) * 1000
        pair = f"({fmt(x)}, {fmt(y)})"
        print(f"{name:36}{d:>12.4f}  {pair:24}{ms:>10.2f}  {cls}")
    if n > BRUTE_LIMIT:
        print(f"(Brute force skipped for n > {BRUTE_LIMIT}.)")
    print("\n(With tied distances, methods may report different pairs at the same distance.)")
    print("All methods find the same distance. The divide-and-conquer version is"
          "\nTheta(n log n) but no faster than sort-and-scan, which is simpler, so it is"
          "\nnot a good algorithm for the 1-D problem.")
