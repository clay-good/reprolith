"""The README's checkable claims, checked.

The README is the first thing anyone reads and the easiest thing to leave behind. Two of its
claims are mechanically verifiable against the repository, and both have a failure mode that is
invisible on inspection: a command that was renamed still reads fine in a code block, and a count
of published certificates stays plausible forever.

Pure stdlib, so this runs on the dependency-free core gate.
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

from reprolith.cli import build_parser

_ROOT = Path(__file__).parent.parent
#: The README is short now and sends readers to `docs/in-depth.md` for the full account, so the
#: counts and the command reference it used to carry are held to that page.
_README = (_ROOT / "docs" / "in-depth.md").read_text(encoding="utf-8")


def _subcommands() -> set[str]:
    parser = build_parser()
    action = next(a for a in parser._actions if isinstance(a, argparse._SubParsersAction))
    return set(action.choices)


def test_every_command_the_readme_shows_is_a_command() -> None:
    """A renamed command still reads perfectly in a code block. Someone copying the line finds out
    instead — which is the whole cost of a README nobody checks."""
    shown = {
        match.group(1)
        for match in re.finditer(r"^reprolith ([a-z][a-z-]*)", _README, re.MULTILINE)
    }
    assert shown, "the README shows no CLI commands; this check would pass vacuously"
    unknown = shown - _subcommands()
    assert not unknown, f"the README shows commands the CLI does not have: {sorted(unknown)}"


def test_the_readme_shows_every_command_the_cli_has() -> None:
    """It used to show a useful subset with the omission signposted, and the check that pinned
    that said to drop it rather than weaken it if the block ever grew to the whole surface. It
    has: `presubmission`, `dossier` and `bundle` were installed all along and named nowhere, so
    the front page described a smaller tool than the one a reader has. A command added without a
    line here is a command nobody finds."""
    shown = {
        match.group(1)
        for match in re.finditer(r"^reprolith ([a-z][a-z-]*)", _README, re.MULTILINE)
    }
    assert _subcommands() - shown == set()
    assert "reprolith --help" in _README  # still the right place for the flags no block shows


#: How the README words each certificate count it states. A count that changes makes the sentence
#: wrong in a way no reader can detect, so the number and the word are pinned together.
#: Longest first: "thirty" is a substring of "thirty-one", so a shorter spelling that happens to
#: be a prefix would match the longer sentence and check the wrong number.
_WORDED_COUNTS = {"thirty-one": 31, "thirty-two": 32, "thirty-three": 33,
                  "thirty-four": 34, "thirty-five": 35, "thirty-six": 36,
                  "thirty-seven": 37, "thirty-eight": 38,
                  "thirty-nine": 39, "forty-one": 41, "forty-two": 42,
                  "forty-three": 43, "forty-four": 44, "forty-five": 45, "forty-six": 46, "forty-seven": 47,
                  "forty": 40, "thirty": 30}

#: What the counted sentence is *about*. The word alone is not unique in this README: the
#: claim-selection section says a paper's "thirty-three published numbers" are not thirty-three
#: independent things to check, and while the certificate count happened to be thirty-three too,
#: this check was reading whichever sentence came first in its own dictionary order. It failed
#: the day the counts diverged, which is the good ending — a quote that is not unique is a guard
#: pointed at the wrong text.
_COUNTED = "published certificates"


def test_the_published_certificate_count_the_readme_states_is_the_count() -> None:
    published = len(list(_ROOT.glob("datasets/**/milestone/certificates/*.json")))
    assert published > 0, "no published certificates found; this check would pass vacuously"
    for word, number in _WORDED_COUNTS.items():
        if f"{word} {_COUNTED}" in _README:
            assert published == number, (
                f"the README says '{word}' published certificates and the repository has "
                f"{published}; update the sentence, or this file's _WORDED_COUNTS if the wording "
                "changed"
            )
            return
    raise AssertionError(
        f"the README no longer states a '<count> {_COUNTED}' in any wording this knows; add it to "
        "_WORDED_COUNTS so the claim stays checked"
    )


def test_the_front_pages_reproduction_split_is_the_certificates_split() -> None:
    """The strongest sentence on the page — "fifty-seven reproduce, six do not" — is checkable.

    It is also the one most likely to go stale: every claim added to the corpus moves it, and a
    front page that overstates how much reproduces is the single worst thing this repository could
    publish about itself.
    """
    import json

    # The sentence counts the certificates checked against one paper's tables — the four metformin
    # deposits. The acetaminophen certificate, judged only against a figure, has its own paragraph.
    tabled = {
        accession for accession, entry in json.loads(
            (_ROOT / "datasets" / "pkpd_claims.json").read_text(encoding="utf-8")
        )["entries"].items() if entry["claims"]
    }
    assert len(tabled) == 4
    reproduced = missed = 0
    for path in _ROOT.glob("datasets/milestone/certificates/*.json"):
        if path.stem not in tabled:
            continue
        certificate = json.loads(path.read_text(encoding="utf-8"))
        for assessment in certificate["assessments"]:
            if assessment["verdict"] == "reproduced":
                reproduced += 1
            else:
                missed += 1
    assert (reproduced, missed) == (185, 15), (reproduced, missed)
    assert (
        "One hundred and eighty-five reproduce, ten do not, and five cannot be evaluated" in _README
    )
    assert "**two\nhundred claims**" in _README and reproduced + missed == 200


def test_the_front_page_does_not_claim_the_extraction_it_has_not_built() -> None:
    """It reads a paper's tables and says so; extraction at scale is unbuilt and must stay said.

    The paragraph describing sixty-three claims read from a paper sits four lines above the one
    admitting extraction is unbuilt, and an edit to either can quietly turn that into a
    contradiction.

    This used to pin the sentence "Reading claims out of prose is not built at all", which stopped
    being true when `propose_claims_from_prose` was written to measure the prose route and left
    unshipped because it reached nothing. The front page said unbuilt where the honest word is
    *measured*, and a test pinning the stale sentence is how a page stays stale. What is pinned now
    is the claim that survives: prose is read and buys nothing, and extraction at scale is the
    piece that is missing.
    """
    # Collapsed, because the sentence wraps and a line break is not a change of claim.
    flowing = " ".join(_README.split())
    assert "measured to reach no paper the tables miss" in flowing
    assert "at scale* is the piece that is not built" in _README


def test_the_front_page_claims_no_clean_pass_while_no_certificate_is_one() -> None:
    """This page held up one entry as a clean, unqualified pass twice, and was wrong both times.

    First by quoting the better half of its evidence — "seven tissues, worst error 0.17%" over a
    certificate carrying fourteen claims whose worst is 0.37%. Then more fundamentally: its seven
    AUC claims rest on reading the deposit's declared time unit as an error, which is a reading
    Reprolith made, so the entry is `partially-reproduced` like the other three.

    The sentence is checkable, so it is checked: while no committed PK/PD certificate is an
    unqualified `reproduced`, the front page must not say one is.
    """
    import json

    overalls = {
        json.loads(p.read_text(encoding="utf-8"))["overall"]
        for p in _ROOT.glob("datasets/milestone/certificates/*.json")
    }
    assert overalls, "no PK/PD certificates found; this check would pass vacuously"
    if "reproduced" in overalls:
        return  # a clean pass exists again; the page is free to say so, and should.
    for overstatement in ("clean, unqualified pass", "first in this class to come back"):
        assert overstatement not in _README, overstatement
    assert "Not one of the metformin four is a clean pass" in _README


_WORDED = {
    3: "Three", 4: "Four", 5: "Five", 6: "Six", 7: "Seven", 8: "Eight", 9: "Nine", 10: "Ten",
}


def test_the_front_pages_account_of_the_queue_is_the_queue() -> None:
    """Two numbers on the front page were stale, and one of them went stale the day it was written.

    "three values under 4 of the 33 standing certificates" outlived six new certificates, and "six
    of the eight load-bearing assumptions are this engine's limits" stopped being true the moment a
    spatial claim could state its own domain — which also retired the *example* the sentence gave,
    the wall the spatial solver ran under. All three are derived on every call, so none of them had
    to be believed. Held here for the reason the registry's copy is held: the page and the surfaces
    answer from one derivation, and a page that overstates what is unreviewed is the worst thing
    this repository could publish about itself, in the direction that flatters it least.
    """
    from reprolith.mcp_server import default_data_dir, load_repository

    query, _ = load_repository(default_data_dir(), aggregate=True)
    report = query.verification_queue()
    total = report["pending_count"] + report["engine_limits_count"]

    assert (
        f"under **{report['certificates_affected']} of the {report['standing_certificates']}**"
        in _README
    )
    if report["engine_limits_count"] == 0:
        # The half is empty, and the page says so rather than quietly dropping the sentence: a
        # reader who knew that half existed should learn what happened to it, and one who did not
        # should not be told about a limitation this engine no longer has.
        assert "That half is now **empty**" in _README
        assert not report["engine_limits"]
        assert "this half is empty" in report["engine_limits_note"]
    else:
        assert f"{_WORDED[report['engine_limits_count']]} of the {_WORDED[total].lower()}" in _README
        # And the example it gives is one of the items actually in that half today.
        engine_classes = {item["question"] for item in report["engine_limits"]}
        assert all(
            "ensemble" in question or "sampled" in question for question in engine_classes
        ), (
            "the engine-limit half is no longer all about sampled ensembles; the README names "
            "that as its example"
        )
