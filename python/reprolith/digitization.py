"""Reading a figure's values in, when somebody has already read them off the picture.

Every published claim in this repository whose values live in a **figure** abstains. The
tolerance for such a claim exists (``ReferenceKind.DIGITIZED_FIGURE``, and a band three to five
times wider than a printed number's), the claims themselves are enumerated — a shipped SED-ML
document says exactly which curves a paper shows — and there has never been a way to give one a
value. So `certify_curves` runs the model and then throws the run away: ``not-evaluable``, with
the reason on the claim line. Measured on the seeded set, seven of the ten open-access papers put
their results in figures and nowhere else, which is the whole of the remaining reach.

This closes the intake half of that. It does **not** digitize anything: no pixels are read here,
and reading them is a curator's job with a plot digitizer. What arrives is that tool's output —
points in the figure's own units — and what this module does is the part a digitizer cannot do:
say whether the series is usable as a reference, and put it on the grid the run is sampled at.

Four refusals earn their place, and each one is a way a digitization is wrong rather than
imprecise.

``a series with no provenance is not read``
    The figure, the curve within it, and the tool that read it are required. A reference value
    with no statement of where it came from is the defect this repository was already caught by
    once, in the other direction: a claim's reported Cmax recorded as a number its paper does not
    print. A digitized point is a *measurement of a picture*, and it travels as one.

``a point outside its own axes is a calibration error, not a reading``
    Every digitizer works by calibrating two axis points and mapping pixels through them. Get the
    calibration wrong and the points come out plausible, ordered, smooth, and wrong. A series
    whose points fall outside the axis range the curator states is refused by name — the cheapest
    check that catches the failure that produces the most confident wrong answer available.

``nothing is extrapolated``
    A run sampled past the last point the curator read is not compared against a guess. Resampling
    outside the digitized span raises, naming the time and the span, so a claim is judged over the
    window the figure actually shows or not at all.

``a value is never given to a claim that has one, or to one that is not a target``
    Overwriting reference data would replace a number the archive shipped — the paper's own
    recorded series — with one read off a picture of it. And a `report`'s data set is retained
    non-targetable on purpose; handing it values would promote it into a result the paper never
    staked. Both are the curator's call through a tracked revision, not this function's.

What remains uncovered, and is stated rather than fixed: between two read points the reference is
a straight line, in the axis's own scale, and a claim judged on a grid far finer than the reading
is being judged partly against that interpolation. The digitized-figure tolerance is what covers
it, and :func:`series_resolution` reports the largest gap so the curator can see how much work it
is doing. It is validated against series generated from known functions, and against one published
figure: thirty curves read off Figure 5 of Zake et al. 2021, whose peaks agree with the paper's own
Table 6 (`tests/test_figure_reading_zake2021.py`). The reading was a curator's, not this module's.
"""

from __future__ import annotations

import json
import math
from collections.abc import Container, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from enum import Enum
from typing import Any

from .dossier import DossierClaim
from .oracle import (
    ComparisonMethod,
    ReferenceKind,
    default_tolerance,
    worst_point_deviation,
)

#: Slack on the axis-range check, as a fraction of the axis span in its own scale. A digitizer
#: writes a point that sits on the frame as the frame value plus float noise; this absorbs that
#: and nothing else. A mis-calibration is off by percents, not by parts in a billion.
_FRAME_SLACK = 1e-9


class AxisScale(str, Enum):
    """How the figure's axis is drawn — which is how a reading between two points is joined."""

    LINEAR = "linear"
    LOG10 = "log10"


class AmbiguousPanel(ValueError):
    """A document plots more than one figure and the template was not told which one this is.

    Its own error, because it is not a defect in anybody's document: a paper with two panels is a
    paper with two panels, and the caller has a question to answer rather than a file to repair.
    Reporting it as "cannot read the document" would tell an author their SED-ML is broken.
    """


@dataclass(frozen=True)
class Axis:
    """One axis of the panel a series was read off: its range, its unit, and its scale."""

    minimum: float
    maximum: float
    unit: str
    scale: AxisScale = AxisScale.LINEAR

    def __post_init__(self) -> None:
        if not self.unit.strip():
            raise ValueError("every axis must state its unit; an unstated unit is not a reading")
        for bound in (self.minimum, self.maximum):
            if not math.isfinite(bound):
                raise ValueError(f"axis bounds must be finite, not {bound}")
        if self.minimum >= self.maximum:
            raise ValueError(
                f"axis minimum {self.minimum} is not below its maximum {self.maximum}"
            )
        if self.scale is AxisScale.LOG10 and self.minimum <= 0.0:
            raise ValueError(
                f"a log10 axis cannot reach {self.minimum}; its minimum must be above zero"
            )

    def transform(self, value: float) -> float:
        """The value in the scale the axis is drawn in, which is where interpolation is linear."""
        return math.log10(value) if self.scale is AxisScale.LOG10 else value

    def untransform(self, value: float) -> float:
        return 10.0**value if self.scale is AxisScale.LOG10 else value

    def contains(self, value: float) -> bool:
        """Whether a read point falls inside the axes the curator says it was read off."""
        if not math.isfinite(value):
            return False
        if self.scale is AxisScale.LOG10 and value <= 0.0:
            return False
        low, high = self.transform(self.minimum), self.transform(self.maximum)
        slack = _FRAME_SLACK * (high - low)
        return low - slack <= self.transform(value) <= high + slack

    def to_dict(self) -> dict[str, Any]:
        return {
            "minimum": self.minimum,
            "maximum": self.maximum,
            "unit": self.unit,
            "scale": self.scale.value,
        }


#: How a source location states that its values were read off a picture. A claim judged in the
#: figure band has to say this — :func:`reprolith.certify._reading_required` refuses one that does
#: not — and this is the phrase the join writes, so the two cannot drift into disagreeing about
#: what stating a reading looks like.
DIGITIZED_BY = "digitized from the figure with "


@dataclass(frozen=True)
class DigitizedSeries:
    """One curve read off one figure panel, with everything needed to judge it as a reading."""

    #: The claim these values are the reference for. The pairing is the curator's: no rule here
    #: decides that the upper curve of Figure 3A is the plasma claim rather than the liver one.
    claim_id: str
    figure: str
    curve: str
    digitizer: str
    x_axis: Axis
    y_axis: Axis
    points: tuple[tuple[float, float], ...]
    #: Columns where the line is drawn straight up or down — a dose, a bolus — each as
    #: ``(x_from, x_to, y_low, y_high)``: the slice of x it fills and the values it covers there.
    #: Such a column holds no single value, and the curve passes through every value in it.
    strokes: tuple[tuple[float, float, float, float], ...] = ()
    #: How precisely the picture places a stroke along x, measured from the picture itself (how
    #: far apart its lines draw jumps that sit together); required when there are strokes.
    strokes_located_within: float = 0.0

    def __post_init__(self) -> None:
        for field_name in ("claim_id", "figure", "curve", "digitizer"):
            if not getattr(self, field_name).strip():
                raise ValueError(f"a digitized series must state its {field_name.replace('_', ' ')}")
        if len(self.points) < 2:
            raise ValueError(
                f"'{self.curve}' has {len(self.points)} point(s); a curve needs at least two"
            )
        previous: float | None = None
        for x, y in self.points:
            if not self.x_axis.contains(x):
                raise ValueError(
                    f"'{self.curve}' reads x={x} {self.x_axis.unit}, outside its own axis "
                    f"[{self.x_axis.minimum}, {self.x_axis.maximum}] — the calibration is wrong, "
                    "not the curve"
                )
            if not self.y_axis.contains(y):
                raise ValueError(
                    f"'{self.curve}' reads y={y} {self.y_axis.unit}, outside its own axis "
                    f"[{self.y_axis.minimum}, {self.y_axis.maximum}] — the calibration is wrong, "
                    "not the curve"
                )
            if previous is not None and x <= previous:
                raise ValueError(
                    f"'{self.curve}' reads x={x} after x={previous}; the points must increase "
                    "along the axis, and two readings at one x are two values for one place"
                )
            previous = x
        for x_from, x_to, low, high in self.strokes:
            if not (x_from < x_to and low <= high):
                raise ValueError(
                    f"'{self.curve}' has a stroke [{x_from}, {x_to}] x [{low}, {high}] that is not "
                    "a slice of x and a range of values"
                )
            if not all(self.x_axis.contains(x) for x in (x_from, x_to)) or not all(
                self.y_axis.contains(y) for y in (low, high)
            ):
                raise ValueError(f"'{self.curve}' has a stroke outside its own axes")
        if self.strokes and not (
            math.isfinite(self.strokes_located_within) and self.strokes_located_within > 0.0
        ):
            raise ValueError(
                f"'{self.curve}' records strokes and not how precisely the picture places them: "
                "a stroke's position is only as good as the picture draws it"
            )

    def stroke_bounds(self, times: Sequence[float]) -> tuple[tuple[int, float, float], ...]:
        """The samples of ``times`` that fall in a stroke's slice, and the values that slice shows.

        A stroke is a jump the picture draws inside one column, so it says the curve covers every
        value from its foot to its top somewhere in that slice — not where in it. The slice is
        widened over any neighbouring column the reading holds no point in (the line hidden or
        unreadable there, so the jump could be in it), then by how precisely this picture places a
        stroke at all. Its values are the stroke's extent together with the read points inside the
        widened slice, since the curve also passes through those. A sample in a slice is judged
        against that range — a model inside it agrees with the picture, one outside misses by its
        distance — rather than against an interpolation across a jump the picture does not draw.
        """
        xs = [x for x, _ in self.points]
        slices = []
        for x_from, x_to, low, high in self.strokes:
            column = x_to - x_from
            while x_from - column > xs[0] and not any(x_from - column < x < x_from for x in xs):
                x_from -= column
            while x_to + column < xs[-1] and not any(x_to < x < x_to + column for x in xs):
                x_to += column
            x_from -= self.strokes_located_within
            x_to += self.strokes_located_within
            near = [y for x, y in self.points if x_from <= x <= x_to]
            slices.append((x_from, x_to, min([low, *near]), max([high, *near])))
        bounds = []
        for index, time in enumerate(times):
            held = [(low, high) for x_from, x_to, low, high in slices if x_from <= time <= x_to]
            if held:
                bounds.append((index, min(a for a, _ in held), max(b for _, b in held)))
        return tuple(bounds)

    @property
    def span(self) -> tuple[float, float]:
        """The x range actually read — outside it there is no reference, only extrapolation."""
        return self.points[0][0], self.points[-1][0]

    @property
    def source_location(self) -> str:
        """Where these numbers came from, over the whole reading. See :meth:`source_line`."""
        return self.source_line()

    def source_line(self, *, window: tuple[float, float] | None = None) -> str:
        """Where these numbers came from, in the form a claim cites its source.

        It carries what the reading cost as well as where it came from, because this string is the
        only part of a reading that reaches the certificate. `figure-check` measures that cost for
        the curator and the curator is not the person the certificate is for: a reader sees
        ``[figure-reading]`` and a band twice as wide, and could not see whether the reading itself
        already spent that band or none of it. A `reproduced` at 0.20 where the curator's own
        straight lines spend 0.15 is a different fact from one where they spend 0.001, and until
        now the certificate said the same thing for both.

        ``window`` is the run the claim is judged over, and the cost is measured over it rather
        than over the whole reading — a bend outside the judged window, and the range it adds to
        the scale, are both things the verdict never sees. :func:`attach_digitized_values` knows
        that window from the grid it resamples onto and passes it, so a certificate quotes the cost
        of the comparison it published rather than of the file it was read from.
        """
        cost = interpolation_cost(self, window=window)
        if cost["measurable"]:
            spent = (
                f"{cost['points']} points, its own interpolation spending "
                f"{cost['budget_share']:.0%} of the pass budget"
            )
        elif cost["unmeasurable_because"] == "window-holds-no-interior-point":
            # Not "too few points", which is what this line used to say here and is false of a
            # reading that may be forty points long. The window is what has nothing in it, and the
            # curator's fix is to read a point inside the stretch the run is judged over.
            low, high = cost["window"]
            spent = (
                f"{cost['points']} points, none of them strictly inside the {low:g}-{high:g} window "
                "it is judged over, so what its interpolation costs there cannot be measured — "
                "read a point inside that stretch"
            )
        else:
            spent = (
                f"{cost['points']} points, too few to measure what its interpolation costs — three "
                "read points are the fewest that can check a join against a reading"
            )
        return (
            f"{self.figure}, {self.curve} "
            f"({DIGITIZED_BY}{self.digitizer}; {spent})"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "claim": self.claim_id,
            "figure": self.figure,
            "curve": self.curve,
            "digitizer": self.digitizer,
            "x_axis": self.x_axis.to_dict(),
            "y_axis": self.y_axis.to_dict(),
            "points": [[x, y] for x, y in self.points],
            **({"strokes": [list(s) for s in self.strokes],
                "strokes_located_within": self.strokes_located_within} if self.strokes else {}),
        }


def _axis(record: Mapping[str, Any], which: str) -> Axis:
    axis = record.get(which)
    if not isinstance(axis, Mapping):
        raise ValueError(f"the figure states no {which}: every reading needs its axes")
    missing = [key for key in ("minimum", "maximum", "unit") if key not in axis]
    if missing:
        raise ValueError(f"the {which} states no {', '.join(missing)}")
    blank = [
        key for key in ("minimum", "maximum")
        if axis[key] is None or isinstance(axis[key], str) and not axis[key].strip()
    ]
    if blank:
        # A template arrives with these blank, and `float(None)` from inside the reader is the
        # shape this repository already fixed once in the claims loader: the ordinary mistake
        # surfacing as a TypeError with no statement of which line to go and write.
        raise ValueError(f"the {which} states no {', '.join(blank)}: it has not been filled in yet")
    try:
        scale = AxisScale(str(axis.get("scale", "linear")))
    except ValueError:
        raise ValueError(
            f"the {which} is drawn '{axis.get('scale')}'; this reader knows "
            f"{', '.join(s.value for s in AxisScale)}"
        ) from None
    return Axis(
        minimum=float(axis["minimum"]),
        maximum=float(axis["maximum"]),
        unit=str(axis["unit"]),
        scale=scale,
    )


def _pair(point: Any) -> tuple[float, float]:
    """One [x, y] point, refusing anything longer rather than reading past it."""
    if isinstance(point, (str, bytes)) or len(point) != 2:
        raise ValueError("a point is exactly two numbers")
    return float(point[0]), float(point[1])


def read_digitized_figure(text: str) -> tuple[DigitizedSeries, ...]:
    """Read a curator's digitization of one figure panel; raise on anything it cannot trust.

    One file is one panel: the axes are stated once and every series in it was read off them,
    which is what a panel means. A file holding curves from two panels is two files.
    """
    try:
        record = json.loads(text)
    except json.JSONDecodeError as malformed:
        raise ValueError(f"the digitization is not JSON: {malformed}") from None
    if not isinstance(record, Mapping):
        raise ValueError("the digitization must be an object naming a figure and its series")
    figure = str(record.get("figure", "")).strip()
    digitizer = str(record.get("digitizer", "")).strip()
    if not figure or not digitizer:
        raise ValueError(
            "a digitization must name the 'figure' it was read off and the 'digitizer' that read "
            "it; a value with no provenance is not a reference"
        )
    x_axis, y_axis = _axis(record, "x_axis"), _axis(record, "y_axis")
    series = record.get("series")
    if not isinstance(series, Sequence) or isinstance(series, str) or not series:
        raise ValueError(f"{figure} carries no 'series': there is nothing to read")

    read: list[DigitizedSeries] = []
    for entry in series:
        if not isinstance(entry, Mapping):
            raise ValueError(f"{figure} holds a series that is not an object")
        points = entry.get("points")
        if not isinstance(points, Sequence) or isinstance(points, str):
            raise ValueError(f"{figure}'s series '{entry.get('curve', '?')}' carries no points")
        try:
            # Length-checked rather than indexed past: a three-number point is a digitizer writing
            # something this reader does not understand — an error bar, a second series, a label —
            # and taking its first two silently is how a reference gets built out of the wrong
            # column with nothing to show for it.
            pairs = tuple(_pair(p) for p in points)
        except (TypeError, ValueError, IndexError, KeyError):
            raise ValueError(
                f"{figure}'s series '{entry.get('curve', '?')}' has a point that is not an "
                "[x, y] pair of numbers"
            ) from None
        try:
            strokes = tuple(
                (float(a), float(b), float(c), float(d))
                for a, b, c, d in entry.get("strokes", ())
            )
        except (TypeError, ValueError):
            raise ValueError(
                f"{figure}'s series '{entry.get('curve', '?')}' has a stroke that is not "
                "[x_from, x_to, y_low, y_high]"
            ) from None
        read.append(DigitizedSeries(
            claim_id=str(entry.get("claim", "")),
            figure=figure,
            curve=str(entry.get("curve", "")),
            digitizer=digitizer,
            x_axis=x_axis,
            y_axis=y_axis,
            points=pairs,
            strokes=strokes,
            strokes_located_within=float(record.get("strokes_located_within", 0.0)),
        ))
    paired = [s.claim_id for s in read]
    duplicated = sorted({c for c in paired if paired.count(c) > 1})
    if duplicated:
        raise ValueError(
            f"{figure} pairs more than one curve with claim(s) {', '.join(duplicated)}: which "
            "curve the claim reads is the curator's statement, and two of them is not one"
        )
    return tuple(read)


def series_resolution(series: DigitizedSeries) -> dict[str, Any]:
    """How finely the curve was read: the count, the span, and the widest gap it was read over.

    The widest gap is the number that matters, and it is reported rather than judged. Between two
    read points the reference is a straight line in the axis's scale, so a gap covering a third of
    the span means a third of the comparison is against the curator's interpolation and not
    against the figure.
    """
    low, high = series.span
    xs = [series.x_axis.transform(x) for x, _ in series.points]
    width = xs[-1] - xs[0]
    gap = max(b - a for a, b in zip(xs, xs[1:]))
    return {
        "points": len(series.points),
        "span": [low, high],
        "widest_gap": gap,
        "widest_gap_fraction": gap / width if width > 0 else float("nan"),
    }


def interpolation_cost(
    series: DigitizedSeries, *, window: tuple[float, float] | None = None
) -> dict[str, Any]:
    """What this reading's own straight lines cost, measured against the curator's own points.

    :func:`series_resolution` reports the widest gap, which is geometry: it says how much of the
    comparison is interpolated and nothing about how wrong the interpolation is. A straight line
    read at five points is joined perfectly and warned about anyway; an oral PK curve read at ten
    is joined badly and warned about the same. The missing term is curvature, and the reading
    already contains it.

    So drop each interior point in turn, rejoin its two neighbours the way the reference is joined
    — a straight line in each axis's own scale — and see how far that line falls from the point the
    curator actually read. That residual is the reading's curvature expressed in the units the
    verdict is expressed in, computed from the curator's data alone, with no model, no paper and no
    assumed shape.

    It is an **over-statement, in the safe direction**, and the size of the over-statement is not a
    constant. A leave-one-out join spans two gaps where the reference spans one, so it costs more
    than the joins actually used. Measured against functions whose value is known everywhere
    (``tests/test_digitization_interpolation_cost.py``) it runs from 1.0x the true worst-point
    error at five points to 3.9x at forty — approaching the 4x a smooth curve predicts, and nowhere
    near it when the reading is coarse enough that the doubled gap covers a different shape. That
    is why nothing here divides it down: a fixed correction would under-state the cost by four-fold
    exactly where the reading is worst.

    That over-statement is about the curvature the reading *resolved*. What it cannot see at all is
    curvature the reading never resolved: a spike falling entirely between two read points leaves
    no residual at any read point, and no statistic computed from the reading can find it. So this
    is not a bound on the true cost in general — it is a measurement of how much a reading
    disagrees with itself, generous about what it can see and blind to what it cannot.

    ``window`` is the run's own ``(start, end)``, and it closes the one direction this number could
    under-state. Without it the residual is normalized by the range of everything the curator read,
    while the claim is judged over the run's window — which :func:`window_faults` requires the
    reading to *cover* and therefore permits it to exceed. A reading spanning 0-24 h judged on a run
    over 0-12 h was normalized by a range the verdict never uses, and where the unjudged half is
    where the curve does most of its moving that divided the number by 2.3x too much. Given the
    window, only the bends inside it are measured and only the reference inside it sets the scale,
    so the number is in the units the verdict is actually in. It is still optional, and omitting it
    still reports the whole reading — a reading with no document beside it has no window to be
    judged over, and inventing one would be stating what a run does from a picture of it.

    The window must lie inside what was read, which is the condition :func:`window_faults` already
    holds a reading to. One reaching past either end raises, and deliberately is not clipped to the
    span: clipping would return a number measured over a different window than the one asked for,
    with nothing saying so.

    ``budget_share`` is the number to act on: the residual carried through the same normalization
    and rescaling :func:`~reprolith.oracle.judge_curve` applies to a worst point, as a fraction of
    the digitized-figure pass threshold. Above 1.0 the reading's own straight lines are estimated
    to spend the whole budget before the model is consulted.
    """
    read = [y for _, y in series.points]
    low, high = window if window is not None else series.span
    # Same keys in the same order as the measured result below, so a consumer serializing either
    # gets one shape rather than two that happen to carry the same names.
    blank: dict[str, Any] = {
        "points": len(read),
        "window": [low, high],
        "measurable": False,
        # Why it is not measurable, because the two causes are different facts about the reading
        # and the citation line reported them as one. A reading of two points is too coarse to
        # check itself anywhere; a reading of forty whose judged window happens to fall between two
        # of them is a fine reading judged over a stretch it says nothing inside — and telling that
        # curator their forty points are "too few" is false as well as useless.
        "unmeasurable_because": None,
        "worst_at": None,
        "worst_read": None,
        "worst_interpolated": None,
        "worst_residual": None,
        "normalized": None,
        "budget_share": None,
    }
    if len(read) < 3:
        # Two points are one straight line with no interior reading to check it against. Reported
        # as not measurable rather than as zero: a reading with nothing to disagree with is not a
        # reading that agrees.
        return {**blank, "unmeasurable_because": "under-read"}

    xs = [series.x_axis.transform(x) for x, _ in series.points]
    ys = [series.y_axis.transform(y) for _, y in series.points]
    rejoined = list(read)
    for index in range(1, len(xs) - 1):
        weight = (xs[index] - xs[index - 1]) / (xs[index + 1] - xs[index - 1])
        rejoined[index] = series.y_axis.untransform(
            ys[index - 1] + weight * (ys[index + 1] - ys[index - 1])
        )
    # Interior only, and inside the window only: an endpoint has no rejoin and a residual of
    # exactly zero, so including them reports the first reading as "the worst place" whenever the
    # curve is joined perfectly — which is precisely the reading that needs no attention. A bend
    # outside the window is a bend the verdict never looks at.
    measured = [
        i for i in range(1, len(read) - 1) if low < series.points[i][0] < high
    ]
    if not measured:
        return {**blank, "unmeasurable_because": "window-holds-no-interior-point"}
    # The scale is the reference over the judged window and nothing else: the two ends, sampled the
    # way the join samples them, and every reading between. With no window given these are exactly
    # the curator's own points, so the whole-reading number is unchanged.
    edges = resample_series(series, [low, high])
    frame = [edges[0]] + [read[i] for i in measured] + [edges[1]]
    rejoined_frame = [edges[0]] + [rejoined[i] for i in measured] + [edges[1]]
    normalized = worst_point_deviation(frame, rejoined_frame)
    worst = max(measured, key=lambda i: abs(rejoined[i] - read[i]))

    # The same tolerance the claim will be judged under, read from the table rather than restated:
    # a default that moves there has to move this number with it.
    tol = default_tolerance(
        ComparisonMethod.CURVE_NORMALIZED_DISTANCE, ReferenceKind.DIGITIZED_FIGURE
    )
    scaled = (
        normalized * (tol.reproduced_within / tol.partial_within)
        if tol.partial_within > 0.0
        else normalized
    )
    return {
        "points": len(read),
        "window": [low, high],
        "measurable": True,
        "unmeasurable_because": None,
        "worst_at": series.points[worst][0],
        "worst_read": read[worst],
        "worst_interpolated": rejoined[worst],
        "worst_residual": abs(rejoined[worst] - read[worst]),
        "normalized": normalized,
        "budget_share": (
            scaled / tol.reproduced_within if tol.reproduced_within > 0.0 else float("inf")
        ),
    }


def resample_series(series: DigitizedSeries, times: Sequence[float]) -> tuple[float, ...]:
    """The digitized curve on the run's own sample grid, interpolated in the axes' own scales.

    Raises rather than extrapolate: a time outside the digitized span has no reference behind it,
    and returning the last read value there would compare the model against the edge of a picture.
    """
    # Materialized for the same reason the claims are: the grid is walked twice, to check it and
    # to sample it, and a caller passing an iterator would have it consumed by the check.
    times = tuple(times)
    if not times:
        raise ValueError(
            f"'{series.curve}' was asked for no samples: a claim resampled onto an empty grid "
            "gets no reference, which is indistinguishable from never having been digitized"
        )
    low, high = series.span
    for t in times:
        if not math.isfinite(t) or t < low or t > high:
            raise ValueError(
                f"'{series.curve}' was read over [{low}, {high}] {series.x_axis.unit} and cannot "
                f"be resampled at {t}: outside that span there is no reading, only extrapolation"
            )
    xs = [series.x_axis.transform(x) for x, _ in series.points]
    ys = [series.y_axis.transform(y) for _, y in series.points]

    resampled: list[float] = []
    for t in times:
        target = series.x_axis.transform(t)
        index = 0
        while index < len(xs) - 2 and xs[index + 1] < target:
            index += 1
        left, right = xs[index], xs[index + 1]
        weight = 0.0 if right == left else (target - left) / (right - left)
        resampled.append(series.y_axis.untransform(ys[index] + weight * (ys[index + 1] - ys[index])))
    return tuple(resampled)


def curve_reference(
    series: DigitizedSeries, *, duration: float, steps: int, first: int = 0
) -> tuple[float, ...]:
    """The digitized curve on the grid a ``duration``/``steps`` run is sampled at.

    A curve claim is judged point against point, so the reference must sit on the run's own
    ``steps + 1`` uniform samples over ``[0, duration]``. Sampling it anywhere else is a defect the
    oracle can only see as a length mismatch, and this is the one place that grid is derived from
    the same two numbers the claim already states. A window the curator did not read over raises
    here rather than being padded. ``first`` drops the samples before a claim's comparison starts
    (:attr:`reprolith.CurveClaim.judged_from`): only those from it on need a reading under them.
    """
    if steps < 1:
        raise ValueError(f"a run of {steps} steps samples no interval to compare over")
    if duration <= 0.0:
        # A window of zero returns the initial condition at every sample, and a curve judged over
        # it reproduces perfectly by construction — the shape `certify_curves` records its protocol
        # to make visible, refused here rather than published.
        raise ValueError(
            f"a window of {duration} has no curve in it: every sample is the initial condition, "
            "and a comparison over it passes whatever the model does"
        )
    return resample_series(series, [duration * i / steps for i in range(first, steps + 1)])


def in_time_unit(series: DigitizedSeries, *, factor: float, unit: str) -> DigitizedSeries:
    """The same reading with its x axis carried into the unit a model's own clock runs in.

    A figure is drawn in the unit its readers think in and a model runs in the unit its author
    declared, and those are routinely not the same: Sluka et al. 2016 plot their metabolism module
    over forty **minutes** and the deposit of it states its time in **seconds**. The reading is
    placed on a run's grid by its x numbers, so without this the two are laid against each other
    sixty-fold apart — a reference that is ordered, smooth, plausible and aligned to the wrong
    places, which is the failure :func:`time_unit_notes` exists to report.

    What converts is the axis, not the curve: every x is multiplied, the axis bounds with them,
    and the y values are untouched. On a log10 axis a positive factor is a constant shift in the
    scale the reading is joined in, so which points join to which is unchanged there too.

    The factor is the caller's, and a claim that states one publishes it — see
    :func:`reprolith.figure_claims`, whose ``time_scale`` states the factor, the unit it converts
    to, and where the factor comes from, so the conversion is on the certificate rather than
    hidden in a file of numbers already multiplied.
    """
    if not math.isfinite(factor) or factor <= 0.0:
        raise ValueError(
            f"a time conversion is a positive factor, not {factor}: an axis cannot be reversed or "
            "collapsed onto a point by a change of unit"
        )
    if not unit.strip():
        raise ValueError("a converted axis must state the unit it is now in")
    axis = series.x_axis
    return replace(
        series,
        x_axis=Axis(
            minimum=axis.minimum * factor,
            maximum=axis.maximum * factor,
            unit=unit,
            scale=axis.scale,
        ),
        points=tuple((x * factor, y) for x, y in series.points),
        strokes=tuple((a * factor, b * factor, c, d) for a, b, c, d in series.strokes),
        strokes_located_within=series.strokes_located_within * factor,
    )


def pairing_faults(
    claims: Iterable[DossierClaim],
    series: Iterable[DigitizedSeries],
    *,
    carrier: str = "this dossier",
) -> tuple[str, ...]:
    """Every way this digitization is paired with the wrong claims, named one per fault.

    The pairing is the curator's statement and the one part of the file nobody can guess, so it is
    also the part a typo, a renamed output, or a digitization read against an older document
    breaks silently. These three faults were reachable only from :func:`attach_digitized_values`,
    which is to say only from Python: a curator working at the terminal wrote the pairing, filled
    in the reading, and was told nothing until somebody else ran the join. They live here so the
    way in and the way out cannot disagree about what a bad pairing is.

    ``carrier`` names what the claims came from, because the same fault reads differently to the
    two callers: a dossier this repository ingested, or the author's own document.

    All of them are reported, never the first one only. A curator fixing one id at a time learns
    nothing about the other four.
    """
    claims, series = tuple(claims), tuple(series)
    by_claim = {s.claim_id: s for s in series}
    known = {claim.id for claim in claims}
    faults: list[str] = []
    # One file is one panel and cannot pair two curves with one claim — the reader refuses that.
    # Two files can, and nothing saw it: the join keys the readings by claim id, so the second
    # panel's curve silently replaced the first's and one of the two readings was never used.
    paired = [reading.claim_id for reading in series]
    for claim_id in sorted({c for c in paired if paired.count(c) > 1}):
        panels = sorted({r.figure for r in series if r.claim_id == claim_id})
        # The same panel twice is the ordinary slip — one file passed under two names — and it is
        # not "more than one panel". Saying it was would send a curator looking for a second
        # picture that does not exist.
        where = (
            f"more than one panel ({', '.join(panels)})" if len(panels) > 1
            else f"{paired.count(claim_id)} readings, all of them in {panels[0]}"
        )
        faults.append(
            f"claim '{claim_id}' is paired with {where}: which curve a claim reads is the "
            "curator's statement, and two of them is not one"
        )
    unpaired = sorted(set(by_claim) - known)
    if unpaired:
        faults.append(
            f"the digitization names claim(s) {', '.join(unpaired)}, which {carrier} does not "
            "carry: a reading paired with nothing is a reading of the wrong figure"
        )
    for claim in claims:
        if claim.id not in by_claim:
            continue
        if not claim.targetable:
            faults.append(
                f"claim '{claim.id}' is retained non-targetable, and giving it values would "
                "promote it into a result the paper never staked; that is a tracked revision"
            )
        elif claim.reference_data:
            faults.append(
                f"claim '{claim.id}' already carries {len(claim.reference_data)} reference "
                "value(s); a reading off the picture does not replace numbers the paper shipped"
            )
    return tuple(faults)


def panel_faults(
    series: Iterable[DigitizedSeries],
    panels: Sequence[Any],
    *,
    carrier: str = "this dossier",
) -> tuple[str, ...]:
    """Every digitization file whose readings come from more than one of the document's plots.

    One file is one panel because its axes are stated once. :func:`figure_template` will not write
    two plots into one file for that reason — but a file can be written by hand, or by an older
    template, and once the axis ranges are filled in there is nothing left to notice: the second
    panel's curves are calibrated against the first panel's axes, and what comes out is ordered,
    smooth, plausible and wrong by a constant factor.

    ``panels`` are :class:`reprolith.sedml.SedmlPanel` records. A reading paired with no plot at
    all is not reported here — that is the pairing check's finding, and saying it twice in
    different words helps nobody.
    """
    of_plot = {
        curve_id: panel for panel in panels for curve_id in panel.curve_ids
    }
    faults = []
    by_file: dict[str, list[DigitizedSeries]] = {}
    for reading in series:
        by_file.setdefault(reading.figure, []).append(reading)
    for figure, readings in by_file.items():
        found = {
            of_plot[r.claim_id].plot_id: of_plot[r.claim_id]
            for r in readings if r.claim_id in of_plot
        }
        if len(found) < 2:
            continue
        where = ", ".join(panel.label for panel in found.values())
        faults.append(
            f"the readings in {figure} come from {len(found)} of {carrier}'s plots ({where}): one "
            "file states its axes once, so the second plot's curves are calibrated against the "
            "first one's axes"
        )
    return tuple(faults)


def window_faults(
    series: Iterable[DigitizedSeries],
    windows: Sequence[tuple[float, float]],
    *,
    carrier: str = "this dossier",
    unconvertible: Container[str] = (),
) -> tuple[str, ...]:
    """Every reading that does not cover a window the document actually runs.

    Nothing is extrapolated: a claim is judged on the run's own samples, and a sample past either
    end of what the curator read raises rather than being padded with the nearest value. That
    refusal is right and it arrives late — at the join, in Python, after the curator has finished.
    A reading that starts at 0.5 h against a run that starts at 0 is a file that is internally
    perfect and cannot be used, and the two numbers that say so are both on disk while the curator
    is still at the terminal.

    A series covering *any* of the windows is not reported: a document running several time courses
    is one figure per window, and the curator read one of them.

    Windows are compared as numbers, because that is all either file states. That catches a
    reading too *narrow* for the run and nothing else: a figure read in minutes over 0-120 covers a
    run of 0-24 hours numerically, and lands every value in the wrong place. What the two files say
    about their units is compared by :func:`time_unit_notes`, which is the only thing that can see
    it.

    ``unconvertible`` names the series whose reading is in a unit the run is *known* not to be in —
    the ids :func:`time_unit_notes` spoke about. A number compared across two units is evidence of
    nothing, so those are not reported as short readings: Sluka et al. 2016 plot their metabolism
    module over forty minutes and the deposit of it runs in seconds, and calling that reading too
    narrow for its run would send a curator back to re-read a figure that is already right. They
    are still reported, because a curator who does nothing gets a claim that cannot be judged —
    but as the unit question they are, pointing at the conversion a claim can state rather than at
    the reading.
    """
    faults = []
    stated = ", ".join(f"{start:g}-{end:g}" for start, end in windows)
    for reading in series:
        xs = [x for x, _ in reading.points]
        low, high = min(xs), max(xs)
        if any(low <= start and high >= end for start, end in windows):
            continue
        if reading.claim_id in unconvertible:
            faults.append(
                f"series '{reading.claim_id}' was read over {low:g}-{high:g} "
                f"{reading.x_axis.unit} and {carrier} runs {stated} in another unit, so whether it "
                "covers the run is not a question these two numbers answer: state the conversion "
                "on the claim, or re-read the figure against the run's own clock"
            )
            continue
        faults.append(
            f"series '{reading.claim_id}' was read over {low:g}-{high:g} "
            f"{reading.x_axis.unit}, and {carrier} runs {stated}: a claim judged over that window "
            "needs values outside what was read, and nothing here is extrapolated"
        )
    return tuple(faults)


def _conversion_instruction(ratio: float | None, field: str) -> str:
    """What to do about two files in different units, which is not always "fix one of them".

    These notes used to end by saying one of the two files names the wrong unit. That was true
    when nothing could convert a reading, and it stopped being true the day a claim could state
    the conversion: Sluka et al. 2016 draw their acetaminophen curve in µg/mL against a model
    reading mol/L, and their metabolism figure over minutes against a deposit whose clock is
    seconds, and in neither case is any file wrong. Told the file is wrong, a curator goes and
    changes something that was right.

    So the note names the remedy instead, and names the **factor** where the two units are
    commensurable — a figure in minutes against a run in seconds needs 60, and saying so is the
    difference between a finding and an instruction. Where they are not — a mass per volume
    against a molar concentration — the conversion needs a quantity neither file states, and that
    is what it says.
    """
    if ratio is None:
        return (
            f"the two are not commensurable, so the conversion needs a quantity neither file "
            f"states (a molar mass, say): state it as the claim's {field} — the factor, the unit "
            "it converts to, and where the factor comes from — or re-read the figure against the "
            "unit the model uses"
        )
    return (
        f"state the conversion as the claim's {field}, whose factor is {1 / ratio:g}, or re-read "
        "the figure against the unit the model uses; neither file is necessarily wrong, and the "
        "comparison is made in the figure's numbers until one of the two happens"
    )


def time_unit_notes(
    series: Iterable[DigitizedSeries], model_sbml: str, *, carrier: str = "this model"
) -> tuple[str, ...]:
    """What each reading's x axis says, against the unit the model's own clock is in.

    Every time-course reference is put on the run's sample grid by its x values, and both files
    state a unit that nothing compared. A figure read in minutes against a model running in hours
    is not caught by the window check — 0-120 covers 0-24 as numbers — and produces a reference
    that is ordered, smooth, plausible, and aligned to the wrong places.

    **Reported, never a refusal.** Which of the two is wrong is not this function's to decide: the
    deposited metformin models declare their time unit as ``multiplier="3600" scale="2"``, which
    SBML reads as 360000 seconds, while the paper's figures and the shipped recipe are in hours. A
    refusal there would reject a correct reading on the strength of a wrong declaration, and this
    repository's rule is that a fix which can only be one-directional should be.

    Nothing is said when either unit cannot be read, or when the model states none: an absence is
    not a disagreement. Raises ``ValueError`` if the model is not parseable SBML.
    """
    from .ingest import UNSTATED_UNIT
    from .manuscript_values import _unit_ratio, _units_known_to_differ, model_time_unit

    declared = model_time_unit(model_sbml)
    if declared == UNSTATED_UNIT:
        return ()
    notes = []
    for reading in series:
        stated = reading.x_axis.unit
        # The test a *report* needs: a line asserting that two files disagree has to establish
        # it, and a unit nobody here can parse is not evidence of anything. The refusing form of
        # this question — used where not comparing is the safe answer — is `_units_differ`.
        if not _units_known_to_differ(stated, declared):
            continue
        ratio = _unit_ratio(stated, declared)
        notes.append(
            f"series '{reading.claim_id}' was read against an x axis in {stated}, and {carrier} "
            f"states its time in {declared}"
            + (f", which is {ratio:g} times as large" if ratio is not None else "")
            + ": the reading is placed on the run's grid by those numbers, so "
            + _conversion_instruction(ratio, "time_scale")
        )
    return tuple(notes)


def value_unit_notes(
    series: Iterable[DigitizedSeries],
    sedml: str,
    model_sbml: str,
    *,
    carrier: str = "this model",
) -> tuple[str, ...]:
    """What each reading's y axis says, against the unit the model reads that curve's output in.

    The other axis, and the one a curator is likelier to get wrong: the same paper plots the same
    tissue twice, once in mg and once in nmol, and a reading of one panel paired with the other's
    curve is a file that is internally perfect. The unit is composed from the model's own
    declarations — a species is read as a concentration, so its substance unit over its
    compartment's — and the document is what says which species a given curve reads.

    Nothing is said unless the curve reads exactly one model output — a species, read as a
    concentration, or a parameter, read as its own value. A normalized or summed trace is an
    expression, and no single declared unit is the unit of one. **Reported, never a refusal**, for the reason :func:`time_unit_notes` gives.

    Raises ``ValueError`` if either document is not parseable.
    """
    from .ingest import UNSTATED_UNIT
    from .manuscript_values import _unit_ratio, _units_known_to_differ, claim_units
    from .sedml import sedml_curve_targets

    targets = sedml_curve_targets(sedml)
    notes = []
    for reading in series:
        reads = targets.get(reading.claim_id, ())
        if len(reads) != 1:
            continue  # not one output, so not one unit — and the pairing check speaks to the rest
        try:
            declared = claim_units(model_sbml, reads[0])
        except ValueError:
            continue  # a curve reading something this model does not declare is a pairing fault
        stated = reading.y_axis.unit
        if declared == UNSTATED_UNIT or not _units_known_to_differ(stated, declared):
            continue
        ratio = _unit_ratio(stated, declared)
        notes.append(
            f"series '{reading.claim_id}' was read against a y axis in {stated}, and {carrier} "
            f"reads '{reads[0]}' in {declared}"
            + (f", which is {ratio:g} times as large" if ratio is not None else "")
            + ": the reading becomes that claim's reference values as they stand, so "
            + _conversion_instruction(ratio, "value_scale")
        )
    return tuple(notes)


def attach_digitized_values(
    claims: Iterable[DossierClaim],
    series: Iterable[DigitizedSeries],
    *,
    times: Sequence[float],
) -> tuple[DossierClaim, ...]:
    """Give each paired claim the curve read off its figure, on the grid ``times`` samples.

    A claim with no series is returned untouched — still figure-referenced, still abstaining —
    because a partial digitization is a partial digitization and not a reason to guess the rest.
    The reference kind is always ``digitized-figure``: a value read off a picture cannot be
    recorded as a printed number, so the wider band it is judged in is not escapable from here.
    """
    # Both are read twice — once to check the pairing, once to apply it — so a caller passing a
    # generator would otherwise have its claims consumed by the check and get an empty result.
    claims, series = tuple(claims), tuple(series)
    faults = pairing_faults(claims, series)
    if faults:
        raise ValueError("; ".join(faults))
    by_claim = {s.claim_id: s for s in series}

    attached: list[DossierClaim] = []
    for claim in claims:
        reading = by_claim.get(claim.id)
        if reading is None:
            attached.append(claim)
            continue
        # Resampled first: an unusable grid is the grid's fault, and deriving the judged window
        # from it before it has been checked reports that as a missing minimum.
        values = resample_series(reading, times)
        attached.append(DossierClaim(
            id=claim.id,
            quantity=claim.quantity,
            conditions=claim.conditions,
            source_location=(
                f"{claim.source_location}; values from "
                f"{reading.source_line(window=(min(times), max(times)))}"
            ),
            targetable=True,
            reference_kind=ReferenceKind.DIGITIZED_FIGURE,
            reference_data=values,
        ))
    return tuple(attached)


#: The fields a template leaves for the curator, in the order the file lists them.
_FILL_IN = (
    ("figure", "which figure and panel you read"),
    ("digitizer", "the tool that read it, with its version"),
)


def figure_template(sedml: str, *, panel: str | None = None) -> dict[str, Any]:
    """A digitization file for the curves a document plots, with the claim pairing filled in.

    The pairing is the one mechanical part of this file and the one nobody can guess: a claim id
    read off a SED-ML document is ``plot_0__plot_0_0_0__plot_0_0_1``, it has to match exactly, and
    a digitization paired with an id the dossier does not carry is refused. So the template writes
    the ids and the curve each one plots, and leaves everything that is a *reading* blank — the
    figure, the tool, both axis ranges, and every point. None of those can be derived from a
    document, and a template that filled in an axis range would be stating what a picture shows.

    A curve the document already ships values for gets no stub, with the reason: those are the
    paper's own recorded points, and a reading of a picture of them is a downgrade.

    One file is one panel, so a document plotting more than one figure has to be told which. The
    axes are stated once per file and every series in it was read off them; writing two plots'
    curves into one file would hand the curator a single pair of axis ranges for two pictures, and
    the second panel's readings would be calibrated against the first panel's axes — ordered,
    smooth, plausible and wrong by a constant factor, which is precisely what the axis-range
    refusal exists to catch and cannot see once it is baked into the file. Which of a paper's
    figures a plot is remains the curator's statement, so this refuses and lists them rather than
    picking one or splitting on a guess.
    """
    from .sedml import enumerate_sedml_claims, enumerate_sedml_panels

    all_panels = enumerate_sedml_panels(sedml)
    readable = {p.plot_id: p for p in all_panels}
    if panel is not None and panel not in readable:
        known = ", ".join(p.label for p in all_panels) or "none"
        raise ValueError(
            f"this document has no plot '{panel}'; it plots {known}"
        )
    # Only a panel with a curve that needs reading is a panel there is a choice between: one whose
    # curves the document already ships values for has nothing to digitize, and asking a curator
    # to choose between the one figure they can read and one they must not is a question with a
    # single answer.
    needs_reading = {
        claim.id for claim in enumerate_sedml_claims(sedml)
        if claim.targetable and not claim.reference_data
    }
    panels = [p for p in all_panels if needs_reading.intersection(p.curve_ids)]
    if panel is None and len(panels) > 1:
        raise AmbiguousPanel(
            "one digitization file is one figure panel, and this document plots "
            f"{len(panels)}: {', '.join(p.label for p in panels)}. Name the one you read — its "
            "axes are stated once per file, and two panels' curves under one pair of axis ranges "
            "is a reading calibrated against the wrong picture"
        )
    chosen = readable.get(panel) if panel is not None else (panels[0] if panels else None)
    within = set(chosen.curve_ids) if chosen is not None else set()

    claims = enumerate_sedml_claims(sedml)
    series, notes = [], []
    if chosen is not None:
        notes.append(f"these curves are your document's plot {chosen.label}")
    for claim in claims:
        if claim.id not in within:
            continue
        # A curve inside a plot is non-targetable for exactly one reason: the document plots it
        # from a data file it ships. Skipping it silently said nothing about the panel's other
        # curve — and whether the values were loaded decided whether the curator was told, which
        # is a fact about this call and not about their document.
        if not claim.targetable or claim.reference_data:
            notes.append(
                f"'{claim.id}' ({claim.quantity}) is plotted from values your document ships "
                f"({claim.source_location}), so it needs no reading: a digitization of a picture "
                "of them would replace your own recorded points"
            )
            continue
        series.append({"claim": claim.id, "curve": claim.quantity, "points": []})
    if not series:
        notes.append(
            "this document plots no curve that needs a reading, so there is nothing to digitize"
        )
    else:
        # Said here because here is where it is actionable: after the curve is read, "you read it
        # too coarsely" costs the curator the reading. A flawless five-point reading of an oral PK
        # curve misses the curve it was read off by 0.25 against a 0.20 pass budget, and a
        # ten-point one by 0.09 (tests/test_digitization_interpolation_cost.py).
        notes.append(
            "read about twenty points per curve, and more where it bends: between two of your "
            "readings the reference is a straight line, and a flawless five-point reading of a "
            "PK-shaped curve already misses it by more than the whole tolerance"
        )
    return {
        "figure": "",
        "digitizer": "",
        "x_axis": {"minimum": None, "maximum": None, "unit": ""},
        "y_axis": {"minimum": None, "maximum": None, "unit": "", "scale": "linear"},
        "series": series,
        "notes": notes,
    }


def unfilled_figure(record: Mapping[str, Any]) -> tuple[str, ...]:
    """Which of a template's blanks are still blank, named one per line.

    A template handed straight back is the ordinary mistake. Reading it would refuse on whichever
    blank it happened to reach first, which says nothing about the other four; this says what is
    left to write.
    """
    unfilled = [
        f"'{field}' is blank — {what}"
        for field, what in _FILL_IN
        if not str(record.get(field) or "").strip()
    ]
    for which in ("x_axis", "y_axis"):
        axis = record.get(which)
        if not isinstance(axis, Mapping):
            unfilled.append(f"'{which}' is missing — the range and unit the curve was read against")
            continue
        for key in ("minimum", "maximum"):
            value = axis.get(key)
            if value is None or isinstance(value, str) and not value.strip():
                unfilled.append(f"'{which}.{key}' is blank — where that end of the axis sits")
        if not str(axis.get("unit") or "").strip():
            unfilled.append(f"'{which}.unit' is blank — what the axis measures")
    for entry in record.get("series") or ():
        if isinstance(entry, Mapping) and not (entry.get("points") or ()):
            unfilled.append(
                f"'{entry.get('claim', '?')}' has no points — the curve has not been read yet"
            )
    return tuple(unfilled)


__all__ = [
    "AmbiguousPanel",
    "Axis",
    "AxisScale",
    "DigitizedSeries",
    "attach_digitized_values",
    "curve_reference",
    "figure_template",
    "interpolation_cost",
    "pairing_faults",
    "panel_faults",
    "read_digitized_figure",
    "resample_series",
    "series_resolution",
    "unfilled_figure",
    "window_faults",
]
