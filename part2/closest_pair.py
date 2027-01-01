"""Closest pair of points in the plane, O(n log n) divide and conquer.

Kleinberg & Tardos Sec. 5.4 / Levitin Sec. 5.5. Sort once by x and once by y.
Split at the median x into Q (left) and R (right), solve both, and let
delta = min(delta_Q, delta_R). A closer pair across the line x = x* (the
largest x in Q) must lie in the strip |x - x*| < delta. Walking the strip in
y order, each point only needs the following points whose y differs by less
than delta: at most 7 of them by the packing argument.
    T(n) = 2T(n/2) + O(n)   =>   O(n log n)

Squared distances are compared throughout, so no square root can round a
pair out of the strip.
"""
import math
from dataclasses import dataclass

TRACE_LIMIT = 4000   # largest n for which a step-by-step trace is recorded


@dataclass
class ClosestPairResult:
    distance: float
    d2: float              # exact squared distance (use this for comparisons)
    i: int                 # indices into the input list, i < j
    j: int
    distance_computations: int
    calls: int
    max_depth: int
    events: list = None    # step trace for the GUI, or None


MAX_COORD = 1e100   # same range the dataset loader enforces
MIN_COORD = 1e-100


def check_range(points):
    """Squared distances must not overflow (wrong 'inf' answers) or underflow (false 0s).

    With coordinates 0 or of magnitude in [1e-100, 1e100], every nonzero gap is at least
    about 1e-116 and at most 2e100, so its square stays a normal double.
    """
    for p in points:
        for v in (p[0], p[1]):
            if not math.isfinite(v) or abs(v) > MAX_COORD or 0 < abs(v) < MIN_COORD:
                raise ValueError(f"coordinate {v!r} is outside the supported range "
                                 f"(0, or magnitude {MIN_COORD:g} to {MAX_COORD:g})")


def _dist2(p, q):
    dx = p[0] - q[0]
    dy = p[1] - q[1]
    return dx * dx + dy * dy


def closest_pair(points, trace=False):
    """Divide and conquer. Returns a ClosestPairResult.

    With trace=True (n <= TRACE_LIMIT) it also records events:
      ("split", depth, x_lo, x_hi, x_star, size)
      ("base",  depth, ids, best)
      ("strip", depth, x_lo, x_hi, x_star, delta, ids)
      ("compare", i, j, d2, improved)
      ("merge", depth, x_lo, x_hi, best)
    where best is (d2, i, j).
    """
    n = len(points)
    if n < 2:
        raise ValueError("need at least two points")
    if trace and n > TRACE_LIMIT:
        raise ValueError(f"tracing is limited to n <= {TRACE_LIMIT}")
    P = [(float(x), float(y), i) for i, (x, y) in enumerate(points)]
    check_range(P)
    Px = sorted(P)
    Py = sorted(P, key=lambda p: (p[1], p[0], p[2]))
    events = [] if trace else None
    in_left = bytearray(n)
    stats = {"dist": 0, "calls": 0, "depth": 0}

    def better(best, d2, a, b):
        if d2 < best[0]:
            return (d2, min(a, b), max(a, b)), True
        return best, False

    def solve(Px, Py, depth):
        stats["calls"] += 1
        if depth > stats["depth"]:
            stats["depth"] = depth
        m = len(Px)
        if m <= 3:
            best = (math.inf, min(Px[0][2], Px[1][2]), max(Px[0][2], Px[1][2]))
            for a in range(m - 1):
                for b in range(a + 1, m):
                    stats["dist"] += 1
                    best, _ = better(best, _dist2(Px[a], Px[b]), Px[a][2], Px[b][2])
            if events is not None:
                events.append(("base", depth, [p[2] for p in Px], best))
            return best

        mid = m // 2
        Qx, Rx = Px[:mid], Px[mid:]
        x_star = Qx[-1][0]
        x_lo, x_hi = Px[0][0], Px[-1][0]
        for p in Qx:
            in_left[p[2]] = 1
        Qy = [p for p in Py if in_left[p[2]]]
        Ry = [p for p in Py if not in_left[p[2]]]
        for p in Qx:
            in_left[p[2]] = 0
        if events is not None:
            events.append(("split", depth, x_lo, x_hi, x_star, m))

        best = min(solve(Qx, Qy, depth + 1), solve(Rx, Ry, depth + 1))
        delta2 = best[0]
        strip = [p for p in Py if (p[0] - x_star) * (p[0] - x_star) < delta2]
        if events is not None:
            events.append(("strip", depth, x_lo, x_hi, x_star, math.sqrt(delta2),
                           [p[2] for p in strip]))
        for a in range(len(strip)):
            p = strip[a]
            for b in range(a + 1, len(strip)):
                q = strip[b]
                dy = q[1] - p[1]
                if dy * dy >= best[0]:
                    break
                stats["dist"] += 1
                d2 = _dist2(p, q)
                best, improved = better(best, d2, p[2], q[2])
                if events is not None:
                    events.append(("compare", p[2], q[2], d2, improved))
        if events is not None:
            events.append(("merge", depth, x_lo, x_hi, best))
        return best

    d2, i, j = solve(Px, Py, 0)
    return ClosestPairResult(math.sqrt(d2), d2, i, j, stats["dist"], stats["calls"],
                             stats["depth"], events)


def closest_pair_brute(points):
    """All n(n-1)/2 pairs. Returns (distance, i, j)."""
    n = len(points)
    if n < 2:
        raise ValueError("need at least two points")
    check_range(points)
    best = (math.inf, 0, 1)
    for a in range(n - 1):
        pa = points[a]
        for b in range(a + 1, n):
            d2 = _dist2(pa, points[b])
            if d2 < best[0]:
                best = (d2, a, b)
    return math.sqrt(best[0]), best[1], best[2]


def no_pair_closer_than(points, d2):
    """Independent check that no two points are at squared distance < d2.

    Buckets points into a grid of side sqrt(d2) and compares neighbouring cells;
    expected O(n) when d2 really is the minimum. Used to verify large files
    where brute force is too slow.
    """
    if d2 <= 0:
        return True
    side = math.sqrt(d2)
    try:
        return _grid_check(points, d2, side)
    except OverflowError:
        # coordinates / side overflowed (huge coordinates, tiny distance): use an exact sweep
        return _sweep_check(points, d2)


def _sweep_check(points, d2):
    pts = sorted(points)
    for a in range(len(pts)):
        p = pts[a]
        for b in range(a + 1, len(pts)):
            q = pts[b]
            dx = q[0] - p[0]
            if dx * dx >= d2:
                break
            if _dist2(p, q) < d2:
                return False
    return True


def _grid_check(points, d2, side):
    grid = {}
    for x, y in points:
        cx, cy = math.floor(x / side), math.floor(y / side)
        for gx in (cx - 1, cx, cx + 1):
            for gy in (cy - 1, cy, cy + 1):
                for q in grid.get((gx, gy), ()):
                    if _dist2((x, y), q) < d2:
                        return False
        grid.setdefault((cx, cy), []).append((x, y))
    return True
