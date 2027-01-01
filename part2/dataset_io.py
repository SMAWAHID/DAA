"""Reading and writing the dataset text files.

Closest-pair file              Integer-multiplication file
    # comment lines...             # comment lines...
    n                              <first integer, decimal digits>
    x1 y1                          <second integer>
    ...
    xn yn

Lines starting with '#' and blank lines are ignored. Files come from the user's
disk (any file can be picked in the GUI), so everything is validated and sizes
are capped before any algorithm sees the data.
"""
import io
import math
import os
import re
from dataclasses import dataclass, field

MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_POINTS = 1_000_000
MAX_DIGITS = 200_000
# Squared distances of coordinates in this range neither overflow nor underflow a double:
# gaps are 0 or at least ~1e-116, and at most 2e100.
MAX_COORD = 1e100
MIN_COORD = 1e-100

CLOSEST_PAIR = "closest_pair"
INTEGER_MULTIPLICATION = "integer_multiplication"

_INTEGER_RE = re.compile(r"[+-]?\d+")
_COUNT_RE = re.compile(r"\+?\d+")


class DatasetError(ValueError):
    """The file is not a valid dataset; the message says why."""


@dataclass
class Dataset:
    kind: str
    name: str
    data: object                     # list of (x, y) points, or (x_digits, y_digits)
    comments: list = field(default_factory=list)

    @property
    def size(self):
        if self.kind == CLOSEST_PAIR:
            return len(self.data)
        return max(len(self.data[0].lstrip("-")), len(self.data[1].lstrip("-")))


def _split(text):
    """Comment lines and (line number, text) data lines.

    Reads lazily and stops once there are more data lines than any valid file
    can have, so a crafted file of millions of short lines is rejected early
    instead of being held in memory.
    """
    comments, data = [], []
    for lineno, raw in enumerate(io.StringIO(text), 1):
        line = raw.strip()
        if not line:
            continue
        if line.startswith("#"):
            comments.append(line[1:].strip())
            continue
        data.append((lineno, line))
        if len(data) > MAX_POINTS + 1:
            raise DatasetError(f"more than {MAX_POINTS + 1:,} data lines; the limit is "
                               f"{MAX_POINTS:,} points")
    return comments, data


def detect_kind(data_lines):
    # A point file always has two-number lines after its count; a file whose lines all
    # hold a single token can only be (an attempt at) an integer-multiplication file.
    if data_lines and all(len(line.split()) == 1 for _, line in data_lines) \
            and len(data_lines) != 1:
        first = data_lines[0][1]
        if len(data_lines) > 2 and _COUNT_RE.fullmatch(first) and int(first) == len(data_lines) - 1:
            return CLOSEST_PAIR   # "n" then n lines: a point file whose y values are missing
        return INTEGER_MULTIPLICATION
    return CLOSEST_PAIR


def parse_points(data_lines):
    if not data_lines:
        raise DatasetError("file has no data lines")
    lineno, first = data_lines[0]
    if len(data_lines) == 1:
        raise DatasetError(f"line {lineno}: only one data line. A point file needs the count "
                           f"n followed by n 'x y' lines; a multiplication file needs two "
                           f"integers on separate lines")
    if not _COUNT_RE.fullmatch(first):
        raise DatasetError(f"line {lineno}: expected the point count n, got {first[:40]!r}")
    n = int(first)
    if not 2 <= n <= MAX_POINTS:
        raise DatasetError(f"line {lineno}: n must be between 2 and {MAX_POINTS}, got {n}")
    if len(data_lines) - 1 != n:
        raise DatasetError(f"header says n = {n} but the file has {len(data_lines) - 1} point lines")
    points = []
    for lineno, line in data_lines[1:]:
        parts = line.replace(",", " ").split()
        if len(parts) != 2:
            raise DatasetError(f"line {lineno}: expected 'x y', got {line[:40]!r}")
        try:
            x, y = float(parts[0]), float(parts[1])
        except ValueError:
            raise DatasetError(f"line {lineno}: coordinates must be numbers, got {line[:40]!r}")
        if not (math.isfinite(x) and math.isfinite(y)):
            raise DatasetError(f"line {lineno}: coordinates must be finite numbers")
        for v in (x, y):
            if abs(v) > MAX_COORD or 0 < abs(v) < MIN_COORD:
                raise DatasetError(
                    f"line {lineno}: coordinate {v!r} is out of range; use 0 or a magnitude "
                    f"between {MIN_COORD:g} and {MAX_COORD:g}")
        points.append((x, y))
    return points


def normalize_integer(token):
    if not _INTEGER_RE.fullmatch(token):
        raise DatasetError(f"not a decimal integer: {token[:40]!r}")
    sign = "-" if token[0] == "-" else ""
    digits = token.lstrip("+-").lstrip("0") or "0"
    if len(digits) > MAX_DIGITS:
        raise DatasetError(f"integer has {len(digits)} digits; the limit is {MAX_DIGITS}")
    return "0" if digits == "0" else sign + digits


def parse_integers(data_lines):
    if len(data_lines) != 2:
        raise DatasetError(f"an integer-multiplication file needs exactly two integers, one "
                           f"per line; this file has {len(data_lines)}")
    out = []
    for lineno, line in data_lines:
        try:
            out.append(normalize_integer(line))
        except DatasetError as exc:
            raise DatasetError(f"line {lineno}: {exc}")
    return tuple(out)


_KIND_NAME = {CLOSEST_PAIR: "a closest-pair", INTEGER_MULTIPLICATION: "an integer-multiplication"}


def parse_dataset(text, name="<text>", expected_kind=None):
    comments, data = _split(text)
    kind = detect_kind(data)
    if expected_kind is not None and kind != expected_kind:
        raise DatasetError(f"this looks like {_KIND_NAME[kind]} file, not "
                           f"{_KIND_NAME[expected_kind]} file")
    parsed = parse_points(data) if kind == CLOSEST_PAIR else parse_integers(data)
    return Dataset(kind, name, parsed, comments)


def _looks_like_text(text):
    """Reject bytes that happened to decode (e.g. binary data starting with FF FE)."""
    sample = text[:100_000]
    if not sample:
        return True
    printable = sum(1 for ch in sample if ch.isprintable() or ch in "\r\n\t")
    return printable / len(sample) >= 0.95 and "\x00" not in sample


def read_dataset(path, expected_kind=None):
    size = os.path.getsize(path)
    if size > MAX_FILE_BYTES:
        raise DatasetError(f"file is {size / 2**20:.0f} MB; the limit is "
                           f"{MAX_FILE_BYTES // 2**20} MB")
    with open(path, "rb") as fh:
        raw = fh.read()
    # Windows Notepad saves "UTF-8" with a byte-order mark and "Unicode" as UTF-16
    encoding = "utf-16" if raw[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig"
    try:
        text = raw.decode(encoding)
    except UnicodeDecodeError:
        text = None
    if text is None or not _looks_like_text(text):
        raise DatasetError("not a text file (expected UTF-8 or UTF-16 text)")
    return parse_dataset(text, os.path.basename(path), expected_kind)


def _header(comments):
    return "".join(f"# {c}\n" for c in comments)


def write_points(path, points, comments=()):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(_header(comments))
        fh.write(f"{len(points)}\n")
        fh.writelines(f"{x:.4f} {y:.4f}\n" for x, y in points)


def write_integers(path, x, y, comments=()):
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(_header(comments))
        fh.write(f"{x}\n{y}\n")
