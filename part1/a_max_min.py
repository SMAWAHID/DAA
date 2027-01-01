"""Part 1(a) - Levitin Ex 5.1.2: largest and smallest elements by divide and conquer.

Recurrence (key comparisons), n = 2^k:
    C(n) = 2C(n/2) + 2,  C(2) = 1,  C(1) = 0   =>   C(n) = 3n/2 - 2
Brute force (one pass, two comparisons per element): 2(n - 1).
"""
from functools import lru_cache

from .common import Counter, fmt, get_array, get_size, header, preview, random_reals


def max_min_dc(A, counter=None):
    """Return (largest, smallest) of a non-empty sequence A."""
    if len(A) == 0:
        raise ValueError("array must be non-empty")
    c = counter if counter is not None else Counter()

    def solve(lo, hi):
        if lo == hi:
            return A[lo], A[lo]
        if hi == lo + 1:
            c.tick()
            return (A[hi], A[lo]) if A[lo] < A[hi] else (A[lo], A[hi])
        mid = (lo + hi) // 2
        max1, min1 = solve(lo, mid)
        max2, min2 = solve(mid + 1, hi)
        c.tick(2)
        return (max1 if max1 > max2 else max2), (min1 if min1 < min2 else min2)

    return solve(0, len(A) - 1)


def max_min_brute(A, counter=None):
    if len(A) == 0:
        raise ValueError("array must be non-empty")
    c = counter if counter is not None else Counter()
    largest = smallest = A[0]
    for i in range(1, len(A)):
        c.tick()
        if A[i] > largest:
            largest = A[i]
        c.tick()
        if A[i] < smallest:
            smallest = A[i]
    return largest, smallest


@lru_cache(maxsize=None)
def dc_comparisons(n):
    """Exact count from the recurrence for any n (left half gets ceil(n/2))."""
    if n <= 1:
        return 0
    if n == 2:
        return 1
    return dc_comparisons((n + 1) // 2) + dc_comparisons(n // 2) + 2


def closed_form_power_of_two(n):
    return 3 * n // 2 - 2


def demo():
    header("Part 1(a): Largest and smallest element (divide and conquer)",
           "Levitin, 3rd Ed., Exercise 5.1.2, p. 174")
    n = get_size(max_n=1_000_000)
    A = get_array(n, random_reals)
    print(f"\nA = {preview(A)}")

    c_dc, c_bf = Counter(), Counter()
    dc = max_min_dc(A, c_dc)
    bf = max_min_brute(A, c_bf)
    print(f"\nDivide and conquer : max = {fmt(dc[0])}, min = {fmt(dc[1])}, "
          f"key comparisons = {c_dc.count}")
    print(f"Brute force        : max = {fmt(bf[0])}, min = {fmt(bf[1])}, "
          f"key comparisons = {c_bf.count}")
    print(f"\nRecurrence C(n) for n = {n}: {dc_comparisons(n)}"
          f"   (3n/2 - 2 = {fmt(3 * n / 2 - 2)}; exact when n is a power of 2)")
    print(f"Brute force 2(n-1)         : {2 * (n - 1)}")
    saved = 2 * (n - 1) - c_dc.count
    print(f"Divide and conquer saves {saved} comparisons "
          f"({100 * saved / (2 * (n - 1)):.1f}%), but both are Theta(n).")
