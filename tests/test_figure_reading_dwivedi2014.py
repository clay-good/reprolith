"""A panel with no box, ticks drawn inward, and a deposit that ships one regimen of the three.

Dwivedi et al. 2014's Figure 3a is the paper's own simulation of serum CRP under placebo and under
8 mg/kg anti-IL-6R antibody every four and every two weeks. It was blocked on one line of geometry:
the panel is drawn with an L-shaped pair of axes rather than a closed frame, and the digitizer
could only locate a panel by its frame. It now locates one by its two axis lines (``axes: open``),
still measured from the picture rather than stated by a curator.

Three things about it are worth testing beyond "the model reproduces it".

The **ticks are drawn inward**, inside the plotting area, and their JPEG fringe is a faint wash of
colour the trace gives to whichever line it fits best: unpainted, the week-8 tick put a 15-point
spike in the Q4W curve. Each tick is painted out where the scan found it.

The **two labelled ticks that cannot be seen** — 100 lies under the placebo line, 50 is the
corner — are left out of the labels, and the calibration still checks the pairing: the gap makes a
wrong label set uneven.

And **the deposit does not ship the figure's run**. Its week-2, 6 and 10 events add ``DoseQ2W``,
which is 0, so as shipped it is the Q4W arm, at 300 mg and at a Kd of 2.5 pmol/l. The figure is
560 mg (8 mg/kg for 70 kg, per BioModels' curation notes) at the 1 nmol/l the paper states it
assigned, and at the shipped Kd the curves are 70 to 97 points of baseline away.
"""

from __future__ import annotations

import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest
from reprolith import ReferenceKind, Verdict, figure_claims, read_digitized_figure

_REPO = Path(__file__).resolve().parents[1]
_DATASETS = _REPO / "datasets"
_FIGURE = _DATASETS / "figures" / "Dwivedi2014_figure3"
_MANIFEST = json.loads((_FIGURE / "manifest.json").read_text(encoding="utf-8"))
_ENTRY = json.loads((_DATASETS / "pkpd_claims.json").read_text(encoding="utf-8"))["entries"][
    "BIOMD0000000537"
]
#: The deposit's antibody off-rate; its on-rate is 1000, so this over that is the Kd in nmol/l.
_UNBIND = "mw1c4bc9c3_52ad_4ef7_bf7f_97b0e2101ead"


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


def _claims() -> dict[str, dict]:
    return {record["claim_id"]: record for record in _ENTRY["figure_claims"]}


def test_each_regimen_is_the_deposits_two_dose_inputs_read_off_its_events() -> None:
    """Q2W is not "both inputs at 560": the week-0, 4 and 8 events add Dose *and* DoseQ2W.

    So Q2W at 8 mg/kg every two weeks is Dose 0 and DoseQ2W 560 — setting both would give 1120 mg
    at weeks 0, 4 and 8 — and Q4W is the other way round. Placebo is neither.
    """
    regimens = {
        claim_id: (overrides["Dose"], overrides["parameter_1"])
        for claim_id, overrides in (
            (cid, record["parameter_overrides"]) for cid, record in _claims().items()
        )
    }
    assert regimens == {
        "fig3a-CRP-placebo": (0.0, 0.0),
        "fig3a-CRP-Q4W": (560.0, 0.0),
        "fig3a-CRP-Q2W": (0.0, 560.0),
    }
    for record in _claims().values():
        # The paper's stated Kd, 1 nmol/l, on the deposit's on-rate of 1000.
        assert record["parameter_overrides"][_UNBIND] == 1000.0
        # The deposit computes the figure's y quantity itself, so no value conversion is stated.
        assert record["species"] == "CRP____of_baseline" and "value_scale" not in record
        assert record["time_scale"]["factor"] == 168.0 and record["time_scale"]["unit"] == "h"


def test_only_the_claims_that_rest_on_an_assumption_are_qualified_by_one() -> None:
    """A flat placebo curve is the same under any clock and any body weight."""
    recorded = {assumption["id"]: assumption for assumption in _ENTRY["assumptions"]}
    assert set(recorded) == {"undeclared-time-unit-read-as-hours", "body-weight"}
    assert all(assumption["load_bearing"] for assumption in recorded.values())
    for claim_id, record in _claims().items():
        if claim_id == "fig3a-CRP-placebo":
            assert record["assumption_qualified"] is False
            assert record["rests_on_assumptions"] == []
        else:
            assert record["assumption_qualified"] is True
            assert set(record["rests_on_assumptions"]) == set(recorded)


def test_the_claims_are_judged_on_the_runs_clock_over_the_window_the_panel_was_read_on() -> None:
    curves = figure_claims(_ENTRY["figure_claims"], base_dir=_DATASETS)
    assert len(curves) == 3
    for curve in curves:
        assert curve.reference_kind is ReferenceKind.DIGITIZED_FIGURE
        assert "placed on the run's clock in h by x168" in curve.cited_source
        assert curve.duration == 2008.0
    # The reading runs from before week 0 to 11.96 weeks: the lines are drawn from the y axis, a
    # sixth of a week before the week-0 tick, and that is read rather than snapped onto the tick.
    for series in read_digitized_figure((_FIGURE / "fig3a.json").read_text(encoding="utf-8")):
        xs = [x for x, _ in series.points]
        assert min(xs) < 0.0 < 2008.0 / 168.0 <= max(xs)


def test_the_published_certificate_reproduces_all_three_curves() -> None:
    certificate = json.loads(
        (_DATASETS / "milestone" / "certificates" / "BIOMD0000000537.json").read_text(
            encoding="utf-8"
        )
    )
    verdicts = {a["claim_id"]: a["verdict"] for a in certificate["assessments"]}
    assert verdicts == {
        "fig3a-CRP-placebo": Verdict.REPRODUCED.value,
        "fig3a-CRP-Q4W": Verdict.REPRODUCED.value,
        "fig3a-CRP-Q2W": Verdict.REPRODUCED.value,
    }
    # Two of the three rest on load-bearing assumptions, so the paper is not a clean pass.
    assert certificate["overall"] == "partially-reproduced"
    assert {a["id"] for a in certificate["assumptions"]} == {
        "undeclared-time-unit-read-as-hours", "body-weight",
    }


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_open_axes_are_located_where_a_frame_is_refused() -> None:
    """The reason for the mode, on a synthetic L: `_frame` finds no box, `_open_axes` finds the L."""
    import numpy as np

    digitizer = _digitizer()
    picture = np.full((300, 400, 3), 255.0)
    picture[250:253, 40:380] = 0.0   # x axis, three rows of ink
    picture[20:253, 40:43] = 0.0     # y axis, three columns of ink
    ink = digitizer._ink(picture)
    with pytest.raises(ValueError, match="no frame found"):
        digitizer._frame(ink)
    top, bottom, left, right = digitizer._open_axes(ink)
    assert (top, right) == (20.0, 379.0)
    assert bottom == pytest.approx(251.0) and left == pytest.approx(41.0)
    # A picture with no axis at all is refused rather than given a panel.
    with pytest.raises(ValueError, match="no axis pair found"):
        digitizer._open_axes(digitizer._ink(np.full((300, 400, 3), 255.0)))


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_a_wrong_label_set_across_the_hidden_ticks_is_refused() -> None:
    """Two labelled ticks cannot be seen, and the labels say which by leaving them out.

    That is checked rather than trusted: the gap is uneven where a wrong label set would be even.
    """
    digitizer = _digitizer()
    found = sorted(_report()["y_ticks_px"], reverse=True)
    (panel,) = _MANIFEST["panels"]
    assert panel["y_ticks"] == [60, 70, 80, 90, 110]
    digitizer._calibrate(found, panel["y_ticks"], "y")
    for wrong in ([60, 70, 80, 90, 100], [50, 60, 70, 80, 90], [60, 70, 80, 100, 110]):
        with pytest.raises(ValueError, match="from evenly spaced"):
            digitizer._calibrate(found, wrong, "y")


def _report() -> dict:
    return json.loads(_run_digitizer()[1].splitlines()[0])


_RUN: list[tuple[dict, str]] = []


def _run_digitizer() -> tuple[dict, str]:
    """Read the committed manifest into a scratch copy, once: (reading, printed report)."""
    if not _RUN:
        import tempfile

        with tempfile.TemporaryDirectory() as scratch:
            copy = Path(scratch)
            for name in ("manifest.json", _MANIFEST["image"]):
                (copy / name).write_bytes((_FIGURE / name).read_bytes())
            done = subprocess.run(
                [sys.executable, str(_REPO / "scripts" / "digitize_figure_panels.py"),
                 str(copy / "manifest.json")],
                check=True, capture_output=True, text=True, encoding="utf-8",
            )
            reading = json.loads((copy / "fig3a.json").read_text(encoding="utf-8"))
        _RUN.append((reading, done.stdout))
    return _RUN[0]


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_the_committed_reading_is_what_the_image_gives() -> None:
    assert _run_digitizer()[0] == json.loads(
        (_FIGURE / "fig3a.json").read_text(encoding="utf-8")
    )


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_the_inward_ticks_are_painted_out_and_took_no_line_with_them() -> None:
    """What the ticks removed is reported, and it is fringe: no red or yellow-green at all.

    The cyan it removed is the wash the week-8 tick put in that line's column — the cyan curve is
    over two hundred rows away from every tick — and the covered Q4W line is *shared* with the
    Q2W line over it for its first two weeks rather than skipped, which the unpainted week-0 tick
    prevented.
    """
    report = _report()
    (ticks,) = [b for b in report["blanked"] if b["region"] == "inward ticks"]
    assert ticks["count"] == 7 + 5
    assert ticks["pixels"]["#CC4F55"] == 0 and ticks["pixels"]["#D1DC98"] == 0
    q4w = next(s for s in report["series"] if "every 4 weeks" in s["curve"])
    assert q4w["shared"] > 50


@pytest.mark.skipif(
    _missing("COPASI", "libsbml"),
    reason="the optional 'engine' extra (python-copasi, python-libsbml) is not installed",
)
def test_the_stated_kd_and_each_curves_own_regimen_are_what_decide_it() -> None:
    """Each override must be visible: drop the paper's Kd, or swap the regimens, and it fails."""
    from dataclasses import replace

    from reprolith import PaperIdentity, certify_curves, engine_pin

    sbml = (_DATASETS / _ENTRY["model_file"]).read_text(encoding="utf-8")
    paper = PaperIdentity(**_ENTRY["paper"])
    curves = {c.claim_id: c for c in figure_claims(_ENTRY["figure_claims"], base_dir=_DATASETS)}

    def verdict(claim):
        (assessment,) = certify_curves(
            sbml, paper=paper, engine_pin=engine_pin(), claims=[claim]
        ).assessments
        return assessment.verdict

    q2w = curves["fig3a-CRP-Q2W"]
    assert verdict(q2w) is Verdict.REPRODUCED
    shipped_kd = tuple((k, 2.5 if k == _UNBIND else v) for k, v in q2w.parameter_overrides)
    assert verdict(replace(q2w, parameter_overrides=shipped_kd)) is Verdict.FAILED
    q4w_regimen = curves["fig3a-CRP-Q4W"].parameter_overrides
    assert verdict(replace(q2w, parameter_overrides=q4w_regimen)) is not Verdict.REPRODUCED
