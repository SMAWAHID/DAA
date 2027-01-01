"""Part 1(h) #3 - Kleinberg & Tardos, Ch. 5 Exercise 3 (p. 246): bank card fraud.

n bank cards; the only operation is an "equivalence tester" that says whether
two cards belong to the same account. Is there a set of more than n/2 cards
that are all equivalent?

If a class is a majority of the whole set, it is a majority of at least one
half. So recursively get each half's majority card (if any), and test each of
those at most two candidates against every card in the current range.
    T(n) = 2T(n/2) + O(n) tests   =>   O(n log n) equivalence tests
"""
from .common import get_size, get_rng, header, preview, read_values, read_yes_no


class EquivalenceTester:
    """Hides the account numbers; the algorithm can only ask same-account questions."""

    def __init__(self, accounts):
        self._accounts = list(accounts)
        self.tests = 0

    def __len__(self):
        return len(self._accounts)

    def equivalent(self, i, j):
        self.tests += 1
        return self._accounts[i] == self._accounts[j]


def find_majority_card(T):
    """Index of a card whose class has more than n/2 cards, or None."""
    if len(T) == 0:
        return None

    def solve(lo, hi):
        if lo == hi:
            return lo
        mid = (lo + hi) // 2
        size = hi - lo + 1
        tried = []
        for cand in (solve(lo, mid), solve(mid + 1, hi)):
            if cand is None or any(T.equivalent(cand, t) for t in tried):
                continue  # same class as a candidate already counted here
            tried.append(cand)
            matches = sum(1 for k in range(lo, hi + 1)
                          if k == cand or T.equivalent(cand, k))
            if matches > size // 2:
                return cand
        return None

    return solve(0, len(T) - 1)


def find_majority_brute(T):
    n = len(T)
    for i in range(n):
        matches = sum(1 for k in range(n) if k == i or T.equivalent(i, k))
        if matches > n // 2:
            return i
    return None


def random_cards(n, rng, plant_majority):
    accounts = [rng.randrange(1, n + 1) for _ in range(n)]
    if plant_majority:
        target = rng.randrange(1, n + 1)
        for i in rng.sample(range(n), n // 2 + 1 + rng.randrange(n - n // 2)):
            accounts[i] = target
    rng.shuffle(accounts)
    return accounts


BRUTE_LIMIT = 3_000


def demo():
    header("Part 1(h) #3: Is there a majority of equivalent bank cards?",
           "Kleinberg & Tardos, Algorithm Design, Ch. 5 Exercise 3, p. 246")
    n = get_size(max_n=200_000, label="Number of cards n")
    if read_yes_no("Generate random cards?"):
        plant = read_yes_no("Plant a majority account?")
        accounts = random_cards(n, get_rng(), plant)
    else:
        print("Account number of each card:")
        accounts = read_values(n, int, "one whole-number account id per card")
    print(f"\nAccounts = {preview(accounts)}")

    T = EquivalenceTester(accounts)
    idx = find_majority_card(T)
    if idx is None:
        print(f"\nDivide and conquer: no account owns more than n/2 cards "
              f"({T.tests} equivalence tests)")
    else:
        size = accounts.count(accounts[idx])
        print(f"\nDivide and conquer: card #{idx} (0-based; account {accounts[idx]}) belongs to a "
              f"class of {size} > {n // 2} cards ({T.tests} equivalence tests)")
    if n <= BRUTE_LIMIT:
        T2 = EquivalenceTester(accounts)
        idx2 = find_majority_brute(T2)
        same = (idx is None) == (idx2 is None) and (
            idx is None or accounts[idx] == accounts[idx2])
        found = "none" if idx2 is None else f"card #{idx2} (account {accounts[idx2]})"
        print(f"Brute force       : {found} "
              f"({T2.tests} equivalence tests, worst case n(n-1) = {n * (n - 1)}). "
              f"Results agree: {same}")
    else:
        print(f"(Brute force skipped for n > {BRUTE_LIMIT}.)")
