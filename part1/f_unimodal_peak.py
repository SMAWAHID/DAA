"""Part 1(f) - Kleinberg & Tardos, Ch. 5 Solved Exercise 1 (p. 242): peak of a unimodal array.

A[0..n-1] holds distinct numbers that rise up to an index p and then fall.
Probe A[mid] and A[mid+1]: if A[mid] < A[mid+1] we are still on the rising
slope, so p > mid; otherwise p <= mid. Each step halves the range:
    T(n) = T(n/2) + 2 probes   =>   at most 2*ceil(log2 n) probes, O(log n)
"""
import math

from .common import get_array, get_size, header, preview


class ProbeArray:
    """Read-only array that counts how many entries the algorithm reads."""

    def __init__(self, values):
        self._values = list(values)
        self.probes = 0

    def __len__(self):
        return len(self._values)

    def __getitem__(self, i):
        self.probes += 1
        return self._values[i]


def find_peak(A):
    """Index of the peak of a unimodal sequence, reading O(log n) entries."""
    if len(A) == 0:
        raise ValueError("array must be non-empty")
    lo, hi = 0, len(A) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if A[mid] < A[mid + 1]:
            lo = mid + 1
        else:
            hi = mid
    return lo


def find_peak_linear(A):
    if len(A) == 0:
        raise ValueError("array must be non-empty")
    best = 0
    best_val = A[0]
    for i in range(1, len(A)):
        v = A[i]
        if v > best_val:
            best, best_val = i, v
    return best


def probe_bound(n):
    return 2 * math.ceil(math.log2(n)) if n > 1 else 0


def random_unimodal(n, rng):
    values = rng.sample(range(1, 10 * n + 1), n)
    values.sort()
    peak_value, rest = values[-1], values[:-1]
    p = rng.randrange(n)
    rng.shuffle(rest)
    return sorted(rest[:p]) + [peak_value] + sorted(rest[p:], reverse=True)


def unimodal_error(values):
    if len(set(values)) != len(values):
        return "values must be distinct"
    i = 0
    while i + 1 < len(values) and values[i] < values[i + 1]:
        i += 1
    while i + 1 < len(values) and values[i] > values[i + 1]:
        i += 1
    return None if i == len(values) - 1 else "values must rise and then fall"


def demo():
    header("Part 1(f): Peak of a unimodal array",
           "Kleinberg & Tardos, Algorithm Design, Ch. 5 Solved Exercise 1, p. 242")
    n = get_size(max_n=1_000_000)
    values = get_array(n, random_unimodal, kind=int, validator=unimodal_error,
                       rule="distinct values that rise and then fall, e.g. 1 4 9 7 2")
    print(f"\nA = {preview(values)}")

    A, B = ProbeArray(values), ProbeArray(values)
    p = find_peak(A)
    q = find_peak_linear(B)
    print(f"\nDivide and conquer: peak at index {p} (0-based; value {values[p]}), "
          f"{A.probes} entries read (bound 2*ceil(log2 n) = {probe_bound(n)})")
    print(f"Linear scan       : peak at index {q} (value {values[q]}), "
          f"{B.probes} entries read")
