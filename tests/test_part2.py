"""Correctness checks for Part 2-3: closest pair, Karatsuba, dataset files."""
import math
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from part2 import closest_pair as cp  # noqa: E402
from part2 import dataset_io as io  # noqa: E402
from part2 import generate_datasets as gen  # noqa: E402
from part2 import karatsuba as ka  # noqa: E402


@pytest.fixture
def rng():
    return random.Random(302)


# ---- closest pair -----------------------------------------------------------
def _point_sets(rng):
    for n in range(2, 120):
        yield [(rng.uniform(-50, 50), rng.uniform(-50, 50)) for _ in range(n)]
        yield [(rng.randint(0, 6), rng.randint(0, 6)) for _ in range(n)]       # duplicates
        yield [(3.0, rng.uniform(0, 100)) for _ in range(n)]                  # one vertical line
        yield [(rng.uniform(0, 100), 7.0) for _ in range(n)]                  # one horizontal line


def test_closest_pair_matches_brute(rng):
    for pts in _point_sets(rng):
        res = cp.closest_pair(pts)
        d_bf, _, _ = cp.closest_pair_brute(pts)
        assert res.distance == d_bf
        assert res.i < res.j
        assert math.dist(pts[res.i], pts[res.j]) == pytest.approx(res.distance, abs=1e-12)


def test_closest_pair_trace_does_not_change_answer(rng):
    pts = [(rng.random(), rng.random()) for _ in range(500)]
    plain, traced = cp.closest_pair(pts), cp.closest_pair(pts, trace=True)
    assert (plain.d2, plain.i, plain.j) == (traced.d2, traced.i, traced.j)
    kinds = {e[0] for e in traced.events}
    assert kinds == {"split", "base", "strip", "compare", "merge"}
    assert traced.events[-1][0] == "merge" and traced.events[-1][4][0] == traced.d2


def test_closest_pair_is_n_log_n_in_distance_computations(rng):
    n = 20000
    res = cp.closest_pair([(rng.random(), rng.random()) for _ in range(n)])
    assert res.distance_computations < 8 * n * math.log2(n)
    assert res.max_depth <= math.ceil(math.log2(n))


def test_grid_check_detects_wrong_answers(rng):
    pts = [(rng.uniform(0, 1000), rng.uniform(0, 1000)) for _ in range(3000)]
    res = cp.closest_pair(pts)
    assert cp.no_pair_closer_than(pts, res.d2)
    assert not cp.no_pair_closer_than(pts, res.d2 * 1.000001)


def test_grid_check_survives_overflowing_cell_index():
    # d2 = 1e-300 stays positive, but x / sqrt(d2) = 1e450 overflows; must fall back, not crash.
    # closest_pair() itself now rejects such coordinates, so the verifier is called directly.
    pts = [(1e300, 0.0), (1e300, 1e-150), (-1e300, 5.0)]
    d2 = 1e-300
    assert cp.no_pair_closer_than(pts, d2)
    assert not cp.no_pair_closer_than(pts, d2 * 4)


@pytest.mark.parametrize("pts", [
    [(1e200, 0), (2e200, 0), (3e200, 5)],          # squared gaps overflow
    [(1e300, 0), (-1e300, 0), (5e299, 1)],         # every distance would be inf
    [(1e-200, 0), (2e-200, 0), (0, 1e-180)],        # squared gaps underflow to 0
])
def test_closest_pair_rejects_coordinates_outside_safe_range(pts):
    with pytest.raises(ValueError, match="supported range"):
        cp.closest_pair(pts)
    with pytest.raises(ValueError, match="supported range"):
        cp.closest_pair_brute(pts)


def test_closest_pair_at_range_edges_is_exact():
    pts = [(1e100, 0.0), (-1e100, 0.0), (0.0, 1e-100), (0.0, 0.0)]
    res = cp.closest_pair(pts)
    assert res.d2 == 1e-200 and {res.i, res.j} == {2, 3}


@pytest.mark.parametrize("bad", ["12_3", "--5", "+-5", "", "1e3"])
def test_multiply_rejects_malformed_integers(bad):
    with pytest.raises(ValueError, match="not a decimal integer"):
        ka.multiply(bad, "3")


@pytest.mark.parametrize("text,needle", [
    ("12345\n", "only one data line"),
    ("1\n2\n3\n", "exactly two integers"),
    ("123 456\n", "only one data line"),
    ("1_0\n" + "1 2\n" * 10, "expected the point count"),
    ("2\n1e200 0\n2e200 0\n", "out of range"),
])
def test_helpful_errors_for_easy_mistakes(text, needle):
    with pytest.raises(io.DatasetError, match=needle):
        io.parse_dataset(text)


def test_kind_mismatch_message():
    with pytest.raises(io.DatasetError, match="looks like an integer-multiplication file, "
                                              "not a closest-pair file"):
        io.parse_dataset("123\n456\n", expected_kind=io.CLOSEST_PAIR)


def test_millions_of_tiny_lines_rejected_early(tmp_path):
    path = tmp_path / "flood.txt"
    path.write_text("1\n" * (io.MAX_POINTS + 50), encoding="utf-8")
    with pytest.raises(io.DatasetError, match="data lines"):
        io.read_dataset(path)


def test_builtin_product_restores_digit_limit_under_threads():
    import threading
    before = sys.get_int_max_str_digits()
    big = "7" * 6000
    threads = [threading.Thread(target=ka.builtin_product, args=(big, big)) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sys.get_int_max_str_digits() == before


def test_closest_pair_rejects_tiny_input_and_big_trace():
    with pytest.raises(ValueError):
        cp.closest_pair([(0, 0)])
    with pytest.raises(ValueError):
        cp.closest_pair([(i, i) for i in range(cp.TRACE_LIMIT + 1)], trace=True)


# ---- Karatsuba --------------------------------------------------------------
@pytest.mark.parametrize("limb_digits,threshold", [(1, 1), (1, 4), (3, 2), (9, 1), (9, 32)])
def test_karatsuba_matches_python(rng, limb_digits, threshold):
    for _ in range(150):
        dx, dy = rng.randint(1, 300), rng.randint(1, 300)
        x = str(rng.randint(10 ** (dx - 1), 10**dx - 1))
        y = str(rng.randint(10 ** (dy - 1), 10**dy - 1))
        want = ka.builtin_product(x, y)
        for method in ("karatsuba", "schoolbook"):
            assert ka.multiply(x, y, method, limb_digits, threshold).product == want


@pytest.mark.parametrize("x,y", [("0", "123"), ("-0", "5"), ("-12", "12"), ("-7", "-8"),
                                 ("000123", "0010"), ("9" * 500, "9" * 500),
                                 ("1" + "0" * 999, "1" + "0" * 400)])
def test_karatsuba_edge_cases(x, y):
    want = ka.builtin_product(x, y)
    assert ka.multiply(x, y, limb_digits=1, threshold=1).product == want
    assert ka.multiply(x, y).product == want


def test_karatsuba_beats_schoolbook_in_limb_mults():
    x = "7" * 9000
    k, s = ka.multiply(x, x), ka.multiply(x, x, "schoolbook")
    n = 1000  # limbs
    assert s.stats.limb_mults == n * n
    assert k.stats.limb_mults < 0.25 * s.stats.limb_mults


def test_karatsuba_tree_records_the_identity():
    x, y = "12345678", "87654321"
    res = ka.multiply(x, y, limb_digits=1, threshold=1, trace_depth=10)
    root = res.tree
    assert len(root.children) == 3 and root.m == 4
    B = 10
    val = lambda limbs: int(ka.from_limbs(limbs, 1))  # noqa: E731
    assert val(root.z1) == val(root.x1) * val(root.y0) + val(root.x0) * val(root.y1)
    assert val(root.result) == int(x) * int(y)
    assert val(root.result) == (val(root.z2) * B ** (2 * root.m) + val(root.z1) * B**root.m
                                + val(root.z0))


def test_karatsuba_rejects_bad_parameters():
    with pytest.raises(ValueError):
        ka.multiply("1", "2", limb_digits=10)
    with pytest.raises(ValueError):
        ka.multiply("1", "2", threshold=0)
    with pytest.raises(ValueError):
        ka.multiply("1", "2", method="fft")


# ---- dataset files ----------------------------------------------------------
def test_points_round_trip(tmp_path, rng):
    pts = [(round(rng.uniform(-9, 9), 4), round(rng.uniform(-9, 9), 4)) for _ in range(300)]
    path = tmp_path / "p.txt"
    io.write_points(path, pts, ["hello"])
    ds = io.read_dataset(path)
    assert ds.kind == io.CLOSEST_PAIR and ds.data == pts and ds.comments == ["hello"]


def test_integers_round_trip(tmp_path):
    path = tmp_path / "m.txt"
    io.write_integers(path, "123" * 50, "9" * 101, ["c"])
    ds = io.read_dataset(path)
    assert ds.kind == io.INTEGER_MULTIPLICATION and ds.data == ("123" * 50, "9" * 101)


@pytest.mark.parametrize("text,needle", [
    ("", "no data"),
    ("3\n1 2\n3 4\n", "header says n = 3"),
    ("2\n1 2\n3\n", "expected 'x y'"),
    ("2\n1 2\nnan 4\n", "finite"),
    ("2\n1 2\na b\n", "numbers"),
    ("1\n1 2\n", "between 2"),
    ("12a\n34\n", "decimal integer"),
    ("2\n2\n3\n", "expected 'x y'"),
])
def test_malformed_files_are_rejected(text, needle):
    with pytest.raises(io.DatasetError, match=needle):
        io.parse_dataset(text)


def test_oversized_integer_rejected():
    with pytest.raises(io.DatasetError, match="limit"):
        io.parse_dataset("1" * (io.MAX_DIGITS + 1) + "\n5\n")


def test_wrong_kind_rejected():
    with pytest.raises(io.DatasetError, match="not a closest-pair file"):
        io.parse_dataset("123\n456\n", expected_kind=io.CLOSEST_PAIR)


@pytest.mark.parametrize("encoding,bom", [("utf-8", b"\xef\xbb\xbf"), ("utf-16", b"")])
def test_notepad_encodings_are_accepted(tmp_path, encoding, bom):
    # Notepad writes UTF-8 with a byte-order mark, and "Unicode" as UTF-16 (BOM included)
    path = tmp_path / "notepad.txt"
    path.write_bytes(bom + "3\r\n1 2\r\n3 4\r\n9 9\r\n".encode(encoding))
    ds = io.read_dataset(path)
    assert ds.kind == io.CLOSEST_PAIR and ds.data == [(1, 2), (3, 4), (9, 9)]


def test_binary_file_rejected(tmp_path):
    path = tmp_path / "b.txt"
    path.write_bytes(b"\xff\xfe\x00\x81" * 10)
    with pytest.raises(io.DatasetError, match="UTF-8"):
        io.read_dataset(path)


def test_shipped_datasets_are_valid_and_meet_the_spec():
    cp_files = sorted((ROOT / "datasets" / "closest_pair").glob("*.txt"))
    im_files = sorted((ROOT / "datasets" / "integer_multiplication").glob("*.txt"))
    assert len(cp_files) == 10 and len(im_files) == 10
    for path in cp_files + im_files:
        ds = io.read_dataset(path)
        assert ds.size > 100, path.name


def test_generation_is_reproducible():
    spec = gen.CP_SPECS[2]
    rng1, rng2 = random.Random(spec[4]), random.Random(spec[4])
    assert spec[5](rng1, 50) == spec[5](rng2, 50)
