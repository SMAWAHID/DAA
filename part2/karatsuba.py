"""Integer multiplication: Karatsuba divide and conquer vs. the grade-school method.

Kleinberg & Tardos Sec. 5.5 / Levitin Sec. 5.4. Numbers are little-endian lists
of limbs in base B = 10^k (k = 1 gives plain decimal digits). Split both at m
limbs: x = x1*B^m + x0 and y = y1*B^m + y0. Then
    z2 = x1*y1,  z0 = x0*y0,  z1 = (x1 + x0)(y1 + y0) - z2 - z0
    x*y = z2*B^2m + z1*B^m + z0
which is three half-size products instead of four:
    T(n) = 3T(n/2) + O(n)  =>  O(n^log2(3)) = O(n^1.585),  against O(n^2).
Below `threshold` limbs the grade-school method takes over.

Python's own int multiplication is used only to check results, never inside
the algorithms (apart from multiplying two single limbs).
"""
import re
import sys
import threading
import time
from dataclasses import dataclass, field

DEFAULT_LIMB_DIGITS = 9
DEFAULT_THRESHOLD = 32


@dataclass
class MulStats:
    limb_mults: int = 0     # single-limb multiplications: the basic operation
    calls: int = 0
    max_depth: int = 0


@dataclass
class KaratsubaNode:
    """One recursive call, kept for the GUI's recursion tree."""
    depth: int
    x: list
    y: list
    m: int = 0
    leaf: bool = False
    x1: list = None
    x0: list = None
    y1: list = None
    y0: list = None
    z2: list = None
    z0: list = None
    z1: list = None
    result: list = None
    children: list = field(default_factory=list)


@dataclass
class MulResult:
    product: str
    stats: MulStats
    seconds: float
    limb_digits: int
    tree: KaratsubaNode = None


# ---- limb arithmetic --------------------------------------------------------
def to_limbs(digits, k):
    """'12345', k=2 -> [45, 23, 1]. digits must be a non-negative decimal string."""
    digits = digits.lstrip("0")
    return [int(digits[max(0, i - k):i]) for i in range(len(digits), 0, -k)]


def from_limbs(limbs, k):
    if not limbs:
        return "0"
    top = str(limbs[-1])
    return top + "".join(str(limb).zfill(k) for limb in reversed(limbs[:-1]))


def _trim(a):
    while a and a[-1] == 0:
        a.pop()
    return a


def _add(a, b, B):
    if len(a) < len(b):
        a, b = b, a
    out, carry = [], 0
    for i in range(len(a)):
        t = a[i] + (b[i] if i < len(b) else 0) + carry
        if t >= B:
            out.append(t - B)
            carry = 1
        else:
            out.append(t)
            carry = 0
    if carry:
        out.append(carry)
    return out


def _sub(a, b, B):
    """a - b for a >= b."""
    out, borrow = [], 0
    for i in range(len(a)):
        t = a[i] - (b[i] if i < len(b) else 0) - borrow
        if t < 0:
            out.append(t + B)
            borrow = 1
        else:
            out.append(t)
            borrow = 0
    return _trim(out)


def _add_into(res, a, offset, B):
    carry, i = 0, 0
    while i < len(a) or carry:
        t = res[offset + i] + (a[i] if i < len(a) else 0) + carry
        if t >= B:
            res[offset + i] = t - B
            carry = 1
        else:
            res[offset + i] = t
            carry = 0
        i += 1


def schoolbook_limbs(a, b, B, stats):
    if not a or not b:
        return []
    res = [0] * (len(a) + len(b))
    nb = len(b)
    for i, ai in enumerate(a):
        carry = 0
        for j in range(nb):
            t = res[i + j] + ai * b[j] + carry
            carry = t // B
            res[i + j] = t - carry * B
        res[i + nb] += carry
    stats.limb_mults += len(a) * nb
    return _trim(res)


def karatsuba_limbs(a, b, B, threshold, stats, depth=0, trace_depth=0):
    """Returns (product limbs, trace node or None)."""
    stats.calls += 1
    if depth > stats.max_depth:
        stats.max_depth = depth
    node = KaratsubaNode(depth, a, b) if depth < trace_depth else None
    if not a or not b or min(len(a), len(b)) <= threshold:
        res = schoolbook_limbs(a, b, B, stats)
        if node:
            node.leaf, node.result = True, res
        return res, node

    m = max(len(a), len(b)) // 2
    x0, x1 = _trim(a[:m]), a[m:]
    y0, y1 = _trim(b[:m]), b[m:]
    z2, n2 = karatsuba_limbs(x1, y1, B, threshold, stats, depth + 1, trace_depth)
    z0, n0 = karatsuba_limbs(x0, y0, B, threshold, stats, depth + 1, trace_depth)
    zs, ns = karatsuba_limbs(_add(x1, x0, B), _add(y1, y0, B), B, threshold, stats,
                             depth + 1, trace_depth)
    z1 = _sub(_sub(zs, z2, B), z0, B)

    res = [0] * (len(a) + len(b) + 1)
    _add_into(res, z0, 0, B)
    _add_into(res, z1, m, B)
    _add_into(res, z2, 2 * m, B)
    _trim(res)
    if node:
        node.m = m
        node.x1, node.x0, node.y1, node.y0 = x1, x0, y1, y0
        node.z2, node.z0, node.z1, node.result = z2, z0, z1, res
        node.children = [c for c in (n2, n0, ns) if c is not None]
    return res, node


# ---- public API -------------------------------------------------------------
_INT_RE = re.compile(r"[+-]?[0-9]+")


def _split_sign(s):
    s = s.strip()
    if not _INT_RE.fullmatch(s):        # int() would accept "1_000", and lstrip "--5"
        raise ValueError(f"not a decimal integer: {s[:40]!r}")
    neg = s.startswith("-")
    return neg, s.lstrip("+-").lstrip("0") or "0"


def multiply(x, y, method="karatsuba", limb_digits=DEFAULT_LIMB_DIGITS,
             threshold=DEFAULT_THRESHOLD, trace_depth=0):
    """Multiply two decimal strings. method is 'karatsuba' or 'schoolbook'."""
    if not 1 <= limb_digits <= 9:
        raise ValueError("limb_digits must be between 1 and 9")
    if threshold < 1:
        raise ValueError("threshold must be at least 1")
    neg_x, dx = _split_sign(x)
    neg_y, dy = _split_sign(y)
    B = 10 ** limb_digits
    a, b = to_limbs(dx, limb_digits), to_limbs(dy, limb_digits)
    stats = MulStats()
    t0 = time.perf_counter()
    tree = None
    if method == "karatsuba":
        limbs, tree = karatsuba_limbs(a, b, B, threshold, stats, 0, trace_depth)
    elif method == "schoolbook":
        stats.calls = 1
        limbs = schoolbook_limbs(a, b, B, stats)
    else:
        raise ValueError(f"unknown method {method!r}")
    seconds = time.perf_counter() - t0
    product = from_limbs(limbs, limb_digits)
    if product != "0" and neg_x != neg_y:
        product = "-" + product
    return MulResult(product, stats, seconds, limb_digits, tree)


_DIGIT_LIMIT_LOCK = threading.Lock()


def builtin_product(x, y):
    """Reference answer from Python's int arithmetic, used only for verification.

    The interpreter-wide int/str digit limit is lifted for the conversion. The lock
    stops two GUI worker threads from interleaving set/restore and leaving the
    limit switched off for good. Callers bound the input size (dataset_io.MAX_DIGITS).
    """
    with _DIGIT_LIMIT_LOCK:
        old = sys.get_int_max_str_digits()
        sys.set_int_max_str_digits(0)
        try:
            return str(int(x) * int(y))
        finally:
            sys.set_int_max_str_digits(old)
