"""Shared helpers for the Part 1 demos: operation counters and console input."""
import math
import random

MIN_N = 10  # the project requires a user-defined input size of at least 10


class Counter:
    """Counts one basic operation (key comparison, multiplication, probe, ...)."""

    __slots__ = ("count",)

    def __init__(self):
        self.count = 0

    def tick(self, k=1):
        self.count += k


MAX_TOKEN_DIGITS = 4000   # Python refuses to convert integers longer than 4300 digits


def _short(token):
    return repr(token[:20] + ("…" if len(token) > 20 else ""))


def parse_number(token, kind=float):
    """Parse one token as int, float, or (kind='number') int-if-possible.

    Non-finite floats (nan, inf) are rejected: they break every ordering
    the algorithms rely on. Error messages are meant to be shown to the user.
    """
    if "_" in token:                       # Python would accept 1_000; a user means a typo
        raise ValueError(f"{_short(token)} is not a plain number")
    if len(token) > MAX_TOKEN_DIGITS:
        raise ValueError(f"{_short(token)} has too many digits")
    if kind is int:
        try:
            return int(token)
        except ValueError:
            raise ValueError(f"{_short(token)} is not a whole number") from None
    if kind == "number":
        try:
            return int(token)
        except ValueError:
            pass
    try:
        value = float(token)
    except ValueError:
        raise ValueError(f"{_short(token)} is not a number") from None
    if not math.isfinite(value):
        raise ValueError(f"{_short(token)} is not a finite number")
    return value


def read_int(prompt, lo=None, hi=None, default=None):
    while True:
        raw = input(prompt).strip()
        if not raw and default is not None:
            return default
        try:
            value = parse_number(raw, int)
        except ValueError as exc:
            print(f"  Please enter a whole number ({exc}).")
            continue
        if lo is not None and value < lo:
            print(f"  Must be at least {lo}.")
        elif hi is not None and value > hi:
            print(f"  Must be at most {hi}.")
        else:
            return value


def read_number(prompt, kind=float, lo=None, hi=None):
    while True:
        raw = input(prompt).strip()
        try:
            value = parse_number(raw, kind)
        except ValueError as exc:
            print(f"  Please enter a valid number ({exc}).")
            continue
        if lo is not None and value < lo:
            print(f"  Must be at least {lo}.")
        elif hi is not None and value > hi:
            print(f"  Must be at most {hi}.")
        else:
            return value


def read_yes_no(prompt, default=True):
    suffix = " [Y/n]: " if default else " [y/N]: "
    while True:
        raw = input(prompt + suffix).strip().lower()
        if not raw:
            return default
        if raw in ("y", "yes"):
            return True
        if raw in ("n", "no"):
            return False
        print("  Please answer y or n.")


def read_values(n, kind=float, rule=None):
    """Read exactly n numbers typed by the user, possibly over several lines."""
    what = "whole numbers" if kind is int else "numbers"
    print(f"Enter {n} {what} separated by spaces or commas (several lines are fine)"
          + (f".\nRule: {rule}." if rule else ":"))
    values = []
    while len(values) < n:
        line = input(f"  [{len(values)}/{n}] > ")
        try:
            parsed = [parse_number(t, kind) for t in line.replace(",", " ").split()]
        except ValueError as exc:
            print(f"  Line rejected ({exc}); please re-enter it.")
            continue
        values.extend(parsed)
    if len(values) > n:
        print(f"  Using the first {n} values; {len(values) - n} extra ignored.")
    return values[:n]


def get_size(max_n=100_000, min_n=MIN_N, label="Input size n"):
    return read_int(f"{label} ({min_n}..{max_n}): ", lo=min_n, hi=max_n)


def get_rng():
    """Ask for an optional seed so a random input can be reproduced."""
    seed = input("Random seed (blank for a fresh random input): ").strip()
    if not seed:
        seed = random.randrange(1_000_000)
        print(f"  Using seed {seed} (type it next time to get the same input)")
    else:
        try:
            seed = int(seed)   # so a typed "396208" reproduces the printed seed 396208
        except ValueError:
            pass               # any other text is a valid seed too
    return random.Random(seed)


def get_array(n, generator, kind=float, validator=None, rule=None):
    """Either generate an input with generator(n, rng) or read one from the user.

    validator(values) returns an error message, or None when the input is valid;
    rule describes the constraint up front so the user knows it before typing.
    """
    if read_yes_no("Generate a random input?"):
        return generator(n, get_rng())
    while True:
        values = read_values(n, kind, rule)
        error = validator(values) if validator else None
        if error is None:
            return values
        print(f"  Invalid input: {error}. Please try again.")


def random_reals(n, rng, lo=-1000.0, hi=1000.0):
    return [round(rng.uniform(lo, hi), 2) for _ in range(n)]


def distinct_error(values):
    return None if len(set(values)) == len(values) else "values must be distinct"


def preview(seq, limit=30):
    seq = list(seq)
    if len(seq) <= limit:
        return "[" + ", ".join(fmt(x) for x in seq) + "]"
    head = ", ".join(fmt(x) for x in seq[:15])
    tail = ", ".join(fmt(x) for x in seq[-5:])
    return f"[{head}, ... ({len(seq) - 20} more) ..., {tail}]"


def fmt(x):
    """Numbers for display: 12 significant digits, so nearby values stay distinct."""
    if isinstance(x, float):
        return f"{x:.12g}"
    return str(x)


def format_big(x, keep=15):
    """Show huge integers as leading...trailing digits plus the digit count.

    Python 3.11+ refuses str() on ints above 4300 digits, so this never calls
    str() on the full value.
    """
    if not isinstance(x, int) or abs(x) < 10**60:
        return fmt(x)
    sign = "-" if x < 0 else ""
    x = abs(x)
    digits = int(x.bit_length() * math.log10(2))
    while 10**digits <= x:
        digits += 1
    lead = x // 10 ** (digits - keep)
    tail = x % 10**keep
    return f"{sign}{lead}...{tail:0{keep}d}  ({digits} digits)"


def header(title, source):
    print("\n" + "=" * 72)
    print(title)
    print(source)
    print("=" * 72)
