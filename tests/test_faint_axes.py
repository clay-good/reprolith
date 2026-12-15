"""Axes drawn in light grey are located, and the thresholds that assumed black are scaled to them.

Demin et al. 2013 draw every panel's L in a grey about a third as dark as black, one pixel wide
and anti-aliased across three. The open-axes locator misses both lines by a hair, and the 0.8
tick threshold finds four of six y ticks and one of eight x ticks. The faint mode is a curator's
statement about the picture (`"axes": "open-faint"`), like inward ticks, so no committed reading
can move with it; its numbers are still measured off the image.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[1]


def _missing(*modules: str) -> bool:
    for module in modules:
        try:
            importlib.import_module(module)
        except ImportError:
            return True
    return False


def _digitizer():
    sys.path.insert(0, str(_REPO / "scripts"))
    try:
        return importlib.import_module("digitize_figure_panels")
    finally:
        sys.path.remove(str(_REPO / "scripts"))


def _faint_l(grey: float):
    """A one-pixel L at ``grey`` (0 black, 255 white), anti-aliased onto a row each side."""
    import numpy as np

    picture = np.full((300, 400, 3), 255.0)
    edge = 255.0 - (255.0 - grey) * 0.4
    picture[249, 40:380] = picture[251, 40:380] = edge
    picture[20:252, 40] = picture[20:252, 42] = edge
    picture[250, 40:380] = grey
    picture[20:252, 41] = grey
    # Ticks two pixels long below the x axis and left of the y axis, as light as the axes they hang
    # from: the length Demin's are, which is what leaves them under a black line's threshold.
    for x in range(80, 380, 50):
        picture[252:254, x] = grey
    for y in range(40, 250, 50):
        picture[y, 38:40] = grey
    return picture


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_a_grey_l_is_missed_by_the_black_locator_and_found_by_the_faint_one() -> None:
    import numpy as np

    digitizer = _digitizer()
    ink = digitizer._ink(_faint_l(170.0))
    with pytest.raises(ValueError, match="no axis pair found"):
        digitizer._open_axes(ink)
    top, bottom, left, right, x_dark, y_dark = digitizer._faint_open_axes(ink)
    assert bottom == pytest.approx(250.0, abs=0.01) and left == pytest.approx(41.0, abs=0.01)
    # The ends are where the lines stop, which the 0.5 threshold a black line uses could not
    # follow: this grey is a third of black.
    assert (top, right) == (20.0, 379.0)
    assert x_dark == pytest.approx((255 - 170) / 255, abs=0.01)
    assert y_dark == pytest.approx(x_dark, abs=0.01)
    # The ticks along each line clear the threshold once it is scaled by the line's darkness, and
    # not before.
    x_band = ink[251:255, 44:383].sum(axis=0)
    assert len(digitizer._runs(x_band, 0.8 * x_dark)) == 6
    assert len(digitizer._runs(x_band, 0.8)) == 0
    # Paper with nothing on it is refused rather than given a panel.
    with pytest.raises(ValueError, match="no faint axis pair found"):
        digitizer._faint_open_axes(digitizer._ink(np.full((300, 400, 3), 255.0)))


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_a_black_l_reads_the_same_darkness_as_black() -> None:
    """The scale is a measurement: on black axes it is one, which is what the other modes assume."""
    digitizer = _digitizer()
    *_, x_dark, y_dark = digitizer._faint_open_axes(digitizer._ink(_faint_l(0.0)))
    assert x_dark == pytest.approx(1.0) and y_dark == pytest.approx(1.0)
