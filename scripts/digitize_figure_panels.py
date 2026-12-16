"""Read the curves off a published figure's panels: a curator's plot digitizer, not Reprolith's.

Reprolith reads no pixels (`docs/figure-values.md`): a reading is a curator's act, and what the
package handles is whether that reading can be trusted and how it is put on a run's grid. This
script is the curator's side of that line, kept in the repository so the reading it produced can
be re-derived from the published image rather than taken on trust. Nothing under `python/` imports
it, and its output goes through exactly the reader and checks a WebPlotDigitizer file does.

What it reads and what it does not:

* **The calibration comes from the picture.** Each panel's frame and tick marks are located in the
  image, to a fraction of a pixel, and the pixel-to-value map is a least-squares line through the
  ticks. A tick count that disagrees with the labels, or ticks that are not evenly spaced, stop the
  reading — that is a mis-calibration, the failure that produces values ordered, smooth, plausible
  and off by a constant factor.
* **A panel with no box is located by its two axes** (``"axes": "open"``): the y axis is the
  leftmost column inked down most of the crop, the x axis the lowest row inked across it, and the
  panel's top and right are where those two lines end. Still a measurement, not a rectangle a
  curator states. Ticks drawn into the panel (``"ticks": "inside"``) are scanned for there, and
  each is painted out where it was found before the trace, since its fringe is colour a line
  would otherwise be given; the report says what went with them. Axes drawn in light grey rather
  than black (``"axes": "open-faint"``) are found the same way on a profile summed across a line's
  three-pixel width, and every threshold that assumed black ink — following each line to its end,
  finding the ticks along it — is scaled by that line's own measured darkness, which the report
  states.
  Vertical gridlines drawn at the x ticks (``"gridlines": "at x ticks"``) are painted out where the
  tick scan found them, so a dull line cannot take the gridline's grey for its own edge.
* **The tick labels do not.** Which number is written under each tick is read by eye and stated in
  the manifest, as it would be typed into any plot digitizer. That is the one human step.
* **Each curve is read by its colour**, column by column: every pixel whose colour is the line's
  colour laid over the white background (anti-aliased edges included) is weighed by how much of the
  line it holds, and the column's value is the weighted centre. Each pixel goes only to the colour
  it fits best. Where a line is wholly or partly under one drawn after it and both strokes are
  thin, they coincide to within a stroke width and share a position; where the covering stroke is
  steep the column is skipped and the reading interpolates across it. The printed report counts
  the columns of each kind.
* **Where every line starts**, for a panel the manifest says has a common origin: its value is
  measured from the first inked column, and it is placed on the tick the manifest names only if
  that ink is within two pixels of it.

Usage::

    python scripts/digitize_figure_panels.py datasets/figures/Zake2021_figure5/manifest.json

It rewrites the readings the manifest names, beside the manifest. Needs Pillow and numpy, neither
of which the package depends on.
"""

from __future__ import annotations

import argparse
import io
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

# Imported under its own name: it decodes image bytes, and `open` is what the repository's text
# encoding guard reads as a text file opened at the machine's encoding.
from PIL.Image import open as decode_image

#: Ink darker than this, with little colour, is the frame and its ticks.
_DARK = 0.35
#: A frame line crosses most of its panel; text and ticks do not.
_FRAME_SHARE = 0.6
#: How far a tick may sit from an even spacing, as a share of one step. Shared by both
#: calibrations: see :func:`_calibrate` for why it is a share and not a count of pixels.
_TICK_RESIDUAL_SHARE = 0.03
#: How much of the line's colour a pixel must hold to count as part of the line.
_MIN_COVERAGE = 0.2
#: How far a pixel may sit from "the line's colour over white" and still be that line. A faint
#: edge pixel of one line can sit within 45 of another line's colour at a fifth of its strength —
#: the blue line's edge read as green, a 5% spike at a single column — so every pixel is also given
#: only to the line it fits best.
_MAX_COLOUR_RESIDUAL = 25.0


def _hex(colour: str) -> np.ndarray:
    colour = colour.lstrip("#")
    return np.array([int(colour[i:i + 2], 16) for i in (0, 2, 4)], dtype=float)


def _runs(profile: np.ndarray, threshold: float) -> list[float]:
    """The weighted centres of each run of ``profile`` above ``threshold``."""
    centres: list[float] = []
    start = None
    for i, value in enumerate(list(profile) + [0.0]):
        if value > threshold and start is None:
            start = i
        elif value <= threshold and start is not None:
            idx = np.arange(start, i)
            weights = profile[start:i]
            centres.append(float((idx * weights).sum() / weights.sum()))
            start = None
    return centres


def _ink(rgb: np.ndarray) -> np.ndarray:
    """How dark and colourless each pixel is: 1 for black, 0 for white or any coloured line."""
    grey = rgb.mean(axis=2)
    colourless = (rgb.max(axis=2) - rgb.min(axis=2)) < 40
    return np.where(colourless, (255.0 - grey) / 255.0, 0.0)


def _frame(ink: np.ndarray) -> tuple[float, float, float, float]:
    """(top, bottom, left, right) of the panel's frame, in crop pixels."""
    height, width = ink.shape
    rows = _runs(ink.sum(axis=1), _FRAME_SHARE * width * 0.5)
    cols = _runs(ink.sum(axis=0), _FRAME_SHARE * height * 0.5)
    if len(rows) < 2 or len(cols) < 2:
        raise ValueError(f"no frame found: rows {rows}, columns {cols}")
    return rows[0], rows[-1], cols[0], cols[-1]


#: How far along an open axis's line a gap may run before the line is taken to have ended: an
#: inward tick or the stroke of a curve crossing the axis can lighten a pixel or two of it.
_AXIS_GAP_PX = 2


def _line_end(profile: np.ndarray, start: int, step: int) -> int:
    """The last index of the inked run in ``profile`` from ``start`` towards ``step``."""
    end, gap, i = start, 0, start
    while 0 <= i + step < profile.size and gap <= _AXIS_GAP_PX:
        i += step
        if profile[i] > 0.5:
            end, gap = i, 0
        else:
            gap += 1
    return end


def _open_axes(ink: np.ndarray) -> tuple[float, float, float, float]:
    """(top, bottom, left, right) of a panel drawn with two axis lines and no box.

    Many figures draw only a y axis and an x axis — an L, not a closed frame — and :func:`_frame`
    rightly finds no frame there: it needs two long lines each way. Here the panel is located from
    the one pair that is drawn, and it is still *measured* rather than stated: the y axis is the
    leftmost column inked down most of the crop and the x axis the lowest row inked across most of
    it, each to a fraction of a pixel, and the panel's top and right are where those two lines end.
    Those ends are where a plotting program stops an axis, which is its range; the ticks the
    calibration then finds along each line are what says what that range is worth.
    """
    height, width = ink.shape
    rows = _runs(ink.sum(axis=1), _FRAME_SHARE * width * 0.5)
    cols = _runs(ink.sum(axis=0), _FRAME_SHARE * height * 0.5)
    if not rows or not cols:
        raise ValueError(f"no axis pair found: rows {rows}, columns {cols}")
    bottom, left = rows[-1], cols[0]
    # Along each line, the darkest of the rows (or columns) it is drawn in, so a line two or three
    # pixels thick that anti-aliases onto its neighbours is followed as one.
    near_x = slice(max(int(round(bottom)) - 1, 0), int(round(bottom)) + 2)
    near_y = slice(max(int(round(left)) - 1, 0), int(round(left)) + 2)
    along_x = ink[near_x, :].max(axis=0)
    along_y = ink[:, near_y].max(axis=1)
    top = float(_line_end(along_y, int(round(bottom)), -1))
    right = float(_line_end(along_x, int(round(left)), +1))
    if bottom - top < _FRAME_SHARE * height * 0.5 or right - left < _FRAME_SHARE * width * 0.5:
        raise ValueError(
            f"the axis lines found do not meet: y axis rows {top:g}-{bottom:g}, "
            f"x axis columns {left:g}-{right:g}"
        )
    return top, bottom, left, right


def _faint_open_axes(ink: np.ndarray) -> tuple[float, float, float, float, float, float]:
    """:func:`_open_axes` for axes drawn in light grey, and how dark each line measured.

    Some plotting programs draw their axes in a grey a third as dark as black, one pixel wide and
    anti-aliased across three. Neither line then clears the share of the crop a black line would,
    though both are plainly there: on Demin et al. 2013's Figure 3 the x axis peaks at 78 against a
    threshold of 87 and the y axis at 65.9 against 66. Summing each profile across three adjacent
    rows (or columns) gathers the line back into one, and its darkness — the median, along the
    line, of the darkest of the three — is what every later threshold is scaled by: following the
    line to its end at half of it, and the ticks along it at the same 0.8 a black line uses times
    it. Returns ``(top, bottom, left, right, x_darkness, y_darkness)``.
    """
    height, width = ink.shape
    across = np.ones(3)
    rows = _runs(np.convolve(ink.sum(axis=1), across, "same"), _FRAME_SHARE * width * 0.5)
    cols = _runs(np.convolve(ink.sum(axis=0), across, "same"), _FRAME_SHARE * height * 0.5)
    if not rows or not cols:
        raise ValueError(f"no faint axis pair found: rows {rows}, columns {cols}")
    bottom, left = rows[-1], cols[0]
    near_x = slice(max(int(round(bottom)) - 1, 0), int(round(bottom)) + 2)
    near_y = slice(max(int(round(left)) - 1, 0), int(round(left)) + 2)
    along_x = ink[near_x, :].max(axis=0)
    along_y = ink[:, near_y].max(axis=1)
    # Measured over the half of each line nearest the corner, which every L draws: the far half is
    # what is being looked for, so it cannot be what the threshold is taken from.
    x_dark = float(np.median(along_x[int(left) + 2: int(left) + 2 + width // 2]))
    y_dark = float(np.median(along_y[max(int(bottom) - 2 - height // 2, 0): int(bottom) - 2]))
    if min(x_dark, y_dark) <= 0.05:
        raise ValueError(f"the faint axes measured no darker than the paper: {x_dark:.2f}, {y_dark:.2f}")
    top = float(_line_end(along_y / y_dark, int(round(bottom)), -1))
    right = float(_line_end(along_x / x_dark, int(round(left)), +1))
    if bottom - top < _FRAME_SHARE * height * 0.5 or right - left < _FRAME_SHARE * width * 0.5:
        raise ValueError(
            f"the faint axis lines found do not meet: y axis rows {top:g}-{bottom:g}, "
            f"x axis columns {left:g}-{right:g}"
        )
    return top, bottom, left, right, x_dark, y_dark


def _covered_box(ink: np.ndarray) -> tuple[float, float, float, float, float, float]:
    """:func:`_frame` for a box whose left edge the curves are drawn over, and how dark it is.

    A figure whose lines all start with a bolus draws each one's rise up the box's left edge, and
    the coloured strokes hide the grey line under them: on Koeller et al. 2021's Figure 2G that
    edge is inked down 93 of its 140 rows, short of the share a frame edge must clear, so
    :func:`_frame` finds the top, the bottom and the right edge and no left one. The bottom edge is
    not covered, and it starts where the box's corner is, so the left edge is measured there: the
    first column of the bottom edge's run, followed outward from its middle at half its darkness.
    The box's darkness is measured along its uncovered edges — the bottom for the x ticks, the
    right for the y ticks — the same median of the darkest of three that
    :func:`_faint_open_axes` takes. Returns ``(top, bottom, left, right, x_dark, y_dark)``.
    """
    height, width = ink.shape
    # The rows and the right edge as :func:`_frame` finds them, one pixel wide: summed across three
    # as :func:`_faint_open_axes` does, the legend's and the tick labels' text rows clear the
    # threshold too, and the bottom edge is no longer the last run.
    rows = _runs(ink.sum(axis=1), _FRAME_SHARE * width * 0.5)
    cols = _runs(ink.sum(axis=0), _FRAME_SHARE * height * 0.5)
    if len(rows) < 2 or not cols:
        raise ValueError(f"no covered box found: rows {rows}, columns {cols}")
    top, bottom, right = rows[0], rows[-1], cols[-1]
    near_x = slice(max(int(round(bottom)) - 1, 0), int(round(bottom)) + 2)
    near_r = slice(max(int(round(right)) - 1, 0), int(round(right)) + 2)
    along_x = ink[near_x, :].max(axis=0)
    along_r = ink[:, near_r].max(axis=1)
    # The right half of the bottom edge is box, whatever the left half is: the edge is measured
    # there and followed left from its middle.
    middle = int(right) // 2
    x_dark = float(np.median(along_x[middle: int(right) - 2]))
    y_dark = float(np.median(along_r[int(top) + 2: int(bottom) - 2]))
    if min(x_dark, y_dark) <= 0.05:
        raise ValueError(f"the box measured no darker than the paper: {x_dark:.2f}, {y_dark:.2f}")
    left = float(_line_end(along_x / x_dark, middle, -1))
    if right - left < _FRAME_SHARE * width * 0.5:
        raise ValueError(f"the box's bottom edge runs only from column {left:g} to {right:g}")
    return top, bottom, left, right, x_dark, y_dark


def _covered_open_axes(ink: np.ndarray) -> tuple[float, float, float, float, float, float, int]:
    """:func:`_open_axes` for a y axis the curves are drawn over, and where it shows.

    A figure whose every line starts at time zero draws each one's opening rise straight up the y
    axis, and the coloured strokes hide the grey line under them: on Dwivedi et al. 2014's Figure
    2d it is visible only as a stub above the tallest curve, 14 rows of a 226-row axis, so no
    column of the crop is inked down most of it and :func:`_open_axes` finds no y axis at all. The
    x axis is uncovered, and the corner is measured from it: the y axis is the column where the x
    axis line ends on the left, and the panel's top is where the stub starts in that column.
    Returns ``(top, bottom, left, right, x_darkness, y_darkness, stub_end)``: the stub's darkness
    scales the y tick threshold, and ``stub_end`` is the last row of it, below which the column is
    the curves' and not the axis's.
    """
    height, width = ink.shape
    rows = _runs(ink.sum(axis=1), _FRAME_SHARE * width * 0.5)
    if not rows:
        raise ValueError(f"no x axis found: rows {rows}")
    bottom = rows[-1]
    near_x = slice(max(int(round(bottom)) - 1, 0), int(round(bottom)) + 2)
    along_x = ink[near_x, :].max(axis=0)
    middle = int(np.argmax(along_x[width // 4: 3 * width // 4])) + width // 4
    left, right = _line_end(along_x, middle, -1), _line_end(along_x, middle, +1)
    if right - left < _FRAME_SHARE * width * 0.5:
        raise ValueError(f"the x axis found is too short: columns {left}-{right}")
    column = ink[:, max(left - 1, 0): left + 2].max(axis=1)
    inked = np.nonzero(column[: int(bottom)] > 0.5)[0]
    if inked.size == 0:
        raise ValueError(f"no y axis shows above the curves in column {left}")
    top = int(inked[0])
    stub_end = _line_end(column, top, +1)
    x_dark = float(np.median(along_x[left: right + 1]))
    y_dark = float(np.median(column[top: stub_end + 1]))
    return float(top), float(bottom), float(left), float(right), x_dark, y_dark, int(stub_end)


def _calibrate(ticks: list[float], labels: list[float], axis: str) -> tuple[float, float]:
    """Least-squares value = a + b * pixel through the ticks, refusing an uneven or miscounted set.

    Evenness is bounded as a **share of one tick step**, which is the rule the grey-tick
    calibration below has always used and the reason it gives: a figure re-rendered or scaled from
    the size it was drawn at carries the original's whole-pixel tick positions, a pixel or two
    either way, and an absolute bound in pixels calls that a mis-calibration on a wide axis while
    letting a genuinely crooked narrow one through. The two calibrations held one measurement to
    two different rules until 2026-11-24; they hold it to the same one now, and the number lives
    in one place.
    """
    if len(ticks) != len(labels):
        raise ValueError(
            f"{axis}: {len(ticks)} tick marks found in the image and {len(labels)} labels stated"
        )
    pixels, values = np.array(ticks), np.array(labels, dtype=float)
    slope, intercept = np.polyfit(pixels, values, 1)
    residual_px = np.abs((intercept + slope * pixels - values) / slope).max()
    spacing = float(np.median(np.diff(np.sort(pixels)))) if len(pixels) > 1 else 0.0
    if spacing <= 0.0 or residual_px > _TICK_RESIDUAL_SHARE * spacing:
        raise ValueError(
            f"{axis}: ticks are {residual_px:.2f} px from evenly spaced, "
            f"{residual_px / spacing:.1%} of a step" if spacing > 0.0
            else f"{axis}: the ticks found share one position, so they state no scale"
        )
    return float(intercept), float(slope)


def _coverage(rgb: np.ndarray, colours: list[str]) -> dict[str, np.ndarray]:
    """How much of each line colour every pixel holds, given only to the colour it fits best.

    A pixel is a line's colour laid over white at some strength; the strength is the least-squares
    share of the line's ink, and the residual is how far the pixel sits from that. A pixel that is
    no line's colour within the tolerance belongs to none of them.
    """
    ink = 255.0 - rgb
    shares, residuals = [], []
    for colour in colours:
        full = 255.0 - _hex(colour)
        share = (ink @ full) / float(full @ full)
        shares.append(share)
        residuals.append(np.abs(ink - share[..., None] * full).max(axis=2))
    best = np.argmin(np.stack(residuals), axis=0)
    return {
        colour: np.where(
            (best == index) & (shares[index] >= _MIN_COVERAGE)
            & (residuals[index] <= _MAX_COLOUR_RESIDUAL),
            shares[index], 0.0,
        )
        for index, colour in enumerate(colours)
    }


#: Two strokes this close are touching, and the one drawn later may be covering part of the other.
_TOUCHING_PX = 2
#: Rows of a stroke's lower end that hold its centre: a line here is about three pixels wide.
_ORIGIN_STROKE_PX = 2
#: How far the first column of ink may sit from the tick the lines are said to start at.
_ORIGIN_REACH_PX = 2.0
#: A column inked over this share of the panel's height is the frame rather than a line. A steep
#: opening rise is the closest a line comes: on the figures here it reaches 83% of the height,
#: while a frame edge reaches 95% and over.
_FRAME_COLUMN_SHARE = 0.9
#: A stroke no taller than this in one column is a flat stretch of line, a few pixels wide; a
#: taller one is a steep stretch, and a line hidden under it could be anywhere along it.
_THIN_PX = 6


#: A stroke taller than this in one column is the line drawn straight up or down — a dose, a
#: bolus, an event — rather than a steep stretch of it: three flat stroke widths.
_STROKE_PX = 3 * _THIN_PX


def _stroke(own: np.ndarray, over: np.ndarray) -> tuple[int, int] | None:
    """The first and last row of a vertical stroke this line draws in one column, if it draws one.

    A line that jumps inside one column of the picture — an instantaneous dose — is a stroke from
    the value before the jump to the value after it, and the picture says the curve passes through
    every value in between during that column's slice of time. A single centre is half the jump,
    and skipping the column hands it to an interpolation the picture does not show; the extent is
    what is drawn. Where a line drawn later covers part of the stroke, the hidden part could be
    anywhere under the covering ink, so the stroke runs over the covering ink it touches.
    """
    mine = np.nonzero(own)[0]
    if mine.size == 0:
        return None
    inked = np.nonzero((own + over) > 0)[0]
    # Runs of inked rows, bridging gaps no wider than two strokes touch across.
    runs, start = [], inked[0]
    for previous, row in zip(inked, inked[1:]):
        if row - previous > _TOUCHING_PX + 1:
            runs.append((start, previous))
            start = row
    runs.append((start, inked[-1]))
    held = [(a, b) for a, b in runs if ((mine >= a) & (mine <= b)).any()]
    first, last = min(a for a, _ in held), max(b for _, b in held)
    if last - first + 1 <= _STROKE_PX:
        return None
    return int(first), int(last)


def _stroke_spread(strokes: list[list[list[float]]], column: float) -> float:
    """How far apart, in x, two lines draw the jumps nearest each other: the picture's own measure
    of where a vertical stroke is.

    Two lines dosed at one time are drawn jumping at one place only to the pixel the plotting
    program rounded each to, and on Dwivedi et al. 2014's Figure 4c the 500 mg line jumps two
    columns after the 200 mg line at week 8 and in the same column at weeks 0 and 4. Each line's
    run of stroke columns is a jump; each jump is paired with the nearest jump of every other line,
    and the widest pairing gap is how precisely this picture places a jump. A pairing further
    than four columns is two different events, not one drawn twice, and is not counted. With one
    line there is nothing to compare, and the caller's floor of one column stands.
    """
    starts = []
    for line in strokes:
        jumps: list[float] = []
        previous_end = 0.0
        for x_lo, x_hi, _, _ in line:
            if not jumps or x_lo - previous_end > column / 2:
                jumps.append(x_lo)
            previous_end = x_hi
        starts.append(jumps)
    spread = 0.0
    for i, mine in enumerate(starts):
        for other in starts[i + 1:]:
            for x in mine:
                if other:
                    gap = min(abs(x - y) for y in other)
                    if gap <= 4 * column:
                        spread = max(spread, gap)
    return spread


def _centre(rows: np.ndarray, weights: np.ndarray) -> float:
    return float((rows * weights).sum() / weights.sum())


def _extent(weights: np.ndarray) -> int:
    filled = np.nonzero(weights)[0]
    return int(filled.max() - filled.min() + 1)


def _column(
    rows: np.ndarray, own: np.ndarray, over: np.ndarray, last: float | None
) -> tuple[float | None, str]:
    """Where one line crosses one column: from its own pixels, shared with a line over it, or not.

    A line wholly or partly under a line drawn after it still has a position, and the two strokes
    coincide there to within a stroke width — but only where both are flat. On a steep stretch the
    covering stroke is tall, the hidden line could be anywhere along it, and the column is skipped
    rather than given a value the picture does not show; the reading interpolates across it.
    """
    near = np.zeros_like(over)
    if own.sum() >= 0.5:
        centre = _centre(rows, own)
        mine = np.nonzero(own)[0]
        touching = np.nonzero(over)[0]
        if touching.size == 0 or np.abs(touching[:, None] - mine[None, :]).min() > _TOUCHING_PX:
            return centre, "own"
        window = np.abs(rows - centre) <= _THIN_PX
    elif last is not None:
        window = np.abs(rows - last) <= _THIN_PX
    else:
        window = np.ones_like(over, dtype=bool)
    near[window] = over[window]
    if near.sum() < 0.5:
        return None, "skipped"
    shared = own + near
    if _extent(near) > _THIN_PX or _extent(shared) > _THIN_PX + 2:
        return None, "skipped"
    return _centre(rows, shared), "shared"


def _stroke_width(coverage: dict[str, np.ndarray]) -> float:
    """The median vertical extent of a line's own ink, in pixels, across this panel.

    What it is for: an allowance stated in pixels is really an allowance in *stroke widths*, and
    the two stop agreeing the moment a figure is drawn at a different weight. Taken over every
    column of every colour, so a panel is measured by its own lines.
    """
    extents: list[int] = []
    for share in coverage.values():
        for column in range(share.shape[1]):
            own = share[:, column]
            if own.sum() >= 0.5:
                extents.append(_extent(own))
    if not extents:
        return 1.0
    extents.sort()
    return float(extents[len(extents) // 2])


def _origin(rows: np.ndarray, area: np.ndarray) -> tuple[int, float]:
    """(column, row) of the point every line in the panel starts from.

    Only for a panel the manifest says has one (``common_origin``): curves that begin at the same
    value — a single dose into a body holding none — leave from a single stroke. It is measured, not
    assumed to be zero: the first column holding line ink, and the centre of the lower end of the
    stroke in it, which is where the lines' common start is drawn. Ink of any colour counts here,
    because where every line is drawn over the others the pixels are a blend that fits none of
    them; inside the frame there is nothing but lines on white.
    """
    ink = (255.0 - area.min(axis=2)) / 255.0
    ink = np.where(ink >= 0.1, ink, 0.0)
    # A column inked down most of the panel is the frame, not a line. Its own anti-aliased edge
    # survives inside the plotting area whenever the frame is drawn thicker than the pixel and a
    # half the crop allows for, and the origin was then measured from it: on Benson et al. 2014
    # the first three columns of the area carry five hundred dark pixels each — out of five
    # hundred and thirty-one rows — and the origin came out twenty-one pixels from the tick the
    # curves visibly leave. Nothing else here is changed by this: a line's column is inked over a
    # stroke's width and a steep rise's over part of the range, never over nearly all of it.
    rows_count = ink.shape[0]
    inked = [
        column for column in range(ink.shape[1])
        if ink[:, column].sum() >= 0.5
        and int((ink[:, column] > 0).sum()) < _FRAME_COLUMN_SHARE * rows_count
    ]
    if not inked:
        raise ValueError(
            "every inked column in the plotting area runs its full height, so there is no line "
            "here to take a common origin from"
        )
    first = int(inked[0])
    column = ink[:, first]
    lowest = int(np.nonzero(column)[0].max())
    # The opening rise is nearly vertical, so that column holds a tall stroke; the start is its
    # lower end, about a stroke's half-width above its lowest inked pixel.
    stroke = np.where(np.arange(column.size) >= lowest - _ORIGIN_STROKE_PX, column, 0.0)
    return first, _centre(rows, stroke)


def _blank_regions(
    area: np.ndarray, regions: Any, *, origin: tuple[int, int], colours: list[str]
) -> list[dict[str, Any]]:
    """Paint ``regions`` white in ``area``, and report what each one removed.

    ``regions`` are ``[x0, y0, x1, y1]`` rectangles in *crop* pixels, which is what a curator reads
    off the image. A rectangle entirely outside the plotting area is refused rather than ignored:
    it means the curator measured it against something other than this panel, and a blank that
    silently does nothing is worse than no blank at all.
    """
    r_lo, c_lo = origin
    removed: list[dict[str, Any]] = []
    for x0, y0, x1, y1 in regions:
        rows = slice(max(int(y0) - r_lo, 0), max(int(y1) - r_lo, 0))
        cols = slice(max(int(x0) - c_lo, 0), max(int(x1) - c_lo, 0))
        patch = area[rows, cols]
        if patch.size == 0:
            raise ValueError(
                f"the blank region [{x0}, {y0}, {x1}, {y1}] covers none of the plotting area "
                f"(rows {r_lo}+, columns {c_lo}+): it is measured against a different picture"
            )
        counts = {
            colour: int((share > _MIN_COVERAGE).sum())
            for colour, share in _coverage(patch, colours).items()
        }
        area[rows, cols] = 255.0
        removed.append({"region": [int(x0), int(y0), int(x1), int(y1)], "pixels": counts})
    return removed


def read_panel(image: np.ndarray, panel: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """One panel's reading in the repository's digitization format, and what it cost to take."""
    x0, y0, x1, y1 = panel["crop"]
    crop = image[y0:y1, x0:x1].astype(float)
    ink = _ink(crop)
    open_axes = panel.get("axes") in ("open", "open-faint", "open-covered")
    # How dark each axis line is, as a share of black: every tick threshold below is scaled by it.
    x_dark = y_dark = 1.0
    covered = panel.get("axes") == "open-covered"
    if panel.get("axes") == "open-faint":
        top, bottom, left, right, x_dark, y_dark = _faint_open_axes(ink)
    elif panel.get("axes") == "box-covered":
        top, bottom, left, right, x_dark, y_dark = _covered_box(ink)
    elif covered:
        top, bottom, left, right, x_dark, y_dark, stub_end = _covered_open_axes(ink)
    elif open_axes:
        top, bottom, left, right = _open_axes(ink)
    else:
        top, bottom, left, right = _frame(ink)
    # Which way each axis's ticks are drawn: one word for both, or {"x": ..., "y": ...} for a
    # figure that draws them differently — Dwivedi et al. 2014's Figure 4c puts its x ticks inside
    # the panel and its y ticks outside it.
    drawn_ticks = panel.get("ticks", "outside")
    x_inside, y_inside = (
        (drawn_ticks.get(axis, "outside") == "inside" for axis in ("x", "y"))
        if isinstance(drawn_ticks, dict) else (drawn_ticks == "inside",) * 2
    )
    inside = x_inside or y_inside

    # Ticks sit just outside the frame — left of it for y, below it for x — or, when the manifest
    # says the figure draws them inward, just inside it. An open axis ends at its last tick, so
    # its scan runs past the line's top and right ends; a frame's corners are the frame, so its
    # scan stops short of them. Each scan stops short of the *other* axis's line, which would
    # otherwise read as one long tick in the band.
    if open_axes:
        y_lo, y_hi = int(round(top)) - 3, int(round(bottom)) - 3
        x_lo, x_hi = int(round(left)) + 3, int(round(right)) + 4
    else:
        y_lo, y_hi = int(round(top)) + 2, int(round(bottom)) - 1
        x_lo, x_hi = int(round(left)) + 2, int(round(right)) - 1
    # An inward band starts a pixel further from the line than an outward one ends: on the inside
    # it lies against the axis line's own anti-aliased edge, which is grey ink the whole length of
    # the axis, and JPEG ringing where a coloured line crosses the axis lifts that edge over the
    # threshold — on Dwivedi et al. 2014 it read as a tick at row 117, between two real ones.
    if y_inside:
        y_band = slice(int(left) + 3, int(left) + 7)
    elif y_dark < 1.0:
        # A faint axis is one pixel wide, and its outward ticks end at different distances from
        # it: within a pixel of its centre on Demin et al. 2013, two pixels short on Dwivedi et
        # al. 2014's Figure 4c, whose seven fall one column outside a four-column band. Five
        # columns ending at the line find every tick on both.
        y_band = slice(int(left) - 5, int(left))
    else:
        y_band = slice(int(left) - 4, int(left))
    if covered:
        # Under the curves the axis column is coloured ink, which counts as none, so a tick drawn
        # over it is the darkest thing there and the band takes the column in. Along the visible
        # stub the column is the axis itself, a run a tick would only merge into, so the scan
        # starts below it.
        y_band = slice(int(left), int(left) + 4) if y_inside else slice(int(left) - 4, int(left) + 1)
        y_lo = stub_end + 1
    y_profile = ink[y_lo:y_hi, y_band].sum(axis=1)
    row = int(round(bottom))
    if x_inside and x_dark < 1.0:
        # A grey axis is one pixel anti-aliased across three, so an inward tick starts on the row
        # beside its edge rather than two rows in; that edge row is in the band, and is taken off
        # with the band's median below. On Dwivedi et al. 2014's Figure 2d the ticks are rows
        # 246-247 over an axis at 248-250, and the black band, 243-246, saw half of one.
        x_band = slice(row - 4, row)
    else:
        # Outward ticks four rows deep unless the manifest states otherwise: on Koeller et al.
        # 2021's Figure 2G they are one row long and the labels start four rows below the axis,
        # so a four-row band reads the labels' tops as eleven ticks for eight labels.
        depth = int(panel.get("tick_band_px", 4))
        x_band = slice(row - 6, row - 2) if x_inside else slice(row + 1, row + 1 + depth)
    x_profile = ink[x_band, x_lo:x_hi].sum(axis=0)
    if x_dark < 1.0 or y_dark < 1.0:
        # A faint axis is anti-aliased across three pixels, so the band's first row lies on its
        # edge — grey the whole length of the line, which on Demin et al. 2013 adds 0.21 to every
        # column against a scaled threshold of 0.235, and JPEG noise at column 258 read as a tick.
        # A tick is what stands above that edge, so the edge is measured as the band's median and
        # taken off before the threshold is applied.
        y_profile = y_profile - np.median(y_profile)
        x_profile = x_profile - np.median(x_profile)
    if panel.get("axes") == "box-covered":
        # A one-pixel tick that falls between two columns is drawn half as dark in each: on Koeller
        # et al. 2021's Figure 2G the 50-minute tick reads grey 182 and 186 in columns 123 and 124,
        # where the other ticks read 149-155 in one, and neither half clears the threshold. Summing
        # each position with its neighbours gathers a split tick back into one and leaves a whole
        # one's centre where it was, since its neighbours add the same on both sides.
        y_profile = np.convolve(y_profile, np.ones(3), "same")
        x_profile = np.convolve(x_profile, np.ones(3), "same")
    y_ticks = [y_lo + c for c in _runs(y_profile, 0.8 * y_dark)]
    x_ticks = [x_lo + c for c in _runs(x_profile, 0.8 * x_dark)]
    xa, xb = _calibrate(x_ticks, panel["x_ticks"], f"panel {panel['panel']} x")
    # Image rows grow downward, so the labels pair with the ticks bottom-up. A log axis is evenly
    # spaced in the labels' logarithms, so that is what the ticks calibrate to, and every value is
    # read back through 10**: a line's centre is weighed in pixels, which are linear in the log.
    log_y = panel.get("y_scale", "linear") == "log10"
    y_labels = [math.log10(v) for v in panel["y_ticks"]] if log_y else panel["y_ticks"]
    ya, yb = _calibrate(sorted(y_ticks, reverse=True), y_labels, f"panel {panel['panel']} y")

    def y_at(row: float, digits: int = 5) -> float:
        value = ya + yb * row
        return float(f"{10.0 ** value:.6g}") if log_y else round(value, digits)

    # The plotting area, inside the frame lines, as whole columns and rows.
    c_lo, c_hi = int(np.ceil(left + 1.5)), int(np.floor(right - 1.5))
    r_lo, r_hi = int(np.ceil(top + 1.5)), int(np.floor(bottom - 1.5))
    area = crop[r_lo:r_hi, c_lo:c_hi]
    rows = np.arange(r_lo, r_hi, dtype=float) + 0.5

    order = [series["colour"] for series in panel["series"]]
    # A legend drawn *inside* the frame is a row of short segments in exactly the line colours this
    # separates by, so every column under it reports two places for one curve and the weighted
    # centre lands between them. The curator states where the legend is and it is painted out —
    # which is a statement about the picture, like the tick labels, and is recorded as one: the
    # report says how many pixels of each colour went with it, so a rectangle that swallowed part
    # of a curve is visible rather than silent.
    blanked = _blank_regions(area, panel.get("blank", ()), origin=(r_lo, c_lo), colours=order)
    if inside:
        # Inward ticks are drawn *in* the plotting area, and their JPEG fringe is a faint wash of
        # colour a trace gives to whichever line it fits best. On Dwivedi et al. 2014 the fringe of
        # the week-8 tick read as cyan and pulled that line's centre 360 rows down, a 15-point
        # spike; the week-0 tick made the column where the Q4W line is covered look 388 px tall,
        # so it was skipped instead of shared and two weeks of the curve went unread. Each tick is
        # painted out where the scan found it — an image measurement, not a curator's rectangle —
        # and reported like the legend is, so a tick that took a line's pixels with it says so.
        # It also has to happen here, before the common origin below is measured: that is the
        # first inked column of the area, on the ground that nothing but lines is drawn there, and
        # an inward tick is dark ink in exactly the first columns of it.
        ticks = [[x - 3, bottom - 8, x + 4, bottom + 1] for x in x_ticks] if x_inside else []
        ticks += [[left - 1, y - 3, left + 9, y + 4] for y in y_ticks] if y_inside else []
        tick_blanks = _blank_regions(area, ticks, origin=(r_lo, c_lo), colours=order)
        blanked.append({
            "region": "inward ticks", "count": len(tick_blanks),
            "pixels": {c: sum(b["pixels"][c] for b in tick_blanks) for c in order},
        })
    if panel.get("gridlines") == "at x ticks":
        # A vertical gridline at every x tick is grey, and grey over white is close to the light
        # edge of a dark, barely saturated line: on Demin et al. 2013's Figure 3a the purple curve
        # (#5C4B78, 45 levels between its brightest and dullest channel) was read up to 3.6 points
        # low at six of the eight ticks, its centre pulled down the gridline, and the three more
        # saturated curves were not. Each gridline is painted out where the tick scan found it, two
        # pixels wide as drawn and the full height of the area, so every curve loses those columns
        # rather than one curve gaining a wrong value there; the report says what each colour lost.
        lines = [[x - 1, top, x + 3, bottom] for x in x_ticks]
        line_blanks = _blank_regions(area, lines, origin=(r_lo, c_lo), colours=order)
        blanked.append({
            "region": "gridlines at x ticks", "count": len(line_blanks),
            "pixels": {c: sum(b["pixels"][c] for b in line_blanks) for c in order},
        })
    coverage = _coverage(area, order)
    origin = _origin(rows, area) if "common_origin" in panel else None

    series_out, report = [], {"panel": panel["panel"], "frame_px": [top, bottom, left, right],
                              "x_ticks_px": x_ticks, "y_ticks_px": y_ticks,
                              "blanked": blanked, "series": []}
    if panel.get("axes") in ("open-faint", "open-covered", "box-covered"):
        report["axis_darkness"] = {"x": round(x_dark, 3), "y": round(y_dark, 3)}
    if covered:
        # How much of the y axis the picture shows, which is what the corner was measured without.
        report["y_axis_shows_rows"] = [int(top), stub_end]
    for index, series in enumerate(panel["series"]):
        colour = series["colour"]
        own = coverage[colour]
        # Everything drawn after this line, which is everything that can be covering it.
        over = sum((coverage[c] for c in order[index + 1:]), np.zeros_like(own))
        points: list[list[float]] = []
        strokes: list[list[float]] = []
        counts = {"own": 0, "shared": 0, "skipped": 0}
        last: float | None = None
        for j in range(area.shape[1]):
            if panel.get("vertical_strokes") == "as extents":
                drawn = _stroke(own[:, j], over[:, j])
                if drawn is not None:
                    # Recorded as what the column shows — a time slice and the values the line
                    # covers in it — and given no single value. Higher on the axis is a lower row.
                    x_lo, x_hi = xa + xb * (c_lo + j), xa + xb * (c_lo + j + 1)
                    if x_hi >= panel.get("x_from", float("-inf")):
                        strokes.append([round(x_lo, 4), round(x_hi, 4),
                                        y_at(rows[drawn[1]] + 0.5), y_at(rows[drawn[0]] - 0.5)])
                    counts["stroke"] = counts.get("stroke", 0) + 1
                    last = None
                    continue
            row, how = _column(rows, own[:, j], over[:, j], last)
            if row is None:
                counts["skipped"] += 1
                continue
            counts[how] += 1
            last = row
            x = xa + xb * (c_lo + j + 0.5)
            if x < panel.get("x_from", float("-inf")):
                continue
            points.append([round(x, 4), y_at(row)])
        if origin is not None:
            # Where every line starts. The first column a line can be traced in is often a few
            # tenths of an hour in, because on the opening rise it is under a steeper line drawn
            # after it, and a reading that starts there cannot be resampled at t=0 at all.
            # The lines are drawn from their first sample, so they leave from the tick the manifest
            # names; the first column holding their ink must be within reach of it, or the snap is
            # refused rather than moving a point the picture puts somewhere else.
            j0, row0 = origin
            x_start = float(panel["common_origin"])
            reach = abs(c_lo + j0 + 0.5 - (x_start - xa) / xb)
            # Half a stroke, plus one pixel for the encoder. A line of width w drawn *from* the
            # tick puts its leftmost ink half a width before it, so a fixed allowance in pixels
            # calls a thick-lined figure mis-drawn and lets a hairline one off: Benson et al. 2014
            # draws at four pixels and its ink begins 2.4 px early, which is exactly half a stroke
            # and a little JPEG bleed. Measured from this panel's own lines rather than stated.
            if reach > _stroke_width(coverage) / 2.0 + 1.0:
                raise ValueError(
                    f"panel {panel['panel']}: the lines' first ink is {reach:.1f} px from the tick "
                    f"at {x_start:g}, not where a curve starting there would begin"
                )
            if not points or points[0][0] > x_start:
                points.insert(0, [x_start, y_at(row0)])
                counts["origin"] = 1
        series_out.append({"claim": series["claim"], "curve": series["curve"], "points": points,
                           **({"strokes": strokes} if strokes else {})})
        report["series"].append({"curve": series["curve"], "points": len(points), **counts})

    x_minimum = round(xa + xb * left, 4)
    if "common_origin" in panel and 0.0 < x_minimum - float(panel["common_origin"]) <= abs(xb):
        # On an open axis the origin tick *is* the y axis line, and the line's centre is measured
        # to a fraction of a pixel: on Demin et al. 2013 it came out 0.03 px right of the zero
        # the ticks calibrate to, which put a snapped origin at day 0 outside an axis starting at
        # day 0.0002. An origin the snap accepted, within a pixel of the line, lies on it.
        x_minimum = float(panel["common_origin"])
    if any("strokes" in s for s in series_out):
        column = abs(xb)
        spread = _stroke_spread([s.get("strokes", []) for s in series_out], column)
        report["stroke_spread_columns"] = round(spread / column, 2)
    reading = {
        "figure": panel["figure"],
        "digitizer": panel["digitizer"],
        **({"strokes_located_within": round(max(spread, column), 4)}
           if any("strokes" in s for s in series_out) else {}),
        "x_axis": {"minimum": x_minimum, "maximum": round(xa + xb * right, 4),
                   "unit": panel["x_unit"]},
        "y_axis": {"minimum": y_at(bottom, 4), "maximum": y_at(top, 4), "unit": panel["y_unit"],
                   **({"scale": "log10"} if log_y else {})},
        "series": series_out,
    }
    return reading, report


# ---------------------------------------------------------------------------------------------
# A single dark line among dark markers, with grey ticks inside the frame: the other common way a
# model curve is drawn over the data it was fitted to. Colour cannot separate the line from the
# markers here, so the line is followed by continuity instead.

#: A pixel this dark and this colourless is the line, a marker, or the frame; ticks are grey.
_BLACK = 0.7
#: Grey: lighter than the line, darker than the background. The ticks in such a figure.
_GREY = (0.25, 0.7)
#: How far into the plot a tick reaches before the scan for it stops.
_TICK_REACH_PX = 30
#: Shorter than this, it is a piece of the line or a marker, not a tick.
_MIN_TICK_PX = 7
#: A tick this much longer than the axis's typical one is a major (labelled) one.
_MAJOR_TICK_RATIO = 1.15
#: Columns the line may go unseen — behind a marker, say — before the trace stops.
_LOST_PX = 120
#: Fewer ticks than this on an even spacing, and the calibration is refused.
_MIN_TICKS = 8


def _grey_ticks(band: np.ndarray, along: int) -> list[tuple[float, int]]:
    """(position, length) of each grey tick in a band of pixels running inward from a frame edge.

    ``band`` is indexed [depth, position]: depth 0 is the pixel just inside the frame line.
    """
    grey = (band >= _GREY[0]) & (band <= _GREY[1])
    lengths = np.zeros(band.shape[1], dtype=int)
    for j in range(band.shape[1]):
        n = 0
        while n < band.shape[0] and grey[n, j]:
            n += 1
        lengths[j] = n
    ticks = []
    j = 0
    while j < lengths.size:
        if lengths[j] >= 3:
            k = j
            while k < lengths.size and lengths[k] >= 3:
                k += 1
            weights = lengths[j:k].astype(float)
            ticks.append((along + float((np.arange(j, k) * weights).sum() / weights.sum()) + 0.5,
                          int(lengths[j:k].max())))
            j = k
        else:
            j += 1
    return ticks


def _calibrate_from_frame(
    ticks: list[tuple[float, int]], frame_edge: float, step: float, major_every: float, axis: str,
    direction: int,
) -> tuple[float, float]:
    """value = a + b * pixel, from ticks a fixed step apart counted outward from a frame edge at 0.

    The frame edge carries the axis's 0 label and each tick is one ``step`` from the last; both are
    read off the picture by eye. Every tick found is placed by its distance from the edge, so a
    tick hidden under the line costs nothing, and the fit is refused unless the ticks are evenly
    spaced and every long (labelled) tick lands on a multiple of ``major_every``.
    """
    # Anything shorter than a tick is a piece of the line or a marker that brushed the band.
    ticks = [(p, n) for p, n in ticks if n >= _MIN_TICK_PX]
    if len(ticks) < 2:
        raise ValueError(f"{axis}: only {len(ticks)} ticks found")
    spacing = float(np.median(np.diff(np.sort([p for p, _ in ticks]))))
    # Ticks sit on a lattice counted from the frame edge; anything off it is not one.
    ticks = [
        (p, n) for p, n in ticks
        if abs((p - frame_edge) / spacing - round((p - frame_edge) / spacing)) < 0.1
    ]
    if len(ticks) < _MIN_TICKS:
        raise ValueError(f"{axis}: only {len(ticks)} ticks on an even spacing from the frame")
    positions = np.array([p for p, _ in ticks])
    index = np.round(direction * (positions - frame_edge) / spacing)
    values = index * step
    slope, intercept = np.polyfit(positions, values, 1)
    residual_px = np.abs((intercept + slope * positions - values) / slope).max()
    # Bounded as a share of a tick step, not in pixels: an image scaled up from the one the plot
    # was drawn at carries the original's whole-pixel tick positions, a pixel or two either way.
    if residual_px > _TICK_RESIDUAL_SHARE * spacing:
        raise ValueError(
            f"{axis}: ticks are {residual_px:.2f} px from evenly spaced, "
            f"{residual_px / spacing:.1%} of a step"
        )
    typical = float(np.median([n for _, n in ticks]))
    for (position, length), value in zip(ticks, values):
        if length >= _MAJOR_TICK_RATIO * typical and abs(value / major_every - round(value / major_every)) > 1e-9:
            raise ValueError(
                f"{axis}: a labelled tick at {position:.1f} px reads {value:g}, not a multiple of "
                f"{major_every:g} — the step is misread"
            )
    return float(intercept), float(slope)


def _dark_runs(column: np.ndarray) -> list[tuple[float, int]]:
    """(centre row, length) of each run of line-dark pixels in one column of the plot area."""
    runs, start = [], None
    for i, dark in enumerate(list(column) + [False]):
        if dark and start is None:
            start = i
        elif not dark and start is not None:
            runs.append(((start + i - 1) / 2.0 + 0.5, i - start))
            start = None
    return runs


def _trace(dark: np.ndarray, seed: int) -> dict[int, float]:
    """Follow one line from column ``seed`` both ways: {column: centre row}.

    In each column the dark run nearest where the line is heading is taken, if it is no longer
    than the line's own slope accounts for. A column where none qualifies — a marker sitting on the
    line, the line merging into the frame — is skipped rather than guessed, and the reading
    interpolates across it.
    """
    runs = _dark_runs(dark[:, seed])
    if len(runs) != 1:
        raise ValueError(f"the seed column holds {len(runs)} dark runs; choose one the line has alone")
    trace = {seed: runs[0][0]}
    for direction in (1, -1):
        path = [(seed, runs[0][0])]
        j = seed + direction
        while 0 <= j < dark.shape[1]:
            (j1, r1) = path[-1]
            # Over the last few columns traced, not the last two: two neighbours on one row say
            # "flat" about a line that is still falling, and after a marker that is enough to lose it.
            (j0, r0) = path[max(0, len(path) - 10)]
            slope = (r1 - r0) / (j1 - j0) if j1 != j0 else 0.0
            predicted = r1 + slope * (j - j1)
            gap = abs(j - j1)
            candidates = [
                (abs(c - predicted), c, n) for c, n in _dark_runs(dark[:, j])
                if abs(c - predicted) <= 6 + (1.5 * abs(slope) + 0.5) * gap
                and n <= 10 + 2 * abs(slope)
            ]
            if candidates:
                _, centre, _ = min(candidates)
                path.append((j, centre))
                trace[j] = centre
            elif gap > _LOST_PX:
                break  # lost for long enough that what follows is not this line
            j += direction
    return trace


def _hollow_squares(dark: np.ndarray, size: tuple[int, int]) -> list[tuple[int, int, int, int]]:
    """(top, bottom, left, right) of every hollow square marker of a side in ``size`` pixels.

    A marker is two vertical sides of one height on the same rows, a side's width apart, with a
    dark top and bottom edge between them. The line can make a vertical run of that height where it
    is steep, but not two on the same rows with edges joining them.
    """
    low, high = size
    sides: list[tuple[int, int, int]] = []  # (column, top, bottom)
    for c in range(dark.shape[1]):
        start = None
        for i, v in enumerate(list(dark[:, c]) + [False]):
            if v and start is None:
                start = i
            elif not v and start is not None:
                if low <= i - start <= high:
                    sides.append((c, start, i - 1))
                start = None
    boxes = []
    for c, t, b in sides:
        for c2, t2, b2 in sides:
            if low - 4 <= c2 - c <= high + 4 and abs(t2 - t) <= 3 and abs(b2 - b) <= 3:
                top, bottom = min(t, t2), max(b, b2)
                if dark[top:top + 4, c:c2 + 1].any(axis=0).mean() > 0.8 and (
                    dark[bottom - 3:bottom + 1, c:c2 + 1].any(axis=0).mean() > 0.8
                ):
                    boxes.append((top, bottom, c, c2))
    return boxes


def _grey_tick_ink(band: np.ndarray) -> float:
    """The darkest pixel the tick finder counted in ``band`` — a tick's own grey, not a line's.

    What it is for: a figure whose thinnest curve never reaches the ink a thick one is read at
    needs its own threshold, and a threshold low enough to catch a hairline can be low enough to
    catch the ticks as well — which would hand a trace near the bottom of the frame a lattice of
    short vertical strokes to follow. The separation is measured here rather than assumed, and
    the reading is refused when there is none.
    """
    grey = (band >= _GREY[0]) & (band <= _GREY[1])
    darkest = 0.0
    for j in range(band.shape[1]):
        depth = 0
        while depth < band.shape[0] and grey[depth, j]:
            depth += 1
        if depth >= 3:  # the same run the tick finder counts
            darkest = max(darkest, float(band[:depth, j].max()))
    return darkest


def _grey_tick_calibration(
    ink: np.ndarray, panel: dict[str, Any]
) -> tuple[tuple[float, ...], tuple[int, ...], tuple[float, ...], dict[str, Any]]:
    """The frame, the plotting area inside it, and the value map its inner grey ticks give.

    Shared by the two modes that read a figure drawn in black on white: one dark line among dark
    markers, and several dark lines crossing each other. The calibration is the same act in both —
    count the ticks up from the frame edge that carries the axis's 0.
    """
    top, bottom, left, right = _frame(ink)
    thickness = int(panel.get("frame_px", 4))
    inner_top, inner_bottom = int(round(top)) + thickness, int(round(bottom)) - thickness
    inner_left, inner_right = int(round(left)) + thickness, int(round(right)) - thickness
    below = ink[inner_bottom - _TICK_REACH_PX + 1:inner_bottom + 1][::-1]
    x_band = below[:, inner_left:inner_right]
    x_ticks = _grey_ticks(x_band, inner_left)
    beside = ink[inner_top:inner_bottom, inner_left:inner_left + _TICK_REACH_PX].T
    y_ticks = _grey_ticks(beside, inner_top)
    xa, xb = _calibrate_from_frame(
        x_ticks, left, panel["x_step"], panel["x_major_every"], "x", 1)
    ya, yb = _calibrate_from_frame(
        y_ticks, bottom, panel["y_step"], panel["y_major_every"], "y", -1)
    measured = {
        "x_ticks": len(x_ticks), "y_ticks": len(y_ticks),
        "tick_ink": round(max(_grey_tick_ink(x_band), _grey_tick_ink(beside)), 3),
    }
    return (
        (top, bottom, left, right),
        (inner_top, inner_bottom, inner_left, inner_right),
        (xa, xb, ya, yb),
        measured,
    )


def read_line_panel(image: np.ndarray, panel: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    """One dark line read off a panel whose markers share its colour."""
    x0, y0, x1, y1 = panel["crop"]
    crop = image[y0:y1, x0:x1].astype(float)
    ink = _ink(crop)
    frame, inner, scale, measured = _grey_tick_calibration(ink, panel)
    top, bottom, left, right = frame
    inner_top, inner_bottom, inner_left, inner_right = inner
    xa, xb, ya, yb = scale
    x_ticks, y_ticks = measured["x_ticks"], measured["y_ticks"]

    area = ink[inner_top:inner_bottom, inner_left:inner_right] >= _BLACK
    boxes = _hollow_squares(area, tuple(panel["marker_px"])) if "marker_px" in panel else []
    for top_, bottom_, left_, right_ in boxes:
        # A marker hides whatever line passes behind it: blanked, so a column through one has no
        # line to offer and is skipped, rather than reading the marker's edge as the line.
        area[max(top_ - 3, 0):bottom_ + 4, max(left_ - 3, 0):right_ + 4] = False
    seed = int(round((panel["seed_x"] - xa) / xb)) - inner_left
    trace = _trace(area, seed)
    points = []
    for j in sorted(trace):
        x = xa + xb * (inner_left + j + 0.5)
        if x < panel.get("x_from", float("-inf")):
            continue
        points.append([round(x, 4), round(ya + yb * (inner_top + trace[j]), 5)])
    origin = None
    if panel.get("starts_at_frame_corner"):
        # The line is drawn from the plot's lower-left corner — its first sample, at the frame's
        # 0 on both axes. Read there, and only if the trace reaches within reach of that edge.
        first = points[0][0]
        if first > panel["corner_reach"]:
            raise ValueError(f"the line is traced from x={first:g}, too far from the corner to join it")
        # The same rounding the axis bounds get, since this point is the frame corner itself.
        origin = [round(xa + xb * left, 4), round(ya + yb * bottom, 4)]
        points.insert(0, origin)
    series = panel["series"][0]
    reading = {
        "figure": panel["figure"],
        "digitizer": panel["digitizer"],
        "x_axis": {"minimum": round(xa + xb * left, 4), "maximum": round(xa + xb * right, 4),
                   "unit": panel["x_unit"]},
        "y_axis": {"minimum": round(ya + yb * bottom, 4), "maximum": round(ya + yb * top, 4),
                   "unit": panel["y_unit"]},
        "series": [{"claim": series["claim"], "curve": series["curve"], "points": points}],
    }
    report = {"panel": panel["panel"], "frame_px": [top, bottom, left, right],
              "x_ticks": x_ticks, "y_ticks": y_ticks,
              "columns": inner_right - inner_left, "traced": len(trace), "origin": origin,
              "markers_blanked": len({(box[0], box[2]) for box in boxes})}
    return reading, report


# ---------------------------------------------------------------------------------------------
# Several dark lines on a white field, crossing each other: a figure that plots a species and its
# metabolites together. Colour cannot separate them and continuity alone cannot either — where two
# lines meet, one stroke is both of them, and a tracer that takes it inherits the other line's
# slope and leaves on the wrong branch. So they are followed *together*: every line predicts where
# it is heading, and a stroke two lines both reach for is read as neither.

#: A line this far from where it is heading is not it. Grows with the gap since the line was last
#: seen — a dashed line is lost for a dash's length — but slowly, so a lost trace stops rather
#: than finding its way onto a neighbour.
_REACH_PX = 4.0
#: Columns a line may go unseen before its trace stops. A dash gap, not a journey.
_DASH_PX = 40


def _trace_together(
    dark: np.ndarray, seed: int, rows: list[float], lost: int = _DASH_PX
) -> list[dict[int, float]]:
    """Follow several lines from one column they are separate in: [{column: centre row}].

    Each line is seeded on the run nearest the row the curator read it at, and the stroke widths
    those seeds give are what each line's own strokes are measured against afterwards. In every
    column each line reaches for the run nearest where it is heading; a run that two lines both
    reach for is where they cross, and neither is given a value there — their traces resume on the
    far side and the reading interpolates across, exactly as the colour mode does for a line drawn
    under another.
    """
    runs = _dark_runs(dark[:, seed])
    if not runs:
        raise ValueError("the seed column holds no dark pixels")
    seeds = []
    for row in rows:
        distance, centre, length = min((abs(c - row), c, n) for c, n in runs)
        if distance > _THIN_PX:
            raise ValueError(
                f"a line is seeded at row {row:.0f}, {distance:.0f} px from the nearest stroke in "
                "the seed column — read the seed off the figure again"
            )
        seeds.append((centre, length))
    if len({centre for centre, _ in seeds}) < len(seeds):
        raise ValueError(
            "two lines are seeded on one stroke; seed them in a column they are drawn apart in"
        )
    traced: list[dict[int, float]] = [{seed: centre} for centre, _ in seeds]
    for direction in (1, -1):
        paths = [[(seed, centre)] for centre, _ in seeds]
        j = seed + direction
        while 0 <= j < dark.shape[1]:
            column = _dark_runs(dark[:, j])
            reached: list[int | None] = []
            for path, (_, stroke) in zip(paths, seeds):
                (j1, r1) = path[-1]
                (j0, r0) = path[max(0, len(path) - 10)]
                slope = (r1 - r0) / (j1 - j0) if j1 != j0 else 0.0
                predicted, gap = r1 + slope * (j - j1), abs(j - j1)
                candidates = [
                    (abs(centre - predicted), index)
                    for index, (centre, length) in enumerate(column)
                    if abs(centre - predicted) <= stroke + _REACH_PX + 0.5 * gap
                    and length <= stroke + 2 + 2 * abs(slope)
                ]
                reached.append(min(candidates)[1] if candidates else None)
            taken = [index for index in reached if index is not None]
            crossing = {index for index in taken if taken.count(index) > 1}
            for line, index in enumerate(reached):
                if index is None or index in crossing:
                    continue
                paths[line].append((j, column[index][0]))
                traced[line][j] = column[index][0]
            if all(abs(j - path[-1][0]) > lost for path in paths):
                break
            j += direction
    return traced


def read_lines_panel(
    image: np.ndarray, panel: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Several dark lines read off one panel, each followed by continuity and jointly at crossings."""
    x0, y0, x1, y1 = panel["crop"]
    ink = _ink(image[y0:y1, x0:x1].astype(float))
    frame, inner, scale, measured = _grey_tick_calibration(ink, panel)
    top, bottom, left, right = frame
    inner_top, inner_bottom, inner_left, inner_right = inner
    xa, xb, ya, yb = scale

    threshold = float(panel.get("line_ink", _BLACK))
    if threshold <= measured["tick_ink"]:
        raise ValueError(
            f"the lines are read at ink {threshold:g} and the axis ticks reach "
            f"{measured['tick_ink']:g}: at that threshold a trace can follow a tick"
        )
    area = ink[inner_top:inner_bottom, inner_left:inner_right] >= threshold
    seed_column = int(round((panel["seed_x"] - xa) / xb)) - inner_left
    seed_rows = [(series["seed_y"] - ya) / yb - inner_top for series in panel["series"]]
    traces = _trace_together(area, seed_column, seed_rows)

    # The two edges the ticks are counted from carry their axis's zero — that is the statement the
    # calibration is built on, and it is read off the picture rather than fitted. The least-squares
    # line through the ticks lands a fraction of a pixel from it either way; on those two edges the
    # statement is taken over the residual, and both numbers are reported so the gap is visible.
    # The other two edges are the fit's, there being nothing stated about them.
    fitted_zero = (xa + xb * left, ya + yb * bottom)
    corners = {
        "upper-left": (0.0, round(ya + yb * top, 4)),
        "lower-left": (0.0, 0.0),
    }
    series_out, counts = [], []
    for series, trace in zip(panel["series"], traces):
        points = [
            [round(xa + xb * (inner_left + j + 0.5), 4), round(ya + yb * (inner_top + trace[j]), 5)]
            for j in sorted(trace)
        ]
        corner = series.get("starts_at")
        if corner is not None:
            # The line is drawn from its first sample, which sits on the frame corner the curator
            # names — the only point of it the trace cannot reach, because there the line runs into
            # the frame. It is read off the calibration, and only if the trace arrives within reach
            # of it; otherwise the snap is refused rather than moving a point the picture places
            # elsewhere.
            if corner not in corners:
                raise ValueError(f"'{corner}' is not a corner of the frame: {sorted(corners)}")
            x_corner, y_corner = corners[corner]
            if points[0][0] - x_corner > float(panel["corner_reach"]):
                raise ValueError(
                    f"'{series['curve']}' is traced from x={points[0][0]:g}, too far from the "
                    f"{corner} corner at x={x_corner:g} to join it"
                )
            points.insert(0, [x_corner, y_corner])
        series_out.append({"claim": series["claim"], "curve": series["curve"], "points": points})
        counts.append({"curve": series["curve"], "points": len(points),
                       "columns_read": len(trace), "starts_at": corner})
    reading = {
        "figure": panel["figure"],
        "digitizer": panel["digitizer"],
        "x_axis": {"minimum": 0.0, "maximum": round(xa + xb * right, 4),
                   "unit": panel["x_unit"]},
        "y_axis": {"minimum": 0.0, "maximum": round(ya + yb * top, 4),
                   "unit": panel["y_unit"]},
        "series": series_out,
    }
    report = {"panel": panel["panel"], "frame_px": [top, bottom, left, right],
              "columns": inner_right - inner_left, "line_ink": threshold,
              "fitted_zero": [round(value, 5) for value in fitted_zero],
              **measured, "series": counts}
    return reading, report


def _pixels(path: Path) -> np.ndarray:
    """The image's RGB pixels, decoded from its bytes: an image has no text encoding to choose.

    The format list is explicit so an unexpected file still fails loudly, and it holds **JPEG as
    well as PNG** for a licensing reason rather than a technical one: a figure under a no-
    derivatives licence is redistributed in the bytes its publisher served, and re-encoding it to
    suit this reader would be the one thing that licence forbids. JPEG costs something in return —
    its ringing puts off-colour pixels along every edge — which the colour separation already has
    a tolerance for, and which the reading's own interpolation cost reports if it ever matters.
    """
    with decode_image(io.BytesIO(path.read_bytes()), formats=["PNG", "JPEG"]) as picture:
        return np.asarray(picture.convert("RGB"))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    folder = args.manifest.parent
    image = _pixels(folder / manifest["image"])
    for panel in manifest["panels"]:
        settings = {**manifest["defaults"], **panel}
        reader = {
            "dark-line": read_line_panel, "dark-lines": read_lines_panel,
        }.get(settings.get("mode", ""), read_panel)
        reading, report = reader(image, settings)
        (folder / panel["reading"]).write_text(
            json.dumps(reading, indent=1) + "\n", encoding="utf-8"
        )
        print(json.dumps(report))


if __name__ == "__main__":
    main()
