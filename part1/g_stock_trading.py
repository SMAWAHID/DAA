"""Part 1(g) - Kleinberg & Tardos, Ch. 5 Solved Exercise 2 (p. 244): best single buy/sell.

Given prices p[0..n-1], choose days i < j maximising p[j] - p[i].
The best pair lies in the first half, in the second half, or buys in the first
half and sells in the second; the last is (min of first half, max of second).
    Textbook version, min/max found by scanning: T(n) = 2T(n/2) + O(n) => O(n log n)
    Each call also returning its min and max:    T(n) = 2T(n/2) + O(1) => O(n)
"""
import time

from .common import fmt, get_array, get_size, header, preview


def best_trade_dc(prices):
    """Kleinberg's O(n log n) algorithm. Returns (profit, buy_day, sell_day)."""
    if len(prices) < 2:
        raise ValueError("need prices for at least two days")
    p = prices

    def solve(lo, hi):
        if lo == hi:
            return None
        mid = (lo + hi) // 2
        left, right = solve(lo, mid), solve(mid + 1, hi)
        i = min(range(lo, mid + 1), key=p.__getitem__)
        j = max(range(mid + 1, hi + 1), key=p.__getitem__)
        best = (p[j] - p[i], i, j)
        for cand in (left, right):
            if cand is not None and cand[0] > best[0]:
                best = cand
        return best

    return solve(0, len(p) - 1)


def best_trade_linear_dc(prices):
    """Strengthened divide and conquer: each call also returns argmin and argmax."""
    if len(prices) < 2:
        raise ValueError("need prices for at least two days")
    p = prices

    def solve(lo, hi):
        if lo == hi:
            return None, lo, lo
        mid = (lo + hi) // 2
        best_l, min_l, max_l = solve(lo, mid)
        best_r, min_r, max_r = solve(mid + 1, hi)
        best = (p[max_r] - p[min_l], min_l, max_r)
        for cand in (best_l, best_r):
            if cand is not None and cand[0] > best[0]:
                best = cand
        i_min = min_l if p[min_l] <= p[min_r] else min_r
        i_max = max_l if p[max_l] >= p[max_r] else max_r
        return best, i_min, i_max

    return solve(0, len(p) - 1)[0]


def best_trade_brute(prices):
    if len(prices) < 2:
        raise ValueError("need prices for at least two days")
    best = None
    for i in range(len(prices) - 1):
        for j in range(i + 1, len(prices)):
            gain = prices[j] - prices[i]
            if best is None or gain > best[0]:
                best = (gain, i, j)
    return best


def random_prices(n, rng):
    price, out = 100.0, []
    for _ in range(n):
        price = max(1.0, price + rng.uniform(-5, 5))
        out.append(round(price, 2))
    return out


def positive_error(values):
    return None if all(v > 0 for v in values) else "prices must be positive"


BRUTE_LIMIT = 3_000


def demo():
    header("Part 1(g): Best day to buy and sell (single transaction)",
           "Kleinberg & Tardos, Algorithm Design, Ch. 5 Solved Exercise 2, p. 244")
    n = get_size(max_n=500_000, label="Number of days n")
    prices = get_array(n, random_prices, validator=positive_error, rule="prices must be positive")
    print(f"\nPrices = {preview(prices)}")

    methods = [("Divide and conquer, O(n log n)", best_trade_dc),
               ("Divide and conquer with min/max, O(n)", best_trade_linear_dc)]
    if n <= BRUTE_LIMIT:
        methods.append(("Brute force, O(n^2)", best_trade_brute))
    for name, fn in methods:
        t0 = time.perf_counter()
        gain, i, j = fn(prices)
        ms = (time.perf_counter() - t0) * 1000
        if gain > 0:
            verdict = (f"buy on day {i + 1} at {fmt(prices[i])}, sell on day {j + 1} "
                       f"at {fmt(prices[j])}, profit {fmt(round(gain, 10))}")
        else:
            verdict = "no profitable trade exists (prices never rise)"
        print(f"{name:40}: {verdict}  [{ms:.2f} ms]")
    if n > BRUTE_LIMIT:
        print(f"(Brute force skipped for n > {BRUTE_LIMIT}.)")
