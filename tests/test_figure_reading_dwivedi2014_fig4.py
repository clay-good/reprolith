"""Dwivedi et al. 2014's Figure 4c: doses drawn as strokes, placed only as well as the picture places them.

The anti-IL-6 deposit (BIOMD0000000535) reproduces this panel's peaks, but each dose is drawn as a
vertical stroke inside one pixel column, and a reading of points interpolated across it, a ramp the
figure never draws, so the claims failed at every dose whatever the model did. The strokes are now
recorded as the range they cover, and how precisely a stroke sits along x is measured off the
picture: its two lines' jumps for one dose are drawn up to two columns apart. Pinned here: the
measurement, the certificate, that the bounds are what decides it, and how much dose error this
figure can see at all.
"""

from __future__ import annotations

import importlib
import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[1]
_DATASETS = _REPO / "datasets"
_FIGURE = _DATASETS / "figures" / "Dwivedi2014_figure4"
_MANIFEST = json.loads((_FIGURE / "manifest.json").read_text(encoding="utf-8"))
_ENTRY = json.loads((_DATASETS / "pkpd_claims.json").read_text(encoding="utf-8"))["entries"][
    "BIOMD0000000535"
]
_CERTIFICATE = _DATASETS / "milestone" / "certificates" / "BIOMD0000000535.json"


def _missing(*modules: str) -> bool:
    for module in modules:
        try:
            importlib.import_module(module)
        except ImportError:
            return True
    return False


_RUN: list[tuple[dict, dict]] = []


def _run_digitizer() -> tuple[dict, dict]:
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
            reading = json.loads((copy / "fig4c.json").read_text(encoding="utf-8"))
        _RUN.append((reading, json.loads(done.stdout.splitlines()[0])))
    return _RUN[0]


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_the_committed_reading_is_what_the_image_gives() -> None:
    assert _run_digitizer()[0] == json.loads((_FIGURE / "fig4c.json").read_text(encoding="utf-8"))


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_the_picture_places_a_jump_to_two_columns() -> None:
    """Measured off the picture, not chosen: the 500 mg line jumps two columns after the 200 mg
    line at week 8, and in the same column at weeks 0 and 4."""
    reading, report = _run_digitizer()
    assert report["stroke_spread_columns"] == 2.0
    column = reading["series"][0]["strokes"][0][1] - reading["series"][0]["strokes"][0][0]
    assert reading["strokes_located_within"] == pytest.approx(2 * column, abs=1e-3)
    # Every dose of each line is a stroke: one near each of weeks 0, 4 and 8.
    for series in reading["series"]:
        weeks = {round(x_from / 4) * 4 for x_from, *_ in series["strokes"]}
        assert weeks == {0, 4, 8}


def test_the_published_certificate() -> None:
    certificate = json.loads(_CERTIFICATE.read_text(encoding="utf-8"))
    verdicts = {a["claim_id"]: a["verdict"] for a in certificate["assessments"]}
    assert verdicts == {"fig4c-Ab-500mg": "reproduced", "fig4c-Ab-200mg": "reproduced"}
    # Qualified by the hours clock it shares with 537, so not a clean pass.
    assert certificate["overall"] == "partially-reproduced"
    for assessment in certificate["assessments"]:
        assert "judged against the range it covers" in assessment["protocol"]


def _certify(claims):
    from reprolith import PaperIdentity, certify_curves, engine_pin

    sbml = (_DATASETS / _ENTRY["model_file"]).read_text(encoding="utf-8")
    certificate = certify_curves(
        sbml, paper=PaperIdentity(title="t", doi=""), engine_pin=engine_pin(), claims=claims,
    )
    return [a.verdict.value for a in certificate.assessments]


@pytest.mark.skipif(_missing("COPASI"), reason="the optional 'engine' extra is not installed")
def test_the_strokes_are_what_decide_it_and_a_wrong_dose_still_shows() -> None:
    from reprolith import figure_claims

    claims = figure_claims(_ENTRY["figure_claims"], base_dir=_DATASETS)
    assert _certify([replace(c, bounds=()) for c in claims]) == ["failed", "failed"]

    def dosed(factor: float):
        return [
            replace(c, parameter_overrides=(("Dose", c.parameter_overrides[0][1] * factor),))
            for c in claims
        ]

    # What this figure can see: half the dose, and 1.4 times it, are not reproductions. Between
    # 0.7 and 1.3 times it the curves pass — the digitized-figure band on a curve whose tails are
    # small against a 1,400 nmol/l axis, and the reason the docs state the range beside the pass.
    assert "reproduced" not in _certify(dosed(0.5))
    assert "reproduced" not in _certify(dosed(1.4))
    assert _certify(dosed(1.3)) == ["reproduced", "reproduced"]
