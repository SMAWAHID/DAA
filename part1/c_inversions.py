"""Part 1(c) - Levitin Ex 5.1.9: counting inversions in O(n log n) with mergesort.

While merging sorted halves L and R, taking R[j] before the remaining L[i..]
means R[j] is smaller than every one of them: that adds len(L) - i inversions.
    T(n) = 2T(n/2) + Theta(n)   =>   Theta(n log n)
"""
import time

from .common import Counter, get_array, get_size, header, preview, random_reals


def count_inversions(A, counter=None):
    """Number of pairs i < j with A[i] > A[j]. A is not modified."""
    c = counter if counter is not None else Counter()
    B = list(A)
    tmp = [None] * len(B)

    def sort(lo, hi):  # half-open [lo, hi)
        if hi - lo < 2:
            return 0
        mid = (lo + hi) // 2
        inv = sort(lo, mid) + sort(mid, hi)
        i, j, k = lo, mid, lo
        while i < mid and j < hi:
            c.tick()
            if B[j] < B[i]:
                tmp[k] = B[j]
                j += 1
                inv += mid - i
            else:
                tmp[k] = B[i]
                i += 1
            k += 1
        while i < mid:
            tmp[k] = B[i]
            i += 1
            k += 1
        while j < hi:
            tmp[k] = B[j]
            j += 1
            k += 1
        B[lo:hi] = tmp[lo:hi]
        return inv

    return sort(0, len(B))


def count_inversions_brute(A, counter=None):
    c = counter if counter is not None else Counter()
    n = len(A)
    inv = 0
    for i in range(n - 1):
        ai = A[i]
        for j in range(i + 1, n):
            c.tick()
            if ai > A[j]:
                inv += 1
    return inv


BRUTE_LIMIT = 3_000


def demo():
    header("Part 1(c): Counting inversions in O(n log n)",
           "Levitin, 3rd Ed., Exercise 5.1.9, p. 175")
    n = get_size(max_n=1_000_000)
    A = get_array(n, random_reals)
    print(f"\nA = {preview(A)}")

    c_dc = Counter()
    t0 = time.perf_counter()
    inv = count_inversions(A, c_dc)
    t_dc = time.perf_counter() - t0
    print(f"\nMergesort-based : {inv} inversions, {c_dc.count} comparisons, {t_dc * 1000:.2f} ms")
    if n <= BRUTE_LIMIT:
        c_bf = Counter()
        t0 = time.perf_counter()
        inv_bf = count_inversions_brute(A, c_bf)
        t_bf = time.perf_counter() - t0
        print(f"Brute force     : {inv_bf} inversions, {c_bf.count} comparisons, "
              f"{t_bf * 1000:.2f} ms")
        print(f"Results agree: {inv == inv_bf}")
    else:
        print(f"(Brute force skipped for n > {BRUTE_LIMIT}: it would need "
              f"{n * (n - 1) // 2} comparisons.)")
    print(f"Maximum possible inversions n(n-1)/2 = {n * (n - 1) // 2}")
