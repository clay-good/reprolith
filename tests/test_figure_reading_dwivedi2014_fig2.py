"""Dwivedi et al. 2014's Figure 2d: a log axis, a y axis the curves hide, and a judged start.

The healthy-volunteer deposit (BIOMD0000000534) is the one its curation ties to Figures 2c-d, and
both are drawn on a logarithmic y axis, which the digitizer could not calibrate. Figure 2d also
hides its y axis: every line's opening rise is drawn straight up it. And a log axis cannot draw the
zero each compartment starts at, so the reading begins where the lines enter the axes, which is
where the claims' comparison starts. Each of the three is pinned here to the number it was built
from.
"""

from __future__ import annotations

import importlib
import json
import math
import subprocess
import sys
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[1]
_DATASETS = _REPO / "datasets"
_FIGURE = _DATASETS / "figures" / "Dwivedi2014_figure2"
_MANIFEST = json.loads((_FIGURE / "manifest.json").read_text(encoding="utf-8"))
_ENTRY = json.loads((_DATASETS / "pkpd_claims.json").read_text(encoding="utf-8"))["entries"][
    "BIOMD0000000534"
]
_CERTIFICATE = _DATASETS / "milestone" / "certificates" / "BIOMD0000000534.json"


def _missing(*modules: str) -> bool:
    for module in modules:
        try:
            importlib.import_module(module)
        except ImportError:
            return True
    return False


_RUN: list[tuple[dict, dict]] = []


def _run_digitizer() -> tuple[dict, dict]:
    """Read the committed manifest into a scratch copy, once: (reading, report)."""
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
            reading = json.loads((copy / "fig2d.json").read_text(encoding="utf-8"))
        _RUN.append((reading, json.loads(done.stdout.splitlines()[0])))
    return _RUN[0]


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_the_committed_reading_is_what_the_image_gives() -> None:
    assert _run_digitizer()[0] == json.loads((_FIGURE / "fig2d.json").read_text(encoding="utf-8"))


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_the_covered_axis_shows_only_a_stub_and_both_ticks_are_found_under_the_curves() -> None:
    report = _run_digitizer()[1]
    top, stub_end = report["y_axis_shows_rows"]
    _, bottom, _, _ = report["frame_px"]
    assert stub_end - top < 0.1 * (bottom - top)
    # Both labelled decades are found, and both below the stub: over the column the curves cover.
    assert len(report["y_ticks_px"]) == 2
    assert all(row > stub_end for row in report["y_ticks_px"])
    assert len(report["x_ticks_px"]) == 3


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_the_log_axis_is_calibrated_in_decades() -> None:
    """Pixel rows are linear in the log, so a value read halfway between the two ticks is
    ten to the 1.5, not the arithmetic 55 a linear calibration through 10 and 100 would give."""
    reading, report = _run_digitizer()
    assert reading["y_axis"]["scale"] == "log10"
    low, high = sorted(report["y_ticks_px"])
    per_decade = high - low
    top_value = reading["y_axis"]["maximum"]
    # The axis top is (low - top) pixels above the 10^2 tick: that many decades over 100.
    expected = 100.0 * 10 ** ((low - report["frame_px"][0]) / per_decade)
    assert top_value == pytest.approx(expected, rel=1e-4)


def test_the_claims_are_judged_from_where_the_lines_enter_the_axes() -> None:
    reading = json.loads((_FIGURE / "fig2d.json").read_text(encoding="utf-8"))
    first_week = min(s["points"][0][0] for s in reading["series"])
    for claim in _ENTRY["figure_claims"]:
        start = claim["judged_from"]
        # The first whole hour the reading covers: the start is on the run's 1 h grid, and no
        # sample is judged that the reading would have had to extrapolate to.
        assert start == math.ceil(first_week * claim["time_scale"]["factor"])
        assert claim["duration"] / claim["steps"] == 1.0


def test_the_serum_line_is_read_but_not_claimed() -> None:
    reading = json.loads((_FIGURE / "fig2d.json").read_text(encoding="utf-8"))
    assert "fig2d-Ab-serum" in {s["claim"] for s in reading["series"]}
    assert "fig2d-Ab-serum" not in {c["claim_id"] for c in _ENTRY["figure_claims"]}


def test_the_deposit_restarts_its_fourth_dose() -> None:
    """The finding every claim states: the week-12 event assigns the *initial* antibody plus the
    dose, so the deposit's fourth dose starts from nothing where the paper's adds to the third."""
    sbml = (_DATASETS / _ENTRY["model_file"]).read_text(encoding="utf-8")
    assert 'id="Metabolite_6"' in sbml and 'name="Initial for Ab"' in sbml
    for claim in _ENTRY["figure_claims"]:
        assert "Metabolite_6" in claim["quantity"]


def test_the_published_certificate() -> None:
    certificate = json.loads(_CERTIFICATE.read_text(encoding="utf-8"))
    verdicts = {a["claim_id"]: a["verdict"] for a in certificate["assessments"]}
    assert verdicts == {"fig2d-Ab-liver": "reproduced", "fig2d-Ab-gut": "partial"}
    assert certificate["overall"] == "partially-reproduced"
    for assessment in certificate["assessments"]:
        assert assessment["assumption_qualified"]
        assert "judged over [33.0, 2657.0]" in assessment["protocol"]


def test_the_published_recipe_and_its_sed_ml_say_where_the_comparison_starts() -> None:
    """The dossier holds the reference from hour 33 on, so the recipe beside it must say so.

    Before it did, the bundle published ``0-2657`` at 2,657 steps next to a reference of 2,625
    values: a reader re-running the recipe had more samples than the reference and nothing saying
    which ones it covers. SED-ML states the same thing natively, as ``outputStartTime``, and an
    independent reader is asked whether it agrees.
    """
    from reprolith import build_bundle_sedml
    from reprolith.persistence import bundle_from_dict

    record = json.loads(
        (_DATASETS / "milestone" / "bundles" / "BIOMD0000000534.json").read_text(encoding="utf-8")
    )
    dossier = json.loads(
        (_DATASETS / "milestone" / "dossiers" / "BIOMD0000000534.json").read_text(encoding="utf-8")
    )
    for step in record["recipe"]:
        assert step["window"] == [33.0, 2657.0]
        (claim,) = [c for c in dossier["claims"] if c["id"] == step["claim_id"]]
        assert len(claim["reference_data"]) == step["steps"] - 33 + 1

    exported = build_bundle_sedml(
        bundle_from_dict(record),
        (_DATASETS / _ENTRY["model_file"]).read_text(encoding="utf-8"),
    )
    assert exported.unexpressed == ()
    assert 'outputStartTime="33.0"' in exported.sedml
    assert 'numberOfSteps="2624"' in exported.sedml
    libsedml = pytest.importorskip(
        "libsedml", reason="the optional 'validate' extra (python-libsedml) is not installed"
    )
    document = libsedml.readSedMLFromString(exported.sedml)
    assert document.getNumErrors() == 0, document.getErrorLog().toString()
    simulation = document.getSimulation(0)
    assert (simulation.getOutputStartTime(), simulation.getOutputEndTime(),
            simulation.getNumberOfSteps()) == (33.0, 2657.0, 2624)
