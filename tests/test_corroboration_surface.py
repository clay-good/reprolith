"""Cross-engine corroboration, read from the terminal and over MCP — and its absences.

Corroboration answers the question self-validation cannot: agreement with a ground-truth label
says a verdict was right, not that it was the *model's* behaviour rather than one solver's quirk.
It was computed and committed per class, and rendered on the public registry page alone — so the
two surfaces this repository promises parity between ("the terminal view and the agent view can't
disagree") said nothing about it at all.

What these pin is not that the numbers are large. It is that the **absence** of a check travels as
far as the check does, and that two classes counting different things are never added together.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from reprolith.cli import build_parser, run
from reprolith.mcp_server import milestone_certificate_dirs, milestone_corroboration_records
from reprolith.query import corroboration_held, corroboration_summary

_ROOT = Path(__file__).parent.parent


def test_every_published_class_appears_even_with_no_second_engine() -> None:
    """A class with no record is present and empty, never missing.

    Returning only the classes that have a file would let any reader publish "all corroborated" by
    iterating what happens to be there. Every class carries a record today, so what this holds is
    the *iteration*: the reader is keyed on the published classes rather than on the files that
    happen to exist, which is what makes a class losing its record show up as an empty row instead
    of as one fewer line. The absence rendering itself is exercised below on a constructed record,
    because a repository where nothing is missing cannot exercise it and the day a class does lose
    an engine is the wrong time to find out the path rotted.
    """
    records = milestone_corroboration_records()
    assert set(records) == set(milestone_certificate_dirs())
    assert all(records.values()), sorted(k for k, v in records.items() if not v)


def test_an_empty_committed_record_is_an_absence_and_not_a_vacuous_pass() -> None:
    """A file holding no rows says nothing was re-run. Counted as checked, it would publish a
    class as corroborated on the strength of zero comparisons — `all()` over no rows is true."""
    summary = corroboration_summary({"kinetic": {}, "logical": {}})
    assert summary["by_class"] == {}
    assert summary["unchecked"] == ["kinetic", "logical"]
    assert summary["overall"]["classes_checked"] == 0


def test_claims_and_models_are_never_added_into_one_number() -> None:
    """PK/PD re-runs each claim at its certified dose; the kinetic class re-runs each model once.
    A blended `86` reads as four times what was re-run, so the total keeps the units apart."""
    summary = corroboration_summary(
        {
            "ode-pkpd": {
                "BIOMD1:Cmax": {"engines": ["copasi", "roadrunner"],
                                "engine_independent": True, "distance_at_most": 1e-06},
                "BIOMD1:AUC": {"engines": ["copasi", "roadrunner"],
                               "engine_independent": True, "distance_at_most": 1e-07},
            },
            "kinetic": {
                "BIOMD5": {"engines": ["copasi", "roadrunner"],
                           "engine_independent": True, "distance_at_most": 1e-04},
            },
            "spatial": {},
        }
    )
    assert summary["by_class"]["ode-pkpd"]["unit"] == "claim"
    assert summary["by_class"]["kinetic"]["unit"] == "model"
    assert summary["overall"]["runs"] == {"claim": 2, "model": 1}
    assert summary["overall"]["engine_independent"] == {"claim": 2, "model": 1}
    assert 3 not in summary["overall"]["runs"].values()


def test_the_published_bound_is_the_worst_in_the_class() -> None:
    """A class is only as corroborated as its weakest agreement; publishing the best bound would
    state agreement no claim in it reached."""
    summary = corroboration_summary(
        {"ode-pkpd": {
            "a:1": {"engines": ["copasi"], "engine_independent": True, "distance_at_most": 1e-07},
            "a:2": {"engines": ["copasi"], "engine_independent": True, "distance_at_most": 1e-03},
        }}
    )
    assert summary["by_class"]["ode-pkpd"]["distance_at_most"] == 1e-03


def test_a_class_that_did_not_hold_is_not_summarized_as_holding() -> None:
    summary = corroboration_summary(
        {"ode-pkpd": {
            "a:1": {"engines": ["copasi"], "engine_independent": True, "distance_at_most": 1e-07},
            "a:2": {"engines": ["copasi"], "engine_independent": False, "distance_at_most": 0.4},
        }}
    )
    entry = summary["by_class"]["ode-pkpd"]
    assert (entry["engine_independent"], entry["checked"]) == (1, 2)


def test_a_record_written_before_versions_were_captured_does_not_borrow_todays() -> None:
    """The staleness the engine build exists to make visible.

    A certificate names the software that computed it, and expires when that changes. A
    corroboration bound carries the same weight and named no software at all — a number measured
    against one libRoadRunner read as current against any later build. Filling the gap from the
    installed engines would be worse than leaving it: it would make a stale bound look fresh.
    """
    summary = corroboration_summary(
        {"kinetic": {
            "BIOMD5": {"engines": ["copasi", "roadrunner"],
                       "engine_independent": True, "distance_at_most": 1e-04},
        }}
    )
    assert summary["by_class"]["kinetic"]["engine_versions"] == []


def test_a_class_re_run_across_a_version_change_says_both_builds() -> None:
    """Collapsing them to one would publish a part-stale record as measured on one build."""
    summary = corroboration_summary(
        {"kinetic": {
            "A": {"engines": ["copasi", "roadrunner"], "engine_independent": True,
                  "distance_at_most": 1e-04, "engine_versions": ["4.46", "2.7.0"]},
            "B": {"engines": ["copasi", "roadrunner"], "engine_independent": True,
                  "distance_at_most": 1e-04, "engine_versions": ["4.46", "2.9.0"]},
        }}
    )
    assert summary["by_class"]["kinetic"]["engine_versions"] == [
        "copasi 4.46", "roadrunner 2.7.0", "roadrunner 2.9.0"
    ]


def test_the_committed_records_name_the_builds_they_were_measured_on() -> None:
    """Not that they are any particular version — that they say which."""
    for model_class, record in milestone_corroboration_records().items():
        for key, row in record.items():
            versions = row.get("engine_versions")
            assert versions and all(versions), f"{model_class}/{key} names no engine build"
            assert len(versions) == len(row["engines"])


def test_the_terminal_names_every_published_class(capsys) -> None:
    """Every class prints, with the builds its numbers came out of."""
    assert run(["corroboration"]) == 0
    out = capsys.readouterr().out
    records = milestone_corroboration_records()
    for model_class in records:
        assert model_class in out
    for entry in corroboration_summary(records)["by_class"].values():
        assert ", ".join(entry["engine_versions"]) in out


def test_a_class_that_loses_its_second_engine_prints_as_an_absence() -> None:
    """The path no committed record reaches any more, held on a constructed one.

    Every class carries a record today, so nothing in the repository exercises this — and the
    wording is the whole point of it: a table of only the corroborated classes reads as a
    whole-repository pass. Dropping one class's rows must produce a line saying nothing was
    checked, in the same list as the passes, on both surfaces.
    """
    from reprolith.render import _corroboration_banner

    records = dict(milestone_corroboration_records())
    records["spatial"] = {}
    summary = corroboration_summary(records)
    assert summary["unchecked"] == ["spatial"]
    assert "spatial" not in summary["by_class"]
    banner = _corroboration_banner(records)
    assert "spatial" in banner
    assert "nothing was checked" in banner
    assert "an absence, not a pass" in banner


def test_the_registry_page_and_the_queried_surface_read_one_computation(capsys) -> None:
    """The page is the reason this existed at all, and it must not be able to disagree with the
    surfaces now answering the same question — which it could when it was their only reader."""
    from reprolith.mcp_server import default_data_dir, load_repository
    from reprolith.render import _corroboration_banner

    records = milestone_corroboration_records()
    # The published counts the page and the query both carry: without them the page can say "3
    # model(s) re-run" for a class of five and be in perfect agreement with a surface that also
    # cannot see the other two.
    query, _catalog = load_repository(default_data_dir(), aggregate=True)
    summary = query.corroboration()
    published = {
        model_class: entry["published"]
        for model_class, entry in summary["by_class"].items()
        if "published" in entry
    }
    banner = _corroboration_banner(records, published)
    for model_class, entry in summary["by_class"].items():
        assert f"{model_class}: {entry['checked']} {entry['unit']}(s) re-run" in banner
        if entry.get("uncorroborated"):
            assert f"{entry['uncorroborated']} of {entry['published']} standing" in banner

    assert run(["corroboration", "--json"]) == 0
    assert json.loads(capsys.readouterr().out) == summary


def test_the_committed_registry_page_states_what_the_terminal_states(capsys) -> None:
    """Not the shared function — the published bytes. The page in the repository was built by a
    script; nothing until now checked that it said what a reader at a terminal is told today."""
    page = (_ROOT / "datasets" / "registry.html").read_text(encoding="utf-8")
    assert run(["corroboration"]) == 0
    out = capsys.readouterr().out
    from reprolith.mcp_server import default_data_dir, load_repository

    summary = load_repository(default_data_dir(), aggregate=True)[0].corroboration()
    for model_class, entry in summary["by_class"].items():
        assert f"{model_class}: {entry['checked']} {entry['unit']}(s) re-run" in page
        # The shortfall too, on the page a stranger meets this work through.
        if entry.get("uncorroborated"):
            assert f"{entry['uncorroborated']} of {entry['published']} standing" in page
        assert ", ".join(entry["engine_versions"]) in page
        assert f"{model_class:<18} {entry['checked']:>4} {entry['unit']}(s)" in out
    assert not summary["unchecked"], summary["unchecked"]


def test_the_mcp_tool_and_the_command_are_the_same_answer() -> None:
    """`corroboration` is on the query surface, so both surfaces must expose it. The parity test
    that enumerates every pairing covers the general rule; this one names this tool."""
    from reprolith.mcp_server import TOOL_DEFINITIONS

    assert "corroboration" in {tool["name"] for tool in TOOL_DEFINITIONS}
    subcommands = next(
        a for a in build_parser()._actions if isinstance(a, argparse._SubParsersAction)
    ).choices
    assert "corroboration" in subcommands


# --- a class can be *partly* corroborated, and the count only sees what has a record ------------


def test_a_class_with_more_certificates_than_records_reports_the_shortfall() -> None:
    """The half-open version of the absence above, and it went live the day the spatial class
    published two scalar certificates with no second engine: the page went on reading "spatial
    3 model(s) — all engine-independent" while two of its five had never been re-run. A summary
    whose population is the thing it is summarizing cannot report an absence."""
    summary = corroboration_summary(
        {
            "spatial": {
                "diffusion_D1": {"engines": ["reprolith-fd", "scipy-lsoda"],
                                 "engine_independent": True, "distance_at_most": 1e-03},
            }
        },
        {"spatial": 3},
    )
    entry = summary["by_class"]["spatial"]
    assert entry["checked"] == 1
    assert entry["published"] == 3
    assert entry["uncorroborated"] == 2
    assert summary["overall"]["uncorroborated_certificates"] == 2


def test_a_class_re_running_each_claim_counts_its_certificates_by_accession() -> None:
    """A record key is an accession, or `accession:claim_id` where a class re-runs each claim.
    Counting keys there would report four claims of one paper as four corroborated papers."""
    summary = corroboration_summary(
        {
            "ode-pkpd": {
                "BIOMD1:Cmax": {"engines": ["copasi"], "engine_independent": True},
                "BIOMD1:AUC": {"engines": ["copasi"], "engine_independent": True},
            }
        },
        {"ode-pkpd": 2},
    )
    entry = summary["by_class"]["ode-pkpd"]
    assert entry["checked"] == 2  # two claims
    assert entry["uncorroborated"] == 1  # of two certificates, one has no record at all


def test_a_leftover_record_is_not_reported_as_a_negative_absence() -> None:
    """A record for a certificate that has since been withdrawn is not an absence; reporting it
    as a negative count would be arithmetic standing in for a finding."""
    summary = corroboration_summary(
        {"spatial": {"a": {"engines": ["x"], "engine_independent": True},
                     "b": {"engines": ["x"], "engine_independent": True}}},
        {"spatial": 1},
    )
    assert summary["by_class"]["spatial"]["uncorroborated"] == 0
    assert summary["overall"]["uncorroborated_certificates"] == 0


def test_the_shipped_repository_names_the_certificate_with_no_second_engine(capsys) -> None:
    """Live again, and by a different route each time — which is the argument for the rendering.

    It was written for the spatial class's two scalars; `corroborate_gradient_length` and
    `corroborate_front_speed` closed that within a session. The stochastic class's first-passage
    entry re-opened it: libRoadRunner's Gillespie gives a mean at a time, not a first passage, so
    one of that class's four certificates has no second engine behind it and the surface says so
    rather than reporting "3 model(s) — all engine-independent" over four.

    The PK/PD class re-opened it a third time, and by a route worth naming: Benson et al. 2014's
    deposit states its concentrations in a compartment that is not unit-sized, so this engine
    cannot re-extract it — and the corroboration is driven from the bundles an extraction produces,
    not from the certificate. The claims are judged by running the file as shipped and nothing
    stands behind them but that one run, which the surface says rather than counting six
    corroborated certificates out of seven. Demin et al. 2013's deposit, read on 2026-12-15, takes
    the same route for the same reason (a 9.48 L compartment), so the PK/PD line now names two.

    The other half of honesty is here too: one of the spatial comparisons is a **disagreement**,
    printed rather than absorbed."""
    from reprolith.mcp_server import default_data_dir, load_repository

    summary = load_repository(default_data_dir(), aggregate=True)[0].corroboration()
    assert summary["overall"]["uncorroborated_certificates"] == 5
    assert run(["corroboration"]) == 0
    printed = capsys.readouterr().out
    assert "1 of 5 standing certificate(s) in this class have no second engine" in printed
    # And a third route to the same rendering: the logical class's published-basin entry. CANA
    # reduces constant nodes out of its state graph, so it cannot count basins in the space that
    # certificate reports them in — nine of that class's ten are re-run and the tenth is named.
    assert "1 of 10 standing certificate(s) in this class have no second engine" in printed
    assert "1 of 7 standing certificate(s) in this class have no second engine" in printed
    assert "an absence, not a pass" in printed
    assert "4 of 5 engine-independent" in printed


# The line that says least when the news is worst. Every class that fully agrees publishes the
# distance it agreed to; the one class with a disagreement published "4 of 5 engine-independent"
# — no name, no number — so a reader could not tell which of the five runs to distrust.


def _record(**rows: dict) -> dict[str, dict]:
    return {"spatial": rows}


def test_a_disagreeing_run_is_named_and_its_distance_published() -> None:
    summary = corroboration_summary(_record(
        gradient_length={
            "engine_independent": True, "distance_at_most": 1e-10,
            "engines": ["reprolith-fd", "scipy-lsoda"], "engine_versions": ["a", "b"],
        },
        front_speed={
            "engine_independent": False, "distance_at_most": 0.1,
            "engines": ["reprolith-fd", "scipy-lsoda"], "engine_versions": ["a", "b"],
        },
    ))["by_class"]["spatial"]
    assert summary["engine_sensitive"] == ["front_speed"]
    # The worst bound among the *disagreeing* rows, which is what explains the shortfall.
    # `distance_at_most` is the class's worst overall and answers a different question.
    assert summary["sensitive_distance_at_most"] == 0.1
    assert corroboration_held(summary) == (
        "1 of 2 engine-independent (front_speed differs by at most 1e-01)"
    )


def test_a_class_that_fully_agrees_carries_the_same_keys_empty() -> None:
    """One shape for a consumer: the fields appear whether or not anything disagreed."""
    summary = corroboration_summary(_record(
        gradient_length={
            "engine_independent": True, "distance_at_most": 1e-10,
            "engines": ["reprolith-fd", "scipy-lsoda"], "engine_versions": ["a", "b"],
        },
    ))["by_class"]["spatial"]
    assert summary["engine_sensitive"] == []
    assert summary["sensitive_distance_at_most"] is None
    assert corroboration_held(summary) == "all engine-independent to 1e-10"


def test_a_discrete_comparison_that_disagrees_publishes_no_distance() -> None:
    """Two attractor sets that differ do not "differ by at most 0e+00".

    An exact-match record carries no distance, and a number invented for it would put a discrete
    disagreement on the curve classes' scale — the error `corroboration_held` already exists to
    avoid in the other direction.
    """
    summary = corroboration_summary({"logical": {
        "a": {"engine_independent": True, "comparison": "exact-match", "engines": ["cana"]},
        "b": {"engine_independent": False, "comparison": "exact-match", "engines": ["cana"]},
    }})["by_class"]["logical"]
    assert corroboration_held(summary) == "1 of 2 engine-independent (b does not agree)"


def test_many_disagreements_are_counted_rather_than_all_listed() -> None:
    """A class re-running every claim can disagree on dozens; a list of dozens is not a report."""
    rows = {
        f"ACC:{i}": {
            "engine_independent": i < 2, "distance_at_most": 0.2,
            "engines": ["copasi", "roadrunner"],
        }
        for i in range(8)
    }
    held = corroboration_held(corroboration_summary({"ode-pkpd": rows})["by_class"]["ode-pkpd"])
    assert held == (
        "2 of 8 engine-independent (ACC:2, ACC:3, ACC:4 and 3 more differ by at most 2e-01)"
    )


def test_the_terminal_and_the_public_page_both_name_the_disagreeing_run(capsys) -> None:
    """The committed record has one: the spatial front speed. Both surfaces read one phrase."""
    assert run(["corroboration"]) == 0
    assert "front_speed differs by at most" in capsys.readouterr().out
    page = (_ROOT / "datasets" / "registry.html").read_text(encoding="utf-8")
    assert "front_speed differs by at most" in page
