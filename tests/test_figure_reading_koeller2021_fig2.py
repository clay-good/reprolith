"""Koeller et al. 2021's Figure 2G: a grey box whose left edge the curves cover, and one-row ticks.

Three properties of this panel stopped the digitizer, and each is pinned here:

* the boluses' rises are drawn up the box's left edge, which shows in 93 of its 140 rows, so the
  frame finder saw no left edge; ``"axes": "box-covered"`` measures it where the bottom edge starts;
* the x ticks are one row long with the labels four rows below the axis, so the default band read
  label strokes as ticks (11 marks for 8 labels); the manifest states a two-row band;
* the 50-minute tick falls between two pixel columns, half as dark in each, and neither half cleared
  the threshold; in this mode each column is summed with its neighbours.

The reading is committed and regenerates exactly. No claim is made on it yet.
"""

from __future__ import annotations

import importlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[1]
_FIGURE = _REPO / "datasets" / "figures" / "Koeller2021_figure2"
_MANIFEST = json.loads((_FIGURE / "manifest.json").read_text(encoding="utf-8"))


def _missing(*modules: str) -> bool:
    for module in modules:
        try:
            importlib.import_module(module)
        except ImportError:
            return True
    return False


pytestmark = pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")

_RUN: list[tuple[dict, dict]] = []


def _digitize() -> tuple[dict, dict]:
    if not _RUN:
        with tempfile.TemporaryDirectory() as scratch:
            copy = Path(scratch)
            for name in ("manifest.json", _MANIFEST["image"]):
                (copy / name).write_bytes((_FIGURE / name).read_bytes())
            done = subprocess.run(
                [sys.executable, str(_REPO / "scripts" / "digitize_figure_panels.py"),
                 str(copy / "manifest.json")],
                check=True, capture_output=True, text=True, encoding="utf-8",
            )
            reading = json.loads((copy / "fig2g.json").read_text(encoding="utf-8"))
        _RUN.append((reading, json.loads(done.stdout.splitlines()[0])))
    return _RUN[0]


def test_the_committed_reading_is_what_the_image_gives() -> None:
    reading, _ = _digitize()
    assert reading == json.loads((_FIGURE / "fig2g.json").read_text(encoding="utf-8"))


def test_the_covered_left_edge_is_found_where_the_bottom_edge_starts() -> None:
    _, report = _digitize()
    top, bottom, left, right = report["frame_px"]
    assert (top, bottom, left, right) == (8.0, 151.0, 24.0, 163.0)
    # A grey box: measured, not assumed black.
    assert 0.3 < report["axis_darkness"]["x"] < 0.5


def test_every_tick_is_found_including_the_one_split_across_two_columns() -> None:
    _, report = _digitize()
    x_ticks = report["x_ticks_px"]
    assert len(x_ticks) == len(_MANIFEST["panels"][0]["x_ticks"]) == 6
    # Evenly spaced to within a pixel, the 50-minute tick (between columns 123 and 124) included.
    gaps = [b - a for a, b in zip(x_ticks, x_ticks[1:])]
    assert max(gaps) - min(gaps) < 1.0
    assert 123.0 < x_ticks[4] < 124.0
    assert len(report["y_ticks_px"]) == 5


def test_a_four_row_band_reads_the_labels_as_ticks() -> None:
    """The stated band depth is what this figure needs, not a preference: the default fails."""
    manifest = json.loads(json.dumps(_MANIFEST))
    del manifest["defaults"]["tick_band_px"]
    with tempfile.TemporaryDirectory() as scratch:
        copy = Path(scratch)
        (copy / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
        (copy / _MANIFEST["image"]).write_bytes((_FIGURE / _MANIFEST["image"]).read_bytes())
        done = subprocess.run(
            [sys.executable, str(_REPO / "scripts" / "digitize_figure_panels.py"),
             str(copy / "manifest.json")],
            capture_output=True, text=True, encoding="utf-8",
        )
    assert done.returncode != 0
    assert "tick marks found in the image and 6 labels stated" in done.stderr


def test_the_red_line_reads_as_a_bolus_decay() -> None:
    """The red line's markers sit below it and their columns are skipped, so what is read is the
    line: from about 60 umol/l at 1.1 min, the first column clear of the box's edge, to near zero
    by 40."""
    reading, _ = _digitize()
    red = [s for s in reading["series"] if "red" in s["curve"]][0]["points"]
    assert red[0][0] == pytest.approx(1.08, abs=0.05)
    assert 55.0 < red[0][1] < 65.0
    late = sorted(y for x, y in red if x > 40.0)
    # Near zero, except where Meijer's 40-minute marker sits on the line: there the reading takes
    # it in, 1.9 umol/l at worst, 2.5% of the axis.
    assert late[len(late) // 2] < 0.5
    assert late[-1] < 2.0
