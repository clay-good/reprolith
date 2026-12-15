"""A jump drawn inside one column of a figure is judged against the range it draws.

A dose is an instantaneous jump, and a figure draws it as a vertical stroke inside one pixel column:
the column shows every value from the trough to the peak, and no single value. Interpolating across
it — what a reading of points does — draws a ramp the figure never shows, and the claim fails at
the peak however right the model is. A stroke records the slice and the range; a sample inside it
is judged against the range. These tests pin both directions: the right model passes, and a model
whose jump overshoots the drawn top is charged exactly the overshoot.

The model and the reading are synthetic, generated from one closed form.
"""

from __future__ import annotations

import json
import math
from dataclasses import replace

import pytest
from reprolith import PaperIdentity, Verdict, certify_curves, engine_pin, figure_claims
from reprolith.digitization import Axis, DigitizedSeries, in_time_unit, read_digitized_figure

_K = 0.1
_DOSE = 10.0

# Decay from 10, and a second dose of 10 at t = 12: a jump the figure draws as a stroke.
_SBML = """<?xml version="1.0" encoding="UTF-8"?>
<sbml xmlns="http://www.sbml.org/sbml/level3/version1/core" level="3" version="1">
  <model id="redose">
    <listOfCompartments><compartment id="c" size="1" constant="true"/></listOfCompartments>
    <listOfSpecies>
      <species id="A" compartment="c" initialConcentration="10" hasOnlySubstanceUnits="false"
               boundaryCondition="false" constant="false"/>
    </listOfSpecies>
    <listOfParameters>
      <parameter id="k" value="0.1" constant="true"/>
      <parameter id="dose" value="10" constant="true"/>
    </listOfParameters>
    <listOfRules>
      <rateRule variable="A">
        <math xmlns="http://www.w3.org/1998/Math/MathML">
          <apply><times/><apply><minus/><ci>k</ci></apply><ci>A</ci></apply>
        </math>
      </rateRule>
    </listOfRules>
    <listOfEvents>
      <event id="second_dose" useValuesFromTriggerTime="true">
        <trigger initialValue="false" persistent="true">
          <math xmlns="http://www.w3.org/1998/Math/MathML">
            <apply><geq/><csymbol encoding="text"
              definitionURL="http://www.sbml.org/sbml/symbols/time">t</csymbol><cn>12</cn></apply>
          </math>
        </trigger>
        <listOfEventAssignments>
          <eventAssignment variable="A">
            <math xmlns="http://www.w3.org/1998/Math/MathML">
              <apply><plus/><ci>A</ci><ci>dose</ci></apply>
            </math>
          </eventAssignment>
        </listOfEventAssignments>
      </event>
    </listOfEvents>
  </model>
</sbml>
"""

_TROUGH = _DOSE * math.exp(-_K * 12.0)
_PEAK = _TROUGH + _DOSE


def _curve(t: float) -> float:
    return _DOSE * math.exp(-_K * t) if t < 12.0 else _PEAK * math.exp(-_K * (t - 12.0))


def _reading(tmp_path, *, strokes: bool) -> str:
    """Read at 0.5 h columns; the column holding t = 12 is a stroke, so it has no point."""
    columns = [(i * 0.5, i * 0.5 + 0.5) for i in range(48)]
    points = [[(a + b) / 2, _curve((a + b) / 2)] for a, b in columns if not a <= 12.0 < b]
    record = {
        "figure": "Figure 1 (synthetic)",
        "digitizer": "generated from the closed form",
        "x_axis": {"minimum": 0, "maximum": 24, "unit": "h"},
        "y_axis": {"minimum": 0, "maximum": 20, "unit": "nmol/mL"},
        "series": [{"claim": "redose", "curve": "A", "points": points}],
    }
    if strokes:
        record["strokes_located_within"] = 0.5
        record["series"][0]["strokes"] = [[12.0, 12.5, _TROUGH, _PEAK]]
    (tmp_path / "fig1.json").write_text(json.dumps(record), encoding="utf-8")
    return "fig1.json"


def _claims(tmp_path, *, strokes: bool):
    name = _reading(tmp_path, strokes=strokes)
    return figure_claims([{
        "claim_id": "redose", "quantity": "A over 24 h", "species": "A", "digitization": name,
        "duration": 23.5, "steps": 47, "judged_from": 0.5,
    }], base_dir=tmp_path)


def _verdict(sbml: str, claims) -> tuple[Verdict, str, str]:
    certificate = certify_curves(
        sbml, paper=PaperIdentity(title="synthetic", doi=""), engine_pin=engine_pin(),
        claims=claims,
    )
    (assessment,) = certificate.assessments
    return assessment.verdict, assessment.discrepancy, assessment.protocol


def test_the_reader_carries_strokes_and_refuses_them_without_an_allowance(tmp_path) -> None:
    name = _reading(tmp_path, strokes=True)
    (series,) = read_digitized_figure((tmp_path / name).read_text(encoding="utf-8"))
    assert series.strokes == ((12.0, 12.5, pytest.approx(_TROUGH), pytest.approx(_PEAK)),)
    assert series.strokes_located_within == 0.5
    with pytest.raises(ValueError, match="how precisely"):
        replace(series, strokes_located_within=0.0)
    hours = in_time_unit(series, factor=60.0, unit="min")
    assert hours.strokes[0][:2] == (720.0, 750.0)
    assert hours.strokes_located_within == 30.0


def test_a_stroke_bounds_the_samples_in_its_slice_and_its_neighbours() -> None:
    axis = Axis(minimum=0.0, maximum=24.0, unit="h")
    series = DigitizedSeries(
        claim_id="c", figure="f", curve="A", digitizer="d", x_axis=axis,
        y_axis=Axis(minimum=0.0, maximum=20.0, unit="u"),
        # No point in [12, 13): the column after the stroke went unread too. The point at 13.25
        # reads above the stroke's top, as a line drawn thick at its peak does.
        points=((11.25, 3.4), (11.75, 3.2), (13.25, 13.4), (13.75, 10.5)),
        strokes=((12.0, 12.5, 3.0, 13.0),), strokes_located_within=0.5,
    )
    bounds = dict((i, (low, high)) for i, low, high in series.stroke_bounds(
        [11.0, 11.4, 11.6, 12.0, 12.9, 13.4, 13.6, 14.0]
    ))
    # Widened over the unread column [12.5, 13.0), then by the picture's half hour each way:
    # [11.5, 13.5]. 11.6 and 13.4 are inside only because of that allowance.
    assert sorted(bounds) == [2, 3, 4, 5]
    # The range is the stroke's and the read points' inside the widened slice: the point at
    # 13.25 lifts the top from 13.0 to 13.4.
    assert bounds[3] == (3.0, 13.4)


def test_a_value_conversion_converts_the_ranges_too(tmp_path) -> None:
    """A claim that converts the figure's units converts its strokes' ranges with its points;
    a range left in the figure's units would hold the model to a peak a factor away."""
    _reading(tmp_path, strokes=True)
    (claim,) = figure_claims([{
        "claim_id": "redose", "quantity": "A over 24 h", "species": "A",
        "digitization": "fig1.json", "duration": 23.5, "steps": 47, "judged_from": 0.5,
        "value_scale": {"factor": 1000.0, "unit": "pmol/mL", "basis": "1 nmol is 1000 pmol"},
    }], base_dir=tmp_path)
    assert claim.bounds
    assert max(high for _, _, high in claim.bounds) == pytest.approx(1000.0 * _PEAK)


def test_a_jump_interpolated_across_fails_and_the_drawn_range_reproduces(tmp_path) -> None:
    pytest.importorskip("COPASI", reason="the optional 'engine' extra is not installed")
    unbounded, _, _ = _verdict(_SBML, _claims(tmp_path, strokes=False))
    assert unbounded is not Verdict.REPRODUCED
    verdict, _, protocol = _verdict(_SBML, _claims(tmp_path, strokes=True))
    assert verdict is Verdict.REPRODUCED
    assert "judged against the range it covers" in protocol


def test_a_jump_past_the_drawn_top_is_charged_for_it(tmp_path) -> None:
    """The range is a range, not an excuse: a dose twice the drawn one overshoots the stroke's
    top by a whole dose, and that is the worst point the certificate publishes."""
    pytest.importorskip("COPASI", reason="the optional 'engine' extra is not installed")
    double = _SBML.replace('id="dose" value="10"', 'id="dose" value="20"')
    verdict, discrepancy, _ = _verdict(double, _claims(tmp_path, strokes=True))
    assert verdict is not Verdict.REPRODUCED
    worst = float(discrepancy.split("worst point ")[1].split(" ")[0])
    assert worst > 0.4
