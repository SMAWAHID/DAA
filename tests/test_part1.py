"""Correctness and complexity checks for every Part 1 algorithm."""
import math
import random
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from part1 import a_max_min as a  # noqa: E402
from part1 import b_power as b  # noqa: E402
from part1 import c_inversions as c  # noqa: E402
from part1 import d_quicksort as d  # noqa: E402
from part1 import e_closest_pair_1d as e  # noqa: E402
from part1 import f_unimodal_peak as f  # noqa: E402
from part1 import g_stock_trading as g  # noqa: E402
from part1 import h1_median_two_databases as h1  # noqa: E402
from part1 import h2_significant_inversions as h2  # noqa: E402
from part1 import h3_card_equivalence as h3  # noqa: E402
from part1.common import Counter, format_big, parse_number  # noqa: E402


@pytest.fixture
def rng():
    return random.Random(302)


def arrays(rng, sizes=range(1, 60), reps=3, dup=False):
    for n in sizes:
        for _ in range(reps):
            if dup:
                yield [rng.randint(0, 5) for _ in range(n)]
            else:
                yield [round(rng.uniform(-100, 100), 3) for _ in range(n)]


# (a) ------------------------------------------------------------------------
def test_max_min_matches_builtin(rng):
    for A in arrays(rng, dup=True):
        assert a.max_min_dc(A) == (max(A), min(A)) == a.max_min_brute(A)


@pytest.mark.parametrize("k", range(1, 14))
def test_max_min_comparisons_power_of_two(k):
    n = 2**k
    cnt = Counter()
    a.max_min_dc(list(range(n)), cnt)
    assert cnt.count == 3 * n // 2 - 2 == a.closed_form_power_of_two(n)


def test_max_min_comparisons_match_recurrence(rng):
    for n in range(1, 300):
        cnt, brute = Counter(), Counter()
        A = [rng.random() for _ in range(n)]
        a.max_min_dc(A, cnt)
        a.max_min_brute(A, brute)
        assert cnt.count == a.dc_comparisons(n)
        assert brute.count == 2 * (n - 1)


def test_max_min_empty():
    with pytest.raises(ValueError):
        a.max_min_dc([])


# (b) ------------------------------------------------------------------------
@pytest.mark.parametrize("n", list(range(1, 130)) + [1000, 4097])
def test_power_values_and_counts(n):
    cb, cd, cf = Counter(), Counter(), Counter()
    expected = 3**n
    assert b.power_brute(3, n, cb) == expected
    assert b.power_dc(3, n, cd) == expected
    assert b.power_fast(3, n, cf) == expected
    assert cb.count == cd.count == n - 1
    assert cf.count == b.fast_multiplications(n)
    assert cf.count <= 2 * math.floor(math.log2(n))


def test_power_real_and_negative_base():
    assert b.power_fast(-2, 11) == -2048
    assert b.power_dc(1.5, 10) == pytest.approx(1.5**10)


def test_power_rejects_non_positive_exponent():
    for fn in (b.power_brute, b.power_dc, b.power_fast):
        with pytest.raises(ValueError):
            fn(2, 0)


# (c) ------------------------------------------------------------------------
def test_inversions_match_brute(rng):
    for A in list(arrays(rng)) + list(arrays(rng, dup=True)):
        original = list(A)
        assert c.count_inversions(A) == c.count_inversions_brute(A)
        assert A == original  # input untouched


def test_inversions_extremes():
    n = 500
    assert c.count_inversions(list(range(n))) == 0
    assert c.count_inversions(list(range(n, 0, -1))) == n * (n - 1) // 2
    assert c.count_inversions([7] * n) == 0


def test_inversions_comparisons_n_log_n():
    n = 2**12
    cnt = Counter()
    c.count_inversions(list(range(n, 0, -1)), cnt)
    assert cnt.count <= n * 12


# (d) ------------------------------------------------------------------------
def test_quicksort_sorts(rng):
    for A in list(arrays(rng)) + list(arrays(rng, dup=True)):
        assert d.quicksort(A) == sorted(A)


@pytest.mark.parametrize("n", [2, 3, 10, 57, 500])
def test_quicksort_worst_case_exact(n):
    cnt = Counter()
    d.quicksort(list(range(n)), cnt)
    assert cnt.count == d.worst_case(n) == (n + 1) * (n + 2) // 2 - 3


def test_quicksort_sorted_input_deep_but_no_recursion_error():
    n = 3000  # plain recursion would go 3000 deep and exceed Python's limit
    assert d.quicksort(list(range(n))) == list(range(n))


def test_quicksort_random_is_n_log_n(rng):
    n = 4096
    cnt = Counter()
    d.quicksort([rng.random() for _ in range(n)], cnt)
    assert d.best_case_estimate(n) * 0.9 <= cnt.count <= 2 * d.average_case_estimate(n)


# (e) ------------------------------------------------------------------------
def test_closest_pair_methods_agree(rng):
    methods = (e.closest_pair_dc, e.closest_pair_presorted_dc,
               e.closest_pair_sort_scan, e.closest_pair_brute)
    for A in list(arrays(rng, sizes=range(2, 80))) + list(arrays(rng, range(2, 40), dup=True)):
        results = [m(A) for m in methods]
        dists = {r[0] for r in results}
        assert len(dists) == 1, (A, results)
        for dist, x, y in results:
            assert x <= y and y - x == dist and x in A and y in A


def test_closest_pair_duplicates_zero():
    assert e.closest_pair_dc([5, 1, 9, 5, 20, 33, 40, 41.5, 60, 70])[0] == 0


def test_closest_pair_needs_two():
    with pytest.raises(ValueError):
        e.closest_pair_dc([1.0])


# (f) ------------------------------------------------------------------------
def test_peak_found_with_log_probes(rng):
    for n in list(range(1, 200)) + [10**5]:
        values = f.random_unimodal(n, rng)
        assert f.unimodal_error(values) is None
        P = f.ProbeArray(values)
        p = f.find_peak(P)
        assert values[p] == max(values)
        assert P.probes <= f.probe_bound(n)


@pytest.mark.parametrize("values", [list(range(20)), list(range(20, 0, -1))])
def test_peak_at_ends(values):
    assert values[f.find_peak(values)] == max(values)


def test_unimodal_validator():
    assert f.unimodal_error([1, 3, 2, 4]) is not None
    assert f.unimodal_error([1, 2, 2, 1]) is not None
    assert f.unimodal_error([1, 5, 3]) is None


# (g) ------------------------------------------------------------------------
def test_stock_methods_agree(rng):
    for n in range(2, 120):
        for _ in range(3):
            prices = [rng.randint(1, 50) for _ in range(n)]
            want = g.best_trade_brute(prices)[0]
            for fn in (g.best_trade_dc, g.best_trade_linear_dc):
                gain, i, j = fn(prices)
                assert gain == want and i < j and prices[j] - prices[i] == gain


def test_stock_falling_prices_have_no_profit():
    prices = list(range(100, 80, -1))
    assert g.best_trade_dc(prices)[0] <= 0
    assert g.best_trade_linear_dc(prices)[0] <= 0


# (h1) -----------------------------------------------------------------------
def test_median_two_databases(rng):
    for n in list(range(1, 150)) + [10**5]:
        a_vals, b_vals = h1.random_databases(n, rng)
        A, B = h1.Database(a_vals), h1.Database(b_vals)
        expected = sorted(a_vals + b_vals)[n - 1]
        assert h1.median_of_two(A, B) == expected
        assert A.queries + B.queries <= h1.query_bound(n)


def test_median_disjoint_ranges():
    n = 37
    A, B = h1.Database(range(n)), h1.Database(range(100, 100 + n))
    assert h1.median_of_two(A, B) == n - 1
    A, B = h1.Database(range(100, 100 + n)), h1.Database(range(n))
    assert h1.median_of_two(A, B) == n - 1


def test_database_rejects_out_of_range_query():
    with pytest.raises(IndexError):
        h1.Database([1, 2, 3]).query(4)


# (h2) -----------------------------------------------------------------------
def test_significant_inversions_match_brute(rng):
    for A in list(arrays(rng)) + list(arrays(rng, dup=True)):
        assert h2.count_significant_inversions(A) == h2.count_significant_inversions_brute(A)


def test_significant_inversions_example():
    # significant: (5,2) (5,1) (9,4) (9,1) (4,1); not: (5,4) 5 <= 8, (2,1) 2 <= 2
    A = [5, 2, 9, 4, 1]
    assert h2.count_significant_inversions(A) == h2.count_significant_inversions_brute(A) == 5


# (h3) -----------------------------------------------------------------------
def _majority_class(accounts):
    best = max(set(accounts), key=accounts.count)
    return best if accounts.count(best) > len(accounts) // 2 else None


def test_card_majority(rng):
    for n in range(1, 120):
        for plant in (True, False):
            accounts = h3.random_cards(n, rng, plant)
            want = _majority_class(accounts)
            for finder in (h3.find_majority_card, h3.find_majority_brute):
                idx = finder(h3.EquivalenceTester(accounts))
                got = None if idx is None else accounts[idx]
                assert got == want
            if plant:
                assert want is not None


def test_card_tests_are_n_log_n(rng):
    n = 4096
    T = h3.EquivalenceTester(h3.random_cards(n, rng, plant_majority=False))
    h3.find_majority_card(T)
    assert T.tests <= 2 * n * math.log2(n)


def test_card_exactly_half_is_not_majority():
    accounts = [1] * 10 + [2] * 10
    assert h3.find_majority_card(h3.EquivalenceTester(accounts)) is None


# common ---------------------------------------------------------------------
@pytest.mark.parametrize("token", ["nan", "inf", "-inf", "abc", ""])
def test_parse_number_rejects_bad_tokens(token):
    with pytest.raises(ValueError):
        parse_number(token, float)


def test_format_big_handles_huge_ints():
    x = 3**20000  # far beyond Python's 4300-digit str() limit
    text = format_big(x)
    assert text.endswith("(9543 digits)")
    assert text.startswith(str(x // 10 ** (9543 - 15)))


# QA regressions ---------------------------------------------------------------
def test_printed_seed_reproduces_the_input(monkeypatch, capsys):
    from part1 import common
    answers = iter([""])
    monkeypatch.setattr("builtins.input", lambda _prompt="": next(answers))
    first = common.random_reals(10, common.get_rng())
    seed = capsys.readouterr().out.split("Using seed ")[1].split()[0]
    answers = iter([seed])
    again = common.random_reals(10, common.get_rng())
    assert first == again


def test_quicksort_budget_stops_worst_case_input():
    with pytest.raises(d.BudgetExceeded):
        d.quicksort(list(range(20000)), Counter(), budget=1_000_000)
    assert d.quicksort([3, 1, 2] * 10, budget=1_000_000) == sorted([3, 1, 2] * 10)


@pytest.mark.parametrize("token,kind,needle", [
    ("1_000", int, "plain number"), ("1.5", int, "whole number"),
    ("9" * 5000, int, "too many digits"), ("abc", float, "not a number")])
def test_parse_number_messages_are_user_facing(token, kind, needle):
    with pytest.raises(ValueError, match=needle):
        parse_number(token, kind)


def test_fmt_keeps_nearby_values_distinct():
    from part1.common import fmt
    assert fmt(1234567.1) != fmt(1234567.2)
    assert fmt(1000010.0) == "1000010"


def test_power_underflow_counts_as_agreement():
    import math as m
    r_brute, r_fast = b.power_brute(0.9, 7100), b.power_fast(0.9, 7100)
    assert m.isclose(r_fast, r_brute, rel_tol=1e-9, abs_tol=1e-300)
