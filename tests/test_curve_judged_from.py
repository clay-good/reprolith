"""A curve claim judged from some time in, for a source that shows the curve only from there.

A dosed compartment starts at zero, and a figure on a log axis cannot draw zero: its line enters
the axes some way into the run, and a reading of it has nothing at t = 0 to resample. Before
`judged_from`, such a claim could not be built at all — the reference grid started at zero and
the resampler refused to extrapolate. The run itself is unchanged (still from zero, so a dose at
t = 0 still happens); only the comparison starts later, at one of the run's own samples, which is
SED-ML's ``outputStartTime``.

The model and its "reading" are synthetic and generated from the same closed form, so the values
are known exactly. Needs the ``engine`` extra (python-copasi) for the run.
"""

from __future__ import annotations

import json
import math

import pytest
from reprolith import PaperIdentity, Verdict, certify_curves, engine_pin, figure_claims
from reprolith.certify import CurveClaim, judged_sample

_K = 0.2

# A species that rises from zero toward 8: zero is where a log axis cannot follow it.
_SBML = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/sbml/level3/version1/core" level="3" version="1">
  <model id="rise">
    <listOfCompartments><compartment id="c" size="1" constant="true"/></listOfCompartments>
    <listOfSpecies>
      <species id="A" compartment="c" initialConcentration="0" hasOnlySubstanceUnits="false"
               boundaryCondition="false" constant="false"/>
    </listOfSpecies>
    <listOfParameters><parameter id="k" value="0.2" constant="true"/></listOfParameters>
    <listOfRules>
      <rateRule variable="A">
        <math xmlns="http://www.w3.org/1998/Math/MathML">
          <apply><times/><ci>k</ci><apply><minus/><cn>8</cn><ci>A</ci></apply></apply>
        </math>
      </rateRule>
    </listOfRules>
  </model>
</sbml>
"""


def _rise(t: float) -> float:
    return 8.0 * (1.0 - math.exp(-_K * t))


def _reading(tmp_path, read_from: float) -> str:
    """A log-axis reading of the rise that starts where the line enters the axes."""
    times = [read_from + i * (24.0 - read_from) / 40 for i in range(41)]
    reading = {
        "figure": "Figure 1 (synthetic)",
        "digitizer": "generated from the closed form",
        "x_axis": {"minimum": 0, "maximum": 24, "unit": "h"},
        "y_axis": {"minimum": 0.1, "maximum": 10, "unit": "nmol/mL", "scale": "log10"},
        "series": [{"claim": "rise", "curve": "A", "points": [[t, _rise(t)] for t in times]}],
    }
    (tmp_path / "fig1.json").write_text(json.dumps(reading), encoding="utf-8")
    return "fig1.json"


def _record(name: str, **extra) -> dict:
    return {
        "claim_id": "rise", "quantity": "A over 24 h", "species": "A", "digitization": name,
        "duration": 24.0, "steps": 48, **extra,
    }


def test_the_start_is_one_of_the_runs_own_samples() -> None:
    assert judged_sample(0.0, duration=24.0, steps=48) == 0
    assert judged_sample(1.5, duration=24.0, steps=48) == 3
    with pytest.raises(ValueError, match="falls between the run's samples"):
        judged_sample(1.2, duration=24.0, steps=48)
    with pytest.raises(ValueError, match="leaves nothing"):
        judged_sample(24.0, duration=24.0, steps=48)
    with pytest.raises(ValueError, match="cannot start"):
        judged_sample(-1.0, duration=24.0, steps=48)


def test_a_claim_with_a_start_off_its_grid_is_refused_at_construction() -> None:
    with pytest.raises(ValueError, match="falls between"):
        CurveClaim(
            claim_id="rise", quantity="A", species="A", reference=(1.0,), source_location="x",
            duration=24.0, steps=48, judged_from=1.2,
        )


def test_a_reading_that_starts_after_zero_cannot_be_judged_from_zero(tmp_path) -> None:
    name = _reading(tmp_path, read_from=1.5)
    with pytest.raises(ValueError):
        figure_claims([_record(name)], base_dir=tmp_path)


def test_judged_from_where_the_reading_starts_it_reproduces(tmp_path) -> None:
    pytest.importorskip("COPASI", reason="the optional 'engine' extra is not installed")
    name = _reading(tmp_path, read_from=1.5)
    (claim,) = figure_claims([_record(name, judged_from=1.5)], base_dir=tmp_path)
    # 48 intervals over 24 h; the first three samples (t = 0, 0.5, 1.0) are before the start.
    assert len(claim.reference) == 49 - 3
    assert claim.reference[0] == pytest.approx(_rise(1.5), rel=1e-9)
    certificate = certify_curves(
        _SBML, paper=PaperIdentity(title="synthetic", doi=""), engine_pin=engine_pin(),
        claims=[claim],
    )
    (assessment,) = certificate.assessments
    assert assessment.verdict is Verdict.REPRODUCED
    assert "judged over [1.5, 24.0]" in assessment.protocol
    assert "duration=24.0, steps=48" in assessment.protocol


def test_the_start_is_not_a_way_to_skip_a_miss(tmp_path) -> None:
    """A model that misses the judged stretch still fails there: the start trims samples, not
    the comparison's standard."""
    pytest.importorskip("COPASI", reason="the optional 'engine' extra is not installed")
    name = _reading(tmp_path, read_from=1.5)
    (claim,) = figure_claims([_record(name, judged_from=1.5)], base_dir=tmp_path)
    slower = _SBML.replace('id="k" value="0.2"', 'id="k" value="0.05"')
    certificate = certify_curves(
        slower, paper=PaperIdentity(title="synthetic", doi=""), engine_pin=engine_pin(),
        claims=[claim],
    )
    assert certificate.assessments[0].verdict is not Verdict.REPRODUCED
