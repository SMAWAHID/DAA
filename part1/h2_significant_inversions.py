"""Part 1(h) #2 - Kleinberg & Tardos, Ch. 5 Exercise 2 (p. 246): significant inversions.

A pair i < j is a significant inversion when a_i > 2 a_j. Mergesort with an
extra pass before each merge: with both halves sorted, walk them together and,
for each right element r, count the left elements greater than 2r. As r grows,
2r grows, so one pointer moves monotonically and the pass is linear.
    T(n) = 2T(n/2) + Theta(n)   =>   Theta(n log n)
"""
import time

from .common import get_array, get_size, header, preview, random_reals


def count_significant_inversions(A):
    B = list(A)
    tmp = [None] * len(B)

    def sort(lo, hi):  # half-open [lo, hi)
        if hi - lo < 2:
            return 0
        mid = (lo + hi) // 2
        count = sort(lo, mid) + sort(mid, hi)
        i = lo
        for j in range(mid, hi):           # counting pass on the sorted halves
            while i < mid and B[i] <= 2 * B[j]:
                i += 1
            count += mid - i
        i, j, k = lo, mid, lo              # ordinary merge
        while i < mid and j < hi:
            if B[j] < B[i]:
                tmp[k] = B[j]
                j += 1
            else:
                tmp[k] = B[i]
                i += 1
            k += 1
        tmp[k:k + mid - i] = B[i:mid]
        k += mid - i
        tmp[k:k + hi - j] = B[j:hi]
        B[lo:hi] = tmp[lo:hi]
        return count

    return sort(0, len(B))


def count_significant_inversions_brute(A):
    n = len(A)
    return sum(1 for i in range(n - 1) for j in range(i + 1, n) if A[i] > 2 * A[j])


BRUTE_LIMIT = 3_000


def demo():
    header("Part 1(h) #2: Counting significant inversions (a_i > 2 a_j)",
           "Kleinberg & Tardos, Algorithm Design, Ch. 5 Exercise 2, p. 246")
    n = get_size(max_n=1_000_000)
    A = get_array(n, random_reals)
    print(f"\nA = {preview(A)}")

    t0 = time.perf_counter()
    count = count_significant_inversions(A)
    ms = (time.perf_counter() - t0) * 1000
    print(f"\nModified mergesort: {count} significant inversions [{ms:.2f} ms]")
    if n <= BRUTE_LIMIT:
        t0 = time.perf_counter()
        count_bf = count_significant_inversions_brute(A)
        ms = (time.perf_counter() - t0) * 1000
        print(f"Brute force       : {count_bf} significant inversions [{ms:.2f} ms]")
        print(f"Results agree: {count == count_bf}")
    else:
        print(f"(Brute force skipped for n > {BRUTE_LIMIT}.)")
