"""Part 1(h) #1 - Kleinberg & Tardos, Ch. 5 Exercise 1 (p. 246): median of two databases.

Each database holds n distinct values (2n distinct in total) and only answers
"what is your k-th smallest value?". The median is the n-th smallest of all 2n.
Query both databases at k = ceil(n/2). If A_k < B_k, the bottom floor(n/2) of A
lie below the median and the top floor(n/2) of B lie above it, so drop both
and recurse on ceil(n/2) values per database (symmetrically if A_k > B_k).
    Q(n) = Q(ceil(n/2)) + 2,  Q(1) = 2   =>   2*ceil(log2 n) + 2 queries, O(log n)
"""
import math

from .common import fmt, get_rng, get_size, header, preview, read_values, read_yes_no


class Database:
    """Answers k-th smallest queries (1-based) and counts them."""

    def __init__(self, values):
        self._sorted = sorted(values)
        self.queries = 0

    def __len__(self):
        return len(self._sorted)

    def query(self, k):
        if not 1 <= k <= len(self._sorted):
            raise IndexError(f"k = {k} out of range")
        self.queries += 1
        return self._sorted[k - 1]


def median_of_two(A, B):
    n = len(A)
    if n == 0 or len(B) != n:
        raise ValueError("databases must be non-empty and equal in size")
    a_off = b_off = 0
    while n > 1:
        k = (n + 1) // 2
        drop = n // 2
        if A.query(a_off + k) < B.query(b_off + k):
            a_off += drop     # drop A's lower part; B's upper part falls off the window
        else:
            b_off += drop
        n -= drop
    return min(A.query(a_off + 1), B.query(b_off + 1))


def median_brute(A, B):
    values = [A.query(k) for k in range(1, len(A) + 1)]
    values += [B.query(k) for k in range(1, len(B) + 1)]
    values.sort()
    return values[len(A) - 1]


def query_bound(n):
    return 2 * math.ceil(math.log2(n)) + 2 if n > 1 else 2


def random_databases(n, rng):
    values = rng.sample(range(1, 20 * n + 1), 2 * n)
    return values[:n], values[n:]


def demo():
    header("Part 1(h) #1: Median of two databases with O(log n) queries",
           "Kleinberg & Tardos, Algorithm Design, Ch. 5 Exercise 1, p. 246")
    n = get_size(max_n=1_000_000, label="Values per database n")
    if read_yes_no("Generate random databases?"):
        a_vals, b_vals = random_databases(n, get_rng())
    else:
        rule = "all 2n values (both databases together) must be distinct"
        while True:
            print("Database A:")
            a_vals = read_values(n, float, rule)
            if len(set(a_vals)) == n:
                break
            print("  Database A contains a repeated value. Please re-enter A.")
        while True:
            print("Database B:")
            b_vals = read_values(n, float, rule)
            if len(set(a_vals) | set(b_vals)) == 2 * n:
                break
            print("  B repeats a value (within B or from A). Please re-enter B.")
    print(f"\nA (sorted) = {preview(sorted(a_vals))}")
    print(f"B (sorted) = {preview(sorted(b_vals))}")

    A, B = Database(a_vals), Database(b_vals)
    med = median_of_two(A, B)
    fast_queries = A.queries + B.queries
    A2, B2 = Database(a_vals), Database(b_vals)
    med_bf = median_brute(A2, B2)
    print(f"\nDivide and conquer: median = {fmt(med)}, {fast_queries} queries "
          f"(bound 2*ceil(log2 n) + 2 = {query_bound(n)})")
    print(f"Read everything   : median = {fmt(med_bf)}, {A2.queries + B2.queries} queries")
    print(f"Results agree: {med == med_bf}")
