"""The track-record page's headline, checked against the record it summarizes.

`docs/self-validation.md` is the credibility claim: it is where a reader goes to find out how often
Reprolith's blind verdicts matched independently-established ground truth. Every number on it is a
summary of `datasets/**/milestone/agreement_report.json`, and nothing checked that the summary is
still the record's.

It had drifted, in the direction that flatters. The PK/PD row said "1 partially-reproduced + 30
honest abstentions, **0 wrong verdicts**" while the committed report held one *reproduced* matching
its label, 27 abstentions, and three verdicts that differ from theirs. All three differ in the
stricter direction — a withheld pass, never a false one — which is worth saying and is not what
"zero wrong verdicts" says.

Pure stdlib, so it runs on the dependency-free core gate.
"""

from __future__ import annotations

import json
from pathlib import Path

_ROOT = Path(__file__).parent.parent
_PAGE = (_ROOT / "docs" / "self-validation.md").read_text(encoding="utf-8")
#: The README repeats the same summary in one line, and repeated numbers drift apart. It is
#: checked against the same record here rather than in a second place with its own idea of it.
_README = (_ROOT / "docs" / "in-depth.md").read_text(encoding="utf-8")  # the full account the README links to
#: And the loop record's prose account of the same run, which drifted the same way and by the same
#: mechanism: a number written down once, beside data that kept moving.
_LOOP = (_ROOT / "docs" / "discipline-loop.md").read_text(encoding="utf-8")
#: And the walkable milestone's own README, which a stranger is invited to follow end to end. It
#: held the same run's numbers in a table, a headline, a section title and three sentences.
_MILESTONE = (_ROOT / "datasets" / "milestone" / "README.md").read_text(encoding="utf-8")
_REPORT = json.loads(
    (_ROOT / "datasets" / "milestone" / "agreement_report.json").read_text(encoding="utf-8")
)


def _split() -> tuple[int, int, int]:
    """Matched / abstained / confidently-different, the same split every read surface uses."""
    from reprolith.agreement import summarize_report

    counts = summarize_report(_REPORT)
    return counts["matched"], counts["abstained"], counts["other"]


def test_the_page_states_the_counts_the_committed_report_holds() -> None:
    matched, abstained, other = _split()
    assert (matched, abstained, other) == (3, 19, 9), "regenerate the milestone, then this page"
    assert f"{abstained} honest abstentions" in _PAGE
    assert f"{other} verdicts differing from the label" in _PAGE
    assert f"abstained on {abstained} of {matched + abstained + other} entries" in _PAGE


def test_the_page_does_not_claim_a_clean_sheet_it_no_longer_has() -> None:
    """The specific sentence that drifted, refused by name.

    "Zero wrong verdicts" collapses two different facts — no false pass, and no disagreement at all
    — and the second stopped being true. The first is the one that matters and the page now says
    exactly it.
    """
    matched, abstained, other = _split()
    for page in (_PAGE, _README):
        if other:
            assert "0 wrong verdicts" not in page
            assert "zero verdicts wrong" not in page
            assert "zero wrong verdicts" not in page
    # The page may no longer say "no false pass" while the record holds a verdict stronger than
    # its label: that phrase is the one this file exists to keep honest. What it must do instead is
    # name the stronger verdict, in the report's own words rather than softer ones.
    from reprolith.agreement import confident_differences

    stronger = sum(
        int(d["count"]) for d in confident_differences(_REPORT) if "false pass" in d["direction"]
    )
    if stronger:
        assert "no false pass" not in _PAGE.replace('"no false pass"', "")
        assert "false pass" in _PAGE, "the page must name what the report calls a false pass"
        assert "MODEL2301090001" in _PAGE, "and say which entry it is"
    # The README states the same split in one line, and two places holding one number is how this
    # drifted in the first place.
    assert f"({abstained} abstentions" in _README
    assert "eight verdicts stricter than their label" in _README and other == stronger + 8


def test_the_loop_record_states_the_same_split_as_the_report() -> None:
    """A third page summarizing one run in prose, drifted the same way and for the same reason.

    It said "What the 31 disagreements say", "30 abstentions", and "1 more-careful verdict". There
    are thirty-one disagreements now, twenty-seven abstentions, and four careful verdicts — every
    model this paper deposited. The mouse oral-dose entry needed no salt conversion and was, for a
    day, the one entry matching its label; its AUC claims rest on the deposit's declared time unit,
    so it is qualified too and the class is back to nothing matching.
    """
    matched, abstained, other = _split()
    assert f"## What the {abstained + other} disagreements say" in _LOOP
    assert f"**{abstained} abstentions**" in _LOOP
    assert f"**{other} verdicts differing from the label**" in _LOOP
    # Two entries match their labels now — both acetaminophen models, judged against curves read
    # off their paper's figures — and a record of the disagreements has to say which are not among
    # them.
    assert matched == 3 and "acetaminophen" in _LOOP and "5-lipoxygenase" in _LOOP


def test_the_milestone_readme_states_the_same_split_as_the_report_beside_it() -> None:
    """The fourth page summarizing one run, and the one that sits in the directory it describes.

    It said one certified reproduction and thirty abstentions, headlined "Why 0/31 is the honest
    result", and named a single more-careful verdict. There are four certificates, every one
    `partially-reproduced`, twenty-seven abstentions, and raw agreement of 0/31. Its own
    `agreement_report.json` is in the same directory.
    """
    matched, abstained, other = _split()
    total = matched + abstained + other
    assert f"Why {matched}/{total} is the honest result" in _MILESTONE
    assert f"**{abstained} abstentions.**" in _MILESTONE
    assert f"| `blocked` | {abstained} |" in _MILESTONE
    # The table's rows are checked against the certificates themselves, not against `other`.
    # They were the same number for as long as every disagreement was a *downgrade*, and the first
    # verdict stronger than its label broke that identity: `other` was 9 while the run held 8
    # `partially-reproduced` certificates, so a check written on the old equality asked this page
    # to print a count no file in the directory supports.
    certificates = list((_ROOT / "datasets" / "milestone" / "certificates").glob("*.json"))
    published: dict[str, int] = {}
    for path in certificates:
        verdict = json.loads(path.read_text(encoding="utf-8"))["overall"]
        published[verdict] = published.get(verdict, 0) + 1
    for verdict, count in published.items():
        assert f"| `{verdict}` | {count} |" in _MILESTONE
    # No row for a verdict no entry carries: a table listing `reproduced` | 0 reads as a category
    # the run has, and the run has none. It comes back with the entry that earns it.
    assert ("| `reproduced` |" in _MILESTONE) is (published.get("reproduced", 0) > 0)
    # And the count of published certificates the page promises a reader they will find.
    assert len(certificates) == matched + other == 12


def test_the_committed_data_states_the_split_its_own_report_holds() -> None:
    """Two data files carry the same summary in prose, and prose in a JSON file drifts like any.

    The labelled set's own `caveat` is what every page cites as authoritative about how to read
    these numbers, and it said "30 of 31 entries are blocked, with zero wrong verdicts". The loop
    record's abstention note had the count corrected and left "raw agreement 0/31" behind it. Both
    are read by tests for their schema and by nothing for their arithmetic.
    """
    matched, abstained, other = _split()
    total = matched + abstained + other

    caveat = json.loads(
        (_ROOT / "datasets" / "pkpd_test_set.json").read_text(encoding="utf-8")
    )["caveat"]
    assert f"{abstained} of {total} entries are blocked" in caveat
    assert "zero wrong verdicts" not in caveat

    notes = json.loads(
        (_ROOT / "datasets" / "loop_notes.json").read_text(encoding="utf-8")
    )["notes"]
    abstention = next(n for n in notes if n["id"] == "pkpd-abstained-no-extracted-claims")
    assert f"{abstained} of the thirty-one" in abstention["note"]
    assert f"raw agreement to {matched} of {total}" in abstention["note"]
    assert "0/31" not in abstention["note"]


def test_every_class_readme_states_its_own_report_s_agreement() -> None:
    """The generalization of everything above, so the next class to move is caught by the first.

    Only PK/PD drifted, because it is the only class whose numbers have moved: the other five each
    say `8/8`, `6/6`, `9/9`, `3/3`, `3/3`, and each matches its own report exactly. That is luck
    rather than a check — a class gaining an entry, or losing agreement on one, would leave its
    README saying the old ratio with nothing to notice, which is precisely how PK/PD's four pages
    got where they were.

    A README carrying no `matched/total` ratio is skipped rather than failed: the PK/PD one states
    its split in a table instead, and the tests above hold it to that.
    """
    import re

    from reprolith.agreement import summarize_report
    from reprolith.mcp_server import milestone_certificate_dirs

    checked = 0
    for model_class, directory in sorted(milestone_certificate_dirs().items()):
        report = directory.parent / "agreement_report.json"
        readme = directory.parent / "README.md"
        if not report.is_file() or not readme.is_file():
            continue
        counts = summarize_report(json.loads(report.read_text(encoding="utf-8")))
        ratios = set(re.findall(r"\b(\d+)/(\d+)\b", readme.read_text(encoding="utf-8")))
        stated = {(int(a), int(b)) for a, b in ratios if int(b) == counts["total"]}
        if not stated:
            continue
        assert stated == {(counts["matched"], counts["total"])}, (model_class, stated, counts)
        checked += 1
    assert checked >= 5, f"only {checked} class READMEs state a ratio; this check is going quiet"


def test_every_class_row_names_a_milestone_directory_that_exists() -> None:
    """A row pointing at a directory nobody generated is a track record with no evidence under it."""
    import re

    linked = set(re.findall(r"\]\(\.\./(datasets/[a-z_/]*milestone)/\)", _PAGE))
    assert linked, "the page links no milestone directories; this check would pass vacuously"
    for relative in sorted(linked):
        assert (_ROOT / relative).is_dir(), relative


def test_the_pages_corroboration_transcript_is_what_the_command_prints() -> None:
    """The page shows a `reprolith corroboration` run. Nothing checked that it still prints that.

    It is a transcript, not a paraphrase, and it names engine builds down to the revision of the
    code that produced each number — which is the point of publishing them and also the reason
    they go stale. Those revisions move whenever the class's own code moves, and this page has
    already carried one that was a commit behind for part of a day with the whole suite green.

    The comparison is exact and it is safe to make exact: every field the command prints comes out
    of the committed records, not out of the machine running it, so this holds identically on a
    bare interpreter with no engine installed.
    """
    import io
    from contextlib import redirect_stdout

    from reprolith.cli import run

    buffer = io.StringIO()
    with redirect_stdout(buffer):
        assert run(["corroboration"]) == 0
    printed = buffer.getvalue().strip("\n")

    marker = "$ reprolith corroboration\n"
    assert marker in _PAGE, "the page no longer shows the command this checks"
    shown = _PAGE.split(marker, 1)[1].split("```", 1)[0].strip("\n")
    assert shown == printed, (
        "docs/self-validation.md shows a `reprolith corroboration` transcript that the command no "
        "longer prints; re-run it and paste the output"
    )

