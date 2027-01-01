"""Part 1(b) - Levitin Ex 5.1.3: computing a^n by divide and conquer.

Divide and conquer, a^n = a^floor(n/2) * a^ceil(n/2):
    M(n) = M(floor(n/2)) + M(ceil(n/2)) + 1,  M(1) = 0   =>   M(n) = n - 1
which is exactly the brute-force count, so splitting alone gains nothing.

Reusing the single subproblem (decrease by half, a^n = (a^(n//2))^2 [* a]):
    M(n) = M(floor(n/2)) + 1 + (n mod 2),  M(1) = 0
    =>  M(n) = floor(log2 n) + popcount(n) - 1  in Theta(log n)
"""
import math

from .common import Counter, format_big, get_size, header, read_number


def power_brute(a, n, counter=None):
    if n < 1:
        raise ValueError("n must be a positive integer")
    c = counter if counter is not None else Counter()
    result = a
    for _ in range(n - 1):
        result *= a
        c.tick()
    return result


def power_dc(a, n, counter=None):
    """Plain divide and conquer: two independent half-size subproblems."""
    if n < 1:
        raise ValueError("n must be a positive integer")
    c = counter if counter is not None else Counter()

    def solve(m):
        if m == 1:
            return a
        left = solve(m // 2)
        right = solve(m - m // 2)
        c.tick()
        return left * right

    return solve(n)


def power_fast(a, n, counter=None):
    """Divide and conquer with the identical subproblem solved only once."""
    if n < 1:
        raise ValueError("n must be a positive integer")
    c = counter if counter is not None else Counter()

    def solve(m):
        if m == 1:
            return a
        half = solve(m // 2)
        result = half * half
        c.tick()
        if m % 2:
            result *= a
            c.tick()
        return result

    return solve(n)


def fast_multiplications(n):
    return n.bit_length() - 1 + bin(n).count("1") - 1


def demo():
    header("Part 1(b): Exponentiation a^n (divide and conquer)",
           "Levitin, 3rd Ed., Exercise 5.1.3, p. 174")
    # |a| and n are capped so the exact big-integer result stays printable and fast.
    a = read_number("Base a (integer or real, |a| <= 1e6): ", kind="number",
                    lo=-1_000_000, hi=1_000_000)
    n = get_size(max_n=20_000, label="Exponent n")

    counters = {name: Counter() for name in ("brute", "dc", "fast")}
    r_brute = power_brute(a, n, counters["brute"])
    r_dc = power_dc(a, n, counters["dc"])
    r_fast = power_fast(a, n, counters["fast"])

    print(f"\na^n = {format_big(r_fast)}")
    if isinstance(r_fast, float) and math.isinf(r_fast):
        print("(The result overflows double precision; use an integer base for exact values.)")
    elif isinstance(r_fast, float) and a != 0 and abs(r_brute) < 1e-300:
        print("(The result underflows double precision to about 0; the methods round the "
              "tiny value differently.)")
    # abs_tol: on underflow one method can land on 5e-324 while another gives 0.0
    agree = (r_brute == r_dc == r_fast) or all(
        math.isclose(x, r_brute, rel_tol=1e-9, abs_tol=1e-300) for x in (r_dc, r_fast))
    print(f"All three methods agree: {agree}")
    print(f"\n{'Method':42}{'multiplications':>16}{'theory':>12}")
    print(f"{'Brute force (a*a*...*a)':42}{counters['brute'].count:>16}{n - 1:>12}")
    print(f"{'Divide and conquer a^floor * a^ceil':42}{counters['dc'].count:>16}{n - 1:>12}")
    print(f"{'Divide and conquer, shared half (a^n/2)^2':42}"
          f"{counters['fast'].count:>16}{fast_multiplications(n):>12}")
    print("\nThe two-call divide and conquer does n-1 multiplications, the same as brute"
          "\nforce, plus recursion overhead. Computing a^(n/2) once drops it to Theta(log n).")
