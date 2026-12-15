"""Running the pathway over the test set and scoring agreement (bootstrap tasks 7.1, 8.1).

This drives the blind self-validation run: every catalog entry yields a certificate, and the
result is scored against the ground-truth labels. An entry for which claims have been extracted
and verified is certified with them; an entry for which they have not is honestly ``blocked`` —
Reprolith abstains rather than manufacture a verdict it cannot support (design goal 2: a
confidently wrong verdict is worse than an honest blocked).

A ``blocked`` certificate here is not a failure to reproduce; it records the precise missing
input — the paper's machine-checkable claims — so the gap is evidence for the field, not a
silent gap. Scoring is a pure function of certificates and labels, so the run is reproducible.
"""

from __future__ import annotations

import json
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

from .agreement import AgreementReport, build_agreement_report
from .catalog import CatalogEntry
from .certificate import build_certificate
from .certify import Claim, CurveClaim, certify_model, judged_sample
from .digitization import curve_reference, in_time_unit, read_digitized_figure
from .enums import LifecycleState, OverallVerdict
from .model import Assumption, Certificate, EnginePin, PaperIdentity
from .oracle import ReferenceKind

# Says what actually happened, and who owns the missing input. It used to read "no
# machine-checkable claims extracted from the shipped model artifact", which named a source and an
# operation that never took place: this path fetches nothing and opens nothing. An entry lands here
# because Reprolith holds no extracted claims for the paper, and the transition history recorded an
# `ingesting` step that corroborated the false account. Thirty of the thirty-one PK/PD entries are
# in this state, so it is the single sentence most authors of a blocked paper will ever read.
NO_CLAIMS_REASON = (
    "Reprolith holds no extracted claims for this paper, so there was nothing to reproduce and no "
    "model was run; extracting a paper's targetable claims from its manuscript is not automated "
    "yet, and claims are contributed by hand to datasets/pkpd_claims.json"
)


def _paper_of(entry: CatalogEntry) -> PaperIdentity:
    ids = entry.identifiers
    return PaperIdentity(title=ids.title, doi=ids.doi, pubmed_id=ids.pubmed_id)


def _title_tokens(title: str) -> list[str]:
    """A title as lowercase alphanumeric words, for the loose comparison of last resort."""
    return ["".join(c for c in word if c.isalnum()) for word in title.lower().split() if any(
        c.isalnum() for c in word
    )]


#: The shortest title that can witness an identity on its own, and the share of the longer title it
#: has to cover. A one-word title ("model") is inside half the literature; a title that names three
#: of the other's twelve words is not naming that paper either.
_MIN_WITNESS_WORDS = 3
_MIN_WITNESS_SHARE = 0.6


def _is_word_subsequence(inner: list[str], outer: list[str]) -> bool:
    """Whether ``inner``'s words all appear in ``outer``, in order, and it is long enough to mean it.

    Order-preserving but *not* contiguous: the ordinary variation between two records of one paper
    is an inserted word ("E. coli core model" and "E. coli core metabolic model"), which contiguity
    refused — including the example this module's own docstring gives. Order still matters, because
    a set comparison made word order free and matched "Effect of insulin on glucose uptake" to
    "Effect of glucose on insulin uptake", two different papers.

    The length floor is what a subsequence rule cannot do without: every one-word title is a
    subsequence of something, so "model" would otherwise name any paper containing the word. It
    applies to *containment* only — two records stating the same short title state the same title,
    and there is nothing left to be suspicious of.
    """
    if inner == outer:
        return True
    if len(inner) < _MIN_WITNESS_WORDS or len(inner) < _MIN_WITNESS_SHARE * len(outer):
        return False
    remaining = iter(outer)
    return all(word in remaining for word in inner)


def require_same_paper(entry: CatalogEntry, certificate: Certificate, key: str) -> None:
    """Refuse a certificate keyed to an entry that is not the paper the certificate is about.

    The mapping is keyed by accession-or-title, but the certificate carries its own paper
    identity, and nothing forces the two to agree. A mis-keyed entry would file one paper's
    result under another accession *and* score it against that other paper's ground-truth
    label — a false certificate and a corrupted agreement number from one dataset edit.

    Compared on the stable identifiers where there are any. A title is prose, and one paper is
    legitimately titled two ways in two records ("E. coli core" and "E. coli core metabolic
    model"), so a title check cannot be the primary rule; a DOI or PubMed ID that disagrees is
    another paper.

    But five of the six classes certify models that carry no DOI and no PubMed ID, which left this
    guard vacuous for all but one of the published certificates — a swapped pair was accepted in
    silence and scored against the other paper's label, and the agreement report still read 6/6.
    So whenever that loop compares nothing — no field is stated on *both* sides — the titles are the
    only thing left that distinguishes the two papers, and they are compared, but loosely, exactly
    as loosely as the paragraph above requires. The legitimate variation is one record naming the
    paper more fully than the other ("E. coli core" and "E. coli core metabolic model"), so one
    title whose words appear in the other, contiguously and in order, is accepted. Two titles with no such relation
    are two papers: the measured swap ("Elowitz2000 repressilator" filed under Kholodenko's
    accession) shares nothing and is refused, and so is an empty title, which witnesses nothing.
    """
    stated = _paper_of(entry)
    certified_paper = certificate.paper
    for field in ("doi", "pubmed_id"):
        ours, theirs = getattr(stated, field), getattr(certified_paper, field)
        if ours and theirs and ours != theirs:
            raise ValueError(
                f"certificate filed under {key!r} is for a different paper: entry {field} "
                f"{ours!r} but certificate {field} {theirs!r}"
            )
    # Whenever the loop above compared nothing. Gating on "neither side states an identifier" left
    # the common case unguarded: a certificate that cites its paper properly, filed under an entry
    # that carries no DOI, matched no field on both sides and so was checked by nothing at all.
    compared_an_identifier = any(
        getattr(stated, field) and getattr(certified_paper, field)
        for field in ("doi", "pubmed_id")
    )
    if not compared_an_identifier:
        # Whole words, in order. Raw substrings accept a title of "a"; a token *set* accepts any
        # reordering, so "Effect of insulin on glucose uptake" matched "Effect of glucose on
        # insulin uptake" — two different papers. Order-preserving word containment refuses both
        # and still accepts the variation the doi-only rule existed to tolerate: one record naming
        # the paper more fully than the other. An empty title witnesses nothing.
        ours = _title_tokens(stated.title)
        theirs = _title_tokens(certified_paper.title)
        contained = _is_word_subsequence(ours, theirs) or _is_word_subsequence(theirs, ours)
        if not ours or not theirs or not contained:
            raise ValueError(
                f"certificate filed under {key!r} is for a different paper: no DOI or PubMed ID is "
                f"stated on both sides, and neither title names the other — entry "
                f"{stated.title!r} but certificate {certified_paper.title!r}"
            )


def blocked_certificate(
    paper: PaperIdentity,
    engine_pin: EnginePin,
    *,
    reason: str | Sequence[str] = NO_CLAIMS_REASON,
) -> Certificate:
    """A certificate that abstains: no evaluable claims, with the missing inputs recorded.

    Accepts one reason or several, and normalizes here. `advance_to_outcome` was widened to record
    every missing input and this was not, so a sequence passed to both put a *list* inside
    `Certificate.gap_report`, which is declared `tuple[str, ...]` — and it serialized, digested,
    reloaded through `certificate_from_content` and rendered, with nothing on the honesty path
    refusing it. An annotation is not a check at a boundary that mints certificates.
    """
    reasons = (reason,) if isinstance(reason, str) else tuple(reason)
    if not reasons or not all(isinstance(r, str) and r.strip() for r in reasons):
        raise ValueError(
            "a blocked certificate must record at least one non-empty missing input, as text"
        )
    return build_certificate(
        paper=paper,
        engine_pin=engine_pin,
        assessments=(),
        gap_report=reasons,
    )


def artifact_limits(sbml: str, accession: str) -> tuple[Assumption, ...]:
    """What this engine could not do with the artifact, as its own statement rather than a gap.

    Today there is one: a model whose species state concentrations in a compartment that is not
    unit-sized cannot be re-extracted into a dossier, because the rebuild is amount-based. Nothing
    about the verdict rests on it — the claims are judged by running the file the author shipped —
    so it is recorded **not load-bearing**, which keeps it off the verification queue and out of
    the overall verdict while still appearing on the certificate. `author_can_close` is false for
    the reason it is false everywhere else here: no wording in any paper clears it.
    """
    from .ingest import ingest_sbml

    try:
        ingest_sbml(sbml, entry=accession)
    except ValueError as refusal:
        return (
            Assumption(
                id="artifact-not-re-extractable",
                description=(
                    "this engine could not re-extract the shipped model into a dossier, so no "
                    "gap report is derived from it and nothing here is rebuilt from its parts"
                ),
                chosen=f"the artifact is run as shipped: {refusal}",
                basis=(
                    "the claims are judged by running the author's own file under the pin, which "
                    "is the adopt-and-verify path and needs no rebuild; what is lost is the "
                    "independent extraction, and with it the gap report and the footprints a "
                    "budgeted selection would read"
                ),
                load_bearing=False,
                author_can_close=False,
            ),
        )
    return ()


def _artifact_gaps(sbml: str, accession: str) -> tuple[str, ...]:
    """What the artifact itself leaves out, as the certificate's "what was missing" report.

    The constraint-based class routes its dossier's load-bearing gaps into the certificate; this
    path never consulted a dossier, so a gap Reprolith had recorded — the metformin model states no
    unit for 45 of its 69 extracted values — reached neither the gap report nor the author's fix
    list. Only the gaps the artifact does *not* carry are included: a gap the model file itself
    closes is not something the paper is missing.
    """
    from .ingest import ingest_sbml

    try:
        dossier = ingest_sbml(sbml, entry=accession)
    except ValueError:
        # A model this engine cannot re-extract has no gap report, and that is **not** the
        # author's omission: Benson et al. 2014's deposit states its brain concentrations in a
        # compartment of 1.45 L, and the rebuild is amount-based in a unit compartment. The
        # certificate rests on running the file as shipped, so the verdict is unaffected — but the
        # gap report reaches an author under the heading *fix before you submit*, and a line there
        # saying Reprolith could not rebuild their model would read as something for them to fix.
        # It goes to `artifact_limits` instead, which states it as this engine's.
        return ()
    return tuple(
        f"{gap.kind.value} not stated by the artifact: {gap.element} — {gap.detail}"
        for gap in dossier.load_bearing_gaps()
        if not gap.carried_by_artifact
    )


def certified_from_claims(
    claims_dataset: dict[str, Any],
    *,
    base_dir: Path | str,
    engine_pin: EnginePin,
) -> dict[str, Certificate]:
    """Certify every entry in a claims dataset, keyed by accession.

    Each dataset entry names a model file (resolved under ``base_dir``), the paper, and the
    verified claims; this runs :func:`certify_model` for each and returns the certificates.
    Needs the optional engine extra. Entries with no claims dataset stay blocked in the run.
    """
    base = Path(base_dir)
    certificates: dict[str, Certificate] = {}
    for accession, entry in claims_dataset["entries"].items():
        sbml = (base / entry["model_file"]).read_text(encoding="utf-8")
        claims = [Claim.from_record(record) for record in entry["claims"]]
        curves = figure_claims(entry.get("figure_claims", ()), base_dir=base)
        assumptions = [Assumption(**record) for record in entry.get("assumptions", [])]
        assumptions.extend(artifact_limits(sbml, accession))
        certificates[accession] = certify_model(
            sbml,
            paper=PaperIdentity(**entry["paper"]),
            engine_pin=engine_pin,
            claims=claims,
            assumptions=assumptions,
            gap_report=_artifact_gaps(sbml, accession),
            duration=float(entry["duration"]),
            steps=int(entry.get("steps", 480)),
            curve_claims=curves,
        )
    return certificates


def _states_a_conversion(claim_id: str, scale: Mapping[str, Any], *, field: str) -> None:
    """Refuse a unit conversion that does not say what it is: the factor, the unit, and its basis.

    Both axes of a figure can need one, and a half-stated conversion is the worse failure of the
    two: a factor with no basis multiplies the reference by a number nobody can check, and reads
    on the certificate as a conversion that was justified.
    """
    missing = sorted({"factor", "unit", "basis"} - set(scale))
    if missing:
        raise ValueError(
            f"{claim_id}'s {field} states no {', '.join(missing)}: a unit conversion is a "
            "factor, the unit it converts to, and where the factor is from"
        )


def figure_claims(records: Sequence[Mapping[str, Any]], *, base_dir: Path | str) -> list[CurveClaim]:
    """The curve claims an entry reads off its paper's figures, each joined to its reading.

    A record names the digitization file (under ``base_dir``) and the series in it by claim id, and
    states the window and sample count it is judged on. The values come only from the reading,
    resampled onto that grid and never extrapolated, and the reference kind is always
    ``digitized-figure``: a value read off a picture cannot be recorded as a printed number, so the
    wider band it is judged in is not escapable from a claims file.
    """
    base = Path(base_dir)
    claims = []
    for record in records:
        series = {
            s.claim_id: s
            for s in read_digitized_figure(
                (base / record["digitization"]).read_text(encoding="utf-8")
            )
        }
        reading = series.get(record["claim_id"])
        if reading is None:
            raise ValueError(
                f"{record['claim_id']} names {record['digitization']}, which reads no series for "
                f"that claim (it reads {', '.join(sorted(series))})"
            )
        duration, steps = float(record["duration"]), int(record["steps"])
        overrides = record.get("parameter_overrides", {})
        clock = record.get("time_scale")
        read_in = reading.x_axis.unit
        if clock is not None:
            # A figure drawn over a clock the model does not run on: the metabolism module of
            # Sluka et al. 2016 is plotted over forty minutes and deposited in seconds. The
            # reading stays in the figure's own unit, as read, and the claim states the one factor
            # that carries its x axis onto the run's — the same discipline `value_scale` applies
            # to the other axis, and for the same reason: unconverted, the two are laid against
            # each other sixtyfold apart and what is compared is the wrong places.
            _states_a_conversion(record["claim_id"], clock, field="time_scale")
            reading = in_time_unit(
                reading, factor=float(clock["factor"]), unit=str(clock["unit"])
            )
        judged_from = float(record.get("judged_from", 0.0))
        first = judged_sample(judged_from, duration=duration, steps=steps)
        reference = curve_reference(reading, duration=duration, steps=steps, first=first)
        bounds = reading.stroke_bounds(
            [duration * i / steps for i in range(first, steps + 1)]
        )
        source = reading.source_line(window=(judged_from, duration))
        if clock is not None:
            source = (
                f"{source}; read over an x axis in {read_in} and placed on the run's clock in "
                f"{clock['unit']} by x{float(clock['factor']):.6g} ({clock['basis']})"
            )
        scale = record.get("value_scale")
        if scale is not None:
            # A figure drawn in other units than the model reads its output in: the reading stays
            # in the figure's units, as read, and the claim states the one factor that converts it
            # and where that factor comes from, so the conversion is on the certificate and not
            # hidden in a file of numbers already multiplied.
            _states_a_conversion(record["claim_id"], scale, field="value_scale")
            factor = float(scale["factor"])
            reference = tuple(value * factor for value in reference)
            bounds = tuple((i, low * factor, high * factor) for i, low, high in bounds)
            source = (
                f"{source}; read in {reading.y_axis.unit} and converted to {scale['unit']} "
                f"by x{factor:.6g} ({scale['basis']})"
            )
        claims.append(CurveClaim(
            claim_id=record["claim_id"],
            quantity=record["quantity"],
            species=record["species"],
            reference=reference,
            source_location=source,
            duration=duration,
            steps=steps,
            reference_kind=ReferenceKind.DIGITIZED_FIGURE,
            digitizer=reading.digitizer,
            parameter_overrides=tuple((k, float(v)) for k, v in overrides.items()),
            assumption_qualified=bool(record.get("assumption_qualified", False)),
            judged_from=judged_from,
            bounds=bounds,
        ))
    return claims


def load_claims_dataset(path: Path | str) -> dict[str, Any]:
    """Load a claims dataset (the verified extracted claims per entry)."""
    with open(path, encoding="utf-8") as handle:
        data: dict[str, Any] = json.load(handle)
    return data


# The lifecycle path each outcome walks, so a certified/blocked entry's history is the honest
# record of the pathway (ingest -> reconstruct -> verify -> outcome), not a single jump.
_TO_CERTIFIED = (
    LifecycleState.INGESTING,
    LifecycleState.INGESTED,
    LifecycleState.RECONSTRUCTING,
    LifecycleState.RECONSTRUCTED,
    LifecycleState.VERIFYING,
    LifecycleState.CERTIFIED,
)
_TO_FAILED = _TO_CERTIFIED[:-1] + (LifecycleState.FAILED,)
_TO_BLOCKED = (LifecycleState.INGESTING, LifecycleState.BLOCKED)


def advance_to_outcome(
    entry: CatalogEntry,
    overall: OverallVerdict,
    *,
    at: str,
    actor: str,
    blocked_reason: str | Sequence[str] = NO_CLAIMS_REASON,
    reason: str = "blind run",
) -> None:
    """Walk a queued entry to the lifecycle state matching its run outcome, recording each move.

    ``reproduced``/``partially-reproduced`` end at ``certified``; ``not-reproduced`` at
    ``failed``; ``blocked`` at ``blocked`` with the missing input. Only advances an entry still
    in ``queued`` (a re-run does not double-record). ``reason`` is recorded on every move, so a
    result recorded by an agent through the MCP surface is distinguishable in the history from
    one produced by the blind run.
    """
    if entry.state is not LifecycleState.QUEUED:
        return
    # The walk to BLOCKED passes through INGESTING because the lifecycle requires it (queued's only
    # non-quarantine successor), not because anything was ingested. A reader seeing that step could
    # take it as evidence the artifact was opened, so the reason recorded on it says otherwise; the
    # missing-inputs line beneath carries what is actually missing.
    path: tuple[LifecycleState, ...]
    if overall is OverallVerdict.BLOCKED:
        path = _TO_BLOCKED
    elif overall is OverallVerdict.NOT_REPRODUCED:
        path = _TO_FAILED
    else:
        path = _TO_CERTIFIED
    for state in path:
        step_reason = (
            f"{reason} (lifecycle step; nothing was ingested)"
            if state is LifecycleState.INGESTING and overall is OverallVerdict.BLOCKED
            else reason
        )
        # Every missing input, not the first. `missing_inputs` is a tuple built to hold several,
        # and a certificate whose gap report names three things blocked on one of them: the field
        # exists so a reader learns what would unstall the paper, and one of three published as
        # "the blockers" — with no count and no ellipsis — is the same overstatement in miniature.
        blockers = (blocked_reason,) if isinstance(blocked_reason, str) else tuple(blocked_reason)
        missing = blockers if state is LifecycleState.BLOCKED else ()
        entry.transition(state, at=at, actor=actor, reason=step_reason, missing_inputs=missing)


def run_test_set(
    entries: Sequence[CatalogEntry],
    *,
    engine_pin: EnginePin,
    certified: Mapping[str, Certificate] | None = None,
    blocked_reason: str | Sequence[str] = NO_CLAIMS_REASON,
    advance: bool = False,
    at: str = "blind-run",
    actor: str = "reprolith",
) -> tuple[list[Certificate], AgreementReport]:
    """Produce a certificate for every entry and score agreement with ground truth.

    ``certified`` maps an entry's BioModels accession (or title) to a certificate already
    produced for it; any entry not present is blocked. With ``advance``, each entry's lifecycle
    is walked to its outcome state so the catalog records the run. Returns the certificates in
    entry order and the agreement report comparing each entry's overall verdict to its label.
    """
    certified = certified or {}
    certificates: list[Certificate] = []
    scored: list[tuple[CatalogEntry, OverallVerdict]] = []
    for entry in entries:
        key = entry.identifiers.accession or entry.identifiers.title
        certificate = certified.get(key)
        if certificate is not None:
            require_same_paper(entry, certificate, key)
        else:
            certificate = blocked_certificate(_paper_of(entry), engine_pin, reason=blocked_reason)
        certificates.append(certificate)
        scored.append((entry, certificate.overall))
        if advance:
            advance_to_outcome(entry, certificate.overall, at=at, actor=actor,
                               blocked_reason=blocked_reason)
    return certificates, build_agreement_report(scored)


__all__ = [
    "NO_CLAIMS_REASON",
    "advance_to_outcome",
    "blocked_certificate",
    "certified_from_claims",
    "figure_claims",
    "load_claims_dataset",
    "require_same_paper",
    "run_test_set",
]
