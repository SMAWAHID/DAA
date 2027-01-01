"""Smoke test: the GUI loads each kind of file, animates, and reports correct answers."""
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

tk = pytest.importorskip("tkinter")


@pytest.fixture(scope="module")
def app():
    from gui.app import App
    try:
        a = App()
    except tk.TclError as exc:
        pytest.skip(f"no display: {exc}")
    a.withdraw()
    yield a
    a.destroy()


def pump(app, cond, timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        app.update()
        if cond():
            return
        time.sleep(0.02)
    raise AssertionError("GUI did not reach the expected state in time")


def test_closest_pair_animation_runs_to_the_answer(app):
    path = ROOT / "datasets" / "closest_pair" / "cp_01.txt"
    app.open_path(str(path))
    v = app.cp_view
    pump(app, lambda: v.points is not None and len(v.points) == 128 and v.events)
    v.step_once()
    assert v.pos == 1
    v.finish()
    assert v.pos == len(v.events) and v.state["final"]
    pump(app, lambda: v.verify_var.get())
    assert v.verify_var.get().startswith("✔")


def test_multiplication_tree_and_check(app):
    path = ROOT / "datasets" / "integer_multiplication" / "im_02.txt"
    app.open_path(str(path))
    v = app.im_view
    pump(app, lambda: v.dataset is not None and v.dataset.name == "im_02.txt"
         and v.tree_result is not None and v.product)
    assert v.verify_var.get().startswith("✔")
    root = v.tree.get_children()[0]
    assert len(v.tree.get_children(root)) == 3
    x, y = v.dataset.data
    assert v.product == str(int(x) * int(y))


def test_benchmark_run_draws_charts_without_thread_errors(app, tmp_path, monkeypatch):
    # regression: charts were drawn on the worker thread and raced the Tk canvases
    from part2 import apply_algorithms as apply
    for name in ("RESULTS_DIR", "SOLUTIONS_DIR", "FIGURES_DIR"):
        monkeypatch.setattr(apply, name, str(tmp_path / name.lower()))
    errors = []
    monkeypatch.setattr(app, "report_callback_exception", lambda *exc: errors.append(exc))
    bv = app.bench_view
    bv.run_all()
    while bv.running:                     # redraw the embedded charts while the worker runs
        bv.figs[0][1].draw()
        pump(app, lambda: True)
    pump(app, lambda: not bv.running, timeout=180)
    assert not errors
    assert bv.status_var.get().startswith("Finished"), bv.status_var.get()
    assert len(list((tmp_path / "figures_dir").glob("*.png"))) == 3


def test_bad_file_is_reported_not_crashing(app, tmp_path, monkeypatch):
    bad = tmp_path / "bad.txt"
    bad.write_text("5\n1 2\n", encoding="utf-8")
    shown = []
    monkeypatch.setattr("gui.app.messagebox.showerror", lambda *a: shown.append(a))
    app.open_path(str(bad))
    pump(app, lambda: shown)
    assert "header says n = 5" in shown[0][1]
