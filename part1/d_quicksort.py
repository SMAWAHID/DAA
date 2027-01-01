"""Part 1(d) - Levitin Sec 5.2: quicksort best- and worst-case complexity.

Uses Levitin's Hoare partition with pivot A[l].
    Best case  (every split in the middle): C(n) = 2C(n/2) + n => n log2 n, Theta(n log n)
    Worst case (already sorted array)     : C(n) = (n+1) + n + ... + 3
                                                  = (n+1)(n+2)/2 - 3,   Theta(n^2)
    Average case                          : about 2n ln n = 1.39 n log2 n
"""
import math

from .common import Counter, get_array, get_size, header, preview, random_reals


def hoare_partition(A, l, r, c):
    """Partition A[l..r] around p = A[l]; return the pivot's final index."""
    p = A[l]
    i, j = l, r + 1
    while True:
        i += 1
        while i <= r:          # i > r acts as Levitin's sentinel at A[r+1]
            c.tick()
            if A[i] >= p:
                break
            i += 1
        j -= 1
        while True:            # stops at A[l] = p at the latest
            c.tick()
            if A[j] <= p:
                break
            j -= 1
        if i >= j:
            break
        A[i], A[j] = A[j], A[i]
    A[l], A[j] = A[j], A[l]
    return j


class BudgetExceeded(Exception):
    """Raised when a quicksort run passes its comparison budget."""


def quicksort(A, counter=None, budget=None):
    """Return a sorted copy of A, counting key comparisons in counter.

    It recurses into the smaller part and loops on the larger one, so the
    stack stays O(log n) deep even on the Theta(n^2) sorted input. The
    partitions, and so the comparison count, are the same as plain recursion.
    With a budget, BudgetExceeded is raised once more comparisons than that
    have been made (checked after each partition), so a typed-in worst-case
    input cannot hang the program.
    """
    c = counter if counter is not None else Counter()
    B = list(A)

    def sort(l, r):
        while l < r:
            s = hoare_partition(B, l, r, c)
            if budget is not None and c.count > budget:
                raise BudgetExceeded
            if s - l < r - s:
                sort(l, s - 1)
                l = s + 1
            else:
                sort(s + 1, r)
                r = s - 1

    sort(0, len(B) - 1)
    return B


WORST_CASE_LIMIT = 5_000
COMPARISON_BUDGET = 50_000_000   # roughly 30 s of pure-Python comparisons


def worst_case(n):
    return (n + 1) * (n + 2) // 2 - 3 if n >= 2 else 0


def best_case_estimate(n):
    return n * math.log2(n) if n > 1 else 0


def average_case_estimate(n):
    return 2 * n * math.log(n) if n > 1 else 0


def demo():
    header("Part 1(d): Quicksort best and worst case",
           "Levitin, 3rd Ed., Section 5.2, p. 176")
    n = get_size(max_n=200_000)
    A = get_array(n, random_reals)
    print(f"\nA = {preview(A)}")

    c_in = Counter()
    try:
        result = quicksort(A, c_in, budget=COMPARISON_BUDGET)
    except BudgetExceeded:
        print(f"\nStopped after {c_in.count:,} comparisons: this input drives quicksort "
              f"into its Theta(n^2) worst case\n(a sorted or reverse-sorted array with pivot "
              f"A[l]). Finishing would need about {worst_case(n):,} comparisons.")
        return
    print(f"\nSorted = {preview(result)}")
    print(f"Correct: {result == sorted(A)}")
    if n <= WORST_CASE_LIMIT:
        c_sorted = Counter()
        # distinct sorted keys are the worst case for pivot A[l]; repeated values would
        # make Hoare's scans stop early and the count fall below the formula
        quicksort(list(range(n)), c_sorted)
        measured_worst = c_sorted.count
    else:
        measured_worst = "skipped"

    print(f"\n{'Case':38}{'measured':>14}{'theory':>16}")
    print(f"{'Your input':38}{c_in.count:>14}{average_case_estimate(n):>16.0f}  (~2n ln n)")
    print(f"{'Sorted distinct keys 0..n-1 (worst)':38}{measured_worst:>14}"
          f"{worst_case(n):>16}  ((n+1)(n+2)/2 - 3)")
    if n > WORST_CASE_LIMIT:
        print(f"(The worst-case run is skipped for n > {WORST_CASE_LIMIT}: "
              f"{worst_case(n)} comparisons would take far too long.)")
    print(f"{'Best case (perfect middle splits)':38}{'-':>14}"
          f"{best_case_estimate(n):>16.0f}  (n log2 n)")
    print("\nBest case  C_best(n)  in Theta(n log n)"
          "\nWorst case C_worst(n) in Theta(n^2)")
