"""Demin et al. 2013's Figure 3a, read off faint grey axes and certified with no assumption.

The panel is the one the faint open-axes mode and gridline painting were built for: an L drawn at a
third of black, a grey gridline at every quarter day, and four zileuton doses in four colours. The
deposit states its own clock as a rule and its doses as parameters, so the certificate is the third
clean pass in the PK/PD set.
"""

from __future__ import annotations

import importlib
import json
import subprocess
import sys
from pathlib import Path

import pytest

_REPO = Path(__file__).resolve().parents[1]
_DATASETS = _REPO / "datasets"
_FIGURE = _DATASETS / "figures" / "Demin2013_figure3"
_MANIFEST = json.loads((_FIGURE / "manifest.json").read_text(encoding="utf-8"))
_ENTRY = json.loads((_DATASETS / "pkpd_claims.json").read_text(encoding="utf-8"))["entries"][
    "BIOMD0000000490"
]
_CERTIFICATE = _DATASETS / "milestone" / "certificates" / "BIOMD0000000490.json"


def _missing(*modules: str) -> bool:
    for module in modules:
        try:
            importlib.import_module(module)
        except ImportError:
            return True
    return False


def test_the_claims_set_only_the_dose_the_legend_names() -> None:
    """Nothing is assumed: each claim overrides the deposit's own dose parameter and nothing else."""
    doses = {400.0, 600.0, 800.0, 1000.0}
    assert {c["parameter_overrides"]["DOSE_zf"] for c in _ENTRY["figure_claims"]} == doses
    for claim in _ENTRY["figure_claims"]:
        assert set(claim["parameter_overrides"]) == {"DOSE_zf"}
        assert claim["assumption_qualified"] is False
        assert claim["rests_on_assumptions"] == []
    assert "assumptions" not in _ENTRY


def test_the_clock_is_the_one_the_deposit_states() -> None:
    """The 1,440 every claim multiplies by is the deposit's own rule, not a reading of its units."""
    import re

    sbml = (_DATASETS / _ENTRY["model_file"]).read_text(encoding="utf-8")
    rule = sbml[sbml.index('variable="time_day"'):]
    rule = rule[:rule.index("</assignmentRule>")]
    # time / 1.44e3: the deposit's own statement that one day is 1,440 of its time units.
    assert "<divide/>" in rule and "symbols/time" in rule
    mantissa, exponent = re.search(r"<cn type=\"e-notation\">\s*(\S+)\s*<sep/>\s*(\S+)\s*</cn>", rule).groups()
    assert float(mantissa) * 10 ** int(exponent) == 1440.0
    for claim in _ENTRY["figure_claims"]:
        assert claim["time_scale"]["factor"] == 1440.0
        assert "time_day = time / 1440" in claim["time_scale"]["basis"]


def test_the_published_certificate_is_a_clean_pass() -> None:
    certificate = json.loads(_CERTIFICATE.read_text(encoding="utf-8"))
    assert certificate["overall"] == "reproduced"
    verdicts = {a["claim_id"]: a["verdict"] for a in certificate["assessments"]}
    assert verdicts == {
        f"fig3a-FEV1-ZL{dose}": "reproduced" for dose in (400, 600, 800, 1000)
    }
    assert not any(a["assumption_qualified"] for a in certificate["assessments"])
    # The one recorded assumption is this engine's limit, not the paper's, and bears no load.
    assert [a["id"] for a in certificate["assumptions"]] == ["artifact-not-re-extractable"]
    assert not certificate["assumptions"][0]["load_bearing"]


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
            reading = json.loads((copy / "fig3a.json").read_text(encoding="utf-8"))
        _RUN.append((reading, json.loads(done.stdout.splitlines()[0])))
    return _RUN[0]


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_the_committed_reading_is_what_the_image_gives() -> None:
    assert _run_digitizer()[0] == json.loads(
        (_FIGURE / "fig3a.json").read_text(encoding="utf-8")
    )


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_the_axes_are_measured_faint_and_every_tick_is_found() -> None:
    report = _run_digitizer()[1]
    assert report["axis_darkness"] == {"x": 0.294, "y": 0.43}
    assert len(report["x_ticks_px"]) == len(_MANIFEST["panels"][0]["x_ticks"]) == 8
    assert len(report["y_ticks_px"]) == len(_MANIFEST["panels"][0]["y_ticks"]) == 4


@pytest.mark.skipif(_missing("numpy", "PIL"), reason="the digitizer needs Pillow and numpy")
def test_the_gridlines_were_taken_for_the_dullest_line_and_painted_out() -> None:
    """The reason the option exists, in the report's own numbers.

    Grey over white fits the light edge of a dark, barely saturated colour: the gridlines held
    several times more "purple" than any other colour, and the purple curve is the one that read
    up to 3.6 points low at the ticks before they were painted out.
    """
    (gridlines,) = [
        b for b in _run_digitizer()[1]["blanked"] if b.get("region") == "gridlines at x ticks"
    ]
    assert gridlines["count"] == 8
    purple = gridlines["pixels"].pop("#5C4B78")
    assert purple > 5 * max(gridlines["pixels"].values())
