# Bootstrap findings note (preliminary)

What the ODE PK/PD bootstrap has shown so far. Every claim here traces to committed code, the
labelled test set, or the metformin worked-example certificate. It is preliminary in a narrower
sense than it once was: the full blind run over the 31-entry set is done and committed, but one
paper is certified end to end and the other thirty abstained for want of extracted claims.

## What was built

The complete reproduction engine, dependency-free at its core, with the honesty invariants
enforced in code and checked in CI:

- **Determinism** — same inputs and pin give a byte-identical certificate.
- **Inescapable scope** — every certificate states, in machine and human form, that it attests
  only to computational reproducibility, never biological or clinical validity.
- **Assumption-qualification** — a result that reproduces only because of a load-bearing
  Reprolith assumption can never be reported as an unqualified `reproduced`.

The pipeline runs end to end with the pinned COPASI engine: a dossier compiles to SBML, runs
under the pin, is judged by the oracle against declared tolerances, and produces a per-claim,
scope-flagged certificate. The blind PK/PD test set (31 real BioModels models, 21 curated +
10 non-curated) is labelled from BioModels' curation status.

## What reproduced

**Zake2021 metformin PBPK model** (PLOS ONE 2021), two plasma-Cmax claims from the paper (see
[`datasets/worked_examples/`](../datasets/worked_examples/)):

- **500 mg** dose — reported 6.2, simulated 6.07 nmol/mL (**2.2 %**), `reproduced` cleanly, no
  assumption.
- **1000 mg** dose — reported 11.2, simulated 11.25 nmol/mL (**0.4 %**), but `reproduced` **only
  under a load-bearing assumption**, so reported as assumption-qualified.

Overall verdict: `partially-reproduced` — a clean claim and a qualified one, never rounded up.

## What the field under-specifies most

Two findings, both from real data:

1. **Dosing conventions (salt form) are under-specified.** Metformin reproduction hinges on
   whether the stated 1000 mg is the HCl salt or the free base the model consumes. Get it
   wrong and the claim fails by 26 %; get it right and it reproduces to 0.4 %. The paper's
   nominal dose alone does not tell you which. This is the single most load-bearing detail in
   the one case examined, and it is exactly the kind of ambiguity an honest certificate must
   flag rather than silently resolve.

2. **Published models ship as runnable artifacts but without machine-checkable claims.** The
   SBML encodes the model; it does not encode the paper's figures and reported values. So
   automated reproduction is bottlenecked not at simulation — that works — but at **claim
   extraction from the manuscript**. Every downstream stage is ready; the missing input is a
   machine-readable statement of what each paper claims.

   This is concrete, not hypothetical. Metformin's Cmax was reproducible because the paper
   reported it in a **table** (text). A second attempt — the Sluka2016 acetaminophen PBPK model
   (PLOS ONE 2016) — reached the opposite wall: its validation values live only in **figures**
   (Figs 7–8), with no numeric Cmax in the text. With no digitized reference, the honest verdict
   is to abstain, not to guess a number off a plot. Text-reported claims like metformin's are
   the exception; figure-locked claims are the norm, and the scaling constraint is therefore
   **figure digitization**, not simulation.

   One half of that bottleneck is now closed where a paper ships a **SED-ML** document beside its
   model: its plots are a machine-readable statement of which curves the paper shows, and
   `enumerate_sedml_claims` reads them as dossier claims (see
   [the fast-path note](sedml-fast-path.md)). On the BioModels SED-ML for Kholodenko's MAPK model
   that is exactly the four curves of Figures 2A and 2B, with the second pair correctly attributed
   to the *modified* model. What it does not supply is the other half — the values those curves
   showed — so such a claim is marked figure-referenced with no reference data and the oracle
   abstains. Figure digitization remains the constraint; the document removes the guesswork about
   *which* results a reproduction should be aiming at.

   Measured on Reprolith's own flagship example, the gap between the two halves is wide. The
   metformin PBPK model ships a SED-ML document beside it, and that document declares **81 plotted
   curves** across three figures — every compartment's amount, every concentration, every reaction
   flux. The published certificate checks **two** of the paper's claims, the two plasma Cmax values
   its table reports. Nothing is wrong with the certificate; the 81 are curves whose *values* the
   paper shows only as figures. But it puts a number on the shape of the problem: the artifact-declared
   half of claim extraction now scales to 81 targets in a file Reprolith already shipped, and the
   values half scales to 2.

   There is one route by which a document can close the values half itself, and it is now read: a
   `dataDescription` names a data file the archive ships, and a curve plotted from it is the
   paper's own recorded points rather than a result the model must regenerate. Those values are
   read out of the archive and travel with that curve (`read_sedml_data`). It changes nothing for
   the two documents in this corpus — neither uses one — and it is worth being exact about what it
   would change if one did: it supplies the *measured* series a figure shows, not the paper's
   claim about the model, and SED-ML does not say that the data curve is the reference for the
   simulated curve beside it. Reprolith does not infer that pairing. So the wall moves for a
   document that ships its data, and only as far as the document itself goes.

## The figure boundary is not PK/PD-specific — FBA hits it too

The same wall recurs in the constraint-based class, which rules out "PK/PD figures are just
unusually visual" as the explanation. The landmark *E. coli* iAF1260 reconstruction (Feist et al.,
*Mol Syst Biol* 2007, open access) is on BiGG and ingests and solves cleanly — Reprolith reproduces
COBRApy's maximal growth on the model's distributed minimal medium (glucose uptake 8, O₂ 18.5
mmol·gDW⁻¹·h⁻¹) to solver tolerance (0.7367009…, agreeing to ~10 significant figures). But the
paper reports its predicted growth rate only as
a **figure** — the growth-rate-versus-glucose-uptake sensitivity curve — with no single growth value
in the text (the O₂ cap of 18.5 is text-stated; the growth number is not). So a *manuscript-claim*
reproduction abstains for exactly the reason Sluka2016 does: the number lives on a plot axis, and
guessing it off the figure would violate the honesty rule.

The boundary holds on a second flagship model, so it is not an iAF1260 quirk. Its successor **iJO1366**
(Orth et al., *Mol Syst Biol* 2011, open access via PMC) — the current-generation genome-scale *E.
coli* reconstruction — was fetched and read in full. Its predicted growth rate is likewise never a
single text-stated number: growth is discussed qualitatively and shown in figures, and the paper even
states that phenotypic predictions were "not expected" to change from iAF1260. Its most reproducible
numeric claim is *gene essentiality*, but that is reported in the supplement and rests on the exact
minimal medium and a genotype-matching knockout adjustment that the main text does not pin down — so
an honest per-paper reproduction abstains rather than guess the medium. Two independent flagship
reconstructions, read in full, both wall off at the same place.

This is why the constraint-based blind set is labelled by an **independent tool** (COBRApy) rather
than by paper-reported numbers: cross-implementation agreement on the shipped model is honestly
attainable at scale, whereas paper-figure reproduction is blocked on digitization in every class.
Reprolith's own textbook *E. coli* core value (0.873922, stated in the model's documentation) and
the metformin table remain the exceptions that prove the rule.

## The engine is robust across diverse real models

The engine was hardened against real BioModels, not just synthetic tests. Sweeping the full
31-entry test set surfaced three genuine robustness bugs, now fixed: species resolution by SBML
id (models reuse display names across species), state variables encoded as parameters with rate
rules (the pharmacometrics "parameter + rateRule" idiom, which ships no species), and divergence
detection (an intractable model is blocked, not silently returned as inf/nan). Further sweeps
over 36 more structurally-diverse curated models — glycolysis, cell cycle, signalling, and higher
BioModels ids — ingested and simulated cleanly with no further fixes. Across 67 real models the
engine either runs to a finite result or honestly blocks, which indicates it already generalises
beyond PK/PD toward the kinetic (systems-biology ODE) class the roadmap picks up next.

## Known limits of the distributional oracle

Measured, not estimated — a deep-audit pass ran the population path over a realistic population-PK
envelope (lognormal CV 30% on clearance and volume, 12 sample times, P5/P50/P95 bands, the default
0.15/0.35 band-distance tolerance, 200 replicates per cell):

| Ensemble size | False-fail rate on a *correct* model | Pass rate for a clearance 10% too high |
|---|---|---|
| 20 | 80% | 16% |
| 100 | 21% | 69% |
| 1000 | 0% | 100% |

Two things follow, and neither is a bug in the code. Below ~50 subjects the verdict is dominated
by Monte-Carlo noise, so a correct reproduction routinely reads as failed — fail-safe, but noisy.
At large ensembles the fixed 0.15 default is simply below the power needed to reject a 10% error,
so it passes every time. **The oracle's operating point is set by the ensemble size**, and the
tolerance is not a function of it. Until that is addressed, a population claim's ensemble size and
seed must be read as part of its verdict; `PopulationClaim.protocol` now carries them into the
certificate for exactly that reason.

Related: `ensemble_percentile_bands` feeds `judge_distribution`, but for small integer counts the
pairing does not work. Each band is normalized by its own *temporal* span, so an SSA envelope whose
P5 band runs (3,4,5,5,5) has a span of 2, and a one-molecule sampling wobble is a normalized
distance of 0.5 — an outright failure. Measured on the immigration-death network, the identical
correct model reproduces 0/60 times at n=12 and 1/60 at n=150. Nothing false-certifies, but the
documented integration is not usable at those counts.

## What a model loses on the way in, and what it no longer loses

Artifact intake (`ingest_sbml`) and reconstruction (`build_model_sbml`) are two halves of a round
trip, and anything the dossier in between cannot express is a model silently rebuilt into a
different one. Two such losses were found by auditing the round trip against the repo's own
datasets, and both are closed:

- **Rule kind.** An extracted equation recorded only a target and an expression, so an assignment
  rule (`Y = 2X`, an observable) and a rate rule (`dY/dt = 2X`, a state that grows) were the same
  dossier entry — and reconstruction emitted every one of them as a rate rule. The rebuilt model
  ran, produced finite output, and could be certified against the paper. Equations now carry their
  kind, reconstruction emits the kind it was given, and a parameter an equation determines is
  emitted non-constant instead of frozen at its initial value with its rule dropped.
- **Amount versus concentration.** A species may state its initial value either way, and the two
  agree only in a unit compartment. Adopt-and-verify read the initial *amount* unconditionally, so
  on a concentration-stated model it compared every species against an unset field: 3 of the 6
  shipped kinetic datasets reported a full set of mismatches against their own source file (and in
  Level 3 the unset field reads NaN, so a real mismatch could never be reported at all). Both
  sides now read the value in the convention the model states it in; a concentration in a
  compartment reconstruction cannot represent is refused at intake rather than recorded as an
  amount wrong by that volume.

The general lesson is the one the refusal pattern elsewhere in the codebase already encodes: an
intake path that cannot represent a construct must say so. Silently flattening it produces a model
that is runnable, plausible, and not the one the artifact described.

## When the solver is Reprolith, the certificate says which Reprolith

Re-verification fires when a certificate's engine pin differs from the current one. That works for
the classes an external engine computes — COPASI's version moves, scipy's moves — but four classes
are computed by this package: the SSA, the finite-difference solver, the attractor enumerator, and
the constraint-based analysis layer above the LP call. Their pins carried a package version that has
never been bumped, so the freshness check compared two identical pins: fixing the sampler, the
discretization, or the class-default tolerance table left every certificate that fix invalidated
looking current, and the whole committed corpus of 23 pure-Python certificates was unflaggable.

Those pins now name a *revision*: a digest over the source of the solver and of the oracle it judges
through (`reprolith.pins.algorithm_revision`), since a class-default tolerance decides what the
solver's numbers mean as much as the solver does. It is deliberately blunt — a digest of file bytes,
so a docstring edit moves it too, and nothing depends on a human remembering to bump a constant. A
needless re-run of a dependency-free solver costs seconds; a missed one publishes a number the
current code would not produce. A test holds the corpus to it: a committed certificate carrying an
older revision than the code fails, and the fix is re-running that class's milestone script.

## A doubled peak that averaged out to a pass

The curve verdict was an RMSE over the reference's span, and an average divides a localized miss by
the sample count: a single point passes whenever its error is under `0.10·√N` times the range —
half the range at 25 samples, the whole range at 100, three times it at 1000. Measured on a
201-point one-compartment PK curve, a reconstruction whose **Cmax was twice the paper's** scored
0.0705 and certified as a clean reproduction. Cmax is precisely what such a paper reports, and the
sample count is the reconstruction's own choice, so sampling more finely bought more room for the
peak.

The verdict now answers to the worst single point as well as to the average. The worst point's
budget is the tolerance's own *partial* threshold — the width it already calls tolerable — rescaled
onto the pass threshold, so no new constant enters and the certificate reports both numbers. On the
committed corpus the worst point runs 2.2× to 9× the RMSE ratio with both under 1e-3, so every real
reproduction keeps two orders of magnitude of headroom; the doubled peak now fails.

## Two solvers computing a model the file did not describe

The ingestion lens of the ninth audit found two places where the numbers were right for a model
nobody had written down.

**A dimerization ran at half its stated rate.** The stochastic ingester verifies a rate law
structurally — it refuses anything that is not `k·∏Aᵢ^sᵢ` — and then handed `k` to the SSA
unchanged. But `k` is the deterministic constant and the SSA's propensity is the stochastic form:
for `2A → B` the sampler computes `c·n(n−1)/2` where the law says `k·A²`, and the two agree only at
`c = 2k`. Measured on `2A → B` with `k = 0.001` from 200 molecules, the ensemble tracked
`dA/dt = −k·A²` (mean 167) where the artifact says `dA/dt = −2k·A²` (mean 143). The constant is now
multiplied by `∏sᵢ!`, and the ensemble lands on 143.2. Any ingested model with a reactant
stoichiometry above one was affected.

**Diffusion and decay spent one stability budget twice.** The explicit scheme's amplification at the
shortest wavelength is `1 − 4α − k·dt`, but the two terms were bounded separately (`α ≤ 0.5`,
`k·dt ≤ 1`). A grid at `α = 0.4` with `k·dt = 0.6` — inside both limits — amplifies by −1.2 per step
and oscillates to divergence *while staying finite*, so the oracle's non-finite abstention never
fires and the class publishes a confident `not-reproduced` against a discretization it should have
refused. The joint bound is now checked.

Alongside them, four ways an artifact was read past rather than refused: a flux-bound parameter whose
value is NaN (the solver drops the bound, so the constraint simply vanishes), a gene rule naming a
product the model never declares (the raw id became a gene, and entered the deletion fingerprint as
real), a species declared in moles fed to a molecule-counting sampler, and rules or events that move
a flux bound during a run the LP treats as a steady-state snapshot. The ODE dossier is the one path
that records rather than refuses: it carries most of a model, so an event, an initial assignment, or
a conversion factor it cannot represent is written down as a load-bearing gap. The shipped metformin
artifact has thirty-two initial assignments and an oral-dose event, and the dossier had been silent
about all thirty-three.

## A lethal knockout judged in whatever units it happened to use

The scalar judge divided by the reported magnitude and, when that magnitude was exactly zero, fell
back to the bare absolute difference — a raw number compared against a unitless tolerance. The
verdict was then a function of the claim's units. A knockout a paper calls lethal, against a model
still growing at 0.05 1/h — about 6% of wild-type — read as a "5% relative error" and certified as
reproduced; the identical claim stated in 1/day failed. This is reachable from the constraint-based
front end and from the inline linter an agent gates on, and a reported zero is the *standard* form
of the lethality claim that class exists to check.

A reported zero now needs the scale it is zero relative to. An exactly-zero prediction is exact
agreement and passes without one. Anything else is judged as a fraction of that declared scale, and
a claim that states none abstains, naming what it needs — the abstention discipline the rest of the
oracle already follows.

## Recording work that was not done

The write surface closes the loop: an agent claims a queued paper, reproduces it, publishes a
certificate, and records the result so the unit is not handed out again. Two of its checks were
weaker than they read.

Recording required only that *nobody else* held the lease, so an unclaimed entry could be recorded
by any caller — including one who had just submitted a paper whose title matched another class's
certificate, filing a genome-scale FBA result under a PK/PD accession. Recording is the claim that
this requester did this work, so it now requires holding a live lease; the state check runs first,
so a second recording of finished work is still told that the entry is already certified.

And the timestamp on every transition was the caller's own string, taken verbatim and unparsed —
the record of when a paper was certified was free text supplied by whoever recorded it. It is the
server clock now, and the parameter is gone from the advertised schema.

## What the surfaces were still allowed to say

The read surfaces are where a verdict actually reaches someone, and four of them overstated:

- **The pre-submission report served a withdrawn verdict.** `verdict` and `certificate` both
  carried `superseded_by`; the report that says *"ready to submit"* did not, so an author or agent
  gating a submission could act on a certificate a correction had already replaced. It carries it
  now, and so does the gap report.
- **`gaps` was the one read path returning verdicts bare.** Each gap item carries its claim's
  verdict, and the list came back with no scope flag anywhere — the single exception to the rule
  that no verdict leaves this surface unqualified. It is now returned wrapped, with the scope and
  the supersession beside it.
- **Nothing rendered supersession.** Neither the plain-text certificate nor the published registry
  showed it, though it is part of the machine content — so a withdrawn `reproduced` and the
  `not-reproduced` that replaced it appeared as two equal cards, green badge intact. The human
  certificate names what it supersedes, and the registry marks the superseded card with its
  replacement's digest.
- **The inline stochastic linter answered where the certificate path abstains.** `certify_stochastic`
  refuses to decide a claim whose ensemble noise is comparable to the pass threshold; the linter an
  agent gates a workflow on judged the same number at any trajectory count and recorded no seed. On
  a *provably correct* immigration-death model at ten trajectories, that returns a false `failed` on
  about one seed in eight. Both paths now share one rule about what an ensemble can decide, and the
  inline result records the sampling behind it.

Also closed: an argument of the wrong shape — a list where a mapping belongs — crashed a tool
instead of being refused, escaping a function documented as pure request-to-response.

## An agreement rate that could not have come out any other way

The oracle refuses a bare non-pass: a `partial` or `failed` verdict must carry a root cause, or the
certificate tells the field nothing. The rule was enforced by *raising* when no cause was supplied
— and the callers that matter supply none. `Claim.from_record` does not parse a shortfall at all
(the dataset claims are the reproducing case), and neither the spatial nor the constraint-based
milestone script passes one. So those runs had exactly two possible outcomes: a clean pass, or a
traceback. Measured on the published configurations: the spatial class certifies a diffusivity 40%
wrong as `reproduced` and raises past that, and the `iNF517` growth rate raises at a 20%
overstatement. The 3/3 and 8/8 agreement rates in the milestone artifacts were structurally
guaranteed rather than measured.

An unattributed shortfall is now recorded as one — `uncategorized`, the catalogue's own escape
hatch, against the claim's quantity, with the fault hypothesis pointing at the reconstruction
rather than at the manuscript, because Reprolith does not accuse a paper of an error it has not
diagnosed. Every class front-end uses it, so a genuine miss is published as `not-reproduced` with a
cause attached instead of vanishing into an exception. Tests now perturb a correct reproduction in
each class until it is wrong and assert the certificate says so; the stochastic and logical classes
already discriminated, and now the other four do too.

## Auditing the audit's own code

The ninth pass turned five agents on the repository, and the sharpest lens was pointed at the code
written that same day. Four of its findings were real, and all four are closed:

- **A revision that stopped short of the verdict.** The freshness digest spanned each class's solver
  and the oracle, but not the layer above them — `constraint_based.py`, which builds every
  genome-scale certificate, and `certificate.py`, which decides the headline verdict. Renaming a
  function in the constraint-based layer moved no pin. Revisions now span the whole path from solver
  to verdict.
- **A refusal that only guarded the front door.** The protocol requirement lived on the claim types,
  and the judges and the certificate builder are both public — so the same clean estimation pass for
  `recovered == reported` could be assembled from assessments directly. The invariant now sits in
  `build_certificate` with the other two, where there is no path around it.
- **An assumption for a claim nobody judged.** A stochastic claim that abstains because its ensemble
  cannot resolve it was still given a sampling assumption saying its mean rested on that ensemble —
  and, being load-bearing, it downgraded the certificate on behalf of a judgment never made.
- **A guard that could go vacuous.** The corpus check counted certificates across all four classes
  against one floor, so an empty class directory was covered by the others' count.

## A qualification that names nothing, and a number with nothing behind it

Two flags were carrying weight they could not support.

The stochastic and population classes qualify every verdict they issue, correctly: the mean of an
ensemble and the shape of an envelope both move with the sampling that produced them. But
`assumption_qualified` reads as "this reproduced only because of an assumption Reprolith supplied",
and the certificates listed none — a reader saw a downgrade with no cause attached, which is
indistinguishable from a bookkeeping slip. Both classes now record the sampling itself as a
load-bearing assumption, with the ensemble or the subject count and seed as the value chosen and
"a different seed" among the alternatives, so the qualification points at something.

The estimation and population glue does not run the thing it certifies — the re-fit and the virtual
population are the deferred halves, so the recovered estimate and the simulated bands are handed in.
That made the protocol the only evidence on the certificate that a run happened at all, and it was
optional: a caller could pass `recovered == reported` with no objective, optimizer, starting values,
or dataset stated and publish a clean estimation pass with nothing behind it. Both claim types now
refuse a blank protocol where the claim is built, the way an engine pin refuses a missing version.

## A number nobody could re-run

A simulated metric is a function of the run behind it, and a time-course certificate recorded none
of that run. The sampled classes had already learned this — the stochastic and population claims
carry their seed and their ensemble size, because a mean that agreed on one seed leaves no trace
otherwise — but the two engine-backed front-ends, the scalar PK/PD path and the kinetic curve path,
published a number with no window and no sample count. Three things followed. A claim run over a
vanishingly short duration returns the initial condition, and the metric read off it can agree with
the paper for no reason at all. An AUC and a curve distance both move with how finely the run was
sampled, so the same reconstruction earns different numbers on different grids. And the metformin
example's two claims differ only by dose, so on the certificate they were two identical runs
disagreeing about the answer, with the 779.9 mg free-base figure surviving only as prose in the
assumption block.

Every assessment those two paths produce now carries the run: the window, the sample count, and any
parameter override the claim set. The field was already on the assessment and already omitted from
the content when unset, so the twenty-three certificates whose front-ends state no protocol are
byte-identical; the seven time-course certificates re-digest, and the metformin claims are now
distinguishable from each other in the published file. The rendered certificate labels it
`protocol` rather than `sampling`, since a window is not a seed.

## A dossier that recorded everything about a model except how it moves

Artifact intake reads species, parameters, and rules, and rules become equations — so on a
rule-based PK/PD model the dossier carries most of the model, which is what its docstring claims.
A reaction-based model is the other case, and it is the common one: its laws of motion are its
reactions, and the ingester never read one. The MAPK cascade's dossier recorded eight state
variables, zero equations, and zero gaps. The shipped metformin dossier lists sixty-three
equations, none of which governs any of its twenty-one state variables — they are observables and
compartment volumes. Simulating exactly what that dossier describes gives a plasma curve that is
identically zero, against the 6.07 the certificate is about.

Nothing wrong was ever simulated, because reconstruction refuses to build a model whose state
variables have no rate equation — the fail-safe held for every one of the nine shipped models. But
the artifact was still misdescribed, and one surface believed it: difficulty estimation reads the
gap list, so a dossier missing every law of motion was published in the catalog as `low`, defined
as "a valid shipped model and no gaps: adopt-and-verify with nothing to assume". A reaction network
is now recorded as a load-bearing gap, as are function definitions the model's own expressions
call, and the difficulty follows.

Recording it truthfully then broke the one surface that reads the gap list. Every SBML entry now
carried a load-bearing gap, so the advisory difficulty estimate scored all of them `high` — the
spread across the shipped models inverted from eight `low` and one `high` to the reverse — and an
estimate that is constant routes nothing, which is the only thing it is for. The distinction that
fixes it is the one the honest record needs anyway: a reaction network is missing from the
*dossier* and present in the *artifact*, so adopt-and-verify closes it, while a medium the paper
never stated is missing from both. A gap now says which it is, difficulty ignores the first kind
when the shipped model validates, and the spread is back where it was — with a dosing event still
counting, because that is where reproduction actually fails.

Two smaller fabrications went with it. A unit the model does not state was being filled in as
`dimensionless` — 81 of the 115 values in the metformin dossier, including hepatic blood flows and
a glomerular filtration rate, all at `quoted` confidence — though `Parameter` says in its own
contract that an unstated unit is a gap rather than a value. Dimensionless is not an absence but a
physical claim, and `unit-mismatch` is a catalogued failure mode, so the magnitudes are still
recorded and the missing units are now reported as one gap. And compartments were dropped entirely
while reconstruction builds a single compartment of unit size: a concentration-stated species in a
1799 mL liver was already refused at intake, but an amount-stated one passed through, and the
dossier said nothing about the volume. It says it now.

## Two surfaces that could only agree by luck

The inline linter is what an agent gates its workflow on; the judge is what publishes. They ran the
same comparison until a rule was added to one of them. The worst-point rule that closed the
doubled-peak hole went into `judge_curve` alone, so the same doubled peak on the same 201-point
curve was `not-reproduced` at the certificate and a clean pass at the linter. Both curve linters
now judge through the rule the judge uses.

The reported-zero abstention had drifted the same way. `judge_scalar` abstains and names what the
claim needs; the linter called `relative_error` directly, which raises without a scale — so an
agent linting a lethality claim, the canonical constraint-based claim shape, got a server error
where the certificate would have said "not evaluable, and here is what it needs". `judge_estimation`
had the same hole on its own path.

## Front-ends that could publish a pass or a traceback

The ninth pass found that a class front-end which raises on an uncategorized miss can only ever
emit a clean pass or an exception, and fixed four of them. Three were missed: the estimation, the
population, and the logical front-ends all pass the claim's `shortfall` straight through, and all
three take claims whose `shortfall` defaults to `None`. Each now falls back to the uncategorized
attribution the others use, with the fault hypothesis pointing at the reconstruction. No published
number was affected — the logical milestone attributes its own non-matches, and neither the
estimation nor the population path produces anything committed — but a class that cannot say a
result did not reproduce is not a class that has checked anything.

Alongside them, the pre-submission report was reading its own priority-1 blocker as nothing at all:
the overall rule drops abstentions before deciding, by design, so a certificate with one clean pass
and one un-judgeable claim is `reproduced` — and the report announced "every claim reproduces
cleanly under the pinned engine" directly above a fix list whose first entry was "a reproducer
cannot evaluate this claim". It looks for itself now. An abstained estimation claim was also being
filed at simulation level, so the never-green estimation badge and the estimation fix list did not
see it.

That fix moved the readiness **flag** and not the sentence the flag then falls through to, which
said "every claim reproduces, but not cleanly" — the same false statement about the same
certificate, one word shorter, and the test guarding it asserted the absence of the exact earlier
wording. The sentence was wrong in the other direction too, on the only certificate in this corpus
that reaches it: the mouse peroral entry is the one clean pass here — fourteen claims, all
`reproduced`, worst error 0.27%, no assumption — and its gap report holds one item, eleven of
thirty-four values stating no unit in the model file. Its author was told their results were not
clean when what was missing was a unit. The sentence is now built from the causes present and from
the same list the flag is computed from, so a report cannot say it is not ready for a reason it
does not print — which is exactly how this survived, the flag reading four conditions and the
sentence describing one.

## What the terminal was allowed to leave out

The read surfaces keep paying. Three qualifications the code deliberately computes were reaching
the JSON view and the published registry page but not the terminal:

- **A superseded verdict read as the current one.** `verdict` computes `superseded_by` precisely so
  a withdrawn answer never travels as the live one, and the gap report prints it — the verdict
  command and the human certificate did not. The registry has warned about it since the sixth pass,
  so the terminal was the last surface where a corrected certificate looked current.
- **The self-validation table published six near-perfect scores with no caveat.** `label_basis`
  exists because a class whose entries all carry one label cannot be scored for discriminative
  skill — "always answer that label" scores 100%. It reaches the JSON and the registry banner; the
  human table printed the numbers alone.
- **A mistyped `--data-dir` invented a repository.** A missing `catalog.json` falls back to seeding
  a fresh catalog, which is right for a first run in an empty directory — but the fallback also
  answered a path that does not exist, and a path that is a regular file, with a confident thirty-
  one-entry queue and a claimable backlog. The bootstrap case still works; a directory that is not
  there is now an error naming the path.

`certificates-for` also could not distinguish "this paper has no certificate" from "there is no
such paper", while every other identifier-taking command exits 1 on the second.

## The artifact whose job is re-runnability could not re-run anything

A reconstruction bundle exists so someone else can run what was certified, and the shipped one was
strictly less informative than the certificate beside it. `RecipeStep` recorded a claim id, a
protocol string, an output, and a time span — no sample count, no parameter override, no metric —
so metformin's two steps were identical where the claims differ by dose. Running the bundle exactly
as published gave both claims the 500 mg answer, failing the 1000 mg one by a factor of two, and
the 779.9 mg free-base figure survived only as prose in the assumption block, attached to no claim.

The recipe now carries the three things that make one run differ from another, each omitted from
the record at its default so a recipe stating none is written exactly as before. A test runs the
metformin recipe and nothing else, and lands on both of the paper's reported values.

Its mismatch list was a second version of the same problem: `"mismatches": []` was published for a
comparison nobody had run, because the milestone script never called it. An empty list and an
unrun check are different claims about a paper, so the field distinguishes them now, and the
milestone records the comparison as unchecked with its reason — the dossier was ingested from the
very file it would be compared against, so the result could only ever be empty.

## How wrong a result has to be before each class says so, measured

The tolerances had been described but never measured as a set. Perturbing a real shipped
reproduction until its published verdict changes gives the number each class actually enforces,
beside the agreement it actually achieves:

| Class | Perturbed quantity | Agreement unperturbed | Still `reproduced` at | First non-pass |
|---|---|---|---|---|
| constraint-based | glucose uptake bound, *E. coli* core | rel. err 0 | ±3% | +5% → partial |
| ode-pkpd scalar | metformin dose | 2.2% | +8% / −3% | +10% → partial |
| kinetic curve | rate constant, five models | ≤ 2e-5 | ×1.001 to ×2.0 | ×1.01 to none found |
| spatial | diffusivity | 1.5e-4 | ×1.5 | ×2.0 → partial |
| stochastic | rate constant | 0.6–2.3% | ×1.05 to ×1.20 | ×1.08 to ×1.30 |
| logical | one dropped negation | exact | — | 3 of 6 models: no edit changes the verdict |

Three things in that table are worth stating plainly.

**The curve judge's effective tolerance is 25% of span, not 10%.** The verdict is now the stricter
of an RMSE at 10% and a worst point at 25%, and the worst-point statistic binds whenever the error
is concentrated in under about a sixth of the samples — so on four of five curve shapes even a
*systematic* error is decided by the worst point, at 24.8% to 25.0%. The doubled-peak regression
that motivated the rule is closed at every sample count (it scored 0.0705 and passed at 201
points; it now fails at 25, 101, 201, and 1001), and sample-count gaming is closed with it: the
single-point allowance used to grow as 0.10·√N and is now flat. But a Cmax 25% wrong still passes
as a *curve* claim, while the same Cmax as a *scalar* claim gets 5% — a factor of five that depends
only on how the paper phrased its result. Tightening the worst point to the pass threshold was
measured and rejected: at coarse per-point noise it fails correct work about half the time, where
the present budget never does (0 false failures in 15,000 trials up to 5% per-point noise, three
orders coarser than any real integrator).

**A rate constant can be twice its stated value and still reproduce**, because the certified
species is insensitive to it. The verdict is about one time-course, not about the model, and
nothing on the certificate scopes it that way.

**A logical certificate can attest to a signature that does not identify the network.** For one
published model, all 42 single-literal edits produce the same attractor signature the certificate
matched; for another, five of eight sampled edits do. The method name says `attractor-signature-
match` and its docstring says what that is weaker than, but the certificate does not report how
many other networks would have passed the same check.

## Five figures of a number the machine cannot reproduce

The corroboration artifact recorded each cross-engine distance to five significant figures, which
reads as a measurement. It is not one. Two engines that agree differ by a difference of nearly-equal
numbers, so the pinned engine's own last-place wobble — about 1e-11 relative, and not deterministic
across repeated calls — is amplified into the leading digits. Measured over three regenerations of
the committed corpus, five of six models reproduce their distance exactly and one moves by 8%; the
value committed for that model was not among the three a re-run produced. So the file could not be
regenerated even on the same machine, and the digits that moved were being published as evidence.

The distance is now published as a bound rounded *up*, which is the direction that stays honest: the
number never states better agreement than was measured. The granularity took two attempts, and the
second one is the more interesting result. One significant figure survived the repeated-call wobble
here and was exceeded on CI — a bound of 4e-07 taken on this machine against a live 4.55e-07 there —
because the distance moves between *machines* too, with different engine builds. So the published
granularity is the decade. It still says what the number is for, agreement three to five orders
below the tolerance, without asserting digits no second machine reproduces. The test that caught it
is the one that stays: the committed bound must bound the live distance on every committed model, so
genuine drift toward the tolerance still fails loudly.

## Every class now states what its number rests on

The protocol field started as a PK/PD and kinetic fix, and two classes still published nothing.
A constraint-based optimum is a function of its medium — the thing this class names as its own
first failure mode — so a growth rate certified without one could not be re-derived from the
certificate. The eight published FBA certificates now state the bounds they were solved under and
the reaction maximized, including the honest case: *the model's own distributed bounds (none stated
by the paper)*. The nine logical certificates state the search: how many nodes, and whether the
state space was walked exhaustively or handed to a solver, which is what tells a reader which of
the two paths produced the number.

The logical milestone does not route through the class front-end, so the rule lives in one shared
helper that both call — the same drift that put the worst-point rule in the judge and not the
linter, avoided this time by construction rather than by a later audit.

## A class that could refuse but never fail

The spatial milestone ran at a diffusion number of 0.4 against an explicit scheme stable to 0.5.
That left so little headroom that a diffusivity only 25% larger than stated was *refused as an
unstable discretization* rather than judged — so for the one quantity the class exists to
reproduce, the published configuration could emit a pass or a refusal and nothing else. It is the
same defect the ninth pass found in the verdict path, arriving through the solver's guard instead.

The published grid now runs at 0.2 with twice the steps, which keeps the elapsed time and the
physical scenario identical and still certifies 3/3. A diffusivity twice the stated one now
publishes `not-reproduced` where it used to raise, and a test holds the class to it.

## The rules that reached one surface and not its neighbour

The eleventh audit pass found the same shape of defect three more times: a rule added where it was
first needed, and never carried to the surface beside it.

- **The worst-point rule never reached population envelopes.** A doubled peak that `judge_curve`
  calls `failed` certified as `reproduced` when the identical 201 samples were submitted as a P50
  band, because a band was judged by its RMSE alone. The hole was *larger* here than the one the
  curve rule closed, since the band tolerance is wider: at 201 samples a single point could miss by
  about 2.1x the whole span and still pass.
- **The linter never checked tolerance provenance.** The judge refuses a `class-default` pair that
  is not that comparison's documented default; the linter accepted any of them, so the widest pair
  in the table certified a 24% relative error as reproduced under a provenance reading
  `class-default` — the third linter-versus-judge drift the audits have found.
- **The scope statement was fixed on the way in and not on the way out.** A stored certificate that
  reworded it never loaded, but nothing stopped a caller minting `Scope(machine=
  "clinically-validated", …)` in memory, and the badge rendered it. It is fixed at the type now.

Three more were single-surface bugs of the same family: a one-trajectory SSA ensemble bypassed its
own under-power guard (zero variance reads as "resolvable", but one draw has zero variance by
construction — an exactly-correct model then published `reproduced` on 6 of 40 seeds and `failed`
on 27); `certify_logical` consumed its claims iterable twice, so a generator published an earned
`not-reproduced` as an empty `blocked` certificate; and the cross-engine record judged the raw
distance while publishing it rounded up to the next decade, so a measured 0.011 would have read
"at most 1e-01 -> engine-independent" against a 0.02 criterion.

## What the discipline-loop record does not check

The record ([`discipline-loop.md`](discipline-loop.md)) audits that every disagreement, failure
mode, and default tolerance has a written note, that no note explains a subject that no longer
exists, and that every citation is a path in the repository. Three things it still cannot check,
all found by auditing it the day it landed:

- ~~**A citation that exists but does not say what the note says it says.**~~ Fixed the same day
  it was found: a citation may now carry the literal words it is cited for, every note must have at
  least one such anchored citation, and the audit reads the file. One of the seventeen notes had
  cited a spec that does not contain the requirement it attributed to it.
- **The two default tolerances that are not in the keyed table** — the estimation level's and the
  zero-slack exact match — are named as literals rather than derived from the code, so a third
  non-keyed default would need no note and the gate would stay green. The current set is complete:
  every `CLASS_DEFAULT` tolerance in the package is one of the six table rows, the estimation
  default, or the zero pair.
- **Whether a note is true.** Three claims in the first seventeen notes were wrong on the day they
  were written — a quoted tolerance attributed to all nine logical certificates when six carry it,
  a cross-engine headroom stated as three-to-five orders when the measured range is two-to-five,
  and a spec citation pointing at the wrong file. The gate caught none of them; an audit did.

## What "no disagreement" was allowed to mean

The twelfth pass went at the stages the eleventh had not: the catalog and its persistence, and
ingestion and reconstruction. The theme repeated, one layer down — a check that guarded the way in
and not the way out.

- **Adopt-and-verify reported agreement without comparing anything**, three ways: an initial
  condition held as a parameter plus a rate rule (the PK/PD idiom this ingester supports on
  purpose) was never looked for among the parameters, so a hundred-fold disagreement in a dose read
  as agreement; an initial condition naming nothing in the model at all was passed over, though the
  parameter branch beside it reports exactly that; and a dossier parameter whose counterpart is a
  compartment — a volume of distribution, the commonest PK dossier parameter — matched by name and
  was never compared by value.
- **A load-bearing gap that was not about the medium vanished from an FBA certificate.** The gap
  report filtered on one gap kind, so an objective the paper never named passed validation and then
  reached neither the report nor the per-claim qualification: a clean, unqualified `reproduced`
  with the gap gone from the record. This is the 2026-08 audit's crown-jewel finding, back through
  a door one filter over.
- **The load path accepted certificates the builder refuses.** Deriving the verdict and pinning the
  scope text was only half of "the invariants hold for the ones read back off disk": a stored
  estimation assessment with no protocol, or two assumptions sharing an id, loaded clean. The
  public registry reads certificates from disk and never rebuilds them.
- **A saved catalog could carry a history the state machine forbids.** Only the *endpoint* was
  checked, so a hand-edited file could publish an entry as `certified` through a single
  `queued -> certified` hop that the in-process transition rejects, with a back-dated,
  non-chaining history.
- **Two of the six classes' certificates never expired.** The revision pin exists because "the
  judge is part of the computation", and the four classes Reprolith solves itself carry it — but
  the COPASI and libRoadRunner pins carried only the external engine's own version, so changing a
  class-default tolerance invalidated every PK/PD and kinetic certificate while leaving them
  looking current. Both pins now carry the judge's revision beside the engine's.
- **The pre-submission report said "not yet ready — address the fix list" over an empty fix list**,
  for a claim that reproduced only under a Reprolith-supplied assumption, and for an assumption
  awaiting expert confirmation. Its sibling gap report handles both.
- **Ingestion read past more than it recorded.** A dynamic species with no stated initial value was
  dropped in silence, so the dossier could carry a rate rule for a variable it never declared;
  algebraic rules and unstated compartment sizes produced neither gap nor refusal; and the
  repository's own SBML-qual toggle switch ingested through the core path to a *completely empty*
  dossier — no state variables, no equations, no gaps — which then rated "a valid shipped model
  with nothing to assume". Package content is now a gap, except for `layout` and `render`, which
  describe how to draw a model rather than what it does.
- **The unstated-units gap was flagged as carried by the artifact**, which is definitionally
  backwards: the gap exists *because* the artifact states no unit, so adopting the author's file
  closes nothing. Flagged that way it was discounted out of the difficulty estimate entirely, and
  six shipped models whose every extracted unit is unknown rated `low` while `unit-mismatch` is a
  catalogued failure mode.

## The same-day audit of the same-day fixes

An adversarial pass over the eleventh's own diff, with measurements rather than impressions:

- The new envelope worst-point rule **produced 0 failures in 7,800 trials** of correct work at
  per-point noise up to 5% of band span, and 0 non-reproductions across 1,800 realistic
  Monte-Carlo trials where a paper's 5/50/95 envelope from 5,000 subjects is re-sampled with 50 to
  1,000. The motivating case (a doubled median peak) fails in both the judge and the linter. But
  the discrepancy string named the worst *band* beside another band's worst *point* — it now names
  the band each number came from.
- The new linter provenance gate was exercised over **132 calls** — every entry point crossed with
  paper-stated, reviewer-override, and all seven documented defaults — and refused **nothing**
  legitimate.
- The stochastic guard was correct at one trajectory and **stopped one value short**: two draws of
  a genuinely stochastic model land on the same value **14.6% of the time** (500 seeds), 2.8% at
  three, 0.0% by ten. A zero spread is now evidence of determinism only at 30 trajectories or
  more, which is well above the largest size where a false zero was seen.
- Judging cross-engine agreement on the *published* bound silently made the criterion **2x to 5x
  tighter** than the number passed in, because the bound is a decade. The effective criterion is
  now reported rather than left to be derived.
- The citation anchoring held — **all 25 quotes across the 17 notes are genuinely present** — but
  the gate accepted a quote of one character, or of none. A quote must now be at least twelve
  characters, and the two anchors that pinned only an enum name now quote the tolerance literals
  they are cited for.

## Known limits the audits found and left in place

Recorded rather than fixed, because each needs a design change rather than a patch, and none
can produce a certificate that claims more than it checked:

- **An entry with no accession is queued but not workable.** `submit_paper` needs only a title,
  while `release_work` and `record_result` address an entry by accession, so such an entry could be
  leased and then neither finished nor handed back. It is now refused at claim time with that
  reason rather than stranded, but the catalog still accepts the submission, because a genuinely
  new paper may have no accession yet.
- **The curve threshold is a different standard on every curve** — though much less so than it
  was. The RMSE is taken over the reference's span, so what it admits depends on shape: measured
  before the worst-point rule existed, 15.6% systematic error on a sigmoid, 23.2% on a
  one-compartment bolus, 43.7% on a decaying exponential, 75.3% on a sharp Gaussian peak. Now that
  the worst point also governs, the same measurement gives 14.9% on the sigmoid and 24.8–25.0% on
  the other three, because the worst point binds first there. The spread is a factor of 1.7 rather
  than 4.8, and the ceiling is the 25%-of-span figure above.
- **The curve judge is far more permissive than the scalar judge on the same models.** Over 4,000
  lognormal perturbations of a one-compartment oral PK model at σ=0.2, 70.0% of models passed as
  curve claims while 14.7% passed as scalar AUC claims, and 34% of the curve-passers had AUC or
  Cmax wrong by more than 20%. Which verdict a reconstruction earns depends on how the paper
  phrased its result. (The judge does not falsely accuse: 10% iid noise on a correct curve produced
  zero false failures in 2,000 trials.)
- **The catalog grows without bound from submissions.** Every mutation rewrites the whole file, so
  cost is quadratic in the number of entries: 2,000 submissions took 44 s and produced a 769 KiB
  file both surfaces read at startup. The free `blocked → queued → blocked` cycle is now capped at
  five requeues per entry, but nothing bounds submission itself, and rate-limiting a shared server
  is a deployment concern rather than an engine one.
- **A pinned-at-zero flux and a huge-but-finite value still have edges.** `normalized_curve_distance`
  raises `OverflowError` rather than abstaining once squaring overflows (predicted ≳ 1e155), and an
  all-zero reference has a subnormal cliff where 1e-165 reads as an exact match and 1e-160 as a
  failure. Neither is reachable from a class front-end today: the spatial solver refuses the
  discretizations that would produce them, and a diverging ODE reaches infinity and abstains.

- **A certificate does not record whether the model was author-supplied or rebuilt.** The
  reconstruction bundle records it (`ModelOrigin`), and so do the mismatches it found and the
  claims it could not run — but nothing maps a bundle to a certificate, and `Certificate` has no
  field for any of it. The model-reconstruction spec asks for the origin on the certificate. The
  honesty that matters does travel: a load-bearing assumption downgrades the verdict wherever it
  is recorded.
- **The engine pin is declared, not dispatched on.** `certify_model` runs COPASI whatever pin it
  is handed; a pin naming another engine would be published without ever having run. The pin is
  now required to name an engine and a version, but validating it against the engine that
  actually ran needs engine dispatch, which does not exist.
- **The certified tolerance is far looser than the agreement achieved**, measured across the whole
  set. The constraint-based certificates carry the 5% class default while agreeing with COBRApy to
  about 1e-14, so a 4.8% mis-stated glucose uptake — the class's own first-named failure mode —
  passes as a clean reproduction. The spatial certificates carry the 10% curve default while
  agreeing with the closed-form Gaussian to 4e-05, so the diffusivity the class exists to reproduce
  can be anywhere from 43% low to 85% high and still pass. Only the PK/PD and stochastic classes
  actually consume their tolerance budget. Tightening the others is a recalibration of the whole
  table, not a local change.
- **A curve verdict's threshold means different things on different curves.** The curve distance
  is an RMSE divided by the reference's span, so 10% is between 5% and 54% amplitude accuracy
  depending on the curve's shape — and the certificate reports the ratio, never the normalizer.
- **The published PK/PD bundle cannot re-run the run it describes.** `RecipeStep` has no field for
  the sample count or a parameter override, so the metformin bundle's two steps are identical
  where the claims differ by dose. The certificate now carries both (each claim's protocol states
  the window, the sample count, and the override), so the run is recoverable from the verdict — but
  the bundle, the artifact whose job is to describe how to re-run it, still is not.
  Re-running at hourly output — the only resolution the published recipe supports — adds
  about 4.4% to the Cmax metric, which is most of the 5% tolerance.
- **The pinned engine is not bit-identical across repeated calls in one process.** `simulate`
  alternates between two results with call parity — about 1e-11 relative, on four of the seven
  engine-backed models — against a docstring promising byte-identical series. Datamodel lifecycle
  is not the cause: adding and removing one per call (what the code does) alternates, never
  removing them settles after two calls, and reusing a single datamodel is worse still, giving
  five distinct results in six calls. It is inside COPASI. No certificate is affected — a
  discrepancy is recorded to four decimals and the wobble is eight orders below that — but the
  published *corroboration* distances were, and that is fixed below.
- **The certified engine version is whatever the machine last resolved.** The engine extra names a
  floor, so a certificate pinning `copasi 4.46.300` can be regenerated under a different version
  without anything objecting — the pin is recorded, never dispatched on. This is not theoretical:
  an upstream release published and then yanked as incompatible was installed by CI in that
  window, and every engine job aborted inside the simulator. That release is now excluded by name,
  which is a patch for one version, not for the class of problem.
- **`covers()`, which exists to stop a bundle overstating what it addresses, is called from
  nowhere.** On the shipped pair it returns false, because the claims come from the claims dataset
  rather than from the dossier the bundle names as its source. The honest-coverage machinery an
  earlier pass added is dead code on the shipped data.
- **The units a dossier does carry are unresolvable from the dossier.** The parameters that state
  a unit cite model-local ids (`unit_0`, `unit_1`), and the dossier carries no unit definitions, so
  "389.92 unit_0" needs the original file to read. (A unit the model states *nothing* for is no
  longer fabricated — see below.)
- **The committed corroboration file records no engine versions**, so its staleness cannot be
  detected. A CI job does now install the extra and run the cross-engine tests against live
  engines, so what CI checks is no longer only that a committed JSON says `true`. *(Closed 2026-09-02: every row now
  carries `engine_versions`, read off the two libraries after they produced the trajectories, and
  the three surfaces that publish these bounds print them. A record written before this says
  "engine builds unstated" rather than borrowing the versions installed today, which would make a
  stale bound read as a fresh one.)*
- **An estimation or population certificate accepts any engine pin.** Both are built from numbers
  the caller supplies, with no run of their own, so the pin can name an engine that is not
  installed. Validating it needs engine dispatch, which does not exist; what the claim *can* be
  held to — the protocol behind the supplied number — it now is.

## What a certificate was allowed to say about how it was computed

The thirteenth audit pass ran six independent lenses over the engine, each required to measure its
findings rather than argue them. The recurring shape this time was a *second* account of the same
run that nothing forced to agree with the first — and, where two accounts existed, the stronger one
was the false one.

- **A logical certificate could announce exhaustive enumeration of a space z3 searched.** The pin
  is a claim about what ran and the assessment protocol is another, and `certify_logical` took
  whichever pin the caller passed: a 25-node network published "exhaustive enumeration of all 2^25
  states" one line from a protocol field saying the state space was beyond enumeration, with z3's
  version nowhere on the certificate. The path is a fact about the network's size, so it is read
  off the network now (`solver_pin_for`) and a pin that disagrees is refused.
- **The freshness mechanism did not cover the code that decides which number is judged.** For the
  two classes whose solver is external, the pin's revision spanned the oracle and the certificate
  rule but not `engine.py` (the sampling grid, the species column) or `certify.py` (the metric
  derivation). Measured: a one-line change inside `_metric` flipped both metformin claims from
  `reproduced` (relative error 0.0216 / 0.0045) to `failed` (0.84 / 0.84) while the pin stayed
  byte-identical and `certificates_needing_review` returned zero. Every other class already pinned
  its own analysis layer.
- **The spatial class published clean passes for runs under its own boundary condition.** Its
  docstring called the zero-flux boundary "an unconditional assumption of this class" and left the
  qualification to the caller, who never set it — so a shipped milestone certificate read
  `reproduced` with no assumption block, while the stochastic class took the analogous downgrade
  for its ensemble. On a domain 2.2 standard deviations wide the walls alone cost 23% of the pass
  budget, and at 1.7 the class published `not-reproduced` blaming the paper. Qualified by default
  now, with a load-bearing `spatial-boundary-*` assumption, and the milestone's own ground-truth
  label says `partially-reproduced` so dropping the qualification reads as a disagreement rather
  than as a better number.
- **A reaction term turned a stable-looking grid into finite garbage.** `react_diffuse_1d` accepted
  the pure-diffusion limit of 0.5, where the shortest-wavelength amplification is −1 and the even
  and odd grid points decouple. Measured on Fisher-KPP: correct through α = 0.45, and at α = 0.48
  every value finite and in range with a front speed of −0.005 against an analytic 2.19 — a
  confident `failed`, blamed on the paper, caused by a time step the engine accepted. The
  reaction-bearing solvers are held to 0.4 now, and `front_position` refuses a non-finite profile
  instead of reporting the first crossing among the nodes that survived.
- **The guard that identified a paper compared nothing for 29 of the 30 published certificates.**
  `require_same_paper` compared DOI and PubMed ID only when both sides stated one, and five of the
  six classes certify models that state neither. Filing one kinetic model's certificate under
  another's accession was accepted in silence and scored against that paper's label, and the run
  still reported 6/6. Titles are compared now when nothing stronger exists on either side, loosely
  enough that "E. coli core" and "E. coli core metabolic model" still pass.

Four more were the same door the twelfth pass named — a check on the way in and not the way out, or
the reverse. `build_certificate` and the load path accepted a `failed` verdict with no root cause,
which `render.gap_items` then explained as "no evaluable output" for a claim the certificate says
was evaluated and missed. `summarize_report` refused an inflated abstention count and never checked
the confusion rows it had already parsed, so 55 matches and 45 wrong verdicts published as "100
matched, 0 other of 100" off one edited integer. `compare_sbml_to_dossier` walked dossier to model
only, so a boundary species carrying its own rate rule vanished from the dossier and adopt-and-verify
— which never rebuilds, so never reaches the way-out refusal — reported agreement over half a model.
And the SSA ingester refused a fractional *initial* amount while silently rounding a fractional
*product* stoichiometry, deleting a "0.5 B" product from the network entirely.

Smaller, all measured: `time_to_extinction` returned its own time cap as an extinction time (a
process that never goes extinct reported a mean of 9.13 against a true 39.2); percentile envelopes
had no resolvability guard, so a provably correct model published `failed` on 96 of 100 seeds at
three trajectories; SED-ML paired `numberOfSteps` with `outputEndTime` as though it were a duration
from zero, so a model reproducing its reference exactly linted `failed` at a normalized distance of
4.07; `band_worst_point` used a plain `max`, which steps over the NaN band its twin reports; the
MCP server aggregated every class's certificates regardless of `--data-dir`, so an agent could
certify against a certificate the operator's directory never held; `record_result` was the one
verdict on the server returned without its scope; and two stdio server processes over one data
directory handed out the same unit, with one server's unrelated `submit_paper` erasing another's
recorded certification and all six of its transitions.

Three findings were confirmed and documented rather than fixed, because the honest fix is a
contract change and no certificate this repo publishes reads them: the LP dual is not unique at a
degenerate optimum (20 of 72 shadow prices on *E. coli* core are not determined by the optimum, and
the conserved-moiety pools are reported as 0.0 with the dual unbounded), pFBA's individual fluxes
have alternate optima of their own, and the FVA rescue path relaxes the floor in a way that turns
93 pinned reactions into 8 — converting an earned failure into a silent abstention. Each now says
so where a caller reads it.

## The audit of that audit

Two adversarial agents were then pointed at the fixes above, told to treat them as guilty until
measured innocent, and asked specifically for guards that were too strict, guards that were too
weak, fixes that moved a bug rather than closing it, and tests that would still pass if the fix
were reverted. They found seventeen. The pattern worth recording: **a guard is a claim about what
cannot happen, and it is exactly as trustworthy as the measurement behind it.**

- **The concurrency lock did not lock anything.** It was taken on `catalog.json`'s inode, but the
  catalog is written by atomic rename — so a waiter that opened the file before the rename woke up
  holding an exclusive lock on an orphaned inode and rewrote the winner's work. Measured losing one
  process's write in 4 of 6 runs, which is verbatim the loss it was added to prevent. It also
  raised `FileNotFoundError` on a first run, where the catalog does not exist yet, and that escaped
  the tool-error path entirely. The lock lives on a sidecar now — a file that is only ever locked,
  never replaced.
- **A limit on the diffusion number alone cannot stabilize a reaction term.** `dt = α·dx²/D`, so
  the reaction's share of the amplification grows with `dx²` at fixed α: at the newly-tightened
  α = 0.40, dx = 1.1 still produced a Fisher-KPP front speed of −0.0000 against an analytic 2.19,
  every value finite and in range. The reaction is budgeted against the same [−1, 1] band the
  diffusion number is checked in now, with `f′` estimated by differencing over the profile's own
  range. The rule reproduces the measured cliff (α ≈ 0.465 at dx = 0.5) instead of guessing at a
  constant, and admits every discretization measured to be correct.
- **The NaN fix moved the bug one level down.** `band_worst_point` stopped stepping over a diverged
  band, but `worst_point_deviation`'s own bare `max` still swallowed the NaN, so the same clean
  number next to the same NaN was still published.
- **Two guards were weaker than the sentence they promised.** `require_stated_cause` accepted an
  `implicated`-only assessment, which `render.gap_items` still explained as "no evaluable output" —
  the exact invented sentence — and accepted whitespace as a cause. `require_same_paper`'s new
  title check went quiet whenever *either* side stated a DOI, which is the ordinary case for a
  certificate that cites its paper properly; and raw substring containment accepted a title of "a".
- **The new pin check guarded the builder and not the load path** — in the same batch that hoisted
  `require_stated_cause` onto both, for the stated reason that the registry reads certificates off
  disk and never rebuilds them. Both the pin and the protocol are on the certificate, so the load
  path can compare them, and now does.
- **The confusion cross-check was opt-out by deleting one key**, and the threat model it names is a
  hand edit. **The spatial boundary assumption attached to claims nobody judged**, because the flag
  was read off the claim and the judge abstains internally without raising. **`except ValueError`
  was broad enough** to publish a caller's sign error as an honest abstention. **The percentile
  guard was off by one at its own boundary**, so P2.5 at 40 trajectories — an ordinary 95% envelope
  — still returned the observed minimum wearing a band label. **`max_time` was not a cap**: the
  clock was tested before the jump, so 747 of 2000 runs returned a finite time exceeding it, up to
  4.4x. **The new model-to-dossier sweep reported the ingester's own deliberate omission**, so a
  rules-only model with an unread fixed input could never return "no disagreement".

And four of the new guards had no behavioral test at all — the adversarial pass proved it by
reverting each one and watching the suite stay green apart from the source-hash pins, which fire on
any edit including a comment. Every fix in both batches now has a test that fails when the fix is
removed.

### And the audit of that

A third pass over the fixes-to-the-fixes found twelve more. Three of them were the same mistake
wearing different clothes, and it is worth naming precisely: **the reaction-stability probe
evaluated the caller's function at values the run never visits.** Widening the sampled range by 10%
to anticipate a growing profile meant probing below zero, and so a reaction carrying an ordinary
non-negativity check raised, the probe swallowed the exception, and the entire guard was skipped —
the pathological grid it had just been written to refuse came straight back, admitted. The same
widening sent `u**0.5` complex and crashed the solver, and on a uniform profile at large magnitude
the widening fell below one ulp and the sample step divided by zero. The probe stays inside the
profile's own closed range now, does not swallow anything, and handles growth the way the run does
— by re-checking when the profile leaves the range already checked, which also closes the case
where a profile grows into a stiffer region than the one it started in.

A fourth of the same family: the two-species probe held the partner species at `0.0`, a value the
run never visits, and a slope that is identically zero there — `g(0, v)` for a Brusselator, any
mass-action `−k·u·v` — reported no reaction at all. Measured, that admitted `dt·|∂f/∂u| = 3.0` and
returned 1.1e15 against a converged 2.3e-66. It probes at the partner's real extremes now.

The rest: the model-to-dossier sweep's new restriction read the set of needed values off the
*dossier's* surviving equations, so a state variable the dossier lost entirely — which takes its
equation with it — was never in the set, and the silence it was written to close reopened. A
read-only data directory made the lock's sidecar unopenable, and `PermissionError` escaped the
handler where the previous code returned a clean rolled-back tool error. The pin/protocol check
required the pin to name the *wrong* path, leaving the easier hand edit — deleting the solver, so
the pin names no path at all — loading clean. And the title rule compared token *sets*, so word
order was free: "Effect of insulin on glucose uptake" matched "Effect of glucose on insulin uptake".

Three passes, forty-six findings, and the shape of the last two is the same: **a fix is a claim,
and the claim is worth what its measurement is worth.** None of the second- or third-round defects
were found by reasoning about the code. All of them were found by running it.

### Round four: the rule was written down and not applied to the code written beside it

Twelve more, four of them regressions the previous round introduced. The pattern is sharper than
the last one and worth stating exactly: **round three fixed which values a probe may evaluate,
wrote that rule into the docstring, and then authored two new code paths in the same commit that
break it.** The uniform-profile branch probed `lo + ε` — outside the profile, three lines under a
docstring saying "every probe is a value the profile holds" — and a reaction defined only up to its
carrying capacity crashed with a bare `math domain error`. The two-species probe held the partner
species at `0.0`, a value the run never visits.

A uniform profile is not probed at all now. That is sound rather than a gap: the instability being
guarded against is neighbouring grid points decoupling, and a profile with no spatial variation has
no such mode — the moment the reaction moves it, the re-check fires on the range it reaches.

The same round-three commit added the growth re-check to the one-species solver and not to its
two-species neighbour, so an identical model refused at `dt = 0.008` in one and returned 5.65
against a true 10.0 in the other. Threading the range already checked matters as much as the
re-check itself: a profile that stays uniform at every step is degenerate on every individual
check, so without the union the guard probes nothing at all while the values walk somewhere far
stiffer.

Three guards were still weaker or stricter than their own stated rule. A pin naming *both* paths
satisfied whichever branch was asked. The builder did not enforce the pin/protocol agreement its
own loader does, so `build_certificate` could mint a certificate `certificate_from_content`
refuses — and the logical front-end's version of the check disagreed with both, which is three
guards and two answers about one certificate. And the title rule swung from a token set (word order
free: "Effect of insulin on glucose uptake" matched "Effect of glucose on insulin uptake") to
contiguous words (refusing an inserted word, including this note's own example), when what it wanted
was an order-preserving subsequence with a length floor — because every one-word title is a
subsequence of something, so "model" would otherwise name any paper containing the word.

Four rounds, fifty-eight findings. The yield per round has barely moved: 26, 17, 12, 12. What has
moved is where they live — from the engine, to the fixes, to the fixes' own new branches.

### Round five: a performance margin that blinded the check it was optimising

Six findings, down from twelve — the first real drop in five rounds. One was a genuine regression,
and it is the most instructive kind: the re-check added in round four was measurably slow, so round
four bought speed with a 1% tolerance before re-probing. The tolerance was measured against the
*accumulated* band, which only ever grows, so a profile drifting step by step into a region with
``dt·|f′| = 25`` was never re-probed at all. A case the previous commit refused now returned 4.92
against a true 5.00 — finite, plausible, and wrong, which is this module's own name for the failure
it exists to prevent.

The fix is the one that should have been reached for first: re-check on *any* departure, and pay
for it by probing only the sliver newly entered rather than the whole range again, carrying the
largest slope already measured. That is both correct and faster than the version with the
tolerance — a 20-point grid over 5000 steps went from 0.50s to 0.09s — and it tightened the
estimate enough that a discretization the old code refused now runs and returns the exact steady
state. A guard bought with a heuristic was slower *and* wrong.

Two more of the same family as earlier rounds. The two-species check threaded each partner value's
probed range into the next, so after the first partner the range looked covered and the other eight
never probed anything: an activation window that fires at exactly one partner value reported a
slope of zero, and the run returned 6.4e33. And the pin rule — by then living in three places —
still gave two answers: one layer refused a pin naming no path where the others accepted it, and
two refused a pin naming both where the third accepted it. There is one implementation now, called
from all three.

Five rounds: 26, 17, 12, 12, 6.

## A rule that held everywhere except where it mattered most

Six agents were given disjoint territory — the oracle and agreement layer, certificate provenance,
the constraint-based class, the logical/spatial/stochastic trio, the kinetic and ODE pipeline, and
the three query surfaces — and told that a finding without a runnable repro printing real numbers
was worth nothing, and that they had to try to refute themselves before reporting. Between them
they killed about forty candidates and kept eleven. Two found the same pin defect independently.

The pattern this round is narrower than the last few, and it is a stubborn one: **the rule was
right, and it was applied to all but one of the cases it was written for — and the omitted case
was the one where it mattered most.**

- **A relief that fired at a point instead of on a condition.** `normalized_curve_distance`
  divides by the reference's range, falling back to its mean magnitude when the range is zero,
  because a flat reference has no range to be a fraction of. But the fallback tested
  `span == 0.0`, so it covered exactly the references that never occur and missed every one that
  is *nearly* flat — which is all the real ones: a plateau, a steady state, the median band of a
  stationary ensemble, a digitized flat line. Measured: two 400-trajectory ensembles of one
  stationary immigration-death model, differing only in seed, certify as `failed | worst band P50
  normalized distance 0.7528 | fault: reconstruction` over a 2-copies-in-50 disagreement — and the
  P50 band named "worst-matched" carries the same absolute error as the P90 band that passes at
  0.20, so the certificate points the reader at the best-agreeing band. Worse in both directions
  at once: a digitized plateau reconstructed to 0.5% failed at 0.4208, while an exactly-flat
  reference reconstructed 10% wrong passed at 0.1000. The scale is now the larger of the range and
  the level, which can only widen the denominator — so no comparison that passed can be turned
  into a non-pass, and the committed spatial curves (span/|mean| of 3.89, 4.24, 3.48) are
  bit-identical. The near-flat plateau now scores 0.0050 and the flat band's 4% miss scores 0.0396
  against a true 0.0400. The discrepancy line no longer says "of span", because the denominator is
  no longer always the span.
- **A guard switched off at the value it should be strictest at.** `unresolvable_ensemble_reason`
  returned "this ensemble can resolve the claim" for a reported mean of zero *before* the
  zero-spread check ran, so an extinction or no-expression claim skipped resolvability entirely.
  A one-trajectory ensemble that happened to land on 0 published `reproduced` at "relative error
  0.0000": 87 of 200 seeds on immigration-death with a true mean of 1.0, and 27 of 200 at two
  trajectories. With the two checks in the other order, 0 of 200 at every ensemble size measured,
  while a genuinely deterministic zero model still resolves.
- **A guard covering two of the three ways a parameter is determined.** An override of a parameter
  fixed by a rule or an initial assignment was refused, on the stated ground that "an override that
  does not take is a claim about a run that did not happen". An event assignment determines a
  parameter too, and was not refused — so in a repeated-dose or infusion model, the ordinary shape
  for a COPASI-exported PK model, the event rewrites the very parameter the claim moves. Measured:
  a 3x override changed the answer by 0.01% and published `overrides: kin=3.0` beside
  `reproduced, relative error 0.0000`.
- **A pin spanning four of the five modules that decide the number.** The constraint-based engine
  pin named `fba`, `constraint_based`, `oracle` and `certificate` — but the LP it solves is fixed
  by `ingest_fbc_sbml`, which sets the stoichiometry, the flux bounds and the objective vector.
  Halving the ingested bounds moves *E. coli* core growth from 0.873922 to 0.436961 and leaves the
  pin byte-identical, so the freshness gate keeps certifying the corpus as current. This has
  already happened: commit `2b814dc` ("refuse a minimize objective instead of returning a
  wrong-signed optimum") touched `sbml.py` alone, changed a verdict away from FAILED, and moved no
  revision. The other three self-solved classes were checked before generalizing — none of their
  certified paths reads `sbml.py`, so this was the only pin to widen.
- **A validator the publishing path never called.** `validate_constraint_based` requires each
  objective claim to carry exactly one *numeric* reference value. `certify_constraint_based` never
  called it, read `reference_data[0]`, and let the judge default to a numeric reference — so a
  growth rate the dossier recorded as digitized off a figure was judged at the numeric tolerance
  and then published as `reference_kind: "numeric"`, the certificate asserting a precision of
  reference the paper never gave. It flips real verdicts: a relative error of 0.1062 is
  `reproduced` inside the digitized band and `not-reproduced` inside the numeric one. The rule was
  guarding the way in and not the way out; the milestone's own entry reaches certification through
  `dossier_from_dict`, which validates nothing.

Four more were the same shape one level up — a check that validated its inputs and never its
outputs, and a rule that reached one surface and not its neighbour:

- **A truncated run published as a complete one.** COPASI signals a time course it abandoned —
  step-limit exceeded, integration failure — by returning `False` and recording only the samples it
  reached. `simulate` discarded that return value and never compared the recorded count to the
  requested one. Every recorded sample is finite, so `require_finite` cannot see it. Measured on a
  chattering-event model: 2 of 21 samples, the run stopping at t = 5.0 of 100, and the certificate
  publishing `REPRODUCED, relative error 0.0000` for a claim stated at t = 100, with
  `protocol: duration=100.0, steps=20` printed beside it. Curve claims are caught downstream by the
  oracle's sample-count check; scalar claims — the whole PK/PD class — were not. An abandoned run is
  now the blocked-not-failed signal the module already raises for divergence, and the libRoadRunner
  path, which sets corroboration distances, carries the same check.
- **A stability failure raised as a caller bug.** The decay-step check raised a bare `ValueError`
  while both of its siblings in the same function raise `UnstableDiscretization` — the one exception
  `certify_spatial` catches in order to abstain on a single claim. So an ordinary discretization
  (a 5/min degradation rate at dt = 0.5 min) took down the whole certificate and discarded every
  sibling claim's honest verdict. The threshold itself was measured correct; only the type was wrong.
- **One un-workable entry froze the entire queue.** A previous round taught `claim_work` to refuse an
  accession-less entry, since nothing can finish or release one. It refused the head of the queue and
  *returned*. `seed_candidates` gives every un-curated candidate no accession and nothing in the
  surface can add one, so a single such entry withheld every workable entry behind it, permanently,
  while `backlog_health` went on publishing them as claimable: 3 claimable, 0 obtainable. The refusal
  now steps over them and names how many it stepped over.
- **The terminal could not learn what a blocked paper was blocked on.** `missing_inputs` is *required*
  to be non-empty for a blocked transition — "what is missing is the whole point of the state" — and
  30 of the 31 shipped entries are blocked. The JSON an agent receives carried it; the CLI printed
  only `(blind run)`. Likewise a certificate whose overall verdict is derived from its claims alone
  could show a green badge and an unqualified verdict summary over a non-empty "what was missing"
  report, because a gap that never became a claim cannot lower the overall.

And one that the fix for it immediately caught a second instance of. The metformin certificate —
the render the README and `docs/mcp-server.md` send readers to — published `Engine pin: copasi
4.46.300 / deterministic-lsoda` with no judge revision, while the machine-readable certificate for
the same paper carried one; it had also drifted two code changes behind the protocol text it
printed. Two accounts of how one result was computed, and the reader-facing one was the weaker and
the staler. The freshness gate globbed `*.json` under six milestone directories and could not see
it. It now checks every committed render, and fails on any it cannot attribute to a class rather
than skipping it — which found that the *E. coli* core worked-example render names no revision
either. `scripts/render_worked_examples.py` regenerates all three from the certificates they are
renderings of, so the two accounts cannot drift apart again.

## The audit of that audit, again — and the direction a fix points

Round one's eleven fixes were handed to a fresh agent told to treat them as guilty until measured
innocent, alongside three angles nobody had used: the specs read line by line against the code,
whether the *failure* paths are reachable at all, and the whole project walked as a first-time user
executing every documented claim. Every angle found something. Eight of the survivors were in the
previous round's own fixes, and the two worst were the same mistake: **a repair that is safe in one
direction is not safe, and I checked the wrong direction.**

- **The oracle fix loosened the number it was meant to make honest.** Widening a denominator to
  `max(range, level)` was verified one-directional over 200,000 random references — 0 narrowed,
  3,752 widened — and that argument is worthless, because widening can only turn a miss into a
  pass. On Chassagnole's *E. coli* carbon-metabolism curve, a shipped kinetic milestone reference
  with a range of 2.18 mM against a level of 4.09 mM, the denominator grew 1.87x and a
  reconstruction missing by **43% of everything the curve does** certified as `reproduced`. Six
  further flips were measured on the same model. The level is now used only where the range really
  is noise: below a tenth of the level. That boundary is measured twice over — every curve the
  oracle judges has a range/level of 0.534 or more (then 1.45, 2.45, 2.61, 3.25, 12.18) while the
  flat cases the fallback exists for sit at 0.02 and 0.01, whose geometric midpoint is 0.103; and
  independently it is the curve tolerance's own pass threshold, since a curve that does not move by
  one tolerance-width cannot be measured in units of its own excursion.
- **The badge fix upgraded the verdicts it was meant to leave alone.** Setting amber whenever a gap
  report is non-empty was written for the green case and applied to all four. `run.blocked_certificate`
  always carries a gap report, so all 30 PK/PD abstentions turned from grey to amber, a
  not-reproduced result with a gap turned from red to amber, and grey became unreachable. It now
  only ever downgrades.

Two more of round one's fixes were too strict, which is a defect in this repo and not a safe
default:

- **The event-assignment override guard is reverted.** An event overwrites its target only when its
  trigger fires, so an override still governs the run until that moment and governs all of it if
  the trigger is never satisfied in the window. Three measured shapes — an event firing at the
  moment the claim is read, a trigger never satisfied, an assignment writing the value already
  held — each moved the answer threefold and each was refused. What was actually missing is a
  fourth route the guard never had: a kinetic law's own local parameter shadowing a global of the
  same id, where the law reads the local one, the run comes back bit-identical, and the protocol
  publishes an override that did nothing. That one is unambiguous, and is what the guard now
  refuses. The residual event case needs the trigger evaluated over the protocol window, not a name
  lookup, so it is **disclosed rather than judged**: when an event assignment targets a parameter a
  claim overrides, the certificate's protocol says so and says that whether the event fires within
  the window was not evaluated. That is exactly what is known, and it replaces a silence in which
  the certificate published the override and said nothing about the event that might replace it.
  It fires on no committed certificate — the metformin model has two events and neither assigns to
  the dose parameter its 1000 mg claim overrides — so it is a guard for the next model, verified
  against a constructed one.
- **The constraint-based validator aborted where an abstention was available.** A dossier with no
  targetable claim states nothing to be wrong about — the judging loop is empty and the certificate
  comes out `blocked`, which is first-class output here. Raising on it would have taken down a
  whole eight-model milestone run for one not-yet-extractable entry.

And two were right but reported wrongly: the truncated-run refusal named a stopping time one grid
step later than the engine reached, because COPASI appends a duplicate final row when it abandons a
course, and the text reaches an agent verbatim through the MCP lint tools — erring toward *the run
got further than it did*. It reads the engine's own time column now. The queue fix stepped over
un-workable entries but left `backlog_health` counting them, so a queue of fifty un-curated
candidates still advertised fifty claimable and handed out none.

### What the failure paths could not say

Asking whether each class can publish a true negative — never asked before — found the stochastic
class bounded in a way nothing stated. `unresolvable_ensemble_reason` divided the *reconstruction's*
standard error by the *paper's* reported mean, and for a counting process the variance grows with
the mean, so the further a reconstruction over-predicted the noisier it was and the more certainly
it was ruled unresolvable. At the shipped settings a model over-predicting threefold sat **71
standard errors** outside the pass band and was published as `blocked`, whose published meaning is
"insufficient information", under a reason that was arithmetically false. It was one-sided, too: a
hundredfold *under*-prediction was judged, because under-predicting shrinks the variance. Past about
2.5x over-prediction the class could not publish a true negative at all.

However noisy the ensemble, a mean clear of the pass band by more than three standard errors is not
there by sampling accident, and is now judged. Three is measured: on the immigration-death model
over 200 seeds a *correct* model would be published as a false `not-reproduced` on 9 of 200 seeds at
two standard errors and 2 of 200 at three, with four buying no further improvement, and at forty
trajectories and above it is 0 of 200 — while every wrong model measured re-opens at all three
values. The change can only turn an abstention into a judgement, so no verdict that stood can flip
to blocked.

The same class was also the only front-end still defaulting a shortfall to a *named* cause,
`finite-ensemble-sampling-noise` — on the far side of the guard that has just established the
ensemble's noise is too small to explain a miss. It was filing a 107% discrepancy under a 2.2% noise
source, which is precisely the nearest-wrong-cause the `uncategorized` escape hatch exists to
prevent, and it made this note's own earlier sentence — "every class front-end uses it" — false.
All eight front-ends use it now.

### What the documents claimed

Reading the specs against the code, and then the whole project as a first-time user:

- **An assumption could be attributed to the paper.** `attributed_to` was free text with a default,
  which is to say the invariant "always attributed to Reprolith, never to the paper" was carried by
  the sentence asserting it. A certificate can print "supplied by Reprolith, not the paper" over an
  assumption whose machine form names the paper's own table — two contradictory statements about one
  number, with an agent reading only the false half. Refused now on the build path and the load
  path, the boundary the loader exists to defend. All eight committed assumptions were already clean.
- **The dossier recorded SBML unit *identifiers* as units.** `unit_0`, `unit_2`, `substance` — and
  the units gap counted only the values with no reference at all, so "81 of 115 extracted values
  state no unit" implied the remaining 34 carried usable ones. Every one of those 34 resolves to a
  real unit in the file's own `unitDefinition`s, and none of them said so; the dossier now carries
  both, the source's wording for provenance and what it resolves to (milligram, millilitre,
  nanomole), which is what the ingestion spec asked for and nothing implemented.
- **The spatial milestone README published a cleaner verdict than its certificates carry** —
  "the verdicts are clean **reproduced**", where all three are `partially-reproduced` and every
  claim is assumption-qualified by the boundary condition Reprolith chose. The top-level README and
  `docs/self-validation.md` both say so correctly; this file was missed by the commit that fixed
  them. Corrected, along with a milestone README whose headline said 31 entries "yielded a
  certificate" when thirty are abstentions with no certificate file, a worked example labelling
  `e_coli_core` CC-BY where the repo's own third-party notice says academic and non-profit only, and
  a `--data-dir` flag documented as the remedy for an installed copy without saying it reads exactly
  the one directory named and drops the aggregated six-class view.
- **`github-collaboration` promised an MCP view of collaboration state that no tool provides.** It
  now carries the same "what carries each requirement today" disclosure the autonomous-build-loop
  spec already sets as the precedent, naming both this and the unfiled queue issues as intent rather
  than machinery.

The render freshness gate added last round was itself too weak: it checked the pin line and nothing
else, so a hand-edited verdict in a committed render passed untouched — the same two-accounts-of-one-
result it was added to close, one field over. It now asserts the render is byte-for-byte the
rendering of the certificate beside it.

## The corpus, the modeller's reading, and two servers over one directory

Round three took four angles, three of them new: the previous round's own fixes again; the
ingestion path read as a domain modeller rather than a programmer; the committed *data* recomputed
against independent tools, which nobody had ever checked; and the write path driven from five
concurrent processes.

**The data is sound.** Every FBA growth value reproduces bit-identically against COBRApy, every
kinetic reference curve byte-identically against libRoadRunner, every CANA attractor signature and
SAT fixed-point digest twice over, and every closed form — Poisson, binomial, Gaussian diffusion,
Fisher-KPP, Nagumo, morphogen decay length, bursty Fano, harmonic extinction, Derrida — derived and
checked numerically rather than asserted. Every count in all six agreement reports, in
`docs/self-validation.md`, and on the registry page recomputes from the per-entry rows, and all
thirty published content digests recompute from the certificates. That is the first independent
audit of the corpus itself, and it came back clean but for one thing:

- **A number attributed to a paper that reports a different one.** Four documents, and the
  certificate's own `source_location`, credited "the 11 fixed points of the Li et al. 2004 yeast
  cell-cycle network". Li et al. 2004 report **7**, over 11 nodes, with basins
  1764/151/109/9/7/7/1. The 11 belongs to CANA's bundled *12*-node variant, which adds `CellSize`
  as a free self-loop node; seven of the eleven sit at `CellSize=0` and are exactly the paper's,
  and four exist only at `CellSize=1`. The count was never wrong — CANA returns 11, brute force
  returns 11, and the protocol line honestly said "12 nodes" — but a reader following the
  certificate's own pointer landed on a source reporting something else. The network is now named
  for what it is everywhere it appears.

**What a modeller would notice.** Reading ingestion as someone who might hand Reprolith their own
model found the unit resolution added last round publishing units *inverted*:

- SBML defines a factor as `(multiplier × 10^scale × kind)^exponent`, and the renderer applied the
  exponent to the kind alone. The metformin model's eleven blood flows were published as 3.6e5
  mL/s where the file states mL per 360000 s — wrong by 1.3e11, in a committed artifact — and a
  second-order rate constant came out 1e6 the other way. Strictly worse than the bare `unit_2` it
  replaced, because it reads as resolved. Every rendering now agrees with libsbml's own.
- **A value a rule computes is not a value the paper stated.** SBML makes a rule-determined
  parameter's `value` attribute inert, and models ship whatever was there: BIOMD0000000058 declares
  eight such parameters at `0` that the model runs between 0.5 and 21, and BIOMD0000000051 carries
  seven time-varying cofactor pools — ATP decays 45% over the run — as if they were clamped
  constants. Recorded at `quoted` confidence, the dossier asserted numbers the model never holds,
  and `compare_sbml_to_dossier` compared the dossier against that same inert attribute and
  published "no disagreement" over every one of them. The rule was already written into the two
  neighbouring surfaces — `build_model_sbml` emits such a parameter non-constant, `_apply_overrides`
  refuses an override on one — and had reached neither the ingester nor the check. Metformin's
  dossier drops from 94 stated parameters to 48; the rules that determine the other 46 were always
  carried, so nothing is lost but the false value.
- **The published observable named an amount and meant a concentration.** The bundle recipe and the
  certificate protocol both said `mPlasmaVenous`, which in this SBML is declared
  `hasOnlySubstanceUnits`, in a compartment of 2247 mL. `simulate` reads the engine's concentration
  data, so the number is 6.07 nmol/mL; a stranger resolving the symbol as SBML defines it gets
  13,630.8 nmol and a `failed` verdict at 2199% error. Every other committed model has a
  compartment of size 1, which is why the same ambiguity had already produced a cross-engine defect
  and been recorded as harmless. Protocols and recipes now write `[X]`, and the engine accepts that
  notation, so a bundle re-run strictly as published resolves.

**Two servers, one data directory.** The lock on the sidecar and the atomic write hold: five
processes, SIGKILL mid-write, a real full disk, verdict laundering, replay, unbounded history —
all clean. Two things were not.

- **A blank catalog was silently reverted rather than refused.** The guard re-reads the catalog
  under its lock so a mutation applies to current state; for an *empty* file it skipped the re-read,
  mutated this process's start-up snapshot and wrote that back whole — destroying twenty entries
  another server had persisted, and replying `created: true`. Reachable from the repository's own
  regeneration scripts, which rewrote the catalog with a plain `write_text` that truncates to zero
  before writing ~52 KB and takes no lock. Start-up already refuses a blank catalog and the guard
  already refuses a corrupt-but-non-empty one; this was the third reader of one condition, and it
  disagreed with both. It refuses now, and the six scripts write atomically.
- **A correction published after start-up was invisible to the write path.** `record_result`
  refuses a superseded certificate — "recording one would write that stale verdict into the catalog
  permanently" — but decided supersession against the ledger as it stood when the process started,
  and supersession is expressed by *adding* a file. The same digest was accepted or refused
  depending on whether the server happened to be running, and the retracted verdict went into the
  entry's permanent history while the CLI reading the same directory reported it superseded. The
  ledger is now re-read under the same lock, keyed on the certificate directory's mtime.

## Six classes compared with each other, and a file that means something else

Round four took four angles: the previous round's fixes again; a differential audit *across* the six
classes rather than within one; a sweep for silent truncation; and semantically hostile model files
checked against independent tools. Every angle paid, and half the findings were again in the
previous rounds' own work.

**The unit resolution, third time.** Two more ways it was wrong. SBML Level 2 predefines five unit
names — `substance`, `volume`, `area`, `length`, `time` — that a model may use without defining
them, and reading them as unresolvable identifiers made the units gap say "N of M extracted values
state no unit **in the artifact**" about values whose unit the artifact does state, pushing a fully
specified model from low difficulty to high: the exact defect this resolution was added to remove,
re-created one level down. And `getExponent()` truncates, so a valid `exponent="0.5"` published as
`metre^0` — a different physical dimension, at `quoted` confidence.

**The guard that was both too narrow and too strict at once.** The kinetic-law shadow check added
last round read `getNumLocalParameters`, a Level 3 accessor that returns 0 on Level 2 — and *all
six* committed kinetic models are Level 2, including the one whose 135 local parameters the guard
was written for. It saw none of their 224; the 10 of the corpus's 234 it did see all belong to the
Level 3 PK/PD model, which is a different class. (This read "five of the six" until a claims audit
counted them — the true statement is the sharper one, since no kinetic model was visible at all.) It also unioned every reaction's locals flatly, so a
global shadowed in one reaction was refused where it is the live value in another — the ordinary
"global default, per-reaction local override" idiom — refusing an override that moved the answer
7.4×, under a message stating the opposite. It now refuses only an id that no law anywhere reads
from global scope, read level-agnostically: 119 ids on the model that previously showed 0.

**Comparing the six classes with each other** found two contracts that five honour and one does not.
A zero-duration ensemble comes back as the initial state, and a claim stated there certified as
`reproduced` at relative error 0.0000 — while both time-advancing siblings refuse exactly that at
their certifying front end, and the MCP boundary already refuses it here. And the stochastic protocol
was the only one not naming what it read: the network, the initial state and the species count are
all certificate-level, so two claims reading different species had byte-identical protocol strings
while disagreeing about the answer.

The same comparison caught the resolvability fix reaching one surface and not its twin: the linter
omitted the observed mean, so a threefold over-prediction sitting 66 standard errors outside the
pass band certified as `failed` and linted as "insufficient information" — the sentence this note
already called arithmetically false, still live on the agent-facing gate. The test meant to keep the
two aligned called the shared function directly and never the call sites, so it stayed green; it now
drives both.

**Files that mean something else.** Three well-formed artifacts, zero libSBML diagnostics each,
walked past guards written for exactly their hazard — all in the path an untrusted MCP caller
reaches:

- A Level 2 `stoichiometryMath` (`A → n B`, n=5) read as stoichiometry 1. libRoadRunner gives 500
  molecules; Reprolith gave 100, and `reported_mean=500` — the model's own answer — published as
  `failed`. The `constant` attribute the guard tested is Level 3 only.
- A model-level `substanceUnits="mole"` is the default for every species that omits the attribute,
  so a model declaring itself in moles passed the guard whose docstring says "a species declared in
  moles is read verbatim, so 100 mol becomes 100 molecules and every noise statistic the class
  exists to reproduce is computed for a different system". The sibling ingester already reads that
  fallback.
- Only the *model's* `conversionFactor` was refused, not a *species'*, which rescales that species'
  contribution to every reaction's extent: 1000 under libRoadRunner against 100 here.

**And four things that quietly did less than they said.** A missing class agreement report was
skipped rather than refused, so the registry banner, the CLI table and the MCP payload all published
a smaller denominator as the whole truth — 60 labelled entries becoming 57, on a page still
rendering that class's three certificates. `compare_sbml_to_dossier` kept the *first* value seen
under a local parameter name, so a model holding `k1` at 0.1 and 999.0 reported "no disagreement"
against a dossier stating either one, decided by reaction order. A blocked entry recorded the first
of several gap notes as though it were the blockers. And the non-constant-stoichiometry gap named
one reaction and stopped, under-naming the affected set with no count.

And three more in the round before's fixes, found by re-auditing it:

- **A parameter the model does contain, reported as absent.** Excluding rule-determined names from
  the model's parameter dictionary excluded them from *membership* too, so a faithfully ingested
  dossier reported its own source file as "not present in the model". Worse, the exclusion covered
  *rate*-rule targets, whose `value` is not inert at all — it is the initial condition, and
  "a parameter plus a rate rule" is the PK/PD idiom the ingester supports on purpose. It silently
  undid the earlier fix whose comment sits four lines below it, the one that exists because
  comparing against species alone read a hundred-fold disagreement in a dose as agreement. What has
  no stated value to compare is a narrower thing than what the model does not contain.
- **A change signal blind to how this repository publishes.** The ledger refresh keyed on the
  certificate directory's mtime — which moves when a file is added or removed, and does not move
  when an existing file is rewritten in place. Every milestone script writes `<accession>.json`, so
  a corrected certificate republished under its own name stayed invisible to a live server for the
  life of the process: precisely the case the refresh was added for. It now fingerprints the
  listing.
- **One bad file, then permanent quiet degradation.** The directory was marked seen *before* the
  load, so a single unreadable certificate raised once and was then skipped forever, leaving every
  valid file beside it unread — the smaller-track-record failure that `load_certificates` refuses
  to allow for one file, reintroduced for a whole directory.

## What twenty certificates were pointing at

Round five's sharpest finding came from an angle nobody had taken: reading a finished certificate
as the outside reader it exists to persuade — a reviewer checking an author's reproducibility
claim — rather than auditing the code that produced it.

**Twenty of the thirty published certificates cited a publication as the source of the reference
value, and the reference had been computed by a different tool re-running the same model file.**
The claims dataset states the rule in as many words: *"A claim's reference value comes from the
paper (cited in `source_location`), not from re-running the model."* Every other use of the field
honours it — `"Table 4, Zaharenko dataset (reported 6.2 nmol/mL)"`, `"Fig 3"`, `"Table 2"`. But the
kinetic curves are libRoadRunner's, the seven genome-scale growth rates are COBRApy's, and the
logical attractor structures are CANA's, each recomputed from the committed model, and no
certificate named the tool. The provenance was stored right beside the reference in every dataset
file — `reference_tool` — and dropped on the way to the claim.

That is not a small wording point. Those references are *why* the cross-validation is
non-circular, and the project's documentation says so accurately in five places. None of them is
reachable from the certificate, which `render.py` describes as "a self-contained, plain-text
certificate a stranger can follow". A reader following `doi:10.1038/msb.2011.65` from the iJO1366
certificate finds a paper that publishes no such growth rate. This note's own earlier section
records the internal analysis that for exactly those two models "an honest per-paper reproduction
abstains rather than guess the medium" — while the public artifact said `reproduced`, green, over
their DOI and PMID.

It is also the same defect as the budding-yeast attribution fixed one round earlier — *"a reader
following the certificate's own pointer landed on a source reporting something else"* — which was
fixed for the one entry that surfaced it and not for the nineteen beside it. The rule reached one
certificate and not its neighbours.

Every publication-citing claim now says what produced the number judged against it: *"…
— reference value computed by COBRApy 0.31.1 `slim_optimize` on the model's distributed medium,
not a number read from the paper"*. Nineteen claims across three classes, pinned by a test with a
floor so the guard cannot quietly stop biting. No verdict moved: 8/8, 6/6 and 9/9 as before.

The same reading reached the README's first paragraph, which says Reprolith "checks the output
against the paper's own figures and tables". One of the thirty certificates does that. The claim
is what the project is *for*, and it now says so while being exact about how much of it is built.

**One finding declined, with the reason recorded.** The seven genome-scale certificates disclose on
their protocol line that the paper stated no medium, and that fact reaches neither the gap report
nor the badge — where the spatial class treats an identically-shaped omission as a load-bearing
gap and goes amber. Measured, the alternative matters enormously: an anaerobic medium changes
iJO1366's growth by 75% and iMM904's by 100%. But nothing was *guessed* here. The medium is stated
— by the model file, named in the claim's own `conditions` and in its protocol — and the reference
was computed under that same stated medium. With the reference provenance now on the claim line, a
reader is told exactly what was compared with what. Recording it as a load-bearing gap would
downgrade eight verdicts and invalidate their ground-truth labels for an omission that, once the
claim is honestly scoped, is not there. A too-strict fix is a defect too.

### The pipeline reproduces byte for byte

Determinism is one of the three honesty invariants this project claims, and until now it had been
checked at the level of the content hash — stable under `PYTHONHASHSEED`, `canonical_json` sorting
its keys — never by running the generation pipeline twice and diffing everything it makes.

Five independent clean trees, each extracted with `git archive`, running all eight generators:
baseline; reverse order with `PYTHONHASHSEED=12345`, `LC_ALL=C`, `TZ=Asia/Tokyo`, invoked from `/`
by absolute path with the registry built *before* any milestone; a five-level-deeper path with a
comma-decimal locale (`de_DE.UTF-8`), `TZ=UTC` and `OMP_NUM_THREADS=1`; a from-scratch run with all
64 generated files deleted first; and a third order permutation under `PYTHONHASHSEED=random`.
`diff -rq` across whole trees returns nothing, in every pairing. Checked against the committed
blobs rather than a working directory: **64 produced files, 0 differing from HEAD**.

The solver noise is real and does not reach the artifacts. Four consecutive `simulate` calls on
Kholodenko's MAPK model alternate by 2.94e-4 with call parity, exactly as `engine.simulate`'s
docstring describes — and certifying that model *alone, in a fresh process, at a different parity*
still reproduces the published digest, because the discrepancy is published to four decimals and
the corroboration figure is published as a bound rather than a measurement. Planting a stale
certificate in a milestone directory is pruned, and the registry sorts its rows rather than
inheriting filesystem order, so no iteration order leaks into a published page.

One thing is unexercised rather than proven: `content_hash({"v": -0.0})` differs from
`content_hash({"v": 0.0})`, so a solver sign flip on a zero could in principle move a digest. No
committed certificate contains `-0.0`.

### A claim I made that was not true

The round-four commit said its regression tests were "verified red against a reverted package". For
one of the three — the test covering the hostile stochastic artifacts — that was false, and the
re-audit caught it. All three fixtures declared their rate constant at model scope, so the
mass-action reader refused them *before* any of the three guards under test was reached, and
`pytest.raises(ValueError, match=r".+")` accepted that refusal as proof. The test passed against a
package with every one of the fixes reverted. The numbers quoted in its docstring — 500 molecules
under libRoadRunner against 100 — could not have come from those files, because the reverted code
never ingested them at all.

I ran the revert check per-test in earlier rounds and batched it in that one, then wrote the
stronger sentence anyway. The fixtures now put the rate constant inside the kinetic law so each
file reaches the guard it is for, and each case asserts the specific refusal rather than any
`ValueError`; verified red against the reverted package, one test at a time. A guard is worth what
its measurement is worth, and so is a claim about a test.

Three more of that round's fixes were defective in the same pass:

- **The shadow guard saw only kinetic laws.** Everything else that reads a global — a rule, an
  initial assignment, an event trigger — reads global scope and cannot be shadowed by any
  reaction's local. So one reaction declaring a local `k` made a global `k` that a rate rule
  integrates look fully shadowed, and an override of it was refused under a message saying it has
  no effect on the run. Measured: 54.6x. That is the same defect the round before had just fixed at
  7.4x, one route over — the third time this one guard has been wrong.
- **The Level 2 twin of its own substance-units fix.** Level 2 has no model-level `substanceUnits`;
  its default is the predefined `substance` unit, which a model may redefine — and four of the six
  committed Level 2 kinetic models define it as scaled moles (1e-9, 1e-9, 1e-3, 1e-6). Reading only
  the species attribute returned nothing there, so a model whose amounts are nanomoles passed the
  guard that exists to catch amounts that are not counts. `ingest._resolve_unit` had learned exactly
  this Level 2 rule in the same commit; its neighbour had not.
- **Two flags turned to silence, and one true value to a false one.** Restoring rule-determined
  names to the comparison dictionaries — the fix for a *different* over-reporting defect — put
  their inert `value` attributes back into the comparison, so a dossier stating one agreed with it
  and the check fell silent precisely where it had just been taught to speak. And reading only the
  local values for a reused name published "model 9.0" for a model whose global is 5.0, the
  dossier's own number and the live value in another reaction: a mismatch naming a value the model
  does not hold. There are three cases here, not two — present with a comparable value, present
  with none because a rule computes it, and absent — and collapsing the middle one into either
  neighbour is what produced both defects.

### Breaking the invariants on purpose

Thirty mutations against a frozen copy, full suite each time, with a no-op control to calibrate:
appending a comment to a pinned module turns two `test_pins` cases red on its own, so "773 passed,
2 failed, both test_pins" is the signature of an *unguarded* invariant, not a caught one.

That control is understated, and a later claims audit measured the correction: for `oracle.py`,
`certificate.py` and `logical.py` the no-op signature is **three** failures, not two — the logical
worked example's byte-for-byte rebuild embeds a pin spanning all three, so it fires on a comment
too. Those happen to be the modules carrying most of the mutations below, which means a mutation
caught *only* by that rebuild would read as a behavioural catch under the two-failure signature. It
is worth stating plainly that this weakens the exercise's precision, not just its arithmetic.

Most of what this project claims held. `derive_overall`'s three downgrade routes, the scope
statement at construction and on load, `certificate_from_content` re-deriving the overall verdict
rather than trusting it, all four `require_*` guards, the blindness rules on both the entry and the
query surface, `verdict_for`'s bands, the non-finite abstention, the curve worst-point term, the
`_reference_scale` repair that was explicitly rejected, `load_bearing` in all five modules that mint
assumptions, and tampering with a committed certificate's discrepancy, protocol or tolerance — every
one was caught by a behavioural test. So was inflating the PK/PD agreement report, by the registry's
byte-for-byte rebuild.

Two were not, and both were tests of mine that asserted the wrong thing:

- **The spatial abstention could be deleted.** Replacing the `except UnstableDiscretization` branch
  with "judge the initial profile" left the suite green apart from the pin control. A grid at
  α = 20, against an explicit scheme's limit of 0.5, then published `reproduced` — the "a simulation
  that never happened reads as a perfect reproduction" failure the module names as its own. The test
  guarding it had the right comment above the right call and asserted only that nothing raised.
- **A source-text test let a fixed defect return.** The stochastic root-cause test read
  `inspect.getsource` and checked for two substrings. Comments are source, so restoring the defect
  while leaving the original line in place as a comment satisfied it — and satisfied the loop note
  citing that same line. A previous round's agent had already flagged this test as pinning the
  letter rather than the behaviour, and I did not act on it; that is the second time in this session
  I was told something about my own test hygiene and left it.

Both now assert the published verdict and root cause. And the citation check no longer matches
commented-out code: a note citing source has to find the words in code that runs, since a line that
no longer executes is not the evidence the note claims to rest on.

One thing survived that is not an escape but is the familiar shape. Widening the scalar tolerance
from 5%/15% to 20%/35% fails thirteen tests — ten of them behavioural, the other three being the
pin-and-rebuild control that a bare comment also trips, a distinction the original claim of
"thirteen behavioural catches" did not draw — but the *written record*
does not notice, because the notes for the two defaults every committed certificate actually uses
cite `oracle.py` as a bare path with no quotes, while the other four quote their exact `Tolerance(…)`
lines. The record could have stated 5% over code saying 20%. The rule reached four cases and not the
two that mattered most; both now quote their source.

## What the surfaces told the person being judged

Round six read the outputs aimed at the *author* — the gap report, the fix list, the dossier, the
blocked status — as the modeller whose paper had just been assessed, and used the package as a
third-party library consumer would. Both found things the code audits could not.

**Six of the thirty certificates told an author to fix something no paper could fix.** The spatial
engine implements exactly one boundary condition and the stochastic class judges an ensemble it
sampled itself; both assumptions are Reprolith's limits, not omissions in anyone's paper. The
fix list said *"state the value this claim rests on so it need not be assumed"* anyway — and the
one sentence that explains why the item is unclosable, the assumption's `basis`, was printed by the
sibling `gaps` report and dropped by the surface whose entire purpose is to be acted on. Assumptions
now record whether an author can close them, and an item they cannot says so.

**The spatial certificate asserted a fact about the author's paper that nothing checked.** It read
"evolved under a boundary condition Reprolith imposes, *not one the paper stated*". This front-end
takes claims rather than a dossier and never learns what was stated — its own docstring says it
"cannot see" the dossier's boundary gap — and for the three committed entries there is no paper at
all. It now says what is true: this engine implements one boundary, and Reprolith did not check
what the source specifies.

**Thirty blocked papers were told their model file had been examined.** The reason read "no
machine-checkable claims extracted from the shipped model artifact", naming a source and an
operation that never happened: nothing is fetched and nothing is opened on that path. An entry is
blocked because Reprolith holds no extracted claims for the paper, and the recorded `ingesting`
step — required by the lifecycle, not evidence of ingestion — corroborated the false account. The
reason now says what happened, who owns the missing input, and how to supply it, and the lifecycle
step says it is a lifecycle step.

**And a real, author-fixable gap never reached the author.** The metformin dossier records that 45
of 69 extracted values state no unit — load-bearing, and the only one of its six gaps the artifact
does *not* carry. The constraint-based class routes its dossier's load-bearing gaps into the
certificate; the PK/PD path never consulted a dossier, so the fix list told that author there were
two things to fix where Reprolith's own records held three. The rule reached one class and not its
neighbour, again.

### Using it as a library

Reading `__all__` and trying to build something with it found the surface incomplete in a way no
internal test could: **an exported `certify_logical` refused every pin the exported names could
construct.** Four of the six classes keep their `solver_pin` in a module the package `__init__`
does not re-export, and the guard's own error message names `solver_pin_for(nodes=...)` — also
unreachable. The only route through the public API was to hand-write the magic algorithm substring
into an `EnginePin`, which the guard accepts. `undetermined_shortfall` was unreachable the same way,
so a consumer whose claim did not reproduce could not supply the escape hatch the package itself
uses. All are exported now, and a test builds a logical certificate from exported names only.

Three smaller ones, each the same shape as findings the engine audits kept producing:
`default_tolerance` raised a bare `KeyError` for three of the six comparison methods, where its own
sibling `require_documented_default` holds an exact comparison to 0/0 and says so; `list_catalog`'s
filters were annotated `object` and compared with `is`, so passing the string `"logical"` — which
compares *equal* to `ModelClass.LOGICAL` — returned an empty list rather than an error, a read
surface answering "there are none" to a question it did not understand; and one missing extra
raised two different exception types.

The sharpest of the three is an honesty escape rather than an ergonomic one. `advance_to_outcome`
was widened to record every missing input and `blocked_certificate` was not, so passing a sequence
to both put a *list* inside `Certificate.gap_report` — declared `tuple[str, ...]` — and it
serialized, digested, reloaded through `certificate_from_content` and rendered, with nothing on the
honesty path refusing it. An annotation is not a check, least of all at a boundary that mints
certificates.

### A fix that did not achieve its purpose

Re-auditing the previous round found four more, and the first is the sharpest kind: a repair that
looked right, passed, and did not do the thing it was for.

- **The curve tolerance's loop note still did not redden when the tolerance was widened.** The
  previous round gave the two load-bearing tolerance notes quoted citations, and the commit said
  "both now quote". They did — but the curve note was split into two quotes and the second,
  `"0.10, 0.25, ToleranceSource.CLASS_DEFAULT"`, is *not unique*: it also matches
  `_ESTIMATION_DEFAULT`. Widen the curve default and the note stays satisfied by a line it does not
  cite. Measured: scalar and band mutations redden the note gate, the curve one does not. Both notes
  now quote the whole three-line block, which occurs exactly once. Quoting is not enough; the quote
  has to be unique.
- **The new provenance gate exempted three of the six kinetic certificates.** It sniffed the
  rendered citation for `doi:` or `et al.`, and three entries cite their paper by author-year model
  name — "Tyson1991 - Cell Cycle 6 var". They were never checked, and because they were never
  *counted*, the `>= 19` floor could not notice: their attribution could be stripped with the whole
  suite green, which is exactly the defect the gate was added to prevent. It is driven from the
  datasets that record `reference_tool` now, and asserts an exact count rather than a floor — a
  floor cannot see an entry it never counted.
- **The Level 2 rule was not, in fact, taught to the neighbour whose docstring claimed it.** The
  stochastic ingester learned that Level 2 defaults a species to the predefined `substance` unit,
  and its docstring said "`_resolve_unit` learned this same rule one module over; this is its
  neighbour." It had not: the call site applied only Level 3's model-level fallback, so on Level 2
  every species' unit was recorded as unstated. Measured on the committed corpus, that published a
  *load-bearing* gap reading "8 of 8 extracted values state no unit in the artifact" about a model
  that defines `substance` as nanomole — and pushed a fully specified model's difficulty to high,
  which is verbatim the Level 3 defect recorded as fixed a few lines above it. Four of the six
  committed Level 2 kinetic models were affected. Two of them now report no units gap at all, and
  two drop from `high` difficulty to `low` — BIOMD0000000010 and BIOMD0000000051, both of which
  define `substance` as scaled moles. (Recorded as one until it was counted; three more improve
  without clearing.)
- And the initial-condition branch still said "not present in the model" for a parameter that is
  present and rule-determined — the three-case split the parameter branch had just been given,
  missing from its twin ten lines below.

## Does the answer change with scale?

Every previous round tested the committed corpus or a small constructed model. This one pushed the
solvers until something broke. **Nothing did** — no surviving honesty finding — and since a clean
result is only worth its numbers, here they are.

**The finite-difference solver converges cleanly and roundoff is not a factor.** A Gaussian on
`x ∈ [-10, 10]`, D = 1, judged against the analytic `σ² = σ₀² + 2Dt` at fixed α = 0.4, with the same
FTCS update re-run in exact rational arithmetic to separate truncation from floating point:

| grid | dx | steps | RMSE/span | worst/span | float vs exact rational |
|---|---|---|---|---|---|
| 51 | 0.400 | 31 | 1.708e-03 | 4.525e-03 | 1.55e-16 |
| 101 | 0.200 | 125 | 4.247e-04 | 1.121e-03 | 1.56e-16 |
| 401 | 0.050 | 2000 | 2.736e-05 | 7.001e-05 | — |
| 801 | 0.025 | 8000 | 9.542e-06 | 4.304e-05 | — |

Clean second-order convergence, accumulation at 1.5e-16, and the coarsest grid measured is still 58x
inside the pass threshold. The committed certificates sit in this regime and publish their grid.

**The LP matches COBRApy at genome scale**, objective and parsimonious total flux alike — relative
error 1.3e-16 on *E. coli* core rising to 2.9e-11 on iAF1260's 2,382 reactions. Summation order,
which the brief asked about specifically, is immaterial everywhere measured: the largest
`sum`-versus-`fsum` gap anywhere was 5.7e-13, and 7.1e-15 for the AUC trapezoid at 48,000 samples,
against tolerances of 1e-6 and 0.10.

**A published verdict does not move with sample count.** The one committed PK reproduction, varying
only `steps`: 24 samples gives a relative error of 0.0223 and 48,000 gives 0.0215, across a
2,000-fold change, against a 0.10 threshold. The committed choice is fully converged, and the
protocol publishes it anyway.

**The SAT path is correct at 44–60 nodes** — 16, 12 and 71 fixed points, matching a sympy-derived
reference independent of z3, with every solution re-checked definitionally before it is kept. And
the SSA is unbiased: immigration-death bias falls 0.500 → 0.128 → 0.018 from 100 to 10,000
trajectories, always under two standard errors.

### What the scale run did change

One measured claim was false. The comment on `_FVA_OPTIMUM_TOLERANCE` said the constant keeps a
rescued flux "within the FROG cross-validation tolerance (1e-6)". Reprolith-versus-COBRApy interval
agreement degrades with model size — 2.97e-12 on *E. coli* core, 2.55e-08 on iIT341, **1.85e-03** on
iAF1260 — which is three orders of magnitude *above* the constant, not below it. That is LP
conditioning rather than this slack, and it makes no verdict wrong: a wider interval reads as
un-pinned and abstains, the conservative direction. But the number was not a bound on how closely
two solvers agree, and the comment said it was.

The same run showed that slightly *inverted* intervals — `hi` below `lo` by about 1e-11 — are
routine at scale, 86 of 200 sampled reactions on iIT341. `judge_flux` already treats them as pinned,
because a negative width satisfies any positive slack, which is right: two bounds solved to
different roundoff is a pinned flux, not a contradiction. Nothing said so, and absorbing a case
silently looks exactly like absorbing it deliberately.

### Named as unmeasured, not clean

The agent was stopped while still working and reported honestly on what it had not reached, which is
recorded here so a later session does not read this section as coverage it is not: the pinned-verdict
comparison against COBRApy was cut off before iJO1366, so whether the iAF1260 divergence is a trend
or a one-off is unknown; SSA ensembles above 10,000 trajectories and single trajectories of
10⁵–10⁷ events were not run; shadow prices at genome scale were scripted but never executed; and
the 2-D and reaction-diffusion solvers were not scaled at all — they are library-only today, with
all three committed spatial certificates using the 1-D diffusion path.

One thing worth knowing rather than fixing: exhaustive logical enumeration grows six- to eightfold
per two nodes, so the declared 20-node ceiling costs on the order of tens of minutes. It completes
and it is bounded; it is simply not free.

## What the proposal said it would build

The capability specs were read against the code two rounds ago. The *change* that drove the whole
build — its proposal, its design rationale, its thirty-six tasks — had never been. Two survivors,
and both are claims about scope rather than defects in a computation.

**The design's output-format decision was not taken.** "Stand on the standards ecosystem" listed
"Simulation recipe: SED-ML; bundle: OMEX / COMBINE archive" among the things the contract requires
outputs to validate against. Nothing emits either: there is no SED-ML writer and no archive writer
anywhere in the package — `sedml.py` is a parser, and `grep` for `omex` or `zipfile` across
`python/`, `scripts/` and `tests/` returns nothing. A published bundle is a Reprolith JSON record
that *references* a model file by path, and `ReconstructionBundle.validate()` checks presence and
duplicate ids, never a schema.

That would be a documentation tidy-up if it stayed inside the design document. It did not:
`docs/outreach-shortlist.md` — an outward-facing deliverable — tells COMBINE that the OMEX archive
is "the exact standards Reprolith's bundles target", and offers SED-ML and OMEX maintainers
"concrete recipe/archive validation failures found during reconstruction". Reconstruction produces
no archives and validates no recipes. Approaching a standards body with a conformance claim nothing
in the repository supports is the same failure as a certificate citing a paper for a number the
paper does not contain, aimed at people whose whole business is conformance.

All three now say what is true: the design lists archive emission under what is *not* built, the
outreach rows offer intake experience rather than conformance, and the README's "ships in open
formats" says which format and which container.

**And a flag that asserts a measurement.** Both milestone scripts wrote `validates=True` as a
literal into the model artifact — and `validate_constraint_based` then *checks* that flag as
evidence the adopted model validates, while `estimate_difficulty` reads it as "a runnable model
shipped". The value happens to be correct for every committed model, verified against libSBML. But
it was never measured, and the sharpest evidence that this is out of line with the project's own
standard sits eight lines below it in the same constructor, where the author refused to do exactly
this for the sibling field: *"Left unchecked, and recorded as unchecked… would publish a vacuous
agreement as though something had been verified."* Both scripts compute it now, the way ingestion
always has.

The rest of the change checked out, including the parts most likely to be flattering: the three
unbuilt tasks really are unbuilt and nothing else is quietly half-done; the blind-verdict path
provably cannot read a ground-truth label; the scope statement refuses both an empty and a reworded
value; and a tolerance labelled `class-default` is refused if its width is not one. The proposal's
"deferred, not forgotten" list is stale in the harmless direction — six of the things it defers have
since been built — and is left standing with a note, because a proposal is a record of what was
proposed.

## Auditing the claims, not the code

Nine commits landed in one day, each asserting what was wrong, what was measured, and what was
fixed. Two of those assertions had already been caught and self-reported — a "verified red against a
reverted package" that was not, and three comments claiming a parity the code lacked. So an agent was
pointed at the record itself: re-derive every number, and actually perform every claimed revert.

**The "verified red" claim held.** For the two commits examined in depth, all twenty named tests were
reverted one at a time — the fixed module swapped for its parent's version, that single test run
against the reverted package — and every one went red, 10 of 10 and 10 of 10, each with a distinct
and appropriate failure. That is the claim that had failed once before, and it is worth recording
that it was true here rather than only recording the time it was not.

Most of the numbers held too, and to more precision than they were written with. The 87 of 200 seeds
reproduced to the seed, along with the 27 at two trajectories. The 9 / 2 / 0 measurements behind the
three-standard-error threshold reproduced exactly, including that four buys no further improvement.
The 71 standard errors, the 1.87x denominator growth, the 0.534 and the geometric midpoint of 0.103,
the 135 local parameters, the 34 resolved units, the one-grid-step overstatement — all confirmed.

**Two were false, and both were mine.**

A comment in a regression test said the old normalizer "scored this 0.4208 and failed it". Re-derived
against the parent revision, it scored **0.5000** — RMSE and worst point are both exactly 0.5 on a
plateau alternating half a pixel about 100, over a span of exactly 1.0. No denominator available in
that fixture produces 0.4208; it appears to be left over from an earlier draft of the data. The
number understates rather than flatters — both values fail — which makes it a false measurement
rather than a flattering one, and no less false for that.

And this note itself claimed the committed spatial curves have span over level of "3.67, 2.83 and
4.42". Recomputing them from the milestone's own configuration gives **3.89, 4.24 and 3.48**. No
permutation matches, and no plausible variant — initial profiles, simulated profiles, max over mean,
the pre-tightening diffusion number — produces the claimed triple. The sentence was supporting an
argument that a later round then judged worthless on other grounds, so nothing rested on it; it was
simply wrong, sitting in the document that exists to be the honest record.

Both are corrected in place. The pattern they share with the earlier two is worth naming: every one
was a number or a parity asserted in prose, next to code that was itself correct. The code got
measured; the sentence about the code did not. A claim in a commit message or a comment is exactly
as checkable as a claim in a certificate, and this project already knows what to do about an
unchecked claim — it just had not been applying it to its own record.

Two smaller inaccuracies, both understating: "nine regression tests" was ten, and "seven" was eight.

## Re-running fifty defects, and the gate that skipped the file it was built for

Six rewrites of the same handful of functions in one day is exactly the churn where an early fix
quietly disappears, so every defect fixed today was re-run against HEAD. Almost all held: the
truncated-run refusal, the queue that froze, the badge over a gap report, the resolvability guard,
the blank catalog, the atomic writes, the exported pins, the six tolerance defaults, the twelve
`default_tolerance` combinations, and all six agreement reports recomputed from their own per-entry
rows. Three did not, and two of those contradict something I wrote.

**The badge fix reached one branch of two.** The commit said "it now only ever downgrades", and that
is true of the gap branch it changed — three lines above it, the estimation branch does the identical
unconditional repaint. So a *failed* estimation claim rendered amber instead of red, and an
*abstained* one amber instead of grey: for any estimation-level certificate, red and grey were
unreachable. The spec asks that an estimation result never be green and never read as a clean pass.
That is a cap. It does not authorize promoting a failure, and the abstention path that reaches it is
one an earlier round deliberately created. It is a cap now.

**The render freshness gate skipped the render it was written for.** Two independent holes. Its
byte-for-byte check ran only `if sibling.exists()` — and the three worked-example renders have no
sibling JSON, including the metformin certificate that produced the original finding and that the
README sends readers to. Hand-editing its overall verdict from `partially-reproduced` to
`reproduced` left the entire suite green. And the gate enumerated its population as "every `.txt`
containing `Engine pin:`", so deleting that line removed the file from the gate altogether: verdict
edited, pin line gone, suite green. **The population a check runs over must not be defined by the
thing the check is looking for.** Renders are enumerated by location now, a missing pin line is a
failure rather than an exemption, and the two worked examples are byte-checked against the
certificates `scripts/render_worked_examples.py` already knows they come from.

That is the third claim of mine this session that an audit had to correct, and the most pointed,
because the gate exists precisely to stop a published render from drifting from its certificate.
Writing the check was not the same as checking that the check ran.

**Two real fixes had nothing pinning them.** Reverting the missing-agreement-report refusal to a
`continue` left the suite green; so did truncating a blocked entry's missing inputs to the first of
several. Both are pinned now. And the lesson recorded last round — *a quote is evidence only if it
is unique* — was a sentence in a document, which does not fail a build; `Citation.unmet` now refuses
a source quote that matches more than one line, with prose files exempt.

One more, smaller: `build_certificate` still accepted a non-string into `gap_report`. The previous
round fixed that at `blocked_certificate`, one caller, and named the lesson "an annotation is not a
check at a boundary that mints certificates" — while leaving it unchecked at the boundary that
actually mints them, and on the load path the same commit chose to defend for `attributed_to`. A
list of `Gap` objects passed straight through, serialized, digested, reloaded and printed its `repr`
into the "what was missing" section as though it were a sentence about a paper. Both paths refuse
now.

### The claims audit, second pass

A second agent re-derived every number in today's commits from the code at each revision, and
rebuilt four trees to actually perform every "verified red against a reverted package" claim. It
also checked all eighty backticked `module.symbol` references added today against the package.

**The revert claims hold.** Ten of ten, eight of eight, four of four, and four of five — the single
green being exactly the one already self-reported and recorded above. Nothing new failed.

**Most numbers hold, several to more precision than they were written with.** The 45 of 69 unstated
metformin units (13 of 37 since initial assignments stopped being read as quoted parameters —
see below), the 8 of 8 Level 2 gap, the 119 shadowed ids, the 87 and 27 seeds, the 71 and 66
standard errors, the six span-over-level ratios and the 0.103 midpoint, the 14.6 / 2.8 / 0.8 / 0.0
zero-variance measurements, the 2.968e-12 FVA agreement on *E. coli* core, the 1.3e11 unit
inversion, the 2247 mL compartment and its 2199% consequence, the Li et al. basins summing to 2048,
the four Level 2 models defining `substance` as scaled moles, the three comparison methods that
raised, the twenty tool-computed references, the six unclosable assumptions — all re-derived.

**Three more of mine were wrong, and one is sharper than I wrote it.**

I recorded that "five of the six committed kinetic models are Level 2". **All six are.** The
Level 3 accessor therefore saw *none* of their 224 local parameters — the 10 it did see belong to
the metformin model, which this repository classes `ode-pkpd`, not `kinetic`. I had reached "five
of six" by counting the PK/PD model among the kinetic ones to make the arithmetic come out. The
correct statement is worse for the old code and better as a description: the guard was blind to the
entire kinetic corpus.

A parity comment cited **`ingest._read_species`, a function that has never existed**. The parity it
asserts is real and the neighbouring citation on the line above resolves, which is precisely why
this one reads as checkable. It is the only dangling symbol reference among the eighty added today,
and it survives as a finding only because two commits ago this project decided that a citation a
reader cannot follow is not evidence.

And "one drops from high to low" was two — BIOMD0000000010 and BIOMD0000000051, with three more
improving without clearing. Understating, which is the harmless direction, and still not what the
measurement says.

**What was not checked, so that it is not read as verified:** the genome-scale FVA figures
(2.55e-08 and 1.85e-03) and the 86-of-200 inverted-interval count were not re-derived; nor were most
of the convergence, summation and sample-count numbers from the scale audit beyond the SSA line;
nor the byte-for-byte reproducibility run; nor the two override magnitudes, 54.6x and 7.4x, whose
surrounding structural claims did check out.

## Four capabilities, and what auditing each one's first version found

A round of building rather than a round of auditing: the OMEX writer, the population simulator,
the re-fitting engine, and the archive check all landed here. Each was re-audited immediately, and
each first version had a real defect. Recorded because the pattern is the useful part — **every one
was found by using the thing as its consumer, not by re-reading the code.**

### The fit that returned the caller's own guess

Nelder-Mead does not diverge on a flat landscape. It shrinks its simplex until the convergence test
passes and hands back the point it started from, reporting `converged in N iterations` over a
residual that never improved. Estimating a parameter the trajectory does not read did exactly that:
the caller's starting guess came back as a *recovered estimate*, carrying a protocol saying a fit
produced it, ready for a certificate to publish. An objective that does not move when the
parameters do is now refused before the first iteration.

This is the estimation path's own worst case — a re-fit that never happened, reported as one — and
it was inside the module written to prevent it. Found by writing a test that fit a parameter
nothing reads, expecting an error and getting a number.

### The report that told an author to fix a correct file

The archive check's first output listed metformin's 35 reactions and its events under *fix before
you submit*, with the fix `state this in the archive`. The archive states both perfectly well;
Reprolith's dossier cannot represent them. The same gap shape covers that and a genuine omission —
45 of that model's 69 values stated no unit at the time, 13 of 37 now — and nothing in the shape
distinguishes them, so the
report now puts all of them in their own section, never as a fix, and lets none of them decide
readiness. Telling an author to repair a correct file is worse than saying nothing.

The same output printed the certificate scope statement, whose first words are *This certificate
attests*, above a check that runs no model and issues no certificate.

Both were found by running the new command on the repository's own published archive and reading
the result as the author being judged. Neither is visible in the code.

### The document that read here and nowhere else

The exported SED-ML declared L1V3 over a `numberOfSteps` attribute. L1V3 spells that
`numberOfPoints`; `numberOfSteps` arrives in L1V4. Reprolith's own parser reads `numberOfSteps`, so
the document round-tripped perfectly here and failed schema validation everywhere else, with its
sampling invisible to a strict reader. Found by installing libSEDML — an independent implementation
— and asking it to read the output. It rejected it; it reads the corrected document with zero
errors.

The lesson generalizes past SED-ML: **a writer validated only by its own reader is not validated.**

### Two more, both about names

An exported archive whose experiment sat in one directory and whose model sat in another named the
model by where the archive stored it, not by where a reader resolves it from — so the document
pointed at a file that was not there. Caught by a check added in the same change, on that change's
own first test.

And zip member names were normalized with `lstrip("./")`, which takes a character *set*: a member
named `.hidden.xml` lost its leading dot and matched nothing. The OMEX reader's own normalizer
strips a path prefix and had been correct all along, three files away.

## A published number that moved a decade between two runs

Extending cross-engine corroboration to the PK/PD class surfaced a defect in the mechanism that
was supposed to make corroboration numbers reproducible. `EngineCorroboration.distance_bound`
publishes the distance rounded *up* to the next decade, precisely because the raw distance between
two agreeing engines is a difference of nearly-equal numbers whose leading digits are engine noise.

That was not coarse enough for a distance sitting on a boundary. Metformin measures 1.11e-07 in
isolation and a little under 1e-07 inside a longer run, so **three runs of one milestone script on
one machine published 1e-06 twice and 1e-07 once** — the exact failure the decade rounding exists
to prevent, one boundary over. The kinetic class was checked the same way and is stable across
three runs, so this is a near-boundary effect, not a general one.

The fix lifts the distance by a factor of two before rounding up, so a value that close to a
boundary lands on the same side of it in every observation. It is one-directional by construction:
the margin is greater than one, so the published bound can only ever loosen, and it still never
states better agreement than was measured. The cost is at most one decade — one committed kinetic
bound moved from 1e-05 to 1e-04 — against a criterion three to five orders away. Every verdict is
unchanged.

The general lesson is the one the repository keeps relearning: a mitigation verified on the cases
that motivated it is not verified at its boundary, and the boundary is where the next case sits.

## Two files that agree with each other, and with nothing the paper says

The last piece of the SED-ML fast-path was the one it had been deferring: an archive's experiment
and its model can agree perfectly and still describe a run that produces no result the paper
reports. Nothing in the archive can notice, because the manuscript is not in it.

The case is the repository's own flagship. The metformin PBPK model's shipped document scans the
dose over 389.2, 778.4 and 1167.6 mg. The paper's 1000 mg result is 779.9 mg of free base in the
model's units. Every file validates, the run completes, and a reproducer adopting the document
verbatim lands a few percent away from the published number with nothing to suggest they ran a
different arm. `manuscript_mismatches` reports exactly that one line on those files and nothing
else — the 500 mg claim is silent, because the archive does run it, and Reprolith's own exported
archive passes the same check because it carries the dose as a `changeAttribute`.

What it will not compare is the more interesting half. Not the run window: a claim states hours
and a uniform time course states a unitless number, and reading `outputEndTime="30"` as thirty
hours makes every archive in existence a mismatch. Not a recorded quantity no claim covers: claim
extraction here is partial by construction, so that difference is more often a gap in Reprolith's
own reading than a defect in the archive. Not an id two model elements carry, and not a parameter
the model's own math determines. **Failing to read a document is not evidence that it disagrees**,
and a false accusation against a correct archive costs more than a missed one.

### Three defects in the same day's work, all one shape

Re-auditing the diff within the hour found three, and they rhyme: each was **a number or an
annotation standing in for a check** — which is what the capability itself was built to catch, one
level up.

The value check read a parameter's `value` attribute as what the model runs at. SBML makes that
attribute inert for a parameter an assignment rule or an initial assignment sets, and this very
model carries thirty-two initial assignments. Two harms, and the second is the bad one: a detail
line naming a number nothing uses, and a *real* mismatch silenced whenever the inert value happens
to equal the claim's.

The data-description reader handed a generator that reads both a data source and the model — a
trace normalized by its own data — the raw column as its reference values. Those are not the values
of the ratio anyone plotted.

And the author-facing report counted the claims it was *handed* as "checked against this
experiment". An archive with no experiment compares nothing, however many results an author
supplies. A count that says otherwise is precisely the defect the other two are.

### The advice about a run nobody performs

Then the same check was pointed at a class it was not written for: a real constraint-based archive,
`e_coli_core`. It said *ship a SED-ML document whose plots are the curves your paper shows*. An
fbc model is solved at steady state; there are no curves. The same held for a logical model, which
advances in discrete update steps. The writer had refused to emit a time course for these models
for months; the reader was judging them as if they were one, and telling an author whose files may
be perfect to repair them.

Those findings are now withheld and named rather than issued, and such an archive is never reported
ready — "ready" would claim a reproducer knows what to check, and the questions were withheld, not
answered.

The method is worth more than the fix: **run the tool on a real file from a class it was not
written for.** The previous round's lesson was to read the finished artifact as its reader; this
one is to hand it an input its author never pictured. Both find things no amount of re-reading the
code does.

### The same inert attribute, in three places

The ingester's own comment tells this story about assignment rules: SBML makes a parameter's
`value` inert once a rule computes it, models ship whatever number was there, and recording it made
the dossier "assert a number the model never holds". That rule reached `ingest_sbml`,
`build_model_sbml`, and the override guard. It did not reach **initial assignments**, which do the
same thing to the same attribute — and the gap turned up in three separate modules on one day.

`manuscript_mismatches` read a claim's parameter off it (fixed the hour it shipped).
`ingest_spatial_sbml` read a species' starting concentration off it, reporting 1.0 for a model that
assigns 42. And `compare_sbml_to_dossier` compared against it: measured on the metformin model, **32
of the dossier's values — every compartment volume — were compared against numbers the model
computes over**, and the comparison reported no disagreement. That is the function's own stated
definition of the defect it exists to prevent, one construct to the left. It now reports each of
them as having no stated value to compare, naming which construct determines it.

Having found it three times by tripping over it, the fourth was found by looking. Every reader in
the package that takes a number off an SBML attribute was checked against both constructs:

| Reader | State |
| --- | --- |
| `manuscript_mismatches`, `ingest_spatial_sbml`, `compare_sbml_to_dossier` | had the defect; fixed |
| `certify._apply_overrides` | already refused both — the surface that had learned it |
| `ingest_fbc_sbml`, `ingest_stochastic_sbml`, `ingest_qual_sbml` | refuse a model carrying either construct outright |
| `population._typical` | reads a parameter's value as the population median, and a rule-determined one is refused one call later by the override guard. No defect: a fix written for it was reverted, because a redundant check that changes an established message is a cost, not a repair |
| `ingest_sbml` | records initial-assignment values, with a gap saying it does. The limit below |

The two rows that are *not* defects are the reason to write this down: the next round should not
re-audit them.

One thing was deliberately **not** fixed at the time. `ingest_sbml` excluded assignment-rule
parameters from the dossier and still recorded initial-assignment ones, which is why those 32
values were in the metformin dossier at all. The consistent rule would drop them — and that moves
the dossier's content digest, the published gap counts, and the "45 of 69 extracted values state no
unit" figure that three documents and a test quote. It was a deliberate change with its own blast
radius, not a tail-end edit, so it was written down here with its number rather than done quietly.

**It is done now, and dropping was only half of it** — see "The value the dossier had no way to
carry" below.

## The check had one input, and nothing wrote it

`archive-check --claims` makes the one comparison nothing in an archive can make on itself: does
the shipped experiment run the result the *paper* reports? It is the check that catches the
metformin archive scanning 389.2, 778.4 and 1167.6 mg while the paper's 1000 mg claim is 779.9 mg
of free base — every file valid, the run completing, the number plausible.

It needs a claims file. Nothing in the repository wrote one. The guide showed the schema and left
the author with a blank editor, which is the shape of gap that makes a capability sit unused: the
expensive half was built and the cheap half decided who could reach it.

`claims-template` writes it from the files the author already has. One stub per curve the
document plots — a plot being the document's own statement that a curve is a shown result, the
same line `enumerate_sedml_claims` draws — each naming the model output it reads, beside the
outputs a claim can read and the parameters a claim can set. On the metformin document that is 81
stubs from 81 curves; the author deletes the ones the paper does not show.

**What it must never do is the whole design.** A template that filled in `reported` from the
model would hand the check the model's own output as the paper's claim, and the comparison would
pass by construction — which is precisely the failure the check exists to catch, moved one file
upstream. So `reported` and `source_location` come out blank on every stub of every input, and a
file still carrying those blanks is refused by the loader with each one named, rather than parsed
into a claim with no reference. That property is tested over all 81 stubs of the real document,
not only the synthetic two-species one, and deleting it fails three tests.

Three things are reported rather than guessed at, each for the same reason: a curve that is an
expression over several elements (a claim reads one output), a curve reading something no time
course records (the metformin document plots 35 reaction fluxes), and a curve plotting values the
document itself ships (the paper's own recorded points, not a result the model owes). Each leaves
the output blank and says why, so the blank is what the loader reports rather than an id that
resolves and then fails one step further from its explanation.

The recurring inert-attribute lesson reached this the first time rather than the fourth: a
parameter an `initialAssignment` or an `assignmentRule` determines is listed apart from the
settable ones, because an override aimed at one is refused when the claim runs. On the metformin
model that is 78 of the 94 parameters, and the dose a claim actually sets is in the other 16.

This is **not** manuscript extraction, and the surfaces say so where they could be misread. It
makes the author-supplied path cheap; reading a paper's numbers out of its prose is still what
finding 2 names, and still not built.

## The value the dossier had no way to carry

The last round left one defect written down rather than fixed: `ingest_sbml` dropped
assignment-rule parameters, because SBML makes their `value` inert, and still recorded
**initial**-assignment ones, which does the same thing to the same attribute. On the metformin
model that was **32 of the dossier's 48 parameters** — every compartment volume, each recorded as
a quoted number the model computes over.

The note said the consistent rule would drop them and named the blast radius. Dropping was the
wrong fix on its own, and that is the finding: an initial-assignment target is a real parameter of
the model, and a dossier that simply forgets it declares a model that cannot be rebuilt — the
equations referring to it have nothing to refer to. The assignment-rule case looked like a
precedent because those targets are *already* carried, as `assignment` equations. Initial
assignments had no such carrier, so "be consistent with the neighbour" quietly meant "delete
information the neighbour keeps".

So the carrier was built first. `EquationKind.INITIAL_ASSIGNMENT` is the third kind — `target =
expression`, at the start of the run and not recomputed after it, which is neither a rate nor an
assignment and rebuilds as a different model if it is emitted as either. `ingest_sbml` reads the
32 expressions; `build_model_sbml` emits them as `initialAssignment` elements and declares their
targets constant and value-less. Only then does dropping the inert value lose nothing.

The proof is a round trip, not an inspection. A one-species decay whose rate constant states 99
and is assigned `base * 2` = 1.0: SBML says the model runs 1.0, the dossier used to record 99, and
a model rebuilt from it decayed ninety-nine times too fast with every file valid. Ingested and
rebuilt, it now runs e⁻¹, matching the original under the same engine.

What moved, as predicted: the metformin dossier's parameters 48 → 16, its equations 63 → 95, its
gaps 6 → 5 (the "32 initialAssignments override initial values" gap is not a gap once the dossier
carries them), and the published units figure from **45 of 69 to 13 of 37** — the 32 that left were
alias parameters whose units were as inert as their values. Every certificate, render and the
registry were regenerated; `algorithm_revision` moved with `sbml`.

The method that would have caught this a round earlier is the one the last round already named and
applied only to readers: **sweep the defect shape across every surface, not every reader.** The
inert-attribute rule reached four readers in a day. It never reached the *writer*, and the writer
was the reason the fourth reader could not simply be made consistent.

### And the same construct again, two lines over

Sweeping the fix rather than tripping over it caught the half the first pass missed. An initial
assignment makes a *species'* `initialAmount` and a `parameter + rateRule` state variable's value
inert in exactly the way it makes a constant's inert, and the first pass excluded constants only.
A model whose species starts at 3 and whose rate-driven parameter starts at 2 produced a dossier
recording 7 and 99 — the same defect, on the values a certificate's initial conditions rest on.
Both are still state variables: they have an initial condition, in math, so `build_model_sbml`
emits them without an `initialAmount` and lets the assignment supply it. A state variable with
*neither* a stated value nor an assignment is still a gap, which is its own test, because a fix
that swallows the case it resembles is worse than the defect.

No committed artifact moved for it — no model in the corpus uses the construct — which is the
reason to write it down: it was found by sweeping, not by anything failing.

## The dynamics the dossier had no shape for

The remaining half of the same problem. `ingest_sbml` carried a rule-based model well and a
**reaction**-based one not at all: rules became equations, reactions became a load-bearing gap
whose own text said the state variables it had just listed had no law of motion. A model rebuilt
from such a dossier did not move. Kholodenko's ten-reaction MAPK cascade — the model the gap was
written about — was the case.

It was the largest thing intake read past, and it had no shape to be read into. An equation is
`target = expression`; a reaction is a stoichiometry *and* a rate law, and the ODE system is
derived from the two. So `DossierReaction` carries it in the form the artifact states it. Deriving
the ODEs instead would have been the tempting shortcut and the wrong one: the derivation makes
choices the artifact did not — concentration or amount, which compartment divides what — and a
dossier that makes them silently describes a model the paper never wrote.

**Carried only where a rebuild reproduces the model as itself**, and the gap now names the reason
when it does not, because "not carried" and "has none" are different facts:

| Refused | Why |
| --- | --- |
| more than one compartment | reconstruction puts every species in one; a second is lost |
| a compartment of size ≠ 1 | every concentration in every rate law comes out divided by a different volume |
| a function definition | a law calling one refers to something a rebuild does not declare |
| a reaction with no rate law | it states no dynamics; a reaction in the dossier that moves nothing |
| a law naming a boundary or constant species | intake skips those on purpose, so a rebuild has no such element |

That covers three of the six committed kinetic models and refuses the metformin PBPK model on its
21 compartments — which it already carried a gap about.

**The proof is a round trip, not an inspection**: ingest, rebuild, run both under the same engine,
compare every state variable. MAPK comes back at **7.5e-15** relative over a hundred time units.
The repressilator (twelve reactions *and* nine assignment rules) at 1.4e-9 at t=0.01, 1.2e-7 at
t=1, 1.1e-6 at t=50 — a residual that *grows with the run*, which is what integration error does
through two files of identical math and different element order, and what a changed rate law does
not. Both ends are asserted, so a real difference cannot hide inside a tolerance chosen for the
long run.

One guard has no case in the corpus and is tested anyway: SBML lets a kinetic law's own parameter
shadow a global of the same name, and hoisting one to the model changes which value the law reads.
A synthetic reaction with a local `k` of 2 under a global `k` of 1000 runs five hundred times too
fast if the distinction is lost, with every file still valid.

A reaction-free dossier's dictionary is unchanged — `reactions` and `compartments` are omitted when
empty — so nothing written before this moved its digest.

### Auditing it found three, and the third was the interesting one

**A check guarding the way in and not the way out.** Ingestion refuses to carry a multi-compartment
network; `build_model_sbml` emitted the first compartment and dropped the rest. The result runs,
validates, and is not the model the dossier describes — every species in the second compartment
silently relocated. A hand-authored or reviewer-corrected dossier reaches that path, and reviewer
correction is a supported route. Both conditions are now refused on the way out as well as in.

**A justification that stopped being true.** `compare_sbml_to_dossier` returns early for any model
with reactions, because — its own comment said — such a dossier already carries the `reaction
network` gap saying the dynamics are missing. A carried network has no such gap, so the reason no
longer covered it.

**And the trap in fixing that.** Simply removing the early return would have been worse than
leaving it. The sweep's `needed` set is built from the model's *rules*, and MAPK has none — so on
exactly the models the fix opened it up to, it would have reported "no disagreement" over a model
it never read: a floor that cannot see what it never counted, for the third time in this record.
`needed` now includes what each rate law reads and what each reaction's participants are, and the
test deletes a state variable from a carried dossier and requires the sweep to name it.

### Round three: two SBML constructs the refusal list did not name

Re-auditing the same code against the standard rather than against the corpus found two more, both
in the first version of the carry.

A species reference whose stoichiometry a **rule** computes has no stated number, and libSBML hands
back **NaN** for it — which went straight into the dossier as a recorded value. That is the
inert-attribute defect a fourth time, on a fourth element type. And a **`fast`** reaction is solved
as a pseudo-equilibrium constraint rather than integrated; the rebuild emitted an ordinary reaction
that ran, validated, and was a different model.

The first fix for the stoichiometry was wrong in a way worth recording: it asked
`isSetStoichiometry()`, which is "is the attribute present", and Level 2 defaults an omitted
stoichiometry to 1 while reporting the attribute unset — so it refused every Level 2 model in the
corpus, MAPK included. The question is *is there a number*, and it is `isfinite` on the value, plus
Level 2's `stoichiometryMath`. Neither construct appears in the corpus, so both refusals are
carried by synthetic models; the corpus is not the standard.

## The one number read from a paper, checked against the paper

Everything else in this corpus is checked against its generator. The FBA growth rates reproduce
under COBRApy, the kinetic curves under libRoadRunner, the attractors under CANA, the closed-form
results against the mathematics. Two numbers are the exception — metformin's plasma Cmax at 500 and
1000 mg — and they are the entire basis of the README's "one checks a reconstruction against
numbers read from a paper". Nothing had ever checked them against the paper.

**One of them is not in it.** The 500 mg value was recorded as **6.2 nmol/mL**, cited to Table 4.
The paper prints **6.1** — in Table 6, in Table 4's own `Fitted` row, and in the sentence of its
Results that gives both values in words. 6.2 appears nowhere in the article.

**And both cited the wrong place.** Table 4 is the comparison against *measured* data: 5.7 nmol/mL
at 500 mg (Zaharenko) and 12.9 at 1000 mg (Chung). The values the claims target — 6.1 and 11.2 —
are the paper's own **simulation**, which is Table 6. The 1000 mg claim's source read "Chung
dataset", naming the experiment whose number is 12.9 while carrying 11.2.

The distinction is not pedantic. Reproducing a paper's own model output is exactly what a
reproducibility certificate attests to; reproducing an *experiment* is not, and a certificate that
looks like it claims the second is claiming something it cannot support. The dataset's own
description now says which kind each value is, and gives both pairs so the difference is on the
record.

Neither correction changed a verdict — 6.1 and 6.2 are both inside a 5% tolerance on the same
simulated peak — which is the uncomfortable part. A wrong reference value that still passes is
invisible from inside the pipeline, and it stayed invisible through nineteen audit passes. The only
thing that finds it is going back to the source.

So the source is now committed. `datasets/manuscripts/` quotes the cited rows under the article's
CC BY 4.0, `scripts/fetch_manuscript_tables.py` regenerates them from Europe PMC's open-access full
text (the fetching is dev-only, the way `regenerate_*_references.py` is), and a test in the
dependency-free gate reads only the committed rows. It checks that each claim states the number the
paper prints, that each cites the table the number is in, and — so the first check cannot pass by
coincidence — that the *measured* values are a different pair and are not what is claimed.

The general lesson has a name in this record already, from the eighteenth pass: read the finished
artifact as its reader. This is the version of it that points outward. **A reference value with no
committed source is not evidence, whatever the certificate around it says.** Twenty-nine of the
thirty certificates had one and it was checked; the thirtieth, the one the front page leads with,
did not.

And a one-off test would only have fixed the one entry. `check_claim_values` and
`reprolith claims-check` ask the same question of any claims file against any quoted tables, so
entry thirty-two arrives with the check already built. It asks the weakest question that catches
this defect — *is the number you state printed in the table you cite* — and refuses the stronger
ones on purpose: which cell is the right one is the curator's judgment, and a value matched by
rounding would accept the number a paper *would have* printed rather than the one it did. A claim
citing a figure or a table nobody supplied is **not checked**, in its own list, and never fails the
command; folding that in with the failures would report an absence of evidence as evidence of
absence, which is the mistake the whole module is written to avoid.

## The half of a claims file that comes from the paper

Thirty of the thirty-one PK/PD entries abstain, all for one reason: nobody has said which of each
paper's results to target. Today's earlier work gave an author the *model* half of a claims file —
one stub per plotted curve, naming the output it reads, with the number blank. `claims-propose`
gives the *paper* half: every number a table prints on its own in a cell, with the row's own labels
and the column heading as its source location.

The evidence it works is that it rediscovers, from the tables alone, the two claims a human
extracted from this paper by hand — 6.1 and 11.2 nmol/mL, both with `metric: cmax`, both located
to "Table 6, Tissue Plasma, Dose, mg 500 / 1000, Cmax, nmol/mL column". That is a stronger source
location than the hand-written one it replaces, which said "Table 4, Zaharenko dataset" and was
wrong.

**What it refuses is the design.** It never names a model output: matching a table's "Plasma" to
`mPlasmaVenous` is a judgment, and a wrong match checks a real number against the wrong species —
worse than proposing nothing. It states a metric only where the column heading states one, because
a defaulted `cmax` is a claim about the paper the paper did not make; "Tmax, h" and "Cmax measured-
fitted, %" both come back blank. A cell reading "5.7 (2.1)" states two things and is not proposed.
And a table whose rows are not all the width of its header is skipped and named, rather than
aligned — which brings up the part worth recording.

### A row span is how a number ends up under the wrong heading

JATS writes a cell that spans rows once, on the row it starts. Read positionally, the rows beneath
it come back one cell short, and every value in them shifts a column to the left: the metformin
paper's Table 6 has a `Plasma` cell spanning three doses, so its 1000 mg row reads as though 76.1
were the dose and 11.2 the AUC. That is precisely how a reference value becomes a number the paper
prints *somewhere else* — the defect this morning's corpus fix was about, arriving by a different
route.

So the spans are resolved once, in `scripts/fetch_manuscript_tables.py`, and what is committed is
rectangular. A test asserts it, and the proposer refuses any table that is not — because the fix
belongs in the data, and a reader that quietly tolerates ragged input is a reader that will one day
align it wrongly.

The three commands now compose: `claims-template` from the model, `claims-propose` from the paper,
`claims-check` to confirm each surviving value is printed where it says it is. What still has no
tool is the join between the first two — which table row is which model output — and it is left to
the curator on purpose.

They did not compose on the first try, which is the audit finding. `claims-propose` writes its
records under `candidates` deliberately — a number a table prints is not yet a claim — and both
checks read `claims`, so a candidates file reached either of them as `cannot read the claims:
'claims'`, a bare `KeyError` repr. Both keys are read now, so an unedited candidates file is
refused for the reason that actually applies (**no model output named**) rather than for the key it
is stored under, and a file with neither key is told which keys were expected and which it has.

Reading one tool's output with the other is also a real cross-check, so it is a test: all 63
candidates the metformin tables produce come back confirmed by `check_claim_values`. A proposer
that mis-numbered a column, mis-read a cell, or dropped a thousands separator would emit a value
its own cited table does not print, and the two read those rows by different code paths.

### The survey that would have published a false measurement

Pointing the proposer at the rest of the test set was meant to be a survey: of the thirty-one
entries, how many papers are open access, and how many print a reproducible result in a table?
Twenty-four carry a PubMed id in BioModels' metadata, twelve resolve to open-access full text, and
a scan of every table in those eight papers came back reading: **parameter tables, study
overviews, and diagnostics — no reported model outputs.** That would have been a clean, quotable
number confirming the figure boundary this note already describes.

It was wrong, and the tool was wrong in the same way. One of those papers has a table headed
*"Pharmacokinetic parameters for three models"* whose body is exactly what a reproduction targets —
in vivo against three model variants, AUC and Tmax and Cmax down the side. The scan scored it zero
because every cell reads `10.2 ± 1.18`, and both the scan and `propose_claims` counted only cells
that are a bare number. A floor that cannot see what it never counted, for the fourth time in this
record, and this time it was about to be published as a fact about the literature rather than about
the code.

So the rule changed rather than the survey: a value with a stated spread is a candidate, the value
is the candidate and the spread travels beside it in `reported_spread`, and the source location
quotes the cell as printed. The `±` is unambiguous in a way parentheses are not — those may hold a
range, an interval, or an *n* — so `5.7 (2.1)` is still refused.

The same paper broke a second rule. Its quantities are down the *side* — a `Parameter` column
reading AUC, Cmax, Tmax — and label columns were being recognised by a vocabulary of headings,
which did not include "Parameter". So the row label that says what the number *is* was dropped
from every candidate's source location. A column is now a label if its heading says so **or if
none of its cells is a number**, because a vocabulary has to anticipate every word a paper might
use and a measurement does not. Measuring alone is not enough either: a `Dose, mg` column is
numeric and is still a condition. Both, or the tool is wrong in one direction or the other.

A metric is now read from a row label too, on the same rule as a heading: only where the wording
states one, only when the heading states none, and only when the row names exactly one.

**The first survey was not published, and that is the point.** It rested on a filter that could not
see a third of what it was counting, and its answer looked entirely plausible.

### And then it was made again, and the answer was worth having

Re-run through `propose_claims` itself rather than a second implementation of it, the measurement
stands and is now committed as `datasets/manuscripts/table_survey.json`:

| | |
| --- | --- |
| seeded PK/PD entries | 31 |
| naming a paper the repository can be followed to | 31 |
| resolving to open-access full text | 17 entries, **10 distinct papers** |
| whose tables include a **reported model output** | **3** |

The other seven papers are not short of numbers — their tables hold over a hundred candidates
between them — but every one is a parameter set, a study overview, or a diagnostic. Inputs and
metadata, not results. Their results are in figures.

So the figure boundary is now a number rather than an assertion: on this set, reading tables
reaches **three papers in ten** of the open-access subset. A table reader is worth having and does
not close the claim gap, and the next thing that would is not a better table reader.

One of the three is the paper this repository already has committed claims for, which is the
survey validating itself: pointed at the whole set with no special-casing, its own tooling reaches
the entry a human extracted by hand, and finds its results tables. The other two are new.

### The first version of that table was wrong, for a reason worth keeping

It said 24 of 31 named a paper, 12 were open access over 8 papers, and **one** printed a results
table. Every one of those numbers was an artifact of how the survey found a paper: it read the
model repository's cross-reference only when that reference was a **PubMed id**. Seven entries
cite their paper by **DOI** instead — and four of those seven are the metformin entries, whose
paper is open access, prints its results in five tables, and is the one entry in this repository
with committed claims.

So the first survey measured which identifier a curator happened to use, and reported it as a fact
about the literature. It also excluded, from a census of "which papers state reproducible results",
the single paper this project has already proven states them.

Both identifiers are followed now. The limit that remains is stated in the file and is a different
one: entries outnumber papers — four metformin variants cite one article — so a rate quoted per
entry counts that paper four times, and the paper count is the one to quote.

### "Thirty abstain for want of claims" is not the whole account

Chasing the two newly-found results-table papers to their entries turned up the other half of the
problem. One ships an **R script** as its model; the other a **non-curated** PBPK/genome-scale
hybrid whose second half is a separate non-SBML file. Extracting either paper's claims perfectly
would still produce no certificate, because there is nothing here to run.

So the survey now records each entry's model format and curation status beside its paper, and the
two conditions can be crossed:

| | |
| --- | --- |
| entries shipping a curated SBML model | 21 of 31 |
| entries whose paper states results in a table | 4 (all one paper) |
| entries clearing **both** | **4 — the metformin variants** |

That is the honest state of the seeded set: the entries a certificate could be produced for today
are exactly the four variants of the one paper this repository already has claims for. Nine
entries ship SBML that is not curated, one ships no SBML at all, and the rest state their results
in figures.

It also names the immediate work, which is not a better extractor: **three of those four are the
same paper's other model variants**, sharing tables that have already been read and checked.

## The second entry, and a model named for twice the doses it carries

The survey's own conclusion named the work: three of the four entries clearing both blockers are
the same paper's other model variants, sharing tables already read and checked. One of them is
**BIOMD0000001029**, the twice-daily human model, and the paper's Table 7 gives its plasma Cmax at
three dose levels.

It reproduces, at every level:

| regimen | paper (Table 7) | reconstruction | relative error |
| --- | --- | --- | --- |
| 500 mg twice daily | 6.9 nmol/mL | 6.8907 | 0.13% |
| 1000 mg twice daily | 12.8 | 12.7894 | 0.08% |
| 1500 mg twice daily | 18.5 | 18.5611 | 0.33% |

That is the second entry in this repository certified against numbers read from a paper, and the
first one whose reference values were checked against the source *before* they were committed
rather than months afterwards — `claims-check` was run on them, and the test that pins the values
now iterates over every claimed entry rather than naming metformin, so a third cannot arrive
without its cited rows.

The two larger doses are assumption-qualified for the same reason the single-dose entry's is: the
paper's doses are metformin hydrochloride and the model's input is free base, so 1000 mg and
1500 mg enter as 779.9 and 1169.85. The 500 mg arm needs no assumption — it is the model's own
default.

### The model's name says eight doses; it carries four

`Dose_0_001h`, `Dose__12h`, `Dose_24h`, `Dose_36h`. Four events, in a model whose own name is
*"eight PO administrations with 12h interval"*. Nothing in the file marks the difference, and every
file involved is valid.

The honest thing is to say how much it matters, not to assert either way, so it was measured:
cloning the dose event out to 48, 60, 72 and 84 hours moves the plasma Cmax from **6.8907 to
6.8943** — 0.05%. Under twelve-hour dosing with a 3.9-hour half-life the peak is a steady-state
plateau by the third dose, so *that* claim is not load-bearing on the missing four.

**And the conclusion drawn from it was too wide.** It said "a claim about Cmax is not load-bearing
on the missing four", which is true of plasma and false of the paper's other tissues: red blood
cells have a 21.7-hour half-life, are still accumulating at the fourth dose, and come out **15%
short**. One measurement on one compartment was generalised to a metric. See "Two tissues that do
not reproduce" below, where it is measured on each.

This is the shape of finding the whole project is for: a deposited model that does not do what its
own description says, found by running it rather than by reading it, with the consequence for each
claim measured rather than assumed.

## Two arms that "did not reproduce", and why that verdict would have been wrong

The same paper's Table 5 validates the human single-dose model against four published datasets at
250, 500 and 750 mg. Its "Fitted" column is the model's own output, so those are four more claims
for an entry already certified — and running them was cheap, because the model is committed.

Two of the four came back badly:

| arm | paper | dose changed alone | relative error |
| --- | --- | --- | --- |
| Gusler 500 mg | 6.1 | 6.0663 | 0.55% |
| Chung 1000 mg | 11.2 | 11.2496 | 0.44% |
| **Chung 250 mg** | **3.9** | **3.3091** | **15.2%** |
| **Wen 750 mg** | **9.4** | **8.6816** | **7.6%** |

A claims file recording those four would have published two `not-reproduced` verdicts against a
model that reproduces them perfectly well. The paper says why, in its own Results, one paragraph
above the table:

> the human model was validated ... 250 mg dose dataset from Chung **with one 375 mg pre-dose 12
> hours before the main dose** ... 750 mg dataset from Wen **with one 500 mg pre-dose 12 hours
> before the main dose**

The two arms that failed are exactly the two with a pre-dose, and the one that has none is the one
that reproduces. That is a hypothesis until it is run, so it was run — a 375 mg dose at t=0 and the
250 mg at t=12, reading the peak after the second:

| arm | paper | with the pre-dose the paper states | relative error |
| --- | --- | --- | --- |
| Chung 250 mg | 3.9 | 4.0207 | 3.1% |
| Wen 750 mg | 9.4 | **9.4036** | **0.04%** |

Both reproduce. Nothing is wrong with the model, the paper, or the numbers: what is missing is a
**protocol**, and the protocol is in the prose.

### What that costs, precisely

A Reprolith claim carries `parameter_overrides` — a dose is a parameter, and setting one is how
every claim in this corpus expresses its arm. A *pre-dose twelve hours earlier* is not a parameter
value; it is a second administration, and the shape has no way to say it. So these two claims are
**reproducible, verified by hand, and not expressible**, which is a different kind of blocked from
every other entry in the set and the first one that is Reprolith's own limit rather than the
literature's.

It is also the first measured case of a claim whose protocol the *paper* states fully and the
*artifact* does not: the deposited single-dose model has one dose event, and the run the paper
describes needs two. `archive_mismatches` and `manuscript_mismatches` both look for disagreements
between files; neither can see a run that no file expresses.

What it named for the roadmap was concrete — a claim needs a dosing schedule, not only a parameter
override — and it is built now.

### The schedule, and the four things that had to carry it

A claim's `schedule` is a sequence of segments. Each runs **the author's own model** with its own
parameter values, starting from the state the previous segment ended in, so the model's own dose
event administers every dose and nothing is added to the model. Adding an event would be
reconstruction — a run the artifact does not describe — and would have to be declared as one. The
claim is judged over the last segment; the ones before it condition the state it starts from.

All three of the paper's pre-dosed arms now certify from the committed corpus:

| arm | protocol | paper | reconstruction | error |
| --- | --- | --- | --- | --- |
| Chung 250 mg | 375 mg 12 h earlier | 3.9 | 3.8595 | 1.0% |
| Wen 750 mg | 500 mg 12 h earlier | 9.4 | 9.4034 | **0.04%** |
| El Messaoudi 500 mg | six 500 mg doses, 12 h apart | 6.8 | 6.8943 | 1.4% |

The second agrees to four decimals with an independent by-hand run that added an event to the
model instead. The third is a **seven-segment** schedule and was not part of the design target —
it is the check that the shape generalises past the two segments it was built for, and its answer
lands on the same 6.894 steady-state plateau the *twice-daily* model reaches, which is two
different models and two different mechanisms arriving at one number.

Metformin's single-dose entry carries five claims where it carried two.

The interesting part is what else had to change, because three of the four were surfaces that
would otherwise have reported a run nobody made:

**The state carried forward is an amount, and `simulate` returns a concentration.** Written
straight across, the carried state is divided by the compartment volume — 2247 mL for this model's
venous plasma. Nothing fails and nothing warns: the prior dose simply vanishes, and the answer
comes back *exactly equal* to the no-pre-dose one. That is what a silently discarded segment looks
like, and it is the same units confusion that once put a certificate's 6.07 nmol/mL and 13,630.8
nmol two thousand-fold apart. It is a test now.

**Cross-engine corroboration ran the default arm.** The recipe step is built from
`Claim.parameter_overrides`, which is empty for a scheduled claim — so both new claims were
corroborated against the model's *unmodified 500 mg* run and published `engine_independent: True`
under their own claim ids. The comment directly above that code says corroboration is "driven off
the bundle's own recipe, overrides included, so what is corroborated is the run each claim actually
made and not just the model's default arm". True when written, and a new route walked straight
past it. Both engines walk the segments now, and agree to 1e-06.

**The published record said the default arm too.** `corroboration.json` reported `"overrides": {}`
for a claim that runs at 194.96 mg, because the dose lives in the schedule's last segment. The
milestone's own test compared that field against `step.parameter_overrides` and would have accepted
it.

**And the exporter would have written the defect this project exists to catch.** A uniform time
course cannot say "start from where another run ended", and `_plan` did not look at the schedule —
so the archive would have shipped a document running the reported window *alone*: a neighbouring
arm, producing a plausible number and flagging nothing. Exactly the metformin archive's own defect,
reproduced by Reprolith's writer. It is listed as unexpressed with the reason instead, which is the
mechanism that already existed for a step a document cannot state.

One capability, four surfaces, three of which reported something false until they were checked.

One more thing had to be true for any of it to be affordable. Carrying a model's state through
`simulate` costs one full simulation **per species** — twenty-one for this model, and five seconds
against the run's own quarter-second. The engine's time series already holds every column, so
`final_state` reads them in one run: 5.23 s to 1.09 s, same answer to four decimals.

And that optimisation immediately produced its own version of the same defect. Its first version
defaulted both engines to COPASI's reader, so the corroborating libRoadRunner run would have
carried state computed by COPASI — half the arithmetic shared with the thing it was corroborating,
still reported as two independent engines agreeing. `final_state_with_roadrunner` is the
counterpart, and a test holds the two to each other.

A **fifth** turned up when the suite ran: `manuscript_mismatches` — the check whose entire job is
saying *the archive never runs the dose your paper reports* — also read `parameter_overrides`, so
it saw nothing for the two claims whose dose is hardest for a reader to find, and said nothing
about them. It reports all three now: the paper's own shipped archive runs none of 779.9, 194.96
or 584.89.

A fourth surface turned up on re-reading the diff, and it is the same sentence again: the AUC
convergence guard added an hour earlier took `model`, which for a scheduled claim is the
*unmodified* SBML — the doses live in the segments. It would have measured a different integral's
convergence and reported it under the claim's id. It follows the schedule now. Three surfaces
reporting a run nobody made, then a fourth found by looking rather than by failing: the same
capability, the same mistake, four times.

The limit is in the mechanism and is refused rather than hidden. Each segment restarts the model's
clock — which is *how* the dose is administered, the author's own event firing again — so a model
carrying a second event would fire that one again too, at the same offset into every segment. A
time-triggered event is indistinguishable from a dose here, so a schedule on a model with more than
one event is refused by name. Both metformin models carry exactly one, which is the dose.

## An AUC is a property of the sample grid, and nothing said so

Chasing the mouse intravenous model — the fourth metformin variant, whose Table 2 reports plasma
AUC over 24 hours — turned up something about the engine rather than about the paper. The AUC does
not converge:

| samples | 240 | 480 | 960 | 1920 | 3840 | 7680 |
| --- | --- | --- | --- | --- | --- | --- |
| AUC24 | 658 | 406 | 280 | 218 | 188 | 174 |

Still moving 7.9% at the last doubling. The same measurement on the *human oral* model agrees to
six figures from 240 samples up — 41.4469, 41.4468, 41.4468, 41.4468 — which is why nothing had
ever noticed. A bolus intravenous profile puts almost all of its area in the first minutes of a
twenty-four hour window, and a trapezoidal sum over a uniform grid cannot see it.

`_metric(..., "auc")` has always been a sum over the sample points, and the protocol string has
always recorded the sample count, and the docstring beside it has always said "an AUC and a curve
distance both move with the sample count". All true, all published, and none of it a **check**: an
AUC claim could be judged `reproduced` or `not-reproduced` on a number that was an artifact of
`steps`, and the certificate would look exactly the same either way.

The rule now applied is the one the numbers themselves suggest. The AUC is measured again at twice
the resolution, and the change is compared against the width that separates a pass from a failure
for that claim. **When the metric's own sampling uncertainty is wider than that width, the
comparison cannot tell a pass from a failure**, so the claim abstains — `not-evaluable`, with the
two sample counts and both numbers in the reason. On the mouse model at 480 samples that reads:
*the AUC moves 30.9% between 480 and 960 samples, wider than the 5.0% that separates a pass from a
failure here.*

It is one-directional by construction: it can turn a judgment into an abstention and never the
reverse. And it cost the corpus nothing to adopt, because every committed claim reads a peak —
`cmax` — and not one of them integrates. That is the uncomfortable half: the guard was free
precisely because the metric it protects has never been used, and the first real use of it would
have been the one that got it wrong.

**The sweep that follows it comes back clean, and that is worth recording too.** `_metric` is
called from one place, so there is no sibling front-end computing an unguarded AUC — the shape
this record keeps finding, a rule reaching one surface and not its neighbour, is not present here.
And the curve comparison, which the same docstring says "moves with the sample count", needs no
counterpart: `judge_curve` refuses a reference and a prediction of different lengths, so a curve
claim's grid *is* the claim. An AUC's sample count is a free numerical choice with no bearing on
what the paper reported, which is exactly what makes "measure it again at twice the resolution"
meaningful; doubling a curve claim's grid would not refine the comparison, it would be a different
comparison against a reference that does not exist. That asymmetry is now a test, so the next round
does not chase it.

## Six tolerances fitted to one machine

CI failed on the dosing-schedule commit, and not on anything about dosing. Two of its new tests
asserted that a one-segment schedule gives the same answer as an ordinary run, and that a bulk
end-state read agrees with reading one species at a time — both true, both asserted at `1e-9` and
`1e-8` because that is what they measured *here*. On CI's interpreters the same comparisons come
back at 1.2e-9, 6.3e-8 and 1.7e-7.

The engine's own docstring has said since it was written that COPASI is not bit-identical across
repeated calls in one process, and quantified it at about 1e-11 on the models it was measured on.
What today added is that the size depends on the **installed build**, and the first explanation for
that was wrong. "A newer interpreter is noisier" fits the CI evidence — 3.9 passed, 3.11 and 3.12
failed — and is refuted by building a local 3.12 environment and measuring: **6.2e-12 and 1.8e-11**,
the same as 3.9 here. It is the platform-and-version build of `python-copasi`, not the interpreter,
and the consequence is worse than the wrong diagnosis was: **no local environment can see it**.

Which makes the rule the only defence. A tolerance calibrated against one machine is a threshold
with no basis — the shape this record already names for thresholds fitted to a single observation,
arriving by a route that looked like arithmetic rather than judgement.

Six of them were written today, and all six are now set by *what the check must catch* rather than
by what it happened to measure:

| check | was | now | what it must catch |
| --- | --- | --- | --- |
| one-segment schedule vs ordinary run | 1e-9 | 1e-5 | a dropped segment — 15% |
| bulk end state vs one at a time | 1e-8 | 1e-5 | the wrong column or row |
| MAPK round trip through the dossier | 1e-12 | 1e-4 | a dropped reaction — percent |
| repressilator, short window | 1e-8 | 1e-4 | a changed rate law — percent |
| repressilator, long window | 1e-5 | 1e-3 | the same |
| a local parameter hoisted to global | 1e-9 | 1e-5 | 500x too fast |
| two engines' end states | 1e-4 | 1e-3 | the corroboration criterion's own width |

Every one of them still fails on the defect it was written for, by three orders of magnitude or
more. The measurements stay in the docstrings, where they are a record of what was observed rather
than a bound anything depends on — which is what `EngineCorroboration.distance_bound` already does
for the number it publishes, and for the same reason.

### And one of them was not a tolerance problem at all

The bulk end-state check failed again at the loosened bound — 1.8e-5, on **Linux 3.9**, the one
build that had passed. Loosening it a third time would have been the third wrong answer to the same
question.

`mStomachLumen` starts near 390 and has decayed to **0.053** by twelve hours. The absolute
difference between the two reads is 1e-6. Against what is left, that is 2e-5; against what the
species ever was, it is 1e-10. The comparison was dividing by a vanishing denominator, and every
loosening was buying a little more room in a quantity that keeps shrinking.

It is compared against each species' own scale now — the largest value it reaches over the run —
and the worst case is **3.9e-9 against a 1e-5 budget**, three orders of headroom on a denominator
that does not move. Which is exactly what `judge_scalar` already does through `zero_scale`, in the
words of its own docstring: a value with no magnitude has nothing for a relative tolerance to mean
anything against. The engine layer met the same problem and did not recognise it, twice, because
each failure looked like the previous one.

Then the shape was swept rather than waited for. Two more of the day's checks divided by a value
that can vanish — the dossier round trip, which compares every state variable's **end** value, and
the two engines' end states — and both are measured against each species' own scale now. The round
trip's margins improve rather than loosen: 2.7e-15 on MAPK, 1.4e-9 and 1.1e-6 on the repressilator,
against bounds of 1e-4 and 1e-3. A denominator that does not move buys more room than any amount
of loosening does.

## A parameter with no caller, checked and left alone

`judge_scalar` takes a `zero_scale` — "the size the claim is zero relative to" — because a reported
zero has no magnitude for a relative tolerance to divide by. It is the fix a past round made after
*a lethal knockout judged in whatever units it happened to use*. Sweeping the vanishing-denominator
shape through the package turned up that **nothing passes it**: not `certify_model`, not the FBA
front-ends, not the stochastic one.

That reads like a dead parameter, and it is not. Measured, three cases:

| reported | predicted | scale | outcome |
| --- | --- | --- | --- |
| 0 | 0.05 | none | `not-evaluable`, naming what it needs |
| 0 | 0 | none | `reproduced` — exact agreement |
| 0 | 0.05 | 0.87 | raises: a failed verdict needs an attribution |

So every shipped surface **abstains** on a claim whose reported value is exactly zero, which is the
honest answer and the one the docstring promises. And it is not a hole in lethality checking, which
was the worry: `reaction_essentiality` returns a *set* of indices and is judged by set agreement,
so a lethal knockout never arrives at a scalar comparison against zero in the first place.

The third row raises rather than abstaining, which is the same shape `certify_model` fixed for
itself by supplying `undetermined_shortfall` — but it is unreachable, because reaching it needs a
caller that passes a scale and there is none. Written down so the next round does not chase either
of them.

## Reading the five-claim certificate as its reader

The method the eighteenth pass named, applied to what today changed. Two things a reader trips on,
and only one of them was a defect.

**Six copies of one clause.** The El Messaoudi arm's protocol read
`preceded by 12.0 at Metformin_Dose_in_Lumen_in_mg=389.93` six times over. Everything a person
needs from it — six doses, twelve hours apart, all the same — is exactly what the repetition
buries. Identical *adjacent* segments are counted now (`6 x 12.0 at …`), and only identical
adjacent ones, because a count that merged two different doses would be a protocol nobody could
re-run.

**And one that looked worse than it is.** `Cmax-500mg` is the only claim of the five that reads as
an unqualified pass, and it runs the model at its default 389.92 while asserting "after 500 mg
single oral dose" — an identification nothing in the model states. The parameter's own note gives
metformin's free-base molar mass and nothing else. That looks exactly like a claim reading clean
because the assumption it rests on is baked into a default rather than applied as an override,
which is a shape this record has found before.

It is not. The comparison never uses the conversion: the reference is the paper's own Table 6 row
labelled 500, the run is the model as shipped, and the label is the *paper's* word for its own
simulation. The assumption exists to reach the doses the model does **not** default to, and every
claim that needs it carries it. Written down because the wrong reading is the more natural one,
and because a later round that "fixes" this would be qualifying a claim that earned its clean pass.

## Thirty tissues, and a dose written two ways

Every claim in this corpus read one species. The paper's Table 6 publishes a simulated Cmax for
**twelve tissues at three doses** — thirty-six numbers — and one of them was checked. The other
thirty-five had a committed source and no verdict.

Ten of the twelve map to exactly one species the model declares. Two do not: the model splits
Intestine into a lumen, an enterocyte and a vascular compartment, and Kidney into plasma, tissue
and tubular, so *which* one the paper's row means is a judgement about the paper — the same
judgement `claims-propose` refuses to make, and refusing it here too costs two rows out of twelve.

The ten reproduce, at every dose:

| | worst | where |
| --- | --- | --- |
| 500 mg | 1.64% | red blood cells |
| 1000 mg | 1.80% | red blood cells |
| 1500 mg | 1.07% | red blood cells |

Every other tissue is inside 1%, and eight of thirty are inside 0.1%. The red-blood-cell rows are
the paper's own rounding: it prints 1.0, 1.9 and 2.7, and the model gives 1.016, 1.866 and 2.671.
The metformin single-dose entry now carries **thirty-three claims**, all reproduced, each checked
against a committed row.

### The dose that was written two ways, and one that was wrong

Generating twenty-eight claims mechanically exposed something a hand-written corpus had hidden.
The free-base dose is derived — the paper states hydrochloride, the model's input is free base, and
the assumption block gives the factor — and nothing had ever checked the arithmetic.

The 1500 mg twice-daily claim ran at **1169.85**. The conversion gives **1169.79**. It reproduced
— 18.5611 against the paper's 18.5, a 0.33% error inside a 5% tolerance — so no verdict, no gate,
and no reader could see it. A wrong number that still passes is invisible from inside the pipeline,
which is the third time today that sentence has been the finding.

And the 1000 mg dose was written **779.9** in one claim and **779.86** in another: both correct
roundings of 779.8575, and two derived models in the exported archive for one arm.

`tests/test_dose_conversion.py` makes the arithmetic checkable rather than trusted. Every dose any
claim sets must be the exact conversion of one of the paper's stated doses, rounded to one or two
decimals — checked as an exact rounding rather than within a tolerance, because a relative bound
cannot tell a legitimate one-decimal rounding from that typo: both sit 5.5e-5 from the true value.
It also holds one stated dose to one spelling, and requires the assumption block to name the
numbers the claims actually run.

### A document telling a reproducer to run the same model ten times

Thirty expressible claims produced thirty SED-ML tasks and twenty-one models over **three distinct
runs**. Every 500 mg claim reads a different species of one identical simulation, and each was
being written as its own task; every 1000 mg claim minted its own derived model carrying the same
`changeAttribute`.

A task is a run. Two claims reading different outputs of the same run are one task with two data
generators, and ten claims setting the same dose are one modified model. The exported archive is
now 4 models, 1 time course, 4 tasks and 30 reports — which is what actually happened — and it is
*smaller* than it was with two claims' worth of duplication in it.

## Two tissues that do not reproduce, for two different reasons

The same expansion, applied to the twice-daily entry's Table 7: ten tissues at three doses.
Twenty-four reproduce, worst 0.59%. **Six do not**, and they are the first non-reproducing claims
this corpus has ever published — the engine's failure path had never been exercised on real data.

They miss consistently at every dose, which is the signal that made them worth chasing rather than
loosening: red blood cells 15.3 / 15.7 / 15.2%, brain 20.1 / 20.1 / 20.6%. Two entirely different
causes, both established by measurement.

### The artifact runs less of the protocol than the paper states

The deposited model is named *"eight PO administrations with 12h interval"* and carries four dose
events — the discrepancy this record already noted, and dismissed for Cmax on one compartment's
evidence. Supplying the four missing administrations:

| | half-life | as deposited | with all eight | paper |
| --- | --- | --- | --- | --- |
| plasma | 3.9 h | 6.891 | 6.894 | 6.9 |
| red blood cells | 21.7 h | 2.710 | **3.163** | 3.2 |

15.3% short becomes 1.1%. Nothing in the file is missing or wrong; what is short is the *run*, and
which claims that reaches depends on each tissue's half-life. That is why it had to become a
failure mode nameable **per claim** rather than a property of the model:
`artifact-runs-less-of-the-protocol-than-the-paper-states`, the first PK/PD root cause a blind
verdict in this repository has actually attributed.

### A table cell that contradicts its own row

Brain does not move when the doses are supplied — 5.512 to 5.515 against the paper's 6.9. So the
missing doses are not its cause, and the paper's own numbers say what is:

| Brain ÷ plasma | Table 6 (single dose) | Table 7 (twice daily) |
| --- | --- | --- |
| AUC24 | 0.79 | 0.80 |
| Cmean | — | 0.80 |
| **Cmax** | **0.80** | **1.00** |

Every quantity in Table 7's Brain row is four fifths of plasma's except Cmax, which is exactly
equal to it. The model gives 0.80. A Cmax equal to plasma's cannot sit above an AUC and a Cmean
that are four fifths of it, and 0.80 × 6.9 = 5.52, which is what the model produces.
`apparent-manuscript-error`, faulted to the manuscript — the first time this engine has said that
about a published table, and it says it with the paper's own arithmetic.

### What had to change to say either of them

A dataset claim could not state a root cause. `Claim.from_record` parsed everything except
`shortfall`, with a docstring explaining that dataset claims "are the reproducing,
default-tolerance case" — true until today. Without it both findings would have published
`uncategorized`, *fault: reconstruction*, which is the right answer when nobody has diagnosed a
miss and a false one when somebody has. A half-written attribution is refused rather than
defaulted.

And the repository's own governance caught the rest: adding a failure mode with no
discipline-loop note failed `test_loop_notes`, exactly as designed. The note carries the
measurements above, and its basis is `observed` rather than `spec` — the first failure-mode note
in the record that a run produced rather than a specification anticipated.

## The most serious thing it says was its least explained line

Reading the new certificate as the people it is about — the paper's authors — found the worst
defect of the day.

The gap report rendered the brain claims as the bare token **`apparent-manuscript-error`**. That
is this engine asserting that a named paper's table is wrong, printed beside that paper's DOI, with
**none** of the evidence for it: not the measured discrepancy, not the cell it implicates, not the
ratios that make the case, and no sign that a fault is — in `Fault`'s own words — *"always a
hypothesis, never a proven cause"*. The line directly above it, about an assumption Reprolith
supplied, explained itself in full.

The cause is one call. The report took the **first** of `(root_cause, implicated, fault_hypothesis,
discrepancy)` and dropped the rest, above a comment saying that `implicated` and `fault_hypothesis`
"are causes too" and that the author-facing surface "already reads all three; this is the same rule
on the neighbouring surface". It was not the same rule: that surface joins them, this one chose
one. **A comment claiming a parity the code lacks**, which is a shape this record has named before
— and it was harmless for as long as every shortfall was `uncategorized` against the claim's own
quantity, because then the first field was the only informative one. The first real cause in the
corpus turned a latent defect into the front page.

It publishes all of it now, in the order a reader needs it — what was measured, the category and
the cell it implicates, and the fault marked as a hypothesis:

> relative error 0.2012; apparent-manuscript-error, Table 7's Brain Cmax, which equals plasma's
> while its AUC24 and Cmean are 0.80 of plasma's; fault hypothesis: manuscript

The public registry page carries the same sentence. An accusation without its evidence is worth
less than no accusation, and this one is aimed at people who can check it.

## "FIX BEFORE YOU SUBMIT" followed by a noun phrase

The same read, one surface over. The pre-submission report is the thing this project most wants an
author to run, and under a heading reading *FIX BEFORE YOU SUBMIT* it offered:

> fix: Table 7's Brain Cmax, which equals plasma's while its AUC24 and Cmean are 0.80 of plasma's

That is the finding, restated. It is not a fix, and an author cannot act on it. The field it came
from is `implicated`, which is by definition *the element implicated* — a noun phrase, correct in
its own right and wrong in that slot. It had been the fix text since the surface was written, and
was unnoticeable while every implicated element was the claim's own quantity.

**And it never named the fault direction.** An author told to fix a claim needs to know whether
Reprolith believes their *model* fell short or their *table* has a typo — those are different
pieces of work, and one of them is "check whether we are right about your paper". The two now read
differently, and both say the fault is a hypothesis:

> fix: check Table 7's Brain Cmax … — Reprolith's hypothesis is that the reported value is wrong
> rather than the model, so confirm it against your own run before changing anything

> fix: reconcile the model with what your paper reports: the four dose events the model carries …
> Reprolith's hypothesis is that the shipped model, not the reported value, is what falls short

`Fault` has said "always a hypothesis, never a proven cause" since it was written. Today is the
second surface found not passing that on — the certificate was the first, three commits ago. Both
were silent for the same reason: until this morning no claim in the corpus had a cause worth
stating, so every field carrying one was a placeholder and nothing that dropped or mis-slotted it
could be seen.

**So the third was swept for rather than waited on**, and it is not there. Every surface that reads
a claim's cause was checked against the first real one: the certificate's `certificate` view and the
`gaps` view both carry all four fields (the second because it reads the render's own `gap_items`,
so the fix reached it), and the registry page publishes the joined sentence. Two wrong, three right.
The `gaps` view is now pinned by a test, because it inherits whatever the render publishes and a
later change there could strip the evidence from the surface an *agent* reads with no person in the
loop to notice.

## The first clean pass, and the table nobody had fetched

The paper's mouse models had been written off. Its Table 2 — the intravenous one — reports AUC and
half-life and no Cmax, the AUC does not converge on a bolus profile, and the guard added this
morning abstains on it. That looked like the end of the paper.

It was not. **Table 1 had never been fetched.** The survey pulled Tables 2, 4, 5, 6 and 7 because
those were the ones a claim already cited, and Table 1 is the *oral* mouse table: Cmax, Tmax, AUC
and half-life for nine tissues, the paper's own fitted values. And the article says in as many
words why Table 2 has no Cmax — *"due to the IV curves' decreasing nature, only AUC24 and T1/2
values were calculated for the IV experimental data"* — which is the same fact the convergence
guard discovered numerically, stated in the prose.

Seven of the nine tissues map to one species each. They reproduce at **worst 0.17%**:

| plasma | portal vein | liver | heart | muscle | adipose | brain |
| --- | --- | --- | --- | --- | --- | --- |
| 0.16% | 0.09% | 0.05% | 0.02% | 0.17% | 0.05% | 0.03% |

And with **no assumption at all**: the mice were dosed with metformin, not the hydrochloride salt,
so nothing has to be converted and the model's default dose is already the paper's. That makes
BIOMD0000001027 the first entry in this class to certify as **`reproduced`** — an unqualified pass,
which the overall-verdict rule forbids to any certificate resting on a load-bearing assumption, and
which the two human entries therefore cannot reach.

It is also **the first agreement the blind self-validation run has recorded for this class**. That
number was 0 of 31 this morning and had been zero for the life of the repository; the surface
reporting it already carried the right caveat and needed no change.

The lesson is small and cheap: the survey fetched the tables that were *already cited*. A results
table nobody had claimed from was invisible to it, and it was the one that turned an entry written
off as blocked into the corpus's only clean pass.

### And the record it invalidated

The discipline-loop audit refused the commit, correctly, twice over. A `disagreement` note existed
explaining why BIOMD0000001027 abstained, and it no longer abstains — an orphaned note, "explaining
nothing", which is a failure by that audit's own rule. Its sibling listed thirty entries as
abstaining; three of them now certify.

Rewriting it turned up something the audit could not see. The note on the metformin entry quoted
"relative error 0.0216 and 0.0045" for its two claims — and 0.0216 is the error against **6.2**,
the reference value that turned out not to be in the paper and was corrected this morning. Against
the paper's actual 6.1 it is 0.0055. The note had been stale since that correction, and every one
of its evidence citations still matched, because they quote the certificate's *assumption* block
and not its numbers.

Which is the same shape as the corrected value itself: a number in a document that nothing
re-derives goes quietly out of date, and a citation check that passes tells you only that the
words are still there.

## The accusation, checked with a second metric

The brain claim says a cell of the paper's table is wrong. That rested on the table's own internal
arithmetic — Brain's AUC and mean concentration are 0.80 of plasma's, its Cmax is 1.00 — which is
an argument from the paper about the paper. The engine can do better than that, and it did:

| Table 7, twice-daily 500 mg | AUC24 | Cmax |
| --- | --- | --- |
| **Brain** | 67.4 vs 67.4 — **0.07%** | 5.512 vs 6.9 — **20.1%** |
| **Red blood cells** | 57.1 vs 90.3 — 36.8% | 2.710 vs 3.2 — 15.3% |
| Plasma | 84.3 vs 84.2 — 0.13% | 6.891 vs 6.9 — 0.13% |
| Liver | 701.1 vs 700.4 — 0.09% | 76.797 vs 76.7 — 0.13% |

**The model reproduces the paper's Brain row exactly, and fails on one cell of it.** That is a far
stronger statement than the ratio argument: not "these numbers are mutually inconsistent" but "we
regenerate every other number you published for this tissue".

And the two causes separate cleanly under a second metric, which is what makes it evidence rather
than coincidence. A **manuscript error** is one cell: the rest of the row reproduces. An
**incomplete protocol** is the whole profile: red blood cells miss on exposure *and* peak, because
four doses of eight leaves an accumulating tissue short everywhere, not at one point.

## The first AUC claims in the corpus

The convergence guard added this morning was, in its own note, "free precisely because the metric it
protects has never been used". It is used now. The mouse entry's Table 1 publishes a 24-hour
exposure beside every Cmax, and all seven reproduce — worst **0.37%**, every one converging four to
seven orders inside the pass tolerance, on a smooth oral profile where the guard costs nothing.

Which is the counterpart of the finding that produced the guard: the same metric on the same
paper's *intravenous* mouse model does not converge at all, and the paper says why in prose. One
metric, two models, and the difference is the shape of the curve.

## One entry, three verdicts

The intravenous mouse model was the last of the paper's four, and it had been written off twice —
once for having no Cmax to claim, once for an AUC that would not converge. Both were true and
neither was the whole picture. Its three claims land on **three different verdicts**, which no
other entry in this corpus does:

| | | |
| --- | --- | --- |
| **Stomach** | `reproduced` | 523.85 against 529.5 — 1.07% |
| **Liver** | `failed` | 914.84 against 523.5 — 74.75%, **no cause established** |
| **Plasma** | `not-evaluable` | the AUC still moves 22.2% when the run is sampled twice as finely |

Each is the honest answer to a different question. The stomach exposure reproduces. The liver
exposure does not, and nothing here has diagnosed why — so it publishes `uncategorized` with the
fault laid at the reconstruction, which is what an undiagnosed miss is *supposed* to look like and
the first time this corpus has produced one. And the plasma exposure is not judged at all, because
an intravenous bolus puts nearly all of its area in the first minutes of a twenty-four hour window
and a trapezoidal sum over a uniform grid cannot see it — the guard written this morning, firing on
a real published number for the first time.

An entry that holds a pass, a failure and an abstention at once is also the sharpest illustration of
why a binary ground-truth label cannot score this engine. Its label says `reproduced`.

### A guard caught the paper's own typo

`require_same_paper` refused the certificate outright: the catalog's title says *"single dose
intravenous"* and the deposited model's own `name` attribute says *"single dose intavenous"*. The
check compares the two sides of a filing and neither title named the other, so it would not file the
certificate — which is exactly its job, and the misspelling is in the artifact rather than in
anything here.

## Reading the prose, and finding out it does not help

The roadmap's next lift after tables was prose. The paper this corpus is built on states two of its
committed values in a sentence as well as in a table — *"concentrations in plasma reach a maximum
of 6.1 nmol/mL (0.79 mg/L) and 11.2 nmol/mL (1.45 mg/L)"* — so a prose reader was built to the same
rule as the table one: a candidate is a proposal, the model output is never guessed, and every
candidate carries its **whole sentence**, because "the measured value is 26.1 nmol\*h/mL, and the
simulated value is 91.4" needs the reader to see which half is which.

It works. It rediscovers 6.1 and 11.2 with `metric: cmax` from "reach a maximum of", and ignores
"Fig 4" and "reference 36" because a number with no unit beside it is a citation far more often
than a result.

**And it does not reach a single paper the table reader misses.** Measured across all ten
open-access papers in the set:

| | papers |
| --- | --- |
| state a result in a **table** | 3 |
| state a result in **prose**, naming the quantity | 2 |
| state one in prose but **not** in a table | **0** |

The seven papers with no results table have none in their text either. Their numbers are in the
figures, and the prose that surrounds those figures does not restate them. So prose extraction
broadens what can be read from a paper *already reachable* — worth having, and the natural
companion to the table reader — and moves the reach of this corpus by nothing at all.

That reorders what remains: **figure digitization is not the next lift after prose, it is the only
one.** The measurement is committed beside the table counts so the ordering rests on evidence
rather than on which capability was easiest to imagine building.

### The vocabulary that had to include what it cannot express

One error worth keeping. A sentence names a metric only if it names exactly one, and the first
version's vocabulary held only the metrics this engine *supports* — so *"T1/2 is measured at 0.50h
while the AUC simulations show 0.9h"* looked unambiguous and put `auc` on two half-lives. A term the
reader cannot express still has to make a sentence ambiguous, or the ambiguity check only sees the
half of the vocabulary it likes.

## One hundred and eighteen reactions, and rate laws for none of them

The four certified entries are all one paper. The survey says a fifth paper is in principle
reachable — [PMC5732473](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5732473/) prints a results
table and deposits SBML — so the obvious next move was to run its model. It is
[MODEL1711210003](https://www.ebi.ac.uk/biomodels/MODEL1711210003), an estradiol PBPK model coupled
to a genome-scale network.

It does not run, and the reason is worth writing down: **it ships 118 reactions and a rate law for
none of them.** 114 carry `<kineticLaw><math/></kineticLaw>` — the element present and empty, which
libSBML reports as 114 "container must not be empty" errors and then hands the model back anyway —
and the other 4 carry no `kineticLaw` at all. The deposited file is the reaction topology of the
model. The dynamics live in the companion FBA file and in whatever ran them, neither of which is
SBML.

So the entry is genuinely not reachable, and no extraction capability would change that. What is
worth building is the check that says so *before* an author deposits.

### Three engines, three failures, and not one of them says why

The two engines here were pointed at a model where one reaction of three states no rate:

| | no `kineticLaw` element | `kineticLaw` with empty `math` |
| --- | --- | --- |
| COPASI (the pinned engine) | imports it, abandons the run at t=1.0 of 4.0 | same |
| libRoadRunner | **runs it to completion, that flux taken as zero** | `ASTNode is NULL` |

Not one of those is "this reaction states no rate", which is the single fact that explains all
three. COPASI does not refuse anything: it imports the file, starts the course, and returns 2 of 5
samples, every one of them finite — it is Reprolith's own completion check that turns that into an
error, and a caller reading the series as-is has a short trajectory and no reason to doubt it.
libRoadRunner is loud about the empty shape and silent about the absent one, which is the wrong way
round: the silent case produces a complete, plausible time course in which `A` decays into `B`
exactly as it should while `C` — everything downstream of the rate-less reaction — sits at `0.0`
for the whole run.

So `reactions_without_rate_laws` reports both shapes — the author's fix is the same either way —
and `archive-check` leads its fix list with the finding, above every mismatch, because everything
else in that list assumes there is a run to check.

### The measurement that was an artifact of its own harness

The first version of this section said COPASI *refuses* these files, and the test under it asserted
exactly that. Both were wrong, and wrong in the way that is hardest to see: `importSBML` takes a
**filename**. Handed a document it tries to open a file named by the whole of that document, fails,
and raises — so an assertion that "COPASI rejects this SBML" passes for any string on earth,
including a model that is perfectly fine. The known-good metformin model failing the same way is
what exposed it, and only because it was run as a control.

The engine tests now go through `reprolith.simulate`, which uses `importSBMLFromString` as the rest
of the repository does, and each carries a control: the same model with every rate stated, which
must run the whole course. A test that an engine refuses something proves nothing unless something
it accepts is run beside it.

### The gate that keeps it from being wrong

The cost of this check being wrong is telling an author to repair a file that is already correct,
and there is an entire model class it would be wrong about: a constraint-based model has no rate
laws by construction, and `e_coli_core` would be reported for all 95 of its reactions. The check is
gated on `packages_no_time_course_describes` — the model's own declared package, not a list of
exceptions — so the next fbc model is excluded for the same reason this one is. Swept over every
model committed in this repository, it reports nothing on all twelve that a time course describes,
and the two classes it must not speak about are excluded by their own packages.

## "Entries whose models run" was never the lift

The roadmap has carried two candidate lifts for the corpus's reach: figure digitization, and
entries whose models run. The first had a number attached to it — seven of ten open-access papers
put their results in pictures. The second never did, so all nine non-curated SBML entries were
fetched and probed: loaded, counted, and handed to the pinned engine over a ladder of durations
from 0.1 to 10,000 with the longest completed course recorded.

**Five of the nine run.** Four complete the longest course on the ladder and one stops after 1.0.
Of the four that do not: one is the estradiol model above with no rate laws, one will not import at
all, and two abandon the course at the very first duration.

Then the two surveys were joined, and they turn out to be **disjoint**:

| | has a paper stating a result this can read | does not |
| --- | --- | --- |
| **model runs** | **0** | 5 |
| **model does not run** | 1 | 3 |

The single non-curated entry whose paper prints a results table is the estradiol model — the one
that does not run. Of the five that do run, four name no paper this repository can reach at all and
the fifth's paper prints no results table. Every entry fails, and no two fail on the same side.

So the lift was never models. Five already run, and running them buys nothing, because nothing has
said what their published result is. The corpus is blocked on **claims**, which is where the table
survey and the prose measurement had already pointed, and this closes the other direction: there is
no reserve of unreached entries waiting on a better engine.

The probe is deliberately weak, and says so in the file it writes. Nothing here knows the time scale
a paper used, so "completes a course" is a floor for runnable and "completes none" is a floor for
not-runnable — no claim is reproduced and no verdict is reached. One thing it does get right that
an earlier version of it did not: a state variable is a species *or* a rate rule's target. Three of
these models declare no species at all and keep their entire state in parameters, and probing
species alone would have reported them as un-runnable for a reason that was about the probe.

## Nothing had ever checked a model's inputs

Every certificate in this repository checks a model's **outputs** against numbers a paper prints.
The four deposited metformin models each declare ten tissue-plasma partition coefficients, the
paper prints all ten in its Table 3, and until now nothing compared the two. A deposit carrying a
coefficient its own paper does not report would have reproduced every claim in the corpus and said
nothing: the coefficients are what the reproduction *runs*, so a wrong one moves the outputs and
the tolerance absorbs it or the failure is root-caused to something else.

So `params-check` asks the other question, and the answer is clean: **40 of 40 agree** — ten
coefficients in each of the four models, all of them the numbers the paper prints. That includes
the human models, which carry the *mouse* coefficients, which is what the paper says it did:
"transferable Kt:p values … are transferable among different species."

Two rules keep the check from accusing a correct deposit.

**It compares at the precision the paper printed, and no finer.** The paper prints `0.7` for
adipose and the model carries `0.73`. Demanding equality would report a mismatch the paper's own
table cannot support — it cannot tell `0.73` from `0.749` — so the answer is agreement, and the
limit travels with it: this establishes the model is *consistent with* the printed value, not that
it holds the value the authors fitted. The paper's own arithmetic confirms the unrounded one, as it
happens: its "calculated–estimated, %" column reads 82.5% for adipose, which is `(0.73 − 0.4)/0.4`
and not `(0.7 − 0.4)/0.4`.

**It never compares a value an `initialAssignment` or a rule overrides.** That number is not what
runs, and agreement with it would be the most confident wrong answer available. This repository has
been caught by that exact shape three times in three different readers, so it is a distinct
outcome — *not compared* — reported apart from a mismatch, and it does not fail the command.

The pairing of a table row to a parameter id is the curator's, written down in
`datasets/pkpd_parameters.json` and never inferred: "Lungs" is `Ktp_Lung` and "Intestine" is
`Ktp_IntestineVascular`, and no rule would produce either.

## Six accounts of one run, and the report two files away

The blind PK/PD run is summarized in prose in six places. Every one of them had drifted from the
report it summarizes, and every one in the direction that flatters.

`docs/self-validation.md` — the page a reader goes to for how often Reprolith's blind verdicts
matched independent ground truth — said "1 partially-reproduced + 30 honest abstentions, **0 wrong
verdicts**". The committed report holds **one `reproduced` matching its label, 27 abstentions, and
three verdicts differing from theirs**: three errors in one table cell. The README repeated the
claim in its own wording. The loop record headed a section "What the 31 disagreements say" over
thirty of them, counted 30 abstentions, and named one more-careful verdict where there are three.
The walkable milestone's own README headlined "Why 0/31 is the honest result" with
`agreement_report.json` two files away saying 1/31, and its outcome table had no row for the clean
`reproduced` at all.

The last two are the ones worth naming: `pkpd_test_set.json`'s `caveat` — the sentence every page
cites as the authority on how to read these numbers — and `loop_notes.json`'s abstention note, whose
count had been corrected to 27 at some point while "the raw agreement is 0/31" stayed in the same
sentence. **Prose inside a JSON file drifts exactly like prose in Markdown.** Both files have tests
for their schema and had none for their arithmetic.

The claim that was wrong is worth separating from the claim that is right, because they had been
run together. **"Zero wrong verdicts" collapsed two facts** — no false pass, and no disagreement at
all — and only the second was ever at issue. All three disagreements are a `reproduced` label
against a blind `partially-reproduced`: a *withheld* pass, in the stricter direction, on the three
orally-dosed models whose claims rest on the salt-form assumption. The fourth model, the mouse
intravenous one, needed no conversion, carries no assumption, and is the single entry that matches
its label. So the true sentence is **no false pass**, which is sharper than what the pages claimed
and is the thing this project exists not to get wrong.

It became sayable only because `reprolith self-validation` had begun naming each disagreement's
direction hours earlier, for an unrelated reason: the `other` column was the one number on that
page with no account of itself, sitting beside abstentions that carry a parenthetical explaining
they are not wrong verdicts.

The repository ran the control for this on its own. The *claim*-level headline on the same pages —
eighty claims, 72 reproduce, 7 fail, 1 not evaluable — is asserted against the committed
certificates by `tests/test_readme_claims.py`, and it is still exactly right. The *entry*-level
summary beside it was asserted by nothing, and drifted in six places. Same authors, same pages,
same day; the difference is the check.

The count of surfaces is the finding. A run summarized six times drifts six times, and the fix is
one check reading the report and asserting all six — `tests/test_self_validation_doc.py`, pure
stdlib, on the dependency-free gate — rather than six checks each pinning its own copy. It is
generalized past the class that drifted: every class README's `n/total` ratio is held to its own
report, since the five that are right today are right by luck and not by check.

## The input check could not see a volume, and could not see a unit

The check that had never existed, one day old, was answering about a third of the values it was
asked about — and doing it confidently.

**A PBPK paper's parameter table prints tissue volumes, and those are not parameters.** The reader
read `listOfParameters` and nothing else, so a curator pairing a published liver volume with the
compartment that carries it was told `MISMATCH: the model declares no parameter 'Liver'` — against
a deposit holding 1.50975, the very number the paper prints. Confident, wrong, and about a correct
deposition, which is the worst answer an author-facing check can give. Initial conditions are the
same shape one list over. Both are read now, and the model's own inert-attribute discipline
travels with them unchanged.

The omission report had the same floor, and lifting it ran the opposite way from the guess. Across
the four deposited models the parameter count was not looking at **96** further settable values —
16 compartment sizes and 80 initial conditions. But of the twenty compartments each model declares,
**sixteen are scaled from the body weight by an `initialAssignment`**: their `size` attribute is not
what runs, so the paper omits nothing by not printing them, and they are not counted. Four are left
per model, the lumen and excreta compartments. The parameter number stays a count of parameters —
folding the new kinds into `parameters_the_paper_does_not_state` would have silently redefined a
published measurement rather than adding one, so the by-kind report is a second function.

**And two numbers agreeing says nothing until they are the same quantity.** The check compared bare
numbers. A paper reporting a volume in litres against a deposit carrying it in millilitres came
back `ok` — agreement at a factor of a thousand, and the one error no output check downstream can
catch, because the reconstruction runs the model's own number and reproduces the paper's curve
exactly. Every answer now carries the unit the model declares, resolved through its
`unitDefinition`, because the reference is not the unit: `units="volume"` says nothing, and
`10^-3 litre` is the thing an author can act on. A stated `reported_units` that differs is refused
rather than compared — never a mismatch, since two numbers in different quantities mean nothing to
each other in either direction.

Two things that refusal taught, both in the first version of it.

The rendering is a **second implementation** of one this repository has already been wrong about
once: putting a unit's multiplier and scale outside its exponent states the reciprocal of what the
file says, and got the metformin blood flows wrong by 1.3e11. This module cannot call the libSBML
one — it runs on the dependency-free gate — so the two are now held to each other on every
committed model rather than trusted to stay in step.

And the first version of the refusal compared the two units **as strings**. No author writes
`10^-3 litre`; they write `mL`. So the opt-in would have refused every pairing a real author would
make, which is a check nobody leaves switched on. Both sides are read down to a power of ten and a
base kind first, and only when both parse as one factor with a known prefix — anything else falls
back to the strings, which errs toward refusing. `metre` is left out of that table on purpose: a
bare `m` is both the unit and the milli prefix, and no reading of it is safe enough to compare a
published number against a deposited one.

Alongside, two things that were only ever friction. `params-template` writes the pairing file out
of the model — one row per settable value, the blanks left for the author, and never the model's
own number in the `reported` field, for the reason `claims-template` gives about claims: a template
that filled it in would hand the check the model's value as the paper's, and the comparison would
agree by construction. And both parameter commands now take the COMBINE archive most papers ship,
rather than requiring an author to unzip it to ask a question about their own model.

## A number is a number of something, and nothing said what of

Every certificate here compares a claim's reported value against a value the model produces, and
until now nothing established that the two were the same **quantity**. The unit lived in the free
text of each claim's `source_location` — "the paper simulates 6.1 nmol/mL" — where nothing read it.
A claim in µg/mL against a model reading nmol/mL is a verdict about arithmetic, and it is invisible
downstream: the reconstruction runs the model's own numbers and reproduces the model's own curve to
a fraction of a percent, whatever the paper's column header said.

So the unit is a field now (`reported_units`, on all eighty committed claims), and it is composed
from the model's own declarations rather than read off any one of them. A species' time course is
read as a **concentration**, so the unit is its substance unit over its compartment's own; an
`auc` carries the run's time as well. The paper's own headers draw the same distinction —
`Cmax, nmol/mL` beside `AUC24, nmol*h/mL` — which is why the metric is a term in the answer.

**Seventy of the eighty agree.** The ten that do not are every AUC claim in the corpus, and the
finding is about the deposit.

Each deposited model's `time` unitDefinition is `multiplier="3600" scale="2"`. SBML reads a unit as
`(multiplier × 10^scale × kind)^exponent`, so that is **360000 seconds** — a hundred hours.
libSBML's own `convertToSI` says the same. The paper's tables are per hour, the shipped recipe runs
0 to 24, and every AUC in this corpus is `nmol*h/mL`: the model's declaration is a hundredfold away
from the quantity it is actually run and reported in. Nothing in this pipeline reads `timeUnits`,
so no certificate is wrong because of it — but a reproducer rebuilding the model from its own
declarations would be, by a factor of 100, and that reproducer is exactly who this check is for.
The answer says how far off rather than only that something differs: `10^-9 mole * 3600*10^2 second
/ 10^-3 litre` is notation, and "100 times as large" is the finding.

The paper's own heading is the third side of that triangle, and it was the last one unread. A
curator who takes a value out of a µmol column and labels it nmol passes both the other checks —
the number *is* printed where they say, and the model's unit is whatever it is. `claims-check` now
compares each claim's stated unit against the heading of the column its metric names, in the table
it cites, and only when exactly one column states that metric: a table with two, or none, is
reported as unchecked rather than guessed at. All eighty committed claims are in the unit their own
cited table prints.

The same reading is what a candidate now carries out of `claims-propose`: the unit is in the
heading — `Cmax, nmol/mL` — and dropping it left a curator with a bare number to go back to the
paper for. Measuring that turned up a defect beside it: every table of that paper writes
`Cmax, nmol/mL` except its Table 1, which writes `Cmax. nmol/mL`, and the metric reader split on
the comma alone. Every candidate proposed from that table — the mouse oral-dose model's, one of the
four entries certified here — carried no metric at all, while the unit beside it read cleanly.

`archive-check` says the same thing one level up, where it is the run's own numbers that need a
unit: an experiment running 0 to 30 is thirty of something, and only the model states which.

It reaches an author through `claims-check --model`, beside the check that each value is printed in
the table it cites. A claim that states no unit is reported as not checked and never as agreement:
the absence of a statement is not a statement.

**A figure claim states two units, and neither was compared.** The y axis is the one a curator is
likelier to get wrong and the one nothing else here can see: this paper's own document plots every
tissue twice, in mg on one panel and in nmol on another, so a reading of one panel paired with the
other's curve is internally perfect, paired with a curve the document really plots, covering the
run, and off by six orders of magnitude. It is checked against the unit the model reads *that
curve's own output* in — which element a curve reads is what the document says, and
`sedml_curve_targets` is the accessor that answers it, since a dossier claim records what a curve
*is* and never the element it reads.

**And the x axis had the same hole.** A digitization is required to
state both axes' units and nothing compared either against the model. The window check cannot: a
figure read in minutes over 0-120 *covers* a run of 0-24 hours as numbers, so nothing is refused
and every value is placed somewhere it was not read. `figure-check --model` now compares the two,
and the wording of that check is decided by the finding above — it is **reported, never a
refusal**, because the deposit here is the file with the wrong declaration, and refusing would
reject a correct reading on the strength of it. `window_faults`'s own docstring claimed this case
"fails here"; it fails only in the direction where the reading is too narrow, and it now says so.

## A pass with no measurement behind it

Read the metformin certificate as the person it is written for. Every reproduced claim says
`reproduced`, names the method, and names the budget it was judged against — and does not say how
far off it actually was. The machine-readable form has carried `discrepancy` for every judged claim
since the beginning: `relative error 0.0055`, `0.0003`, `0.0164`. The human form printed none of
them.

For a non-pass the number did appear, once, inside the root cause under WHAT WAS MISSING. For a
pass there is no root cause, so it appeared nowhere at all. A reader saw "reproduced against a 5%
budget" and could not tell a claim that came in at a tenth of that budget from one that came in at
nine tenths — which is the evidence for the certificate's own headline, in a document whose whole
purpose is to be checkable without re-running anything.

It is printed now, on every judged claim, and the two forms are held to each other on it by
`tests/test_render.py` rather than by inspection. Eighteen committed renders were re-rendered from
the certificates they render; nothing algorithmic moved, and the gate that compares each render to
its own certificate JSON is what says so.

## The report written for an author, served to them as JSON

`presubmission` is the one command whose whole purpose is to be read by a person: it turns a
certificate into a prioritized list of what to fix before submitting. It printed the machine view,
always — `--json` was a flag that changed nothing — while `archive-check`, which answers the same
question before any certificate exists, has had a plain-text rendering from the start.

The renderer for it existed too: `render_presubmission_human`, exported from the package and
covered by its own tests, with no surface calling it. Both halves of the defect are the same shape
this repository keeps finding — a check, or a rendering, that exists everywhere except where a
reader would meet it.

`dossier` and `bundle` were the same, and had no renderer at all. The metformin dossier is
ninety-five equations and thirty-seven values deep, printed at a person, with the gaps they are
looking for at the end of it. Both read as pages now, and writing the dossier's own summary line
reproduced the defect it summarizes: `unit` is the string `"unstated"` when the artifact names
none, and a string is truthy, so the first version counted thirteen values with no unit as thirteen
that had one — on the entry whose own gap report says "13 of 37 extracted values state no unit".

## The division a reader takes the corpus's reach from, off by one

The front page divides these certificates in two, and it is the most load-bearing sentence on the
page: the ones whose reference is a number a publication printed, and the ones whose reference is
an independent tool or closed-form mathematics re-running the same model file. Only the first kind
says anything about a *paper*.

It was prose. Counting it — every claim in every committed certificate, classified from its own
cited source — put it off by one. The E. coli core certificate is checked against **0.873922**, the
maximal growth rate reported by the publication that distributes that model, which is a published
number and not a tool's answer, and it was sitting inside the "checked against an independent tool"
count. Five against a publication, twenty-two against a tool, six against mathematics.

Not a large error, and the same shape as every other one here: a true sentence, written once,
about a set that grew. It is counted now (`tests/test_reference_provenance.py`), so the next
certificate lands in one of the three buckets and the sentence it changes fails.

## Two artifacts that could not say what they were

The exported COMBINE archive is the one thing this repository *sends* somewhere. It left anonymous:
a model, an experiment, and nothing saying Reprolith wrote them, which entry they came from, or
whether the reconstruction adopted the author's own model or rebuilt one. It says all three now,
and says what it is *not* — an archive arriving with a reproducibility tool's name on it is exactly
what a reader might take for a finding, so it states in the same words every other surface uses
that it carries a run and no verdict. The first draft of that note wrote the engine pin in, which
would have quietly contradicted a decision `docs/sedml-fast-path.md` had already written down and
reasoned: the pin belongs to the certificate, which is what expires when a solver changes.

And the tool could not say what *it* was. There was no `--version` at all — and a release number
would not have been the answer, since nothing here turns on the release. A verdict turns on the
judge revision, the digest over the code that computed it, which every certificate names. Someone
holding a certificate and asking whether their copy would still produce it needs that digest;
`reprolith --version` prints it, per class. The mapping from a class to the modules its revision is
over now lives in the package rather than only in the test that sweeps for stale renders, with the
two held to each other.

## Three checks whose population was one example

A pattern showed up three times in one pass, each time in a check that was right about what it
looked at and silent about everything else.

**Surface parity was tested on one command.** The specs ask that the terminal and the agent surface
answer the same — "the same entry reports the same verdict through both" — and `catalog` was the
command held to it. Eleven read commands offer `--json`, each documented as emitting what its MCP
tool returns, and ten were checked by nothing: the CLI tests read the CLI, the server tests read
the server, and neither read the other. All eleven agree, and the population is driven from the
CLI's own subcommand list now, so a read command added without a pair fails rather than being
skipped.

**Every CLI test built its own repository.** Each one wrote a catalog and a certificate into a temp
directory and pointed `--data-dir` at it, so the *committed* state — the one a reader meets on
their first command after installing — was exercised by nothing at all. A data file that gained a
field the loader refuses, or a directory that moved, would have passed the whole suite and failed
on `reprolith catalog`.

**And the mutation guards had never been counted by module.** Doing that found the two invariants
this repository states first — the overall-verdict rule and the fixed scope statement — with none
between them, and adding one to each produced a survivor: the refusal that stops a scope being
*reworded* could be deleted with the entire suite green. Not emptiable was never the whole
invariant. A scope reading "clinically validated" is worse than a missing one, and it travels
through the badge, the registry, the human render and the query; only the load path had ever been
tested for it.

## Every file, run unedited into the tool that reads it

A method worth naming, because it found three defects in one afternoon and all three were the same
mistake. The state a curator's file is in *first* is unfinished — a proposal with no model element
named, a template with no value filled in — and every check that meets one has to say so rather
than filling the gap with a default.

`params-propose` writes the paper's value and leaves the model element blank, which is the one
thing it refuses to guess. Run straight into `params-check`, every row came back
`MISMATCH: the model declares no parameter ''` — 169 of them, and a failing exit status, about a
file nobody had finished. `claims-propose` writes a candidate from a "Tmax, h" column with its
metric empty, because that heading names none this reader knows; the unit check turned the
emptiness into `"cmax"` and reported the candidate as being in the wrong unit for the *peak*
column. And a `claims-template` stub for a curve whose output the template would not guess — a
reaction flux — was answered "the model declares no species ''", which is a statement about the
model.

All three now say what is not established, in the file that is not establishing it. The absent key
and the empty value are kept apart where they mean different things: a claims record that omits
`metric` means the documented default, and one that states an empty `metric` means the reader that
wrote it found none.

## The ceiling is not the seeded set's doing

The corpus's reach has been measured on the thirty-one seeded PK/PD entries: a table reader gets
to three papers in ten of the open-access subset, and the entries clearing both that bar and
"ships a curated model" are exactly the four already certified. The honest objection is that
somebody chose that set, so the number might be measuring the choice.

So the same question was put to the entries the seeded set does *not* contain — every curated model
the repository's own search returns for pharmacokinetic and pharmacodynamic terms. There are six.
**Five belong to papers that are not open access**, so nothing here can read a table of theirs at
all. The sixth is open access, prints ninety-five numbers across two tables, and not one of its
column headings names a quantity a reproduction targets: a parameter table, not a results table.

The same question was then put to the **kinetic** class, whose six certificates check Reprolith
against libRoadRunner on the same model file and therefore say nothing about the papers those
models came from. Every one of those papers is closed — one has a PMC identifier and is still not
open access — so that class cannot be moved onto a paper-checked footing by this route either.

The **logical** class cannot be asked at all, and that is deliberate rather than an omission. Its
nine certificates cite their networks in prose — "budding yeast cell-cycle network, CANA's 12-node
variant (after Li et al. 2004)" — and carry no DOI, because several of them are a *variant* of a
paper's network rather than the paper's own, and their reference values are CANA's rather than
anything a paper printed. Attaching an identifier to those would invite precisely the misreading
an earlier audit here found: a value credited to a paper that reports a different number, because
the reference network has a node the paper's does not.

Nothing reachable, in any of the three directions that can be asked. The ceiling is the literature's — open access
first, and then whether a paper prints its model's own outputs as numbers — and not an artifact of
which thirty-one entries were seeded (`scripts/survey_candidate_papers.py`,
`datasets/manuscripts/candidate_survey.json`, read by a test that also fails if a candidate with a
results table ever stops being named).

## Which claims to reproduce, when the budget will not cover them all

A sweep for greedy subset selection — anywhere the engine picks some of a larger candidate pool —
found that the engine does not select at all. `certify_model` and its five siblings check every
claim they are handed; `Dossier.targetable_claims` filters by targetability, not by budget; the
catalog's queue and the verification queue *order* their pools and truncate neither. The only
truncations in the package are five display strings, each of which prints an ellipsis. So the
choosing happens outside the engine, by hand, when a claims dataset is written, and it had no
surface at which to be explainable or contestable.

That is the finding, and it is worse than a greedy implementation would be, because an implicit
selection cannot be audited. `reprolith.selection` is the surface. `select_greedily` is the
baseline — rank by value per unit cost, read down the list — which is the shape every ad-hoc
"which claims can we afford" decision reduces to. `select_jointly` scores the **set**: the sum of
its items' worth, less a penalty for the evidence they share, where two items overlap in
proportion to the Jaccard ratio of their footprints — the parameters, model components, and
upstream assumptions each one's verdict rests on. The penalty for a pair is charged against the
cheaper one, so a pair of duplicates keeps the better claim's evidence and cancels the other's.

The case it exists for, and the test that pins it: a paper whose three highest-scoring claims are
three panels of one figure — the same absorption/elimination fit shown at three doses. Greedy takes
all three and buys three of the model's seven components. The joint search keeps one panel and
spends the rest of the budget on the peripheral compartment and the dosing table, scoring higher on
the objective and covering more of the model. Two structural choices are one-directional on
purpose. An empty footprint means *not characterized* and is charged no overlap, so the objective
never invents a redundancy and drops a claim on the strength of it; and above two hundred thousand
affordable subsets the exhaustive search hands over to a local search **seeded from greedy**, which
only ever moves uphill, so the heuristic path cannot return an answer worse than the baseline it
replaces.

Mutation-testing the suite is what shaped it. Deleting the penalty, the empty-footprint rule, the
cost tie-break, and greedy's own cost-awareness each turned a test red. Deleting the local search's
*swap* neighbourhood did not — the first large-pool test could reach the better set by dropping and
adding, so it never exercised the move it was written for. It was replaced by a pool where every
single drop lowers the score and the budget is full, which is the only regime where a swap is the
only way out.

Footprints are never read off a claim's own prose. A claim's `quantity` and `conditions` are free
text, and matching parameter names out of them would fabricate a dependency graph and then select
against it. They are read off the **model** instead, which states in machine-readable form which
symbols each quantity is computed from: `derive_footprints` walks the reactions, rules, initial
assignments, compartments and function definitions to depth 2, and `DossierClaim` records the
result the way it records a source location, with `dossier_from_dict` carrying it back — a field a
writer emits and a reader drops is the defect shape this package has tripped over often enough to
test for by reflex. Both the depth and the empty-footprint rule were measured rather than chosen,
and both are in `tests/test_footprints.py`: the transitive closure gives all 80 claims one
identical 116-element footprint on a strongly-connected PBPK model, and a target the walk cannot
get beyond maps to the empty set rather than to `{itself}`, because a singleton would publish
thirty-three views of one model as thirty-three independent pieces of evidence.

One thing the proposal asked for is measured and *not* built: the gaps a reconstruction must close
before a claim can run. They are real dependencies, and on this corpus they are the model's rather
than the claim's — the reaction network, the compartment volumes, the function definitions, the
events and the units are needed by every claim alike, so the rule adds the same five elements to
all ninety-three footprints of a paper. Mean pairwise overlap goes 0.265 to 0.399 while the spread
that separates a shared-machinery pair from an independent one falls 0.955 to 0.864: a constant
added everywhere can only push every pair together, and can never tell two claims apart. Worse,
charged as pairwise overlap it makes one more claim's marginal value negative, so the selector
returns a smaller set than the budget allows — three claims at a budget of four on the mouse oral
paper, and three again at a budget of five. `tests/test_footprint_gaps.py` holds all of it,
including the premise, so a dossier that ever records a gap only some claims need reopens the
question rather than passing quietly.

And a footprint now has to say **where it came from**, because the two kinds are not equally
checkable and read identically once written down. A derived footprint is re-derivable: anyone with
the model file gets the same answer. A curator-stated one is a judgment about the model that the
model was never asked to confirm — often better informed, and not checkable by re-running
anything. A footprint with no stated origin is refused where it is built and where it is loaded,
which is the door a contributed or hand-edited dossier comes through; the count is published in
every selection report and printed by both surfaces, and a paper mixing the two says so in its
`limits`. Measured on the corpus: **80 of 80** claims across the four dossiers that exist carry a
footprint derived from the model, and none is curator-stated. The reach that number does *not*
describe is the one that matters — those four papers are the only dossiers in the repository, so
the derivation reaches 4 of the 31 seeded entries and none of the other five model classes, which
ship certificates and agreement reports but nothing for a selection to read.

The half that was left open was the certificate. Under a budget, a claim absent from a certificate
may be one nobody ran, and that cannot share a representation with a claim the paper never made —
and the direction of the error is the whole problem, because attempting only the claims that pass
is the cheapest route to the word `reproduced`. A budgeted certificate now carries the budget, the
objective, and every unattempted claim by id, in a shape that is not a `ClaimAssessment` with a
spare verdict: `not-evaluable` means the claim was run and established nothing, which is a
different statement about the paper. The overall verdict is qualified while one stands, exactly as
a load-bearing assumption qualifies it, and one-directionally — a selection never turns a miss into
a pass. The demonstration is the corpus's own clean sweep: BIOMD0000001027 reproduces all fourteen
of its claims unqualified, and at a budget of three it comes back `partially-reproduced` naming the
eleven it skipped. Three passes are a weaker result than fourteen, and the word has to say so.

## Status and what remains

The engine, the blind run over the 31-entry set (7.1), the agreement report (7.2), the milestone
artifact (8.1), this note (8.2), and the discipline-loop record (7.3, 7.4) are all done and
committed. Both deferred method fences are lifted: a population is simulated, not only judged, and
an estimate is re-derived, not only compared — each validated against closed-form mathematics, and
neither yet pointed at a paper, because no population figure and no shipped dataset are in the
corpus. The adopt-and-verify fast-path is closed on both sides, and the author-facing check reaches
it on an archive or on the two loose files most papers actually ship.

**The claim corpus reached the ceiling the survey predicted.** It began the day as one entry with
two claims, one of which was a number its paper does not contain. It is now **four entries — every
model that paper deposited — carrying eighty claims: 72 reproduce, 7 fail with stated causes, and
1 is honestly not evaluable.** Every reference value is quoted from the article, committed, and
checked against it by a test.

That ceiling is not modesty, it is the measurement: of the thirty-one seeded entries, 21 ship a
curated SBML model, four belong to a paper that states results in a table, and the four that clear
both conditions are exactly the four now certified. Nine ship SBML that is not curated, one ships
an R script, and the rest publish their results in figures. **No further entry in this test set is
reachable**, by this route, from anything already built.

What would lift it, in the order the measurements support:

* **Figures.** Reading tables reaches three papers in ten of the open-access subset. The other
  seven put their results in pictures, and nothing here digitizes one — nor will it. The reading
  is a human act with a plot digitizer, and what was missing was everything on the other side of
  it: a figure claim could not be given a value at all, so it abstained permanently. That half is
  now built (`reprolith.digitization`, `reprolith figure-check`,
  [`figure-values.md`](figure-values.md)). A curator's series becomes a claim's reference on the
  run's own sample grid, interpolated in the scale each axis is drawn in — an exponential decay
  read off a log axis is recovered exactly, where reading the same two points linearly puts the
  midpoint of a decade-wide gap 81% high — and never extrapolated past what was read. The refusal
  that earns its place is the mis-calibration: a digitizer maps pixels through two calibration
  points, and a wrong one yields values that are ordered, smooth, plausible and off by a constant
  factor, which no check downstream can see. A point outside its own axes is the cheapest evidence
  it happened, and it is refused by name. The reference kind is pinned to `digitized-figure`, so
  the band a picture is judged in — 0.20 against a printed number's 0.10 — is not escapable by
  attaching one. **The pairing is checked too** (2026-08-31): given the document those claim ids
  came from, `figure-check` refuses a reading paired with a curve it does not plot, one paired
  with a claim that already has values or is not a target, one claim read off two panels, a file
  holding two of the document's plots, and a reading that does not cover the window the run
  covers. Every one of those was reachable only from Python before, which is to say only after
  somebody else ran the join; and `figure-template` now writes one panel and asks which, since a
  file states its axes once and two panels under one pair of ranges is the second one read against
  the first one's calibration. **No published figure is in this corpus**, so it is validated against series
  generated from known functions: mathematics, not a paper's picture, the same fence the
  population simulator and the re-fitting engine carry. The corpus's reach is unchanged today, and
  what would change it is one curator's digitization of one figure in a paper already here.
* **Figures, and only figures.** That list used to have three items on it. Prose came off it —
  built, and measured to reach no paper the tables miss. And "the results are in the figures" now
  rests on a measured fact rather than an unstated one: **87 of 87** figure-caption paragraphs
  across the ten papers were already inside that prose sweep — a JATS caption is a paragraph
  inside a `<fig>` and the walk covers the whole document — so the text *beside* every picture was
  read, and the boundary is about the pictures. Captions do carry numbers, ten candidates across
  the set; none is attributed to a model and names a metric. Runnable models came off it too: five of
  the nine non-curated entries already run, and not one of them has a paper stating a result this
  can read. Both measurements are committed, and both point the same way.

What *is* established, and was not this morning: the engine's three verdict paths have all now run
on real published numbers. A clean unqualified `reproduced`. Two distinct root-caused failures, one
of them an argument that a published table is wrong, corroborated by regenerating every other
number in that row. An undiagnosed miss that says `uncategorized` rather than inventing a cause.
And an abstention where the number cannot be established at any sampling this engine will call
converged. Every one of those exposed a latent defect in a surface written when no claim had ever
failed — the certificate, the author-facing report, the loop-note record, and the claim shape
itself.

Tasks 2.1-2.3 remain open for the half a table reader does not close.

## A published bound that moved a decade between two runs of one script

Seen live, then diagnosed exactly, then fixed — and the fix replaced an argument that did not
hold.

Regenerating `datasets/milestone/corroboration.json` on one machine, within one session and
against identical code and identical engine builds, published different bounds for two of the
eighty PK/PD claims. `BIOMD0000001027:AUC24-muscle` and `BIOMD0000001028:Cmax-muscle-500mg` went
`1e-06`, then `1e-07`, then `1e-06` across three runs. The other seventy-eight were byte-identical
every time.

**The mechanism, measured.** COPASI is not bit-identical across repeated calls in one process — a
period-two alternation, documented on `distance_bound` and previously measured at about 1e-11
relative. On this model's muscle curve the two phases give normalized distances of **4.89e-08** and
**5.53e-08**, a 13% spread. `distance_bound` lifts a distance by `_MARGIN` (two) before rounding up
to a decade, precisely so two draws either side of a boundary land on one number. Here it lifts
them to 9.79e-08 and 1.11e-07 — either side of 1e-07. The margin did not fail to be big enough; a
*fixed* margin only relocates the unlucky case, because whatever it is, some pair of phases
straddles a boundary after it.

**The fix is to stop publishing one draw.** `corroborate_curve` now measures the comparison twice
and reports the **worst** distance. Two draws, because the non-determinism is period-two within one
process, so two consecutive draws sample both phases and a third adds nothing. Taking the worst of
two published `1e-06` six times out of six, and regenerating both classes' artifacts twice now
produces byte-identical files.

One-directional, like the margin it backs up: the worst of several measurements can only ever state
*weaker* agreement than a single one, so it cannot turn an engine-sensitive result into an
engine-independent one. Two of eighty PK/PD bounds loosened by a decade; the kinetic artifact did
not move at all. No verdict moved either way — every one of these is three to five orders inside
the criterion. What moved is a committed number, which is the thing the method exists to keep
still.

## The corpus published forty AUC claims in the wrong unit and its own check would have said so

Table 6 of the metformin paper prints an AUC24 beside every Cmax it reports, for ten tissues at
three doses. Thirty of those numbers were sitting in `datasets/manuscripts/` — already committed,
already quoted from the article, already read for the Cmax column beside them — and no claim
targeted them. Adding them was mechanical: one AUC claim per Cmax claim from the same table row.
All thirty reproduce, twenty-nine of them to better than 0.2% and the worst (500 mg plasma, 42.2
printed against 41.447 run) at **1.78%**, every one converging exactly between 480 and 960 samples.
The corpus goes from 80 manuscript-checked claims to 110.

**What they turned up is worth more than the thirty.** `claims-check --model` compares each
claim's stated unit against the unit the model reads that output in, and the first AUC claim to
reach it disagreed. All four of this paper's deposited models declare

```xml
<unitDefinition id="time"><listOfUnits>
  <unit exponent="1" kind="second" multiplier="3600" scale="2"/>
</listOfUnits></unitDefinition>
```

— 3600 × 10², or **one hundred hours**. An area read off such a model is, by the model's own
units, in nmol·(100 h)/mL, where every table this paper prints says nmol·h/mL: a factor of a
hundred.

The dynamics settle which is wrong, and they are unambiguous. Tmax (2.0 h), T½ (3.7 h) and the
whole AUC24 column reproduce over a run of **24 model time units** — 24 hours. Under the declared
unit that run is 2400 hours, and an AUC over it would not be within 2% of the paper's. So the
declaration is an error in the deposit and the model's time is hours.

That reading is Reprolith's, not the file's, so it is recorded as a load-bearing assumption
(`time-unit-of-the-deposit`) on every entry carrying an AUC claim, and every AUC claim is
`assumption_qualified`. The consequence is the honesty invariant doing exactly what it is for: the
mouse oral-dose entry, which had been this class's first and only clean `reproduced` and was
announced as such on the front page, is `partially-reproduced`. Blind agreement for the class goes
back from 1/31 to **0/31**. Nothing about the numbers changed — 102 of 110 claims reproduce — and
no certificate now calls itself unqualified.

**The mechanism defect is the part to keep.** The check that finds this was built, committed, and
run against exactly one entry, in the author walkthrough — an entry whose every claim was a peak.
A peak has no time dimension, so eighty committed claims went past a working check without touching
the one thing it had to say. The seven AUC claims already in the corpus, on the mouse entry, had
never been shown it at all.

It runs against every committed entry now
(`test_every_committed_claim_is_in_the_unit_its_own_model_reads`), pinned to the split that is
explained: every peak agrees, every area is off by the deposit's factor of a hundred, and each
entry carrying an area carries the assumption that says which reading was taken. Which is the same
shape as the 18th pass's finding and the 21st's: a check that guards one path is not a check on the
corpus, and a defect shape has to be swept across every reader before it can be called absent.

## The other thirty, and what "AUC24" means on a model that runs 48 hours

Table 7 prints an AUC24 for the same ten tissues at the same three doses under twice-daily dosing,
and the deposited model for it runs **48** hours. Integrating the run gives 162.1 for plasma at
500 mg against a printed 84.2 — a 92% miss that is arithmetic, not science. The paper means one
dosing day, and its own numbers say which: the first 24 hours give 77.8 and the **last** 24 give
84.3. Every tissue agrees with that reading, and the three the earlier accusation rested on land
where `findings-note.md` had measured them by hand: brain 67.446 against 67.4, liver 701.059
against 700.4, red blood cells 57.090 against 90.3.

So a claim can now state the interval its area is taken over, defaulting to the whole run. The
protocol names it beside the run's own length, because a reader given `duration=48.0` and no
interval re-runs the whole thing and gets a number the certificate does not contain. The
convergence guard measures the *windowed* area, since clearing an integral nobody publishes says
nothing about the one the verdict rests on. And an interval stated for a peak is refused rather
than honored — a peak over part of a run is a different quantity, not the same one measured more
carefully.

The export refuses these steps by name, the way it already refuses a claim that follows a prior
administration. A SED-ML report states the whole run; written as one anyway, the archive would ship
the right model at the right dose reporting an area over 48 hours where the paper printed one over
24, with nothing to say which question it answered.

**What the thirty claims say.** Twenty-seven reproduce and three do not, and the three are the red
blood cells at all three doses — the same `artifact-runs-less-of-the-protocol-than-the-paper-states`
cause the peak claims already carry, missing by 37% on exposure where they miss by 15% on peak.
That is the separation that makes the manuscript-error accusation evidence rather than a guess, and
it is now in the certificate rather than in this document: **an incomplete protocol misses the whole
profile; a wrong table cell misses one number in a row that otherwise reproduces.** Brain's AUC
reproduces to 0.07% while its Cmax misses 20%.

**One observation, deliberately not made into a claim.** Muscle at 500 mg reproduces at 3.20% where
every other tissue in that column is inside 0.25%. The table's own dose-proportionality says why:
the 500→1000 mg ratio is 1.835 for every tissue except muscle, which is 1.892, and 633.1/1.836 is
344.8 — the number the model gives. It looks like a second printing error in the same table. It
passes at 3.20%, so it is published as a pass; a second finding is not something to argue into
existence from one ratio.

## The column that bears on the clock, and a guard that asked the wrong question

Tables 6 and 7 print a **Tmax** beside every Cmax, and it is the one column in the paper that bears
on the model's time axis at all. With the time-unit finding standing on a chain of inferences —
Tmax, T½ and the AUC24 column all reproduce over a 24-model-time-unit run, so the declared hundred
hours must be an error — a certified Tmax claim is the plainest possible form of that argument.
It is also the plainest form of the disagreement: a time to peak composes **no** substance unit, so
what `claims-check --model` reports for it is the model's own clock against the paper's hours and
nothing else. `this claim is in h and the model reads that output in 3600*10^2 second, which is 100
times as large`.

Thirty claims land. Twenty-nine reproduce and one does not — and what the odd one out turned up is
worth more than the thirty.

**A time to peak is grid-dependent in a way that is easy to see and easy to miss.** The answer can
only be one of the sample times, so it moves by up to one spacing however smooth the model is. On
this run — 24 hours at 480 samples — the spacing is 0.05 h, which is **2.5% of a reported Tmax of
2.0**: half the width that separates a pass from a failure, spent before the model is consulted.
Every Tmax in Table 6 lands within one spacing of the printed value, so what reads as an error of
2.5% is the grid agreeing exactly.

The AUC convergence guard already existed for exactly this, and it did not fire. It asks whether
the metric's own sampling uncertainty is wider than the tolerance *width* — 5% here — and 1.37% is
not. But the width is not what decides a verdict; a **line** is. Plasma's Tmax at 1000 mg measured
5.26% against a 5% pass line, so the verdict was decided by 0.26% while the run's own sampling
moves the number by 1.37%. Which side of the line it fell on was the grid's answer.

So the guard now takes a second reason to abstain — the distance from the measured error to the
nearest verdict boundary — and requires both, which means it can only ever add abstentions.
**Measured over the committed corpus before it was adopted**, as a threshold must be: of a hundred
grid-dependent claims it changes four, every one a time to peak within a sample spacing of the pass
line, and no area at all. The existing intravenous AUC abstention keeps its own reason, and the two
are told apart in the certificate's own words.

This is the shape the 15th pass named and this one repeated: a check verified in the direction that
did not matter. The guard was written against the question "is this number settled?" when the
question it exists to answer is "is this *verdict* settled?", and until this column was claimed no
number had landed close enough to a line for the difference to show.

## Reading the fix list as the author being judged, again

The four Tmax abstentions went straight to the top of `presubmission`'s **FIX BEFORE YOU SUBMIT**
list, and what the author was handed as the fix was this:

> the TMAX moves 1.4% between 480 and 960 samples — and it landed 0.3% from the nearest verdict
> boundary, so which side of the line it fell on is the grid's answer rather than the model's

That is a statement about *Reprolith's* run. The grid is this tool's choice; nothing an author can
write in their paper changes it, and it was ranked above every claim they could actually fix. It is
the same defect an earlier pass fixed for assumptions — six certificates telling an author to state
a boundary condition only this engine imposes — sitting one field over, on abstentions, unfixed.

`Fault` grows a third value for it. `MANUSCRIPT` and `RECONSTRUCTION` are both hypotheses about the
work being judged; `METHOD` names a shortfall in the judging. It travels on the assessment, so the
fix list can rank such an item last and word it as not theirs while still reporting it — an author
reading eight items should still learn that four claims went unjudged.

The second line was worse, and it was self-inflicted the same morning:

> fix: state the deposited model declares its time unit as 3600*10^2 seconds — one hundred hours —
> where its paper's tables are in hours explicitly so it need not be assumed

The fix template assumes every assumption is an **omission**, which stating the value discharges.
Some are an **error**. Told to state the thing that is wrong, the author is being asked to write
down the defect. An assumption can now carry the act that closes it, and this one says:

> correct the model's `time` unitDefinition — it needs multiplier=3600 scale=0 for an hour, and
> declares multiplier=3600 scale=2, which SBML reads as one hundred of them. Nothing in the paper's
> text can clear this; the file is what states it

Both are the same method that found the first two: read the finished artifact as the person it is
addressed to. Neither was visible from the code.


## One table, two columns, two windows — and only one of them says which

Table 7's AUC24 settled its own window without ambiguity: 84.3 over the run's second day against a
printed 84.2, 77.8 over the first, 162.1 over both. Ten tissues at three doses all agree, so the
column means the final dosing day and nothing else.

Its **Tmax** column, over that same window, does not. The model's peak lands at 37.85 h where the
paper prints 25.9, and the gap is not noise: it is **11.95 h at every one of the thirty rows**, to
within the 0.05 h sample spacing — one dosing interval. Both numbers are "the peak after a dose";
they are the peaks after *different* doses. The model's window contains doses at 24 and 36 hours,
the profile is still accumulating, so its maximum falls after the second; the paper is timing from
the first, or from a steady state its own eight administrations reach and this deposit's four do
not.

Which of those it is is a judgement about the paper, so the column is **not claimed**. Claiming it
would have added thirty failures at 46% that are an unresolved convention rather than a result —
the same "arithmetic, not science" the whole-run AUC would have published, one column over and
harder to see because 46% looks like a finding where 92% looks like a bug.

Recorded rather than skipped, because the next curator to open that table will ask. The peak
*heights* in it are claimed and they reproduce; it is only the timing that has no stated origin.


## The last unclaimed column, and a perfect fit to the wrong quantity

Tables 1 and 6 print a **T½** beside every other number, and it is the obvious next capability: the
one PK metric that needs a fit rather than a read, and the second column after Tmax that bears on
the model's time axis. It is measured out instead.

A terminal half-life is ln(2) over the slope of ln(C) on a run's final log-linear stretch, and this
run has one. Over its last quarter, plasma, liver, muscle and brain decay at the **same** rate — 
4.128, 4.127, 4.118 and 4.128 hours — with the residual under 1e-6 of the variance. That is not
four tissue half-lives; it is the *system's* terminal phase, the slowest compartment governing
everything downstream of it once the fast ones have emptied.

The paper prints **3.7, 2.5, 5.5 and 3.8** for those four tissues. Whatever its column is fitted
over, it is not this, and the table does not say what it is. Red blood cells, whose 22.4 h the run
never reaches equilibrium with inside 24 hours, come out anywhere from 19.6 to 25.4 depending on
how many points the fit takes.

So a `thalf` metric written the obvious way would have published errors from 11% to 65% while its
own diagnostics reported a perfect fit — the failure mode hardest to catch, because everything the
method can say about itself says it succeeded. The number would have been wrong about *which
quantity it is*, and no goodness-of-fit can see that.

Measured and committed rather than built (`test_the_half_life_column_is_not_a_terminal_slope_of_
this_run`), which also means that building it later starts from the measurement instead of from the
assumption. With this, every column this paper prints is either claimed or measured out with a
stated reason: Cmax and AUC24 across four tables, Tmax for the single-dose one, and refusals for
Table 7's Tmax, both T½ columns, and the Intestine and Kidney rows.

## Re-auditing the same day's diff, which is where the next defect always is

The windowed area landed this morning with a docstring saying "a window that names no sample at all
is refused where it is stated, not silently answered with zero". The code did neither. An area over
such a window summed to a clean **0.0** — against a paper's 84.2 that is a total failure attributed
to the model, when what is wrong is that the claim's window and its run do not overlap — and a peak
over the same window raised `max() arg is an empty sequence`, a traceback where a verdict belongs.

Both were reachable the moment a curator wrote a window a hair off the run's end, and the sentence
promising otherwise was written in the same commit as the code that did not do it. That is the
shape this repository keeps finding in its own work and has recorded twice before: a comment
claiming a check the code does not make.

A window is the claim's own statement about which part of the run its paper reports, so a window
the run does not reach is a claim that does not fit its entry — the same kind of mistake as naming
a species the model does not declare, and refused the same way, naming the window, the run's span
and how many samples fell in it. One sample is refused too: an area over it is zero and a peak over
it is that sample, and neither is a reading.

## A test that fails when nothing is wrong

The cross-engine job went red on a run that changed no code it exercises. The test asserts that
three measurements of one curve each publish a distance *exactly* equal to the noise floor, on the
strength of a comment reading "the raw distance here is around 5e-08, well under it". On CI that
model's muscle curve measured **1.37e-07** — legitimately above the floor — and the assertion
failed while the thing the floor exists to stabilise, the published bound, was 1e-06 on all three
draws exactly as the test's own first assertion requires.

Whether a real model's raw distance lands above or below the floor is a property of the machine.
The file already carries that lesson twice, one function below, where a version of the neighbouring
test compared two invocations and failed in CI twice for the same reason — "nothing about the code
was wrong either time, which is the definition of a test that reports noise".

So the real-engine test now asserts what the floor actually guarantees, that no published distance
falls below it, and the floor's rule is checked exactly and without an engine by patching the
distance function the way its sibling patches the aggregation: a distance under the floor comes out
at the floor, and one above it is published as measured rather than pulled down.


## A citation four certificates carried, to a thing nothing had ever built

`openspec/specs/autonomous-build-loop/spec.md` keeps a section naming which of its own
requirements are carried by code and which are carried by the agent in prose. One entry read: the
verification queue's shapes exist, a certificate resting on a queued item is correctly qualified,
but *no code path opens an item*. Reading it against the shipped data made it sharper than the
sentence: four published metformin certificates cite
`verify:time-unit-of-the-Zake2021-deposits`, `derive_overall` withholds a clean pass from anything
carrying such a citation, and a reader who followed one found nothing. The engine's most public
invitation to a domain expert pointed at an empty room.

`queue_from_certificates` builds the items — from the certificates, on every call, stored nowhere,
so the queue cannot drift from what it describes and a superseded certificate stops being a
dependency without anything having to remember it. `reprolith verification-queue`, the MCP
`verification_queue` tool and the registry page are the three readings of the one derivation.

**The design decision was not the derivation; it was the key.** The first draft keyed an item by
the assumption's own id, and the first run of the command showed why that is wrong: the three
certified spatial profiles each carry a boundary-condition assumption whose id names its own claim
— `spatial-boundary-diffusion_D1-profile` and two siblings — under four fields that are
character-for-character identical, because it is one limitation of one solver. Keyed by id, three
items an expert answers three times; keyed by the question, one item with three dependents, which
is both the true impact and the true amount of expert time it costs. The converse is live in the
same corpus: `dose-salt-form` appears on two certificates with different doses in it, and those
must not merge into one item that misstates both.

### Escalating everything, then discovering most of it was not waiting on anyone

The first version published one ranked list of seven and called it "awaiting expert review". On the
committed certificates that was an overstatement of the kind the rest of this page exists to catch:
**six of the eight load-bearing assumptions are Reprolith's own limits**, not anything a paper left
out. The spatial solver implements one boundary condition; the stochastic class judges an ensemble
it drew itself. No expert confirming anything closes either.

`Assumption.author_can_close` already carried that distinction — it was added for the author-facing
fix list, which had the identical problem first, six of thirty certificates carrying an instruction
no wording in any paper could satisfy — and it carries it here. Three questions are open to a
reviewer; four wait on this engine and say so under their own heading. The lesson is one question
to ask of any generated to-do list before publishing it: *who can actually answer this?*

### The same defect one surface over, and then in my own diff

Two more fell out of asking what the existing checks say about the new capability.

- The gap report appended "awaiting expert confirmation" only where a certificate happened to carry
  a hand-written item id. The four metformin certificates have one; the salt-form assumption beside
  them, equally queued and equally answerable, said nothing — two published surfaces disagreeing
  about whether the same kind of value is under review. It now depends on what is true of the
  assumption rather than on what somebody remembered to type.
- Re-auditing the same day's diff, `queue_from_certificates` tested `load_bearing` and nothing
  else, so an assumption carrying an explicit `verification_item` while not flagged load-bearing
  was dropped. That is precisely the pair `derive_overall` consults: the certificate would say its
  clean pass was withheld because a value is under review, and the list of what is under review
  would not have it.

### Twenty-seven blocked entries and one reason

The same reading applied to the catalog. `backlog_health` reported depth by state, class and
difficulty: "31 entries, 0 claimable, 27 blocked" — a dead end, with no indication anywhere that
all 27 are blocked on one and the same missing input. That is the difference between twenty-seven
problems and one, and it is the sentence the build-loop spec asks an agent to be able to write
about why it chose one unit of work over the alternatives. `blocked_on` counts them, ranked by how
many entries the capability would release, and `claim_work`'s refusal carries it too, since the
agent being told there is no work is the one that could build what releases it. The number had been
written by hand into `Catalog.backlog_health`'s own docstring, and had gone stale by three.

### What is deliberately still not built

No expert decision is recorded anywhere on disk, so every item reads as pending and the report
says so rather than implying the queue is being worked. `VerificationQueue.decide` and
`reverify_dependents` are live APIs waiting for a first real decision; inventing one to exercise
them would be fabricating the very thing this capability exists to collect. Nothing files a GitHub
issue. (Reconciling a queue item with an issue's state was in this sentence too, and stopped being
true on 2026-09-06 — `reprolith issue-reconcile` is below.) And `margin` is `None` on every
item and stays that way: the only numbers on a certificate that could supply it are prose a judge
wrote for a person to read, and a number parsed back out of prose is a guess dressed as a
measurement — on the surface where it would be least visible.


## Giving an old field a new job, and finding two places it had never been set right

The verification queue's split — what an expert can decide against what only this engine's
development can close — reads `Assumption.author_can_close`, a field that until then had exactly
one consumer: the author-facing fix list. Giving a field a second load-bearing job is a reason to
go and check every place that sets it, because "right enough for one surface" is not a property
anybody had tested for.

Three front-ends draw their own sample and then judge it. Two of them say so — the stochastic
class's `ssa-sampling-*` and the spatial class's `spatial-boundary-*`, both carrying a comment
explaining that no wording in a paper discharges the assumption. **The population class was left
at the default.** Its two alternatives are `a different subject count` and `a different sampling
seed`, both Reprolith's own knobs; a paper that states its subject count and its variability model
in full still does not discharge it, because Reprolith draws the population and drawing it again
moves the percentiles. Left closable, the fix list answered it with "state *the percentile bands
judged here came from a virtual population Reprolith reconstructed and sampled* explicitly so it
need not be assumed" — the instruction-no-author-can-follow defect this flag exists for, in the
one path the original correction missed.

Fixing it surfaced the second, and the second was already live. The fix list ends with a **roll-up
row** covering every claim that reproduced only under an assumption, and its instruction was a
constant: "state the assumed values listed above explicitly, so these need not rest on them". On
six shipped certificates — three spatial profiles and three stochastic networks — that sentence was
printed one line under a row saying *nothing in the paper can clear this one*. An author reading
the summary is being offered a route to a clean pass that does not exist.

The roll-up now depends on what it is rolling up, in the three cases that are genuinely different:
every value statable, none statable, or mixed — and mixed says which half moves. The unchanged case
is held by its own test, because a correction that quietly removes the useful instruction is the
other way to get this wrong.


## A fix line that is not an English sentence

Reading the same author-facing list again, one row down. An assumption the author *can* close is
answered by interpolating its description into a sentence: `state {description} explicitly so it
need not be assumed`. That reads well when the description is a noun phrase naming a value, and
about half of them are clauses. The shipped salt-form assumption came out as

> state the stated oral doses are metformin HCl; the model's dose input is free base explicitly so
> it need not be assumed

which is the line an author is meant to act on. The description after a colon reads correctly
either way, and it is how the sibling gap row already words the same instruction, so that is what
it says now. Not a wrong instruction like the two above it — a correct one nobody can parse, which
on a list headed *FIX BEFORE YOU SUBMIT* costs about the same.


## The route the library documents, and the route its own classes took

Two of the class front-ends build an engine-limit assumption directly and set `author_can_close`
themselves. The public, documented way to turn a dossier gap into an assumption —
`reconstruction.close_gap`, which exists precisely so a reconstruction does not hand-roll one —
could not set it at all. A consumer following the documented route would produce an assumption
with the flag at its default and hit the same two defects fixed above: an author-facing instruction
nobody can follow, and a place in the verification queue's expert half that belongs in the engine's.

The spatial dossier makes exactly such a gap (`GapKind.BOUNDARY`), and the spatial certify path
goes around `close_gap` to build the assumption. That the library's own class avoided its own
documented route is the whole finding. The parameter is passed through rather than derived, because
nothing in a `Gap` says which kind of gap it is.


## Reading the page I had just added, as somebody who had not added it

The registry's new section opened with "3 load-bearing values that 33 standing certificates on this
page rest on". Every number in it is true and the sentence is not: only **4** of those 33 carry one
of the three. Put next to the size of the repository, a count of unreviewed values reads as a
property of the whole published set, which is the same overstatement as ranking the engine's own
limits as questions for an expert — one heading above, corrected the same morning.

Both halves now say how much of the corpus they reach: three values under 4 of 33, and four engine
limits under 6 of 33. The terminal headings say it too, since they carried the identical pairing.


## The same two corrections, on the artifact people actually read

The gap report was corrected twice today — to say a value is under review whenever it is, rather
than only where somebody had typed an id, and to distinguish a value the paper left out from a
limit of this engine. `render_human`, the certificate a person opens, carried neither. Its
assumption lines showed `[unverified — pending review: <id>]` on the four metformin certificates
and nothing at all beside the salt-form assumption next to them, equally queued; and nothing on any
of them said which questions are answerable.

Three lines now, one per case: pending with an id the certificate names, pending without one, and
`[this engine's limit — no expert decision closes it]` — which also removes the pending marker,
because an item nobody can decide is not pending review.

That makes four surfaces derived from one pair of fields — the certificate, the gap report, the
author fix list and the verification queue — and it took four separate commits to get them to
agree, each found by reading one more artifact as its reader rather than by any check.


## The collaboration surface had no way to accept an answer

`VerificationQueue.decide` and `reverify_dependents` were both built, tested, and unreachable. The
queue is *derived* from the standing certificates on every call and stored nowhere — the property
that keeps it from drifting — and the consequence nobody had drawn is that a decision made against
it lived only as long as the interpreter. So `reprolith verification-queue` printed the same items
as pending for as long as the certificates stood, under a **hard-coded** sentence saying no
decision was stored, while CONTRIBUTING.md told an expert their decision "becomes the record" and
called answering one the most valuable thing they could do here.

Decisions are committed data now, joined to the derived queue by the same function all three
surfaces answer from. Three refusals shaped it, each a way the feature could have published more
than the record supports:

- **It does not lift a qualification.** A confirmed value is still one whose certificates were
  computed while it was unreviewed. The proof is mechanical rather than promised: had the
  dependents been re-issued, the assumption would no longer be load-bearing and the item would not
  be derived at all — so an item still appearing is one whose certificates stand exactly as they
  were.
- **It does not resolve disagreement.** Two answers are two records and a `disputed` flag.
- **It does not trust an id.** A *derived* id is the digest of its own question, so nothing can
  slip underneath it. An id the certificates **name** — the four metformin deposits name
  `verify:time-unit-of-the-Zake2021-deposits` — is an author's string, and the wording, the basis
  and the alternatives under it can all change with the id unchanged, attributing an answer to an
  expert for a question they never read. Every record carries the fingerprint of the question as it
  was answered; a mismatch is *stale* and its item is pending again, with the earlier answer shown
  beside it so the next expert does not silently repeat the work.

The sentence that started this is the finding in miniature: it was a constant, true of the
repository and false of the software the moment a decision was recorded. It is derived from the
file now, so it cannot outlive the state it describes.


## Nothing counted the tries, and the queue offered the worst entry first

The `autonomous-build-loop` spec's own status section named one requirement as carried by nothing:
*repeated failure is parked, not retried forever* — "there is no attempt counter anywhere". Read
against the code, the gap was worse than an absent number. `release_lease` writes no history, and
an abandoned claim does not go through it at all: it ends when the lease expires, which is only the
clock passing. So a claim that achieved nothing left **no trace of any kind**, and the entry was
back in the pool the instant its lease lapsed.

The ranking is what turns that from a nuisance into a trap. `Catalog.claimable` sorts by readiness
first — lower difficulty, on the sound reasoning that a runnable model with no gaps yields a
certificate at lower cost. An *easy* entry that nevertheless defeats everyone who picks it up
therefore sits at the head of the queue in front of every agent that ever asks for work, and each
one spends its slice on the same wall.

The bound is three claims with no lifecycle transition between them, and every part of it is shaped
by a failure mode the surface has already had:

- **Recorded at the claim, not the release**, because release is the half that does not always
  happen.
- **Derived, not latched.** `attempts_without_progress` reads the trailing run against the history
  as it stands, so any transition clears it — including one into `blocked`, which is a real finding
  about the entry rather than a failure to move it. A stored `parked` flag would have needed
  somebody to remember to lower it.
- **Out of the offered pool, not out of reach.** No surface performs quarantine, which is the state
  machine's only other way out of `queued`, so an entry that stopped being claimable at all would
  have been a permanent wedge — the exact shape of defect this catalog keeps finding. `include_parked`
  is the deliberate route; being handed one unasked is the thing being prevented.
- **Named, not merely withheld.** `claim_work`'s refusal and `backlog_health` both carry the parks
  and their diagnoses. A parked entry is still `queued`, so without that line the two numbers
  disagree with nothing to explain them — and "no eligible work" in front of a backlog is the dead
  end this refusal was already taught to talk its way out of once.

The diagnosis distinguishes one agent failing three times from three agents failing once each.
They are different problems, and only one of them is likely to be the entry's fault.


## The template asked an opener for a field the engine does not have

Two things turned up while making the verification issue something a person does not transcribe.

**The read surface could not say which class a certificate belongs to.** The registry page has
always labelled every card with it, and neither the terminal nor the agent surface could answer the
question at all — the class is a property of the *entry*, and nothing in a certificate says which
pathway produced it. So the browsable page and the two queried views were one step from disagreeing
about something the page states thirty-three times. `model_class_of` reads it from the directory a
certificate was published under, which is the same source the page labels its cards from, so they
cannot drift. Getting there needed one correction: keying the label on what each pass *added* to
the shared ledger left the four PK/PD certificates unlabelled, because `--data-dir` is that class's
own directory and had already loaded them.

**And the issue template required a source location Reprolith does not record.** "Where in the
paper this comes from (section, equation, table, or figure)", marked required. A *claim* carries
that; an *assumption* carries a basis, which is a reason and not a place. Every field of that
template was being filled by hand out of a certificate, so the person filling it had one required
box with nothing to put in it — and the plausible thing to put there is the source location of a
claim the assumption qualifies, which points at a different object. The generated body says the
field cannot be answered and gives what does exist: the basis, and the assumption id to grep the
certificates for. The template now says the same thing, so a hand-opened issue is not invited to
invent one either.

This is the same shape as an author told to state the thing that is wrong, and as a queue item
listed under "awaiting expert review" that no expert can close: a form asking for something the
respondent cannot supply, where the cost of the omission is paid in a plausible-looking answer
rather than in a blank.

**And the repository caught me putting it on one surface only.** I had reasoned that generating an
issue body is a formatting concern and CLI-only was defensible. `test_surface_parity` disagreed:
every command that reads this repository is paired with the MCP tool that answers it, or is named
in the file as reading files of the caller's own instead. There is no third category, which is the
point — an agent and a person asking the same question of the same repository get the same object.
So the assembly moved onto the query, both surfaces call it, and the pairing table gained a row.
The table could not express the pairing at first: a derived item id is the hash of its own
question, so unlike a digest or an accession it cannot be written into a fixture and has to be read
off the queue the test just built.


## The loop could not answer its own stop condition, and a test of it shrugged

`autonomous-build-loop` says the loop stops when "the publishable backlog is exhausted, or further
progress is gated entirely on open escalations". Every part of that had become machine-readable
separately — `backlog_health` counts what is claimable and what each blocked entry waits on,
parking is derived from the attempt record, the verification queue splits escalations into what an
expert can decide and what only this engine can — and nothing put them together. Deciding to stop
meant calling three reads and merging them by eye, which is how "the backlog is exhausted" becomes
an assertion instead of an answer. I did exactly that by hand twice this session before building
`loop-status`, which is the evidence the view was missing rather than a hunch that it might be nice.

The reason has to be *which* reason. Everything blocked on one input, everything parked after
repeated fruitless claims, entries carrying no accession, and a genuinely empty backlog all report
zero claimable, and what would lift each is entirely different — a report collapsing them tells a
loop nothing about what to do next.

The thing it refuses to say is "what it accomplished", which the requirement also asks for. That is
the git history; a field here summarizing a run would invent a record this package does not keep.
It counts what stands and says so in the payload.

**And the first test of the standing count was vacuous.** "Standing counts only what still stands"
was checked against the committed corpus, where no certificate has ever been superseded — so both
sides of the assertion computed the same number and it passed with the filter deleted. Mutation
testing caught it; a fixture that actually supersedes something replaced it. The lesson is the one
this repository keeps relearning: a check read off a corpus that has never contained the condition
is a check of nothing, and it looks exactly like a passing test.


## A bound on retrying says how often; it took a second pass to say what stopped them

Parking landed earlier the same day and reported, truthfully, that an entry had been claimed three
times with no lifecycle transition between the claims. What it could not say is whether the three
claimants hit the *same wall*. That is the distinction `blocked_on` already draws for blocked
entries — twenty-seven waiting on one input is one problem, not twenty-seven — and the parked half
of the same report was one attempt record short of drawing it.

`release_work` accepted no reason and wrote nothing, so the information did not exist to aggregate.
It takes one now, recorded onto the attempt the release ends, and the diagnosis groups them: three
claimants reporting one obstacle reads as one obstacle, and distinct reasons are all listed.

The case worth keeping separate is **silence**. An attempt that ends by lease expiry had nobody
there to say anything, and a park with no reasons must not read as a park whose reasons were
unremarkable — so it says that none of them said why, and a mixed park says how many were silent.

One guard here is defended only at the library level, and mutation testing showed the first test of
it was checking the wrong layer: `release_work` refuses a non-holder before `release_lease` is ever
called, so deleting the guard inside `release_lease` broke nothing. Its reachable case is a second
release on an entry already handed back, which would backdate an explanation onto somebody else's
attempt and make the diagnosis report a wall that claimant never described. That is what the test
exercises now.


## Re-auditing the same day's diff: two halves of one feature disagreeing

The rule this repository keeps relearning held again. The morning's change made expert decisions
committed data; re-reading it in the afternoon found that a decision naming an **engine limit**
moved that item out of "not waiting on anyone" and into "decided".

Every other surface says the opposite. The report's own heading says these rest on a choice this
engine had to make and that no expert decision closes one. `issue_for_item` refuses to file one as
a question, in as many words, because asking a stranger for that judgment cannot help. And the
queue was, in the same object, publishing an expert as having settled exactly that.

The fix is neither to honor it nor to hide it: the item stays under its own heading, the decision
is shown where it was recorded, and it carries a line saying it does not close the item — because
what the value waits on is this engine, not a person. The summary sentence counts them separately
for the same reason.

Two halves of one feature disagreeing, found by reading the diff again rather than by any check —
which is the fourth time this session's methods list has been right about where to look.

The same pass found a second one, in the parking diagnosis added an hour earlier. It reported the
*most common* reason claimants gave and nothing else, which reads as unanimity whenever it is not:
three claimants naming one wall and a fourth naming another printed the first and dropped the
second. The claimant who found something **different** is the one worth reading, and was exactly
the one the summary hid. Every distinct reason is listed now, with its count, still leading with
the shared one because that is the actionable case. This is the "floor that cannot see what it
never counted" shape, one more time.

And a third, in `loop-status`, written the same afternoon and specifically to stop this: its
`stop_reason` chose the *first* cause that held rather than every one that did. A backlog can be
part blocked and part parked at once — and entries carrying no accession are a third, unrelated
thing — with what would lift each entirely different, which is the whole argument for the field
existing. The if/elif chain reported the blocked entries and said nothing about the parked ones.
It composes every cause now. Writing the reason a feature is needed and then implementing the
thing it warns against, in the same file, is worth recording plainly.

A fourth followed from fixing the third. The pluralization that made `stop_reason` read as English
was written in the query and never swept to the line the terminal prints *directly above it*, so
one said "1 entry blocked" and the other "1 claimable entries". A formatting helper one surface has
and the other does not is a drift waiting to happen, and this one had already happened within the
hour — so it lives in `render`, where both formatters reach it. The same pass removed a "standing:
0 certificates ()" whose parenthesis had nothing to hold.

The last of the pass went to the load path. `_require_coherent_entry` exists because a hand-edited
or badly merged catalog loads whatever it says, and it did not know about attempts. Parking
compares an attempt's `progress_marker` against the history as it stands, so a marker past the end
of that history can never match — the attempt is invisible to the count for ever and the entry
simply never parks. Silently, and permanently, which is the same shape as the lease expiry that is
not a time, one check above it in the same function.


## A docstring promising the one thing the honesty rules exist to refuse

`reverify_dependents` told its reader that a caller could "re-issue with the unverified
qualification lifted once confirmed". `derive_overall`, three modules away, withholds a clean pass
whenever any assumption is `load_bearing` — and confirming one does not stop it being load-bearing.
The paper still did not state the value, Reprolith still chose it, and it still plausibly changes
the outcome. An expert agreeing with a guess does not turn the guess into something the paper said.

The measurement makes it concrete rather than theoretical: **all twelve queued assumptions on this
repository's certificates are load-bearing**, so on today's corpus no confirmation could lift any
verdict at all. The sentence described an outcome nothing in the code would produce, in the one
function an implementer would read before wiring a decision to a re-certification — which is the
worst possible place for it, because the reader would have built toward it.

What a confirmation actually changes is that the value is no longer *unreviewed*, and that is
reported by the queue and by the certificate's own assumption line rather than by the overall
verdict. A **correction** is the case that moves numbers.

The fix is a corrected docstring, a spec scenario stating the distinction, and a test pinning it —
because the tempting future "fix" here is to make confirmation upgrade the verdict, which the
build-loop spec classes as an automatic gate failure: weakening assumption-qualification is never a
permitted change.

Writing that test took three attempts, and each failure was the same mistake in a different place.
The first qualified the claim as well as supplying the assumption, so the claim's own flag held the
verdict down and deleting the load-bearing rule changed nothing. The second unqualified the claim
but used an assumption that was *both* load-bearing and queued for review, so the two rules covered
for each other — deleting either one still left the other. Only asserting each rule against an
assumption carrying that property alone pins both. A test of an invariant guarded by several
independent rules has to isolate each of them, or it measures whichever one happens to survive.


## The mutation checker had stopped checking one of its guards, and I did it

`mutation_check.py` is run on a weekly schedule, for a reason it states plainly: the failure it
catches is not introduced by the commit that reveals it, so a run only when somebody remembers is a
run that finds it late. Today's work moved the line one of its anchors names — extracting
`question_fingerprint` out of `_item_id` — and that guard, which holds the rule that one solver
limitation asked by three claims is one item and not three, silently stopped being checked at all.
Running the checker after a day of edits rather than waiting for Monday is what caught it.

The rest of the run is the reassuring half: **113 killed, no survivors**, including all twelve
guards from today added to the list in the same pass. Every one of those had been hand-mutated when
it was written and none was in the file — which is the gap the file exists to close, because a
guard proved once by hand is a guard nothing checks next week. That is the same sentence as the
paragraph above, from the other direction.


## The only boundary this engine implements, and what having a second one measured

The verification queue's second heading lists what waits on this engine rather than on a person.
Its largest entry, under three published certificates, was the spatial solver's single wall: "on a
domain narrow enough for the walls to matter the distance moves with a choice the paper did not
make". True, conditional, and unfalsifiable in place — with one boundary there is nothing to move
the answer *to*.

`diffuse_1d` runs three now: zero-flux, Dirichlet (absorbing, or held at a value), and periodic.
Each is validated against an exact solution rather than against another run of this solver — an
eigenfunction of the Laplacian satisfying that boundary decays as `exp(-Dk²t)` without changing
shape — and against what each does to mass, which needs no grid convention at all: reflect, absorb,
wrap. The default is untouched, so every published certificate still means exactly what it meant.

**What the second wall buys is the number.** Each spatial certificate now states what the choice
costs *that claim*, in the statistic its verdict is drawn from: the judged distance moves by 2e-10
to 2e-06 across the alternatives, against a pass threshold of 1e-01. The assumption stays
load-bearing and stays this engine's limit — a claim still carries no field naming a boundary, so
no wording in any paper reaches this front-end — but a reader no longer has to guess whether the
condition in that sentence holds for the run in front of them.

The first version of the measurement compared a maximum absolute concentration difference against a
tolerance that is a *normalized curve distance*. Both are small numbers and the sentence read
fine; it was a length against a ratio. It reports the change in the judged distance now, which is
the quantity the verdict actually turns on.

And measuring it turned up an accuracy fact this repository had written down nowhere. Halving the
grid cuts the Dirichlet error by four and the zero-flux error by **two**: the mirrored ghost point
imposes a zero gradient half a cell outside the domain, at `x = -dx/2` rather than at `x = 0`, and
that offset is first-order. The interior stencil is second-order either way — which is what the
corroboration record says, and it is true — so wherever a wall influences the answer, this solver's
order of accuracy is set by its boundary and not by its stencil. The three certified profiles keep
their walls more than four standard deviations from the peak, which is why it costs them nothing,
and that is now measured rather than assumed.


## The same measurement, for the ensemble — and it was already being computed

Having done it for the wall, the other three entries under "not waiting on anyone" say the same
kind of thing: the mean judged here is an average of an ensemble Reprolith drew, and "the verdict
moves with the count and the seed". By how much was, again, not stated.

It did not need a new computation. `unresolvable_ensemble_reason` already derives the standard
error of the mean and abstains when it exceeds half the pass threshold — it just only ever *speaks*
when the answer is "too much". A claim it passes says nothing about whether it passed at half the
line or at a fiftieth of it, and those are very different certificates carrying identical wording.

Each judged stochastic claim now states it: 1.53%, 1.26% and 0.42% of the reported value against a
5% pass threshold. The first of those is worth reading twice — the abstention line is half the
threshold, 2.5%, so that certificate resolves its claim with a factor of 1.6 in hand. Nothing about
it was wrong; a reader simply could not see how close it ran, and now can.

On the protocol line, not in the assumption's basis. That lesson cost a commit an hour earlier: the
basis is one fact about this engine, and a per-claim number in it splits one question into several,
which is how a solver limitation with three dependents becomes three limitations with one each.


## A measurement nothing checked the direction of

Adding the day's new guards to `mutation_check.py` found one of them unheld. `boundary_sensitivity`
promises the alternative that moves the judged distance **most**, and no test said so — replacing
that choice with "the alphabetically first" passed the whole suite.

The first replacement was a poor mutation, and finding out why was the interesting part. On these
claims the absorbing wall is *always* the worst alternative, because removing mass changes a
profile more than rearranging it, and "dirichlet" sorts before "periodic" — so the wrong rule and
the right one agree on every reachable input. The mutation that matters is the defect worth
fearing: report the alternative that moves it **least**, which understates what the choice costs.
That is the one direction a number attached to an assumption must never err in, and it is killed
now.

The search for a case where the two rules disagree also turned up a physical identity worth
keeping: for a profile symmetric about the centre of the domain, periodic and zero-flux runs
coincide to floating point (1e-17). What leaves one end under periodicity is exactly what the
mirror reflects back. It is now a test, and it checks the two implementations against each other in
the one case where they must agree.


## A refusal whose reason stopped being true is worse than one with no reason

`ingest_spatial_sbml` refuses a file that states a Dirichlet wall, and said why: "this solver's
boundaries are zero-flux Neumann, and running another kind under them is a different model with no
sign that it happened". Adding the second wall made the first half false and left the refusal
standing on it.

The refusal is still right, and the true reason is a different thing entirely: the solver runs a
Dirichlet wall now, but a `SpatialClaim` carries no field naming one, so nothing conveys what the
file states through to the run. Accept it and the model is evolved under walls it did not ask for —
exactly the substitution the refusal prevents.

Why the wrong reason costs more than none: it tells the next implementer to go and write a
Dirichlet solver, which already exists. The accurate reason names what is actually missing — a
field on the claim — and therefore names the work that would lift the refusal. Three surfaces said
the old thing (the docstring, the raised message, and the self-validation page); all three say the
new one.

The edit landed in `sbml.py`, which is a judge module for the constraint-based class, so eight FBA
certificates, three worked-example renders, the registry and a transcript were regenerated for a
change that moved no number. That is the pin doing its job — it hashes the file, so a comment moves
it, and the safe direction of error is a needless re-run.


## The field the last fix named, and what it does to a verdict

The previous entry ended by saying the accurate reason for a refusal "names the work that would
lift it" — a `SpatialClaim` with no field for a boundary. That field exists now, and the ingester
stops refusing a file that states a Dirichlet wall: the model's wall reaches the run instead of
being silently replaced by this engine's.

The interesting part is not the plumbing. Every spatial certificate is downgraded because the wall
the run used was **Reprolith's choice**, and a claim that names its own wall rests on nothing
Reprolith supplied for it. So it carries no boundary assumption and can reach a clean
`reproduced` — publishing the qualification anyway would overstate the uncertainty, which is the
same defect as understating it with the sign flipped, and this repository has spent more effort on
the understating direction than on this one.

What is still refused is narrower and true: a prescribed **non-zero flux**, which is a term this
scheme does not step at all, and a file asking for two different walls at once, which one uniform
boundary cannot express. Both are refused by name rather than run as if the file had said something
else.

Three reasons in one day for one refusal — "the solver has no other wall", "the claim cannot carry
one", and now "the flux term does not exist" — with only the last one still standing. A refusal is
a claim about the engine, and it goes stale exactly as any other claim does.


## Three guards added, three tests that did not reach them

Adding the boundary-field guards to `mutation_check.py` found three of the four unheld, and every
one was the same mistake: the test exercised the feature without reaching the case that makes the
guard load-bearing.

- The claim that *states* its wall also set `assumption_qualified=False`, so the first half of the
  condition was already false and deleting the second half changed nothing.
- The stated wall in the run test was `no-flux` — the default — so throwing the stated wall away
  produced the same numbers.
- Nothing tested a file asking for two different walls at once.

The second is the one worth keeping. Rewritten with a stated *Dirichlet* wall, it still passed with
the boundary discarded, because the two profiles differed by 1e-3 in concentration and by 0.056 in
the **normalized curve distance the verdict is actually drawn from** — inside a 0.1 pass threshold.
A wrong wall reproduced. The fixture is chosen against the judged statistic now (0.55, comfortably
outside), which is the same units lesson as the boundary measurement itself, arriving from the
other direction: a difference that looks large in concentration can be nothing to the verdict.

Fixing the first also found a real defect. Setting the assessment's `assumption_qualified` and the
assumption's existence in two places let them disagree: a claim that stated its wall produced a
certificate carrying **no assumptions** and still reporting `partially-reproduced` — a qualification
nothing on it named. One expression governs both now, because they are one fact.


## The class could measure a decay length and could not certify one

The spatial class had exactly one claim type: a whole reported concentration profile. A paper
almost never prints one as numbers, so reaching a profile claim needs a curator's figure
digitization — the route this corpus is blocked on and has been measured out of.

Meanwhile the module has run morphogen gradients and fitted their decay lengths since the class
landed, validated against `λ = √(D/k)` in its own tests, and none of that was reachable by a
certificate. A decay length is the reportable quantity of a developmental-biology gradient paper
and it is a **scalar in the text** — reachable by the table and prose extraction that already
works. The gap was a claim type joining machinery that already existed to a judge that already
existed.

`GradientClaim` closes it. Three things it does that are the class's existing discipline applied to
a new shape:

- **Everything the number turns on is recorded**, including the fitting window. That window is a
  judgement — too near the source the profile is not yet exponential, too near the far wall the
  zero-flux condition flattens it — so it belongs to the claim, is stated on the certificate, and a
  badly chosen one produces a stated miss rather than a quiet one.
- **It carries no boundary assumption.** A fixed source at one end against a zero-flux far field is
  what a morphogen gradient *is*, not a wall this engine chose in the absence of one. Qualifying it
  would overstate the uncertainty.
- **The continuum length sits beside the judged one.** `√(D/k)` is what the equation says; the
  certificate judges what the discretized run produced, and a reader comparing them sees the
  discretization's cost without running anything.

Two of the tests were written against a premise that turned out to be wrong, which is worth
recording because both premises sounded right. The far tail of a real gradient does **not** stop
decaying — the zero-flux wall flattens it without reversing it — so a window there yields an honest
miss, not an abstention; the abstention needs a genuinely rising profile. And one mutation I wrote
to check the qualification was *equivalent code*: it added gradients to the qualified list after the
assumption tuple had already been built, so it could not fail. A mutation that cannot change
behaviour measures nothing, which is the third time today that lesson has come round.


## A gate that reported its result and did not gate on it

Worth recording against myself. The shell chain used all day was

    ... pytest > log; echo "FULL:$?"; ... pytest > log; echo "CORE:$?"; git commit ... && git push

and `echo` always succeeds, so `$?` was consumed into a *message* and the commit ran whatever the
suites returned. It went unnoticed for as long as the suites passed. The one time they did not —
both hit their 580s `timeout` at once, having been set racing against each other for the same
cores — a commit was pushed on the strength of two lines of text saying `124`.

The change was documentation and CI passed it independently, so nothing wrong reached `main`. The
defect is the process, and it is the shape this repository names most often: a check that reports
rather than enforces. The engine refuses to publish a verdict its evidence does not support, and
the loop publishing that engine was running on a status line.

Fixed by putting the exit status in the condition rather than in a string, and by not running two
full suites at once — the timeout that exposed it was contention, not a failure, which is its own
small lesson about what a wall-clock budget measures.

**And the fix had the same defect.** Piping pytest through `tail` and reading `${PIPESTATUS[0]}`
captures nothing in zsh, which uses `pipestatus`; the status line came out as a bare `EXIT:` with no
number, and an empty string is not obviously wrong at a glance. The lesson is not about shells. A
status that can be *absent* and still look like a status is the same defect as a status that always
reads success — twice in one evening, in the code checking the code. The way to know an exit code
is to branch on it, not to print it: `pytest > log; echo "EXIT:$?"` with no pipe, and read the
number.


## The second spatial scalar, and two more premises that sounded right

`FrontSpeedClaim` certifies a reported invasion front speed — the Fisher-KPP asymptotic
`c = 2√(rD)` that ecology and epidemic-wave papers print in their text. Same argument as the decay
length: it is a number, not a picture, so it is reachable without figure digitization.

It has a subtlety the gradient does not, and the subtlety is the interesting part. **A KPP front
approaches its asymptotic speed only logarithmically**, so a finite-time measurement sits low and
the class-default 5% can fail a *correct* reproduction. Measured on this system: 9.47% low over
10-unit windows, 5.78% over 25, 4.72% over 50, 4.23% over 100. So the default misses a right answer
at the short runs and passes it at the long ones — which is precisely why a wider tolerance has to
be a stated override with its reason, not a number nudged upward.

Rather than only widening it, the claim measures its own convergence: it takes a third reading one
window further on and reports how much the speed is still changing. On the long run that is 0.21%,
so a reader can see the front has essentially settled and the residual 4.23% is the known
logarithmic bias rather than an unconverged measurement. Those are different situations that
looked identical.

Two premises I wrote and had to correct by measuring:

- "The class default would fail this" — not for the configuration I first chose, where the error is
  4.23% against a 5% default. It fails at shorter runs. The test says which, with the numbers.
- "A front that reaches the wall abstains for reaching the wall" — it does not. A KPP front that
  runs out of domain **saturates** it, so nothing descends through the level and the reading looks
  exactly like a profile that never had a front. The guard I wrote was unreachable and the
  abstention a reader would actually get named the wrong cause: "there is no edge to follow", for a
  front that formed perfectly well and hit a wall. The two are named apart now, which is worth more
  than the guard was.


## Both halves of a two-sided record, and neither could see the other

`reprolith verification-issue` has written the GitHub issue for a queue item since the morning of
2026-09-06, and from the moment a person filed one, the two sides of that record drifted with
nothing able to look at both. The drift is not symmetric, which is why it stayed invisible:

- The queue is **derived** from the standing certificates on every call and stored nowhere — the
  property that keeps it from going stale. Its consequence is that an item vanishes the instant its
  certificates are superseded, and the issue filed from it goes on asking a question no published
  result rests on any more.
- The issue is **somebody else's record**. It can be closed without an answer, relabelled, filed
  twice, or never opened at all, and no file in this repository changes when any of that happens.

`reprolith issue-reconcile <issues.json>` reads what `gh issue list --json
number,title,state,labels,body` prints and reports where the two disagree: an issue closed while
its question is still pending, one still asking a question nothing rests on, one that lost the
label its item carries today, two asking the same question, an issue filed for a limit of this
engine that no expert answer closes, and any pending item nobody has filed at all. It touches no
network — the fetch is a `gh` call a person or a workflow makes.

Three decisions in it are the ones worth writing down.

**It matches on the question fingerprint, not on the title or the item id.** Those are both
editable, and an author-named item id (`verify:time-unit-of-the-Zake2021-deposits`) can keep its
name while its wording, basis and alternatives all change — the same reason the decision record
carries a fingerprint. An issue asking the old wording has diverged; it has not stayed attached.

**It is keyed on the label *or* the fingerprint.** Keying on the label alone would let a relabelled
issue — one of the drifts this exists to report — disappear from the report by having drifted. That
is the recurring shape in this repository's own findings: a check whose population is defined by
the thing it is checking for.

**It reconciles and does not resolve.** Nothing closes an issue, reopens one, or edits the queue. A
divergence is a question about which side is wrong, and both sides are somebody's record.

One defect the work found in itself: the first version matched the first 64-hex token in the body,
and a certificate digest is the same shape. An issue quoting one above the question — a maintainer's
edit, a comment — would have been matched on the digest and reported as asking a question nothing
rests on. It takes every token now and prefers the one that is a live question.


## What a repository owes a re-run, asked rather than remembered

Two facts about the published set were true, checkable, and reachable only by somebody who already
knew to look for them.

**An expert's correction changes a value that standing certificates rest on.** The
`verification-queue` spec asks that a correction "triggers re-verification of every dependent
entry"; `reverify_dependents` performs the re-issue and a person has to call it. Nothing was
missing there — re-running a class means its models, its scripts and its solver, and a decision
file carries none of them. What was missing is the question that comes before the call: *which*
standing certificates the correction reaches.

**The judging code moves.** A certificate names the revision of the code that produced its numbers,
and one naming an older revision states a number the current code would not produce.
`tests/test_pins.py` holds the committed corpus to exactly this — which is the corpus, not the
mechanism. A reader running against their own `--data-dir` had no way to ask the same question.

`reprolith recertification-due` (MCP: `recertification_due`) answers both, and re-runs nothing.
Three distinctions are what make it a report rather than a list:

- **A confirmation owes nothing.** The value is still one Reprolith chose, the numbers do not move,
  and the qualification stands either way — so a confirmation is counted and not listed. Listing it
  would present an answer as a re-certification, which is the overstatement this whole surface
  exists to avoid.
- **A rejection owes a re-run it cannot have.** It supplies no replacement value, so its dependents
  are reported as blocked rather than due; asking for a re-run with nothing to re-run against is
  worse than saying so.
- **A class the report cannot name is unchecked, not passed.** The read surface spells the
  constraint-based class `constraint-based` and the judge map spells it `constraint_based`. A label
  falling through there would take a whole class out of the freshness check while the report still
  read as complete — the recurring shape in these notes, a check whose population is defined by
  what it is checking for. The two vocabularies are now held against each other by a test rather
  than by a spelling.

On the shipped repository the answer is that nothing owes a re-run, which is the same fact the pin
test asserts — now available to a reader instead of only to CI.


## The third spatial scalar, and the note that said it could not exist

`PatternClaim` certifies a reported **Turing pattern wavelength** — stripe, spot and digit spacing,
the numbers morphogenesis papers print in their text. Same argument as the decay length and the
front speed: a number rather than a picture, so it is reachable without figure digitization.

The interesting part is that this class's own source carried a note saying why there was no such
claim, and the note was half right. Its obstacle was real: every input a number turns on is recorded
on the certificate so the number can be re-derived from it, and a two-species reaction has no
canonical form — Schnakenberg, the Brusselator and Gierer-Meinhardt are different functions of
`(u, v)`, and a claim carrying a callable documents nothing. Its conclusion was wrong. **Naming the
family is the resolution**: `TURING_KINETICS` holds the three with their rate laws, steady states
and reaction Jacobians, a claim names one and states its two parameters, and a family this class
does not implement is refused by name rather than approximated by a neighbouring one.
`schnakenberg(a=0.1, b=0.9)` is as complete a statement of what was run as a Fisher-KPP front's
logistic growth.

Three measurements decided the rest of the design, and each one changed what I had planned to write.

**The selected mode moves while the pattern is still growing.** On the self-validation
configuration the dominant mode is 22 at t=3, 21 at t=6, and 20 from t=9 on, as the linear growth
phase gives way to a saturated pattern. A wavelength read at an arbitrary step count is the pattern
still forming, and a claim read at t=3 would have published 14.5 for a model that selects 16.0. So
the claim states a confirming window and abstains when the dominant mode changes across it. Unlike
the front speed's residual, this is not a drift to report beside the number: the mode is discrete,
so a change is a jump of a whole measurable step.

**The nonlinear selection is not the linear prediction.** Linear stability picks m=21 on that
configuration; the saturated pattern selects m=20. Those wavelengths are 15.24 and 16.0 — five
percent apart, which is the entire class-default tolerance. So the certificate judges what the run
produced and reports the prediction beside it. Certifying the closed form would have published
15.24 for a model that produces 16.0, and it would have looked like agreement.

**A wavelength is quantized, and a short domain cannot resolve a claim however precisely it
agrees.** The measurable values are `2L/m`, so their spacing near mode `m` is `1/(m+1)`: on a
domain holding five wavelengths the neighbours are 17% apart while a pass is 5%, and a pass and a
fail are the same measurement. The claim reports its own domain's resolution on every certificate
and abstains when it is coarser than the width it would be judged at. Resolving to 5% takes a
domain holding twenty wavelengths, which is why the self-validation domain is four times longer
than the pattern it measures needs. This is the pattern analogue of the grid-establishment check
the PK/PD class already runs.

One more thing it has to say and cannot measure: the admissible modes are `cos(m·pi·x/L)` **because
the domain is zero-flux**, so the wall does not merely shift this number — it decides which numbers
are measurable at all. Every pattern claim therefore carries a load-bearing assumption for it. The
profile claims' wall reports what it costs by re-running under the alternatives; this one cannot,
because the two-species solver implements one wall, and the assumption says so rather than implying
a measurement nobody made.


## A pattern's wall does not bend the answer — it decides which answers exist

The wavelength claim shipped with a load-bearing boundary assumption it could not measure the cost
of: the two-species solver ran one wall, so "the modes are cos(m·pi·x/L) because the domain is
zero-flux" could only be asserted. The module's own note beside `BOUNDARIES` had predicted this
exactly — "periodic walls are the conventional choice for a Turing simulation, so it is worth doing
when something judges one". Something judged one.

`react_diffuse_2species` runs zero-flux and periodic now, and `PatternClaim` carries the wall its
source states, so a claim that names one is run under it and rests on nothing this engine chose.
Three things had to change with the wall, and each is a place where a single-wall implementation
had quietly hard-coded a convention:

- **The grid.** A periodic grid excludes the far endpoint — `x=0` and `x=L` are one point — so the
  same `dx` over the same `L` is one point fewer. Comparing at equal point counts would compare two
  different discretizations and report the difference as the wall's doing.
- **The basis, and therefore the measurable set.** Zero flux admits `cos(m·pi·x/L)` and periodicity
  `cos(2·pi·m·x/L)`, so the wavelengths are `2L/m` against `L/m`: the same length holds half as
  many measurable values under periodicity.
- **The phase.** A periodic domain is translation-invariant, so a pattern is as likely to sit in
  sine as in cosine. Projecting onto the cosine alone would report a strong pattern as absent
  whenever it had drifted a quarter wavelength — which, with no walls to pin it, it will. The
  amplitude there is the magnitude of both projections.

What the measurement then says is more interesting than a number. On the self-validation domain the
zero-flux run selects mode 20 and resolves to 4.76%; the same grid under periodicity admits only
`L/m`, so its best possible resolution is 8.33% and it **measures nothing at all**. The certificate
says that, in those words. An assumption whose alternative cannot even be evaluated at this length
is a stronger statement about the choice than "it moves the answer by x%", and it is the honest one.


## The update scheme was a gap on the way in and nothing on the way out

The logical class has called an unstated update scheme load-bearing since it was written: the
dossier records one as a first-class element, `validate_logical` refuses a dossier that records an
unstated scheme as anything but a load-bearing gap, and the spec says why — synchronous and
asynchronous updating give different cyclic attractors. Every one of those is a check on the way
**in**. On the way out:

- a `LogicalClaim` had no scheme field, so a *stated* scheme could not reach the run;
- `certify_logical` judged fixed points only, and `judge_attractor_set` — the class's answer to a
  reported attractor set, and the one place the scheme changes an answer — was reachable from tests
  and from nothing else. The milestone script re-implemented the comparison rather than calling it;
- no certificate carried an assumption for the scheme, however load-bearing the dossier said it
  was;
- and `solver_pin(scheme=...)` took a scheme from the caller with nothing making it agree with what
  was computed, so a certificate could announce asynchronous updating over a synchronous
  enumeration — two accounts of one number with the stronger one false, which is a defect this
  repository has found in its own output before.

All four are closed. A claim carries its scheme and its reported attractor set; the pin is refused
if it names the other scheme, and refused outright for claims judged under two; and an unstated
scheme earns a load-bearing assumption **only where it could change the verdict**, which is
computed rather than assumed.

That last measurement is exact, which no other sensitivity in this package is: attractors are
enumerated, so "the two schemes agree" is a proof rather than a bound. It also produced the round's
one real defect, and the shape is worth keeping. The first version compared **attractor sets** for
every claim — so on the toggle switch, whose spurious synchronous 2-cycle is the textbook example
of scheme dependence, it qualified a *steady-state* verdict that the 2-cycle cannot touch. A fixed
point is a fixed point under either scheme: a state whose synchronous successor is itself has no
unstable node to flip. The comparison is now of the quantity the claim was judged on, and a
fixed-point claim needs no run at all to answer it. Left as written, it would have downgraded every
fixed-point certificate this class publishes.

One difference from the spatial wall is worth stating, because the verification queue ranks on it:
a scheme is something a paper can state, so this assumption is `author_can_close=True`. The wall is
a limit of the solver and is not.


## Two scalars in the milestone, and the summary that could not see them

The spatial class advertises three scalars a paper prints as numbers — a decay length, a front
speed, a pattern wavelength — as the results reachable without a curator digitizing a figure. Its
blind evidence covered profiles alone. The milestone carries a **decay length** and a **front
speed** now, judged against `λ = √(D/k)` and `c = 2√(rD)`, and scores 5/5.

Two of those entries are worth more than the count. They are the first spatial certificates that
read a clean `reproduced`: a gradient's walls are the model — a fixed source at one end, a zero-flux
far field — rather than a choice this engine made in the absence of one, so nothing qualifies them.
A class whose every published certificate says `partially-reproduced` invites the reading that the
qualification is a property of the class rather than of what its claims state, and these are the
counter-example. A run that started qualifying them would show up as a disagreement.

The **wavelength** is deliberately not among them, and the reason is the finding underneath the
claim: linear stability predicts the fastest-growing mode and the saturated nonlinear pattern
selects a different one. There is no independent closed form for the quantity the certificate
judges, so a blind entry would either score the class against the wrong number or check the solver
against itself.

Publishing them turned up a defect in a surface that had been right for as long as nothing tested
it. `corroboration_summary` is a function of the corroboration **records**, so it could only ever
count what had one: the spatial class went to five certificates and three records, and the terminal,
the agent surface and the public page all went on reading "spatial: 3 model(s) — all
engine-independent" with nothing saying that two of its five were never re-run at all. The
`unchecked` list catches a class with *no* second engine; there was no half-open case until now.
The summary takes the standing certificate count per class now and reports the shortfall — by
accession, since a record key is `accession:claim_id` where a class re-runs each claim, and
counting keys would have read four claims of one paper as four corroborated papers.

And the README's certificate count moved from thirty-three to thirty-five, which found a third
thing: the guard pinning that sentence searched for the *word*, and "thirty-three" appears twice in
this README — once for the certificates and once for a paper's thirty-three published numbers. It
was reading whichever sentence its own dictionary order reached first. It anchors on
"<count> published certificates" now. A quote that is not unique is a guard pointed at the wrong
text, which is the third time that shape has been found here.


## The second engine disagreed, and the reason we had published was the wrong one

Closing the corroboration gap the two spatial scalars published — `corroborate_profile` re-solves a
profile, and a decay length is read *off* a run rather than being one — turned up the most
substantive finding of the day.

The decay length agrees to better than 1e-10, which is expected and uninteresting: a steady state
is the same fixed point for both integrators, so that comparison is not a statement about time
stepping at all.

The **front speed does not agree**. Over the same window, on the same grid, this package's
fixed-step explicit stepper measures 1.9154 and scipy's LSODA measures 2.0100 — 4.7% apart, against
a 2% criterion. The record is published as a disagreement.

And it falsifies a rationale this project wrote down the same day. The front claim's 10% tolerance
was justified by the KPP front's *logarithmic* approach to its asymptotic speed, which is a real
property of the model and, it turns out, the smaller term. Refining the time step at a fixed window
gives 1.9154 at a diffusion number of 0.2, 1.9617 at 0.1 and 1.9856 at 0.05: halving `dt` halves
the deficit, which is first-order convergence in time — forward Euler's own error, not the front's
asymptotics. LSODA, integrating the same semi-discrete system essentially exactly in time, sits at
2.0100, slightly *above* the continuum `2√(rD)`, which is the lattice front rather than the
continuum one.

So the tolerance stays at 10% and its stated reason changed, in the claim's docstring, the
milestone's rationale, the tests and this page. The lesson is one this repository keeps relearning
in new places: **a rationale is a measurement, not an explanation that sounds right.** The
logarithmic story was plausible, cited a real property of the model, and was wrong about which term
dominated — and nothing would have caught it except asking a second implementation, which is
precisely what corroboration is for. It is the first time in this project that a cross-engine
comparison has changed something other than a confidence.

Three committed checks had to change to let the record exist, and each was the same shape: they
asserted that *every* corroboration row was a pass, which was true of the repository and not of the
software. A contract admitting only agreements makes publishing a disagreement impossible, which is
the opposite of what a corroboration surface is for. They check the two directions now — a passing
row is inside its criterion, a row marked as a disagreement is outside it — and the one
disagreement is named rather than skipped by a predicate, so a second one fails until somebody says
so.


## What survives a different integrator, and what does not

The wavelength claim went through the same second engine that had just disagreed about the front
speed, and it came back **exactly** equal: both engines select mode 20 on the Schnakenberg
configuration, so the wavelength is 16.0 either way.

The contrast is the finding, and it is a fact about the two quantities rather than about the
solvers. A front speed is a *rate* read from a moving feature: the time discretization moves the
feature, and the two engines differ by 4.7%. A wavelength is a *selected mode* — which perturbation
grows fastest, and how the nonlinearity saturates it — so it is discrete and structurally stable:
either a different integrator selects the same mode or it selects another one, with nothing in
between. It selected the same one, under both walls.

So the comparison is published as an **exact match** rather than as a distance of zero, following
this package's own rule for the discrete classes: "engine-independent to 0e+00" reads as six orders
better than the curve classes when it is a different kind of statement entirely.

What this does not do is give the wavelength claim a blind milestone entry. Both sides take the
same second-order central differences on the same grid, so LSODA is a second *integrator* and not
a second ground truth — the milestone script says so where a reader would look for the missing
entry.


## A rationale, turned into a number on every certificate

The correction two entries above left the front claim in a state this project does not accept
anywhere else: the reason for its tolerance was right, measured once, and written in a docstring.
Every front certificate now carries the measurement instead. Beside the drift it already reported —
how much the speed is still changing over the next identical window — it reports how much the speed
moves when the time step is **halved**.

On the milestone configuration those two numbers are 0.21% and 2.42%, against a total deficit of
4.23%. A reader with only the first would conclude the run had converged and attribute the whole
deficit to the front's asymptotics, which is exactly the mistake this project made. With both, the
split is read rather than believed.

And once the number exists, it decides something. A speed the step moves further than the
measurement sits from the line it would be judged at abstains, exactly as the PK/PD class abstains
on a grid-dependent metric its sampling could carry across a line. The four cases together say
something sharper than "the class default is too tight for this claim":

| run | tolerance | error | nearest line | verdict |
| --- | --- | --- | --- | --- |
| 10-unit windows | class default 5% | 9.5% | 5.5% away | `partial` — a correct model, missed |
| 10-unit windows | 10% override | 9.5% | 0.5% away | abstains: the step decides it |
| 100-unit windows | class default 5% | 4.2% | 0.8% away | abstains: the step decides it |
| 100-unit windows | 10% override | 4.2% | 5.8% away | `reproduced`, and it is the model's |

So the override is not a wider line, it is **the line far enough away that the discretization
cannot decide it** — which is a reason a reviewer can check rather than a number somebody chose.

It costs one extra measurement at half the step, and the coarse speed is passed in rather than
re-measured — the judge is holding it, and recomputing would re-run two full windows to arrive at a
number already in hand. Where the halved run cannot be read at all — a front that runs into the
wall has no speed at either step — the certificate says the cost is not measured rather than
reporting a zero, which would say the stepper costs nothing.


## A flag that outlived the sentence under it

`Assumption.author_can_close` decides which half of the verification queue a question lands in:
what an expert can settle, and what only this engine's development can. The spatial boundary
assumption carried `False`, on honest grounds — a claim carried no field naming a boundary, so no
wording in any paper could reach the run.

`SpatialClaim.boundary` closed that, and the flag stayed `False`. So "which wall did this paper
use?" — a question a curator can now act on, by stating the wall on the claim and re-certifying
without the assumption at all — sat under **not waiting on anyone**, which is the one distinction
that surface exists to make. The comment beside the flag still said "a claim carries no field
naming a boundary", which is how it survived: the sentence and the flag were both wrong together,
so neither contradicted the other.

Both spatial walls are `author_can_close=True` now, and the queue moved from three questions for an
expert and four engine limits to four and three. What an answer still *cannot* buy is named in the
basis rather than hidden by the flag: an unbounded domain is not implemented for a profile, and a
Dirichlet wall is not implemented for two species, so those are the answers this cannot act on.

The prose that stated the split moved with it — and one of those sentences is now written to *not*
state a count, because it had already gone stale twice. The surfaces report the split; the
documents say that both halves exist and that the line between them moves as the engine does.


## A number that was computed, used once, and thrown away

`_metric_is_established` runs every AUC and every time-to-peak at twice the sample count, so the
PK/PD class knows exactly what its grid costs each of those numbers. It quoted that measurement in
one place: the abstention, when the grid was about to decide a verdict. On the passing side it was
discarded — so a reader of a *published* AUC could not tell a grid that was six figures converged
from one that had just cleared the check, with the answer already paid for.

It is on the protocol line now, against the width the claim is judged at. Across the committed
PK/PD corpus that is 95 measurements: nine exactly zero, most between 1e-07% and 1e-05%, and a
handful between 0.2% and 1.6% — all against a 5% pass width. A peak height carries no such clause,
because it is read off the trajectory rather than summed over it and the question does not arise;
that absence means "not this metric's property", not "unmeasured".

Three significant figures rather than two decimal places, and the reason is the corpus: 76 of the
95 move by less than a hundredth of a percent, so `{:.2%}` printed three quarters of the evidence
as `0.00%`.

The mutation checker caught the first version of the test for it. That test read the *committed*
certificates, which carry the clause whatever the code does — so removing the guard left every
assertion passing. **A test that reads the artifacts does not guard the code that writes them.**
The check certifies a claim live now, and the mutation dies.


## One badge, stale, and thirty-four that did not exist

`render_badge` has been in this package for a long time, with tests, and exactly one `.svg` was
committed beside a certificate. Nothing produced it. And it had gone stale in the direction that
matters: it read `partially-reproduced` where its own certificate now says `partially-reproduced
(gaps)` — a published artifact understating its own verdict, in the one form designed to be
embedded somewhere nobody will look at the certificate behind it.

The registry build writes one beside every certificate now, from that certificate's content, and a
test holds each to being exactly what `render_badge` returns for its sibling — plus the other
direction, that no badge outlives the certificate it describes. Written from the registry builder
rather than from the six milestone scripts, because that is the one place that walks every
published certificate, and six copies of "write the badge" is how five of them end up not having
it. Which is the state this found.


## The fingerprint the field asks for, computed since the class was written and never published

FROG — flux optimum, reaction variability, objective, gene and reaction deletion — is the
constraint-based field's own portable reproducibility artifact, and this class's spec asks it to
generate one and to make a verdict the comparison of two where a second is available.
`frog_fingerprint` has done the first since the class was written. Nothing published one, nothing
compared one, and no committed artifact held one: the whole requirement rested on unit tests.

A second implementation *is* available, and it is the one already used for this class's objective
corroboration. COBRApy computes every FROG component from a different reader and a different LP
backend. Across all 423 components of the reference model — the objective, both variability bounds
and the deletion objective for each of 95 reactions, and the deletion objective for each of 137
genes — the two agree to **3.4e-12 of the objective value**. That record is published beside the
certificates.

Three things had to be got right, and two of them are mistakes this repository has made before.

**The denominator.** The worst component is `R_MALS`'s upper variability bound, where one side says
5.6e-14 and the other 3.0e-12. Measured against each component's own magnitude that is a relative
difference of 3e-03 — a headline number produced entirely by dividing one zero by another. Measured
against the model's own scale it is 3.4e-12. The same trap, in a new place.

**The identifiers.** COBRApy strips the SBML `R_`/`G_` prefixes this package keeps. Aligning the
two fingerprints without knowing that reports *every* reaction as "present in only one fingerprint"
— a naming convention read as a structural disagreement about the model. Ids that genuinely appear
in only one side are still refused rather than compared on the part that lines up, because that
would publish a fingerprint match for two different models.

**The verdict rule, which found the fourth thing.** The first version of this comparison decided
agreement itself, beside `compare_frog` — two implementations of one rule, the shape this project
has caught itself in more than once. Handing COBRApy's side to `compare_frog` as a fingerprint
under these identifiers immediately reported four disagreements the hand-rolled version had called
perfect: **COBRApy returns NaN with an infeasible status where this package returns 0.0** for a
knockout that leaves no feasible flux distribution, and `abs(a - b)` on a NaN is a NaN, which never
becomes the worst difference. So four of the 423 components were not compared at all while the
record said they agreed — a floor that cannot see what it never counted, in code an hour old. The
convention is translated explicitly now and counted in the published record, and a NaN whose status
is *not* infeasible raises rather than being read as zero growth.

**The scope, with its cost measured.** It is published for the reference model only: a fingerprint
is a couple of LPs per reaction plus one per gene, which is 0.8s on this 95-reaction model and 145s
on the 1226-reaction iEK1008, so the genome-scale set would put half an hour on a script that must
be re-run after any change to the solver, the oracle or the verdict rule. What is published is what
a reader can check quickly; what the rest would cost is a measurement rather than a silence.


## The first-passage claim, and two guards that caught it on the way in

`time_to_extinction` has been in this package with its censoring semantics carefully worked out —
a trajectory that reaches its cap returns infinity rather than the cap, because returning `t` made
a censored run indistinguishable from a first passage and a cap silently became the answer. No
claim type could certify one. So the quantity population-dynamics and resistance papers report —
how long a small population, or a drug-resistant clone, survives — was implemented and unreachable,
the same shape as the Turing wavelength and `judge_attractor_set` before it.

`ExtinctionTimeClaim` certifies it, against closed-form ground truth that needs no external tool: a
pure death process leaves the mean first passage to zero at `H(n₀)/k`. The milestone is 4/4 now,
and the new entry reproduces to 1.6% with the ensemble's own noise measured at 1.2%.

It is the one claim in this class that refuses to average. An ensemble in which any trajectory
reached the cap without going extinct abstains, because a mean over the runs that finished is the
mean of a *conditioned* sample — short by an amount the sample itself cannot bound. That is the
verdict-level counterpart of the infinity the sampler already returned, and without it the same
defect would have come back one layer up.

Two of this repository's own guards caught the change as it landed, which is the part worth
recording:

- The **loop-note audit** refused a citation quote that had stopped being unique. A note evidencing
  the finite-ensemble-sampling failure mode quoted a line that my new judge duplicated, and the
  audit's rule — a quote matching more than one line is satisfied by a line it does not cite — fired
  immediately. It is the same rule added to the mutation checker this morning, in the place it was
  invented.
- The **corroboration shortfall** rendering went live again, by a different route than the one it
  was written for. libRoadRunner's Gillespie gives a mean at a time, not a first passage, so this
  entry has no second engine and the surface reports "1 of 4 standing certificates in this class
  have no second engine behind them" rather than three corroborated out of four reading as a sweep.


## The basin nobody could claim, and the ambiguity that turned out to be real

`BooleanNetwork.basin_sizes` has answered "how much of the state space reaches this attractor" since
the logical class was written. It is checked against an independent count over ~1,800 random
networks, and it is the number these papers argue robustness with — Li et al. 2004's yeast
cell-cycle network reaches its G1 steady state from 1764 of 2048 initial states, which is the result
that paper is remembered for. No claim type could reach it: the fourth thing in this repository
found implemented and unreachable, after the Turing wavelength, `judge_attractor_set`, and
`time_to_extinction`.

`ReportedBasin` and `judge_basin_size` certify it. Four decisions, and two of them are things this
repository has been wrong about before:

**A count is judged exactly and a share is judged in a band.** A basin is a number of states in a
finite space; there is no numerical error for a tolerance to absorb, and a 5% band on the toggle
switch would pass a network that reaches its attractor from one state instead of two. A printed
*percentage* is a rounded number, so that form is judged by relative error — and a tolerance handed
to the count form is refused rather than ignored.

**The denominator is on the protocol line, and the measurement says why.** CANA's 12-node variant of
the yeast network adds `CellSize` as a free self-loop input, which doubles the state space without
moving anything: the G1 basin is 1764 states in *both* networks, and 86% of the paper's space
against 43% of CANA's. So a count survives a change of whole and a fraction does not, and a paper
that fixed its inputs before counting reports a share of a smaller space. Without the denominator
beside the verdict, two percentages taken of different wholes read as comparable — the same shape as
the FROG denominator and the unit inversion before it.

**An asynchronous claim abstains; an absent attractor does not.** Under asynchronous updating a
state has one successor per unstable node, so it can reach several attractors and the basins overlap
rather than partitioning anything: the synchronous count exists and answers a different question.
But a reported attractor this network does not *have* is not an abstention — no state flows to an
attractor that is not there, so the basin is zero and the claim fails. That is the strongest
non-reproduction this class can find, and filing it as "could not be judged" would hide it behind
the weakest verdict available.

**The unstated-scheme question was measured, and the answer was not the convenient one.** A basin
claim carries no attractor set, and `scheme_sensitivity`'s existing shortcut reads "no attractor set,
so this is judged on a fixed point, so the schemes provably agree" — which would have waved every
basin claim through under a proof about a quantity it is not. The honest counterpart of a basin
under asynchronous updating is *reachability*: from how many states the attractor can be reached at
all. So both are computed. On Li's network they differ — 1764 states flow to G1 synchronously and
1960 can reach it asynchronously — so an unstated scheme there is a real ambiguity that moves the
number, not a formality, and the certificate says so with both counts. Where they agree, no
assumption is minted, because the reading provably cannot move the verdict. The reachability walk
holds the async state graph's edges rather than one successor per state, so it carries its own,
lower ceiling and reports being out of reach rather than reading as agreement.

Re-reading that diff found the same shape one layer down. A reported attractor this network does
not have makes the synchronous basin zero, and the sensitivity was about to mint a load-bearing
assumption whose basis read "this run counted the 0 states whose trajectory ends in this attractor"
— blaming the scheme for a failure it may have nothing to do with. Whether it does is computable:
an attractor absent under synchronous updating can exist under asynchronous updating, and where it
does the reading genuinely may be the disagreement. Both cases are separated now, and only one of
them qualifies a verdict.

**And then the certificate, which needed no derivation after all.** The first plan for publishing
one was to restrict CANA's 12-node variant to the paper's eleven nodes by pinning its free
`CellSize` input off — a reconstruction that is load-bearing, and measurably so: pinned *on*
instead, the same network has four attractors with basins 1869/79/73/27 and not one of the paper's
seven numbers appears. That would have bought a published basin at the price of an assumption and an
explained blind disagreement.

It was unnecessary. `CellSize` is a self-loop, so no update crosses between the two halves of the
12-node state space — which makes the paper's 2¹¹ space a *closed half* of CANA's 2¹², and every
basin inside it the same **count** here as there. The milestone verifies that closure over all 4096
states rather than arguing it from the rule text, and then certifies the paper's seven basins on the
committed rules with nothing assumed. All seven reproduce exactly, and the logical milestone is
10/10 with one entry — the first in that class — whose reference value is a paper's rather than a
tool's.

It is also the cleanest demonstration of why this claim type judges counts and shares differently:
the same G1 basin is 86% of the paper's space and 43% of CANA's, so a *fraction* claim could not
have been carried across that difference at all. The distinction was written into the judge before
anything needed it, and the first real entry needed it immediately.


## The noise a stochastic model exists to describe, and the error bar it needed

`fano_factor` and `coefficient_of_variation` have been in this package since the class was written,
exported, and checked against the Poisson laws — Fano = 1, CV = 1/√mean. No claim could carry one.
So the quantity a stochastic model is *for* was implemented and unreachable, the fifth thing found
in that state here after the Turing wavelength, `judge_attractor_set`, `time_to_extinction` and
`basin_sizes`. `NoiseClaim` certifies both, and the milestone publishes them against those closed
forms.

**The error bar is the part that could not be borrowed.** Every abstention in this class rests on
comparing the ensemble's own noise to the pass threshold, and the noise of a *mean* is
`sqrt(variance/n)`. A Fano factor is a ratio of moments and does not have that sampling error; the
closed forms that do exist assume a distribution, which is the very thing the claim is about. So it
is resampled — leave-one-out, the statistic recomputed on each subsample — and **not** bootstrapped,
because a bootstrap draws random numbers and this class's whole contract is that a verdict is a
deterministic function of one pinned seed. An error bar that moved on its own would put a second,
unpinned sampler inside the number that decides whether to abstain.

Three checks that it is the right number, not merely a number: it matches `sqrt(2/n)`, the Poisson
theory, to two decimal places; it matches the actual spread of the statistic across twelve
independently seeded ensembles; and libRoadRunner's Gillespie, corroborating the same network,
lands 0.4 combined standard errors away.

**What it then said is worth publishing on its own.** At the 400 trajectories this class certifies
*means* at, a Fano factor's standard error is 7.2% of its value against a 5% pass threshold — the
regime where a correct model routinely misses and a wrong one routinely passes — so the claim
abstains. Resolving it takes 4,000, which the milestone entry uses and whose 2.3% its certificate
prints. A noise statistic costs roughly ten times the ensemble its mean does, and that is now a
measured sentence rather than an intuition.

Two renderings had to stop naming a quantity they were no longer only about, and both are the same
old shape. The shared sampling assumption said "a finite ensemble's **mean** differs from the
model's true mean", which would have qualified a Fano-factor verdict with a sentence about a mean —
generalized to "estimate", so the one question stays one verification-queue item. And the cross-
engine line said "ensemble **means** differ by … resolving a bias above 6.5% **of the mean**", which
is arithmetic that applies unchanged to a Fano factor and wording that does not: the subject is
carried on the record now, and a class comparing two kinds of sampled quantity says "each quantity
compared" rather than picking one of them to name.


## The set a genome-scale paper validates against, computed for years and never certified

`gene_essentiality` and `reaction_essentiality` are cross-validated element-for-element against
COBRApy, and their answers for *E. coli* core — seven genes, eighteen reactions — have been
committed reference data for as long as this class has existed. `certify_constraint_based` judged
**objective values and nothing else**, so the second-most-reported constraint-based result, and the
one a genome-scale paper validates against experimental knockout data, was reachable from tests
alone. That is the sixth quantity found implemented-and-unreachable here.

`ReportedEssentialSet` and `judge_essentiality` close it, and the milestone's *E. coli* core
certificate now carries all three claims — the growth rate and both essential sets — against
COBRApy's own committed answers.

**The cutoff was the real question.** "Essential" is not a property of a model; it is a property of
a model and a threshold, and the two thresholds in use are a millionth of wild-type growth and 1% of
it. They are different sets in general, and neither convention is wrong. Following this repository's
own rule, the choice is measured rather than qualified on principle: a claim stating its cutoff is
judged at it, and one that does not has the sweep re-run at the convention. Where the two sets agree
the choice provably cannot move the verdict and nothing is qualified — which is the case on *E.
coli* core, and why that certificate stays a clean pass. Where they differ, the assumption's basis
counts the deletions that are *near-lethal rather than lethal*, which is exactly what the 1%
convention exists to catch.

Two smaller decisions that are the same lessons in new places. A set reported only as a **count**
is judged as a count and named as one, because two models can agree on how many genes are essential
while sharing not one of them — the attractor-signature distinction, in a second class. And the
comparison uses the **model's own ids**: `reaction_essentiality` answers in column indices, COBRApy
strips the `R_` prefix this package keeps, and aligning the two without knowing that reports all
eighteen reactions as present on one side only. The milestone translates the reference ids and
*checks* the translation against the model rather than trusting it, because the FROG comparison
already paid for that lesson once.

**And the same sweep, one function over.** `judge_flux` has judged a reported flux honestly since
this class was written — pinned and matching is a reproduction, *inside* a wide interval is an
abstention because the model permits the value rather than producing it, outside is a miss — and the
spec has named a reported flux as a target for just as long. Nothing could reach it either.
`FluxClaim` does, and the *E. coli* core certificate now carries all four kinds of claim this class
can make.

The abstention is where the work was. "The model does not determine this flux" is the same sentence
whether the freedom is real biology or a stoichiometric cycle carrying no thermodynamic driving
force — and on this model it is always the second: **the only two reactions unpinned at the optimum
are `FRD7` and `SUCDi`**, its textbook infeasible loop, and the loop law pins them. So the reason
runs the loopless analysis and says which case it is, and names the interval a claim stating
loopless FBA would be judged against. The analysis is the *claim's* property, not a preference: run
where the source did not, or skipped where the source did, it judges the reported number against a
different analysis than the one that produced it.

Two smaller things came out of it. `flux_variability` gained the reaction subset its loopless
sibling has had since it was written — judging one reported flux on a genome-scale model was solving
2,452 linear programs to use two of them. And a test written expecting an abstention to downgrade
the certificate was wrong about the shared rule rather than finding a defect: the overall verdict is
derived from the claims that *were* judged, which is why a certificate with nothing evaluable is
`blocked` rather than `not-reproduced`. The abstention is visible on the claim line, in the counts,
and in the gap report; it does not pretend the rest of the certificate did not happen.

**And the third target, which the second one made obvious.** The spec's flux scenario names three
things a paper can report — a flux, a variability *range*, and an essential set — and with the first
and third reachable the middle one was conspicuous. `FluxRangeClaim` closes it, and the pairing on
one certificate is the clearest statement of what the two flux targets mean: `SUCDi` is one of the
two reactions this model does not pin, so a claim reporting a *value* for it abstains — the model
permits that number rather than producing it — while a claim reporting its *range* reproduces,
because the range is exactly what the model says. Same reaction, same run, opposite verdicts, and
both honest.

Two decisions inside it. **The worse-matched bound governs**, as the worst band governs a population
envelope: a range whose lower bound is right and whose upper bound is out by 40% is not a
20%-disagreeing range, and averaging would publish it as one. And **a bound reported as zero is
judged as a fraction of the reported range's own width** — the common case, since an irreversible
reaction's lower bound is usually zero. An absolute difference there would make the verdict depend
on the flux unit, which is the defect `relative_error` already had to be fixed for once.


## The comparison a limit cycle punishes, and the quantity its paper actually reports

Five of the six models in the kinetic milestone oscillate, and until now the only thing this class
could certify about any of them was the **curve**. That is the one comparison an oscillator is worst
served by: a curve distance is dominated by *phase*, and phase error accumulates with every cycle.

Measured on committed data rather than argued. The repressilator's reference run spans about 75
cycles. Stretch its clock by **1%** — the same trajectory, every peak height and every shape
identical — and the curve distance goes to **0.395 against a 0.10 pass line**, four times over. No
tolerance can separate that from a model that is simply wrong, and no reader of that verdict would
learn that the disagreement was one percent. Which is exactly why these papers report a period.

`metric="period"` and `metric="peak_to_trough"` close it, through the claim type and the certifying
front end that already existed — no new claim shape, so the tolerance provenance, the protocol line,
the budget selection and the grid check all came for free. The milestone publishes both for the
Drosophila circadian clock against libRoadRunner's own trajectory, and Reprolith's COPASI run agrees
with it to four figures on both.

Four decisions, and two of them are defects avoided rather than features:

- **Mean crossings, not peaks.** Every ripple near a maximum is a local maximum. A mean crossing is
  one level for the whole window, and the crossing time is *interpolated* between the samples that
  straddle it — which is why a period does not inherit the grid quantization a time-to-peak does:
  eight samples per cycle still reads a sine's period to a tenth of a percent.
- **Hysteresis at the crossing.** A curve passing through its own mean with any wobble on it
  crosses that level several times in a row, and counted naively each of those opens a new cycle.
  That does not make the period slightly wrong — it *divides* it. A counted cycle has to fall
  clearly below the mean first, by 5% of the window's own peak-to-trough, and the constant is
  checked in both directions: all five oscillators in the corpus read exactly the same period with
  it as without.

  The **mutation checker caught the first test written for this**, which is the part worth
  recording. A guard whose test passes without it is not a guard, and the first version of that
  test — a sine with a ripple near its mean crossing — could not chatter at all: a sine moves
  fastest exactly where it crosses its mean, so the ripple never wins. The shape that does chatter
  is a *spiky* one, a long shallow trough and a brief peak, which is what a cell-cycle model looks
  like: there the trough drifts through the mean slowly and the ripple crosses it over and over.
  Without the margin, that signal reads a period of **0.66 against a true 10.0**, and reads it
  confidently. The test is written on that shape now, and removing the guard turns it red.
- **Materiality is the grid's question, not the metric's.** A settled run with an integrator's
  ripple on it does have mean crossings, and the metric returns them. Whether they are the model's
  dynamics or the solver's noise is answered where that question is already answered for every
  grid-dependent metric — by reading the number again at twice the resolution. That check earned its
  keep on its first run: the cell-cycle model's peak-to-trough moves 8.7% between 200 and 400
  samples, so its spike height is a property of the sampling and no verdict is published for it.
- **`peak_to_trough`, not `amplitude`.** The field spells amplitude both ways — peak-to-trough and
  half of it — and a claim judged under the wrong convention is out by exactly two. The metric is
  named for what it computes so the certificate cannot be misread.

The window rule had to change with it, and the error message that enforced it was left saying "only
an area is integrated over an interval" — true when it was written and false the moment a period
could carry a window. Three metrics take one now, and the sentence says which and why.


## Two capabilities whose only evidence was a test

`simulate_population` and `refit_parameters` are the producing halves of two reproduction levels
whose oracles shipped first. Both are built, both are validated against closed forms, and until now
neither had produced a single artifact a reader could look at:
`docs/population-and-estimation.md` had to say, in as many words, that no row in the registry comes
from either path. The demonstration of each lived inside a test.

That is a state this repository has had to correct in itself repeatedly — the FROG fingerprint, the
basin of attraction, the noise statistics — and the correction is always the same: publish the
artifact. `datasets/population/worked_example/` and `datasets/estimation/worked_example/` carry the
whole walk with nothing hand-written between the model and the verdict, each beside the
`reference.json` it was judged against, each regenerated by the script that writes the other three
worked examples, and each gated the way they are: the render must be the rendering of the committed
certificate, byte for byte, so a hand-edited verdict in a published text is a failure rather than a
publication.

Neither is a paper. The population reference is the closed-form percentiles of a log-normal
one-compartment model and the estimation data is that model's own trajectory — mathematics standing
in for a figure and for a dataset, which each certificate says on its own claim line. What they
demonstrate is that the paths run end to end and land where the mathematics says, which is exactly
what the six milestones demonstrate for the classes.

Reading them as their reader corrected two of my own assumptions rather than the code's. A
population verdict is filed at **simulation** level, not at a population level — the two levels this
engine distinguishes are running the described model and re-fitting it from data, and a population
is the first of those run many times; what makes it a different kind of result is the comparison and
the assumption, both already on the certificate. And the estimation certificate's "what was missing"
line is derived from the claim's level when the certificate is *rendered*, so it is in the render
and not in the stored `gap_report` — which is where the test now looks, because that is the surface
a reader meets it on.

**Auditing the day's own diffs, one metric over.** The period and peak-to-trough metrics went into
the existing claim type deliberately, so that every surface reading a claim would carry them for
free. Two surfaces carried them *wrongly*, and both are the same shape this repository keeps finding:
a check that knew the metrics it was written for.

`claim_units` composes the unit a claim's number is read in — a peak in the output's unit, an area
in that times the clock, and a `tmax` in the clock alone, since what it reports is *when* the peak is
rather than how high. That branch was keyed on the single name `tmax`, so a **period** — a length of
time by construction — was composed as a *concentration*. Nothing had published such a claim yet, so
nothing was wrong in the corpus; the check was wrong, and it is the check that found the metformin
deposits' hundred-hour time unit. It is keyed on a set now, and the two members are named for why
they belong to it.

The prose reader has a docstring warning about exactly the second defect: "a term it cannot express
still has to make a sentence ambiguous, or the ambiguity check only sees the half of the vocabulary
it likes." A period became expressible and the vocabulary did not know the word, so "the period is
24.2 h and the peak reaches 3.1" read as unambiguously a **peak** — the docstring's own example with
a different term in it. `period` is recognised and expressible now; `amplitude` and `peak-to-trough`
are recognised and deliberately not, because the field spells amplitude two ways that differ by a
factor of two — and because "peak-to-trough" contains the word "peak", which without this proposed a
Cmax.


## The differential nobody had written down, and what it found on its first run

Two of this repository's front ends have been caught publishing *nothing* where they should have
published a failure. A non-pass verdict must carry a root cause — the oracle refuses one without it
— so a front end that supplies no fallback cause raises when a claim misses, and the effect is worse
than a wrong number: the path can publish a reproduction or a traceback, and its class's agreement
rate could not have come out any other way. Both were found one front end at a time, after the fact,
and the second was found because somebody happened to write a test with a wrong number in it.

`tests/test_every_front_end_can_publish_a_miss.py` is the differential: **every claim type this
engine has**, driven through its own front end with a reported value that is wrong, asserting that
what comes back is a certificate carrying a root cause. Twelve of them need no optional extra, and
the list is held against the package's own exports rather than against memory — a claim type added
without an entry is a claim type this check does not cover, which is the state that let the defect
happen twice.

It found one on its first run, and not the one it was written for. Every *judged* spatial assessment
records its discretization — D, dx, dt, the step count, the wall — and every spatial **abstention**
recorded none. So a reader met "the front reached the end of the domain (199.5) and saturated it"
with no way to know at what step size, over how many steps, or on what grid: a conclusion about a
run the certificate does not describe. The other four classes attach the protocol on both paths;
this one attached it on one, in six places. One run description per claim kind now, used by the
verdict and by the abstention, so the two cannot drift apart either.

**And then the excuse in it was closed.** The first version of that differential covered the twelve
claim types that need no optional extra and pointed at other test files for the five that do — which
is the thing its own coverage assertion exists to prevent, written into the assertion. Those files
check the claim type they were written for and none of them asks this question. All seventeen are
driven here now, each behind the extra it needs rather than behind a promise that somebody else
checks it.

One smaller thing worth writing down because it is a process failure rather than a code one: the
commit that added the differential **failed CI on a lint error I had already been shown**. The gate
was a compound command that ran ruff and pytest and printed both, and I read the pytest half. The
fix is one line and it is on main; the lesson is that a gate whose output you skim is a gate you did
not run.


## The half of a population claim that could be judged and not produced

The PK/PD class spec asks for both halves of a population figure: "a percentile envelope, prediction
interval, or a reported inter-individual **variability metric**", judged as "a percentile envelope by
its worst-matched band and a variability scalar by relative error". The envelope half has been built
for a long time. The scalar half was judgeable from the day `judge_scalar` existed — and
*unproducible*: `simulate_population` computed each subject's trajectory, took percentiles of them,
and threw the subjects away. The one thing a "%CV of AUC" is a statistic **of** did not survive the
run.

`PopulationRun` keeps them, `subject_metrics` reads each subject's metric through the same function
a single-subject claim uses — so a population's Cmax is that Cmax rather than a second definition
that agrees today — and `VariabilityClaim` certifies the spread.

**Two classes needed the same error bar, so there is now one.** A coefficient of variation is a
ratio of moments whichever class computes it, and its sampling error is not a mean's. The jackknife
written for the stochastic class's noise statistics moved into the shared oracle as
`spread_standard_error`, gained the standard deviation as a third statistic, and the stochastic
names became aliases of it. Two implementations would have disagreed about a zero mean, about the
population-versus-sample variance, or about the jackknife's scaling — and all three decide a verdict.

**What it measured is the population-class echo of the stochastic one.** At 500 subjects — the size
this class simulates an *envelope* at — a 30% CV's standard error is 3.6% of it against a 5% pass
threshold, which is the regime where a correct model misses routinely. It resolves at 1,500 (2.1%).
A spread needs about three times the population its envelope does, exactly as a Fano factor needs
ten times the ensemble its mean does.

And the differential written the day before earned its place immediately: adding a claim type made
`test_every_front_end_can_publish_a_miss` fail on its coverage assertion, before a single behaviour
was checked. That is the check working — a claim type nobody adds to it is a claim type it does not
cover, which is the state that let a front end publish only passes and tracebacks twice.

**The artifacts those slices published were then read as their reader, and recomputed.** Every
number in the four new ones comes back exactly: the population worked example's reference bands
against the closed-form log-normal percentiles (worst difference 0), the estimation example's
observations against the trajectory they were generated from (0), all seven of the logical entry's
basin counts against the committed network's own basins, and the noise entry's Fano factor and CV
against a re-run of its pinned ensemble (0.0161 and 0.0090, the relative errors the certificate
prints). The data is what it says it is.

The code was not quite. Pairing the variability claims with their assumptions sliced the last N
assessments back off the list — and `assessments[-0:]` is the **whole list**, so a certificate
carrying an envelope and no variability claim paired the envelope with nothing. Harmless there, and
one claim away from attaching an assumption to the wrong verdict. The judgments are paired with
their claims where they are made now, and a test certifies both kinds together.


## The front end was on the surface and its arguments were not

The method is the one that found the author-facing defects: write what a *consumer* writes on day
one, using only what the package exports. `from reprolith import certify_constraint_based` works —
and then nothing else that script needs does. `EssentialityClaim`, `FluxClaim`, `FluxRangeClaim`,
`ReportedEssentialSet` and `EssentialKind` were all in `reprolith.constraint_based` and
`reprolith.fba`, while every other class's claim types sit at the root beside their front end. A
consumer could reach the function and could not build a single thing to pass it.

They are exported now, and the guard is driven from the front ends themselves rather than from a
list: `tests/test_public_api.py` reads each exported `certify_*` signature, finds the claim types in
it, and requires the package to export them. The next class to add a claim type is covered without
anybody remembering this test — which is the same rule the claim-type catalogue and the miss
differential are built on, and the third place today it has caught something.

Both of those checks then fired on this change, which is worth recording as the intended behaviour
rather than as noise: the differential's coverage assertion failed because three claim types moved
into `__all__` and its excuse list still said they were not there.


## One classification of a metric, three readers

The two defects the period found on the day it landed were the same defect twice: the engine
computes a set of metric names, and two other modules each kept their own list of what those names
*are*. `claim_units` knew that a `tmax` is read in the run's clock and composed a concentration for
a period; the prose reader's vocabulary did not know the word and read a sentence naming a period as
naming a peak.

Both were fixed one list at a time, which leaves the same seam for the next metric. There is one
classification now — `METRIC_DIMENSIONS` in `reprolith.enums`, beside the verdict vocabularies,
where it has no dependencies and every reader can reach it. It says what kind of quantity each
metric *is*: a length of time, the output's unit times the clock, or the output's own unit. The unit
rule composes from the dimension rather than from a name; the dispatcher's error message lists the
same table; and a test asserts that every classified metric is one the engine actually computes and
that the table-column vocabulary proposes only names it knows.

That is the difference between fixing a defect and closing the shape it came from. The next metric
added to this engine is classified once, and the two surfaces that read it are right by
construction rather than by somebody remembering.



## The domain a closed form is derived in

Three spatial certificates had been published as `partially-reproduced` for a month, and the
qualification on each said the same true thing: the profile matched the analytical Gaussian
exactly, and the wall its run used was Reprolith's own choice rather than something the source
stated. The verification queue listed the alternative a reader could not have — "an unbounded
domain (not implemented, so not measured)" — and being unable to run an infinite grid is not the
kind of limit an expert decision closes, so it sat there.

It sat there under three claims whose reference *is* the free-space Gaussian. The closed form is
derived on a line with no ends. So the one domain those claims actually assert was the one the
engine had recorded as unreachable, and the qualification was describing a wall the source had not
merely failed to state — it had stated its absence.

An infinite grid still cannot be run. What the engine does instead is measure the substitution. For
a diffusive claim two of the edge rules this solver has **bracket** free space: a zero-flux wall
reflects back everything that reaches it, a Dirichlet-at-zero wall absorbs it, and the solution
that lets it leave and never return lies between them. Run the same discretization under both and
the distance between the answers bounds how far either sits from the unbounded one. A claim stating
`boundary="unbounded"` is refused judgement until that bound comes in under a tenth of its own pass
tolerance — so whatever verdict follows, the substitution cannot be what the reader is looking at.
On the shipped grid the bound is 2e-07 to 3e-05 against a budget of 1e-02, and the three profiles
now read a clean `reproduced` carrying no assumption at all.

The first version of the rule was wrong in a way worth keeping on the page, because it looked
right. It compared the wall's effect to the *claim's own residual* — the wall moved the judged
distance by less than the distance itself, and by less than the gap to the nearest verdict line, so
it could not have changed the answer. Both of those are polluted by the very failure they should
catch. On a domain a quarter the shipped width, where the wall reflected a third of the mass back,
the residual was enormous *because* the wall had wrecked the profile, and the wall's contribution
looked small against it. The claim was honoured. Being very wrong satisfied the test for not being
affected by the thing making it wrong.

A statement about the domain has to be tested against the domain. Nothing about how well the claim
reproduces may enter the criterion, and `wall_bracket` is measured strictly between two runs of the
solver — a test replaces the reported profile with zeros and asserts the bound does not move.


## One class's units, six classes of verdicts

The manuscript prose reader proposes a candidate for every number a paper's text states with a unit
beside it. The unit is load-bearing: a bare number in a sentence is a figure reference, a citation
or a year far more often than a result, so a number without one is not proposed. Which makes the
list of units it knows the list of results it can see — and that list was written when this
repository certified one model class. It held concentrations, exposures and times.

The engine certifies six. A paper about any of the other five states its results in units nothing
in that list knew: an invasion front in µm/min, a morphogen's decay length in µm, a specific flux
in mmol/gDW/h, a growth rate in 1/h. Those sentences produced no candidate at all — not a noisy one
a curator would delete, *nothing* — so the surface whose whole purpose is to turn "read the paper
and type them in" into "delete the rows you do not mean" had no rows to offer for five sixths of
what this engine can judge. On the ten open-access papers in the seeded set it now reads 113 numbers
where it read 107, and the papers it reaches are unchanged, because reach was never the unit list's
to fix: seven of the ten put their results in figures.

Widening the units without widening the vocabulary beside them would have been worse than leaving
it alone. A candidate carries a `metric` — how a number comes off a time course — and the reader
names one only where a sentence is unambiguous. "The front reached a peak speed of 2.4 µm/min"
contains "peak", which names a Cmax. Every one of the five classes' quantities is therefore
*recognised and deliberately inexpressible*: a decay length, a flux, a wavelength, a Fano factor, a
basin. None of them is a metric — those claims name their quantity on their own claim type — and
they are in the vocabulary for the reason the half-life is, which this module learned once already:
the ambiguity check only ever sees the half of the vocabulary it knows.

Then the corpus corrected the vocabulary back. Re-running the survey, one paper crossed the line
this repository had measured and written down — that prose reaches no paper the tables miss — and
the sentence behind it was "over a simulated 8 hour time period we ran 50 simulations", proposing an
oscillation *period* on the length of somebody's simulation run. "Period" in the sense of a stretch
of time names no metric, and the phrasings that mean it are removed before the vocabulary is
matched. The measured claim in the README holds again, and it holds because the survey was re-run
against real papers rather than because the sentence in it was left alone.

The unit list then had to be re-read against the sentences it would newly admit, and one of the
additions walked straight into the failure the rule exists to prevent. A bare "s" for seconds turns
"data collected in the 1990s" into 1990 seconds and "Fig 2s" into two — a year and a figure
reference, the two things the unit requirement is there to keep out. Seconds are spelled out and the
abbreviation is left out, which is this module's answer everywhere a reading is not mechanical.


## The gate an agent reaches first

`certify_spatial` has taken a claim's own boundary for weeks, and now measures an unbounded domain
before judging one. `lint_diffusion` — the same judgment, served inline over MCP, and the surface an
agent hits *before* it ever builds a certificate — had one wall, no way to say the source used
another, and no way to state the domain a closed form is actually derived in. It answered a
free-space Gaussian with a bare distance computed against a wall the source does not have.

It takes `boundary` now, including `unbounded`, and it runs the certificate's own rule rather than a
second copy of it: the linter builds a `SpatialClaim`, so the boundary name is validated by the
claim, the wall the stepper runs is `claim.wall`, and the unbounded case is `unbounded_is_honoured`.
Two surfaces with two implementations of one judgment is how they come to disagree about what a
verdict means, and this repository has that failure written down twice already.

Two differences from the certificate are deliberate. An inline result has no assumption block, so
where the certificate would qualify, the linter abstains and says by how much the grid missed. And
the MCP work ceiling charges for three runs rather than one when a claim states an unbounded domain,
because bracketing runs the grid under every wall — a ceiling that counted one would let a caller
ask for three times the work it was checked against.

The mutation checker then caught the test rather than the code, which is what it is for. The first
version of the "it runs the wall the source states" assertion read the protocol string — and the
protocol is built from the claim, so hardcoding the wall in the stepper left the name printed
correctly beside a number from a different model. The guard survived. The assertion compares two
runs now. Its second version was wrong too, and more quietly: it compared a periodic wall against a
reflecting one on a Gaussian centred in its domain, where those two are the *same run*, so it would
have passed against any wall at all. Comparing against the absorbing wall is what makes it a
measurement.


## Four of the seven said what they ran

Writing the inline gate's requirement into the spec — that a verdict states the protocol it rests
on — turned out to be a claim about three functions that did not. `lint_stochastic`,
`lint_diffusion`, `lint_estimation` and `lint_distribution` state their sampling, their
discretization, their optimizer. `lint_curve`, `lint_objective` and `lint_steady_state` returned a
verdict, a distance and a tolerance, and nothing about what produced them.

Each was the same defect in its own class's vocabulary. A curve distance is a function of the window
it was run over, how finely it was sampled and which observable was read; two calls differing in any
of the three are otherwise identical in the result and disagree about the answer. An FBA optimum is
a function of its medium, which is the constraint-based class's own first failure mode — a growth
rate reported without its uptake bounds cannot be re-derived by anyone. And a Boolean fixed point
was answered with no statement of the update scheme, which is not a detail but the question: a state
can be a synchronous fixed point and not an asynchronous attractor. That check is exact *because* a
fixed point is scheme-independent, and the protocol now says so rather than leaving a reader to know
it.

The test that keeps this true is driven from `reprolith.__all__` rather than from a list of seven
names, so the next linter added is covered without anybody remembering the rule — which is how the
claim-type catalogue, the miss differential and the exported-argument guard are all built, and the
fourth place that shape has caught something.


## The outcome that produced no verdict at all

`solve_objective` raises on an infeasible linear program, which is right — an infeasible program has
no optimum. What was wrong is what happened next: the exception travelled straight out of
`judge_objective` and out of `lint_objective`, so a model whose adopted bounds admit no flux
distribution took the certifying run down on one surface and left the MCP boundary as a server error
on the other. Every other FBA outcome has a verdict. This one had a traceback.

It is an abstention rather than a `failed`, because nothing was measured: there is no number that
missed. Both surfaces name the cause, and the certificate's protocol line already states the medium,
which is the likeliest reason a program stops being solvable — a caller's own supplied uptake bounds
reach this from ordinary use, not from a malformed model.

The inline abstention needed one more thing to be honest. `_not_evaluable` carried a single canned
reason — "the run produced non-finite output" — and an abstention naming the wrong cause is worse
than a vague one: it sends a caller looking through their numbers for an overflow that is not there.
It takes a reason now, and the default stands where it fits.

The sweep then found the same defect in code written an hour earlier to fix it. The inline
unbounded-domain abstention put its measurement in the protocol and left the *discrepancy* reading
"the run produced non-finite output" — the canned default, describing an overflow that had not
happened, on a grid that was perfectly finite. A reader of the verdict saw the wrong cause. This is
the shape this repository keeps finding in its own last diff, and the answer is the same each time:
re-audit the fix, not just the bug.


## The front page's account of its own queue

Two numbers on the README were wrong, and one of them was made wrong by the change that preceded
it. "Three values under **4 of the 33** standing certificates" had outlived six new certificates.
"Six of the eight load-bearing assumptions are this engine's limits" stopped being true the moment a
spatial claim could state its own domain — and so did the example the sentence gave, the wall the
spatial solver ran under, which is no longer in that half at all. The engine's own
`engine_limits_note` gave the same retired example, on the terminal, the agent surface and the
public registry.

Every one of those numbers is derived on every call, so none of them had to be believed. They are
held to the derivation now, the way the registry page's copies already were — including the note's
example, which is checked against the questions actually in that half today.

The note says one more thing than it used to, because the correction is the interesting part: what
waits in the engine's half can leave it. The spatial wall sat there as a limit no expert decision
could close, and it left — not by being reclassified, but because the engine learned to measure what
it costs. A reader who takes that half for a permanent property of the work is reading it wrong, and
a count written into prose here would go stale the same way this one did.


## Small and decisive at once

Re-reading the unbounded-domain rule for sentences stronger than the code, one of them was mine: "a
verdict can never turn on the substitution". The rule bounded the wall's effect at a tenth of the
width separating a pass from a failure — which says nothing about a claim whose own distance lands a
hair from that line. There an error far under a tenth of the whole tolerance is exactly what decides
the verdict. Small and decisive at once is what the rule exists to prevent, and the single test did
not prevent it.

The bound is applied twice now: under a tenth of the pass width, *and* under a tenth of the distance
from this claim's judged distance to the nearest verdict line. The second reads the claim's own
residual, which is the quantity that made the first version of this rule circular — and it is safe
here only because the two are required together. A wall that wrecks a profile inflates the residual
and would sail through a margin test; it is stopped by the budget test, which is measured between
runs and cannot be touched by the residual. Each condition can only refuse, so the change is
one-directional, and no shipped verdict moves: the three profiles' bracket is 2.2e-06 against a
margin budget of 1.0e-02.

The alternative was to weaken the sentence. Making it true was about twenty lines, and the sentence
is the whole reason a reader would accept a finite grid standing in for an infinite one.


## A fix an author can act on

The pre-submission spec asks that every fix-list item be an instruction, "never the issue restated:
a finding handed back under a heading that says to fix it gives them nothing to do". The new
infeasible-program abstention broke that the day it landed. Its reason is also its fix line, and an
author whose model came back with *FIX BEFORE YOU SUBMIT — the flux-balance program is not solvable
… HiGHS Status 8: model_status is Infeasible* has been handed a solver's return code.

The reason now says what to check before it says what the solver said: whether the medium the paper
states admits a feasible flux distribution at all — an exchange bound of zero on a required nutrient
makes a program infeasible rather than zero-growth, which is the single most common way this
happens — and whether two bounds the artifact carries contradict each other. The solver's message
stays, after something to act on, because it is the evidence.

Worth recording about the *routing* rather than the wording: the abstention branch of the fix list
knows only two cases, a limit of Reprolith's method and everything else, and everything else hands
back the reason verbatim. That is fine only for as long as every reason is written to be actionable.
The unbounded-domain abstention already was — "run it on a wider grid, or state the wall the source
used" — and it is deliberately *not* filed under Reprolith's own limits, because that heading says
"nothing here is yours to fix" and one of those two routes is the author's.


## "A larger ensemble" is not an alternative

Every one of the five items in the verification queue's engine half — the half that says no expert
decision closes it — offered the same alternative: *a larger ensemble*. That is true of every
ensemble ever drawn, and it left the only route out of that half a number nobody had computed.

It is arithmetic. A standard error falls as 1/√n, the distance from a claim's answer to its nearest
verdict line is already measured, and a tenth of that margin is the same budget the spatial class
holds a finite grid to for an unbounded domain. So each judged ensemble claim now says what would
settle it: the mean count 32× its 400 trajectories (~12,700), the first passage 12× (~23,400), the
Fano factor 44× its 4,000 (~177,500) and the coefficient of variation 8× (~31,800). The numbers
differ by an order of magnitude across claims that all looked identical under "a larger ensemble",
which is the argument for computing them.

Nothing gates on it, and that is deliberate: unlike a wall, an ensemble's error is not something a
reader can measure away without re-running the claim, so the verdicts and their qualification stand
exactly as they were. What changed is that the queue's answer to "what would close this?" is a
number instead of a shrug.

Two things kept it honest. The clause is *not* printed for a claim already clear of its line — a
sentence telling that reader to draw more trajectories would be noise dressed as advice — and it
promises nothing for a claim sitting exactly on a threshold, where no finite ensemble settles
anything. And it reaches all three kinds of ensemble claim: the first version reached the mean
alone, which is three of the five items it exists to answer, and a rule that covers every case it
was written for but one is a shape this repository has caught in itself before.

The mutation checker then caught this slice's test rather than its code, and the shape is worth
naming because it will recur: the first version of "every kind of claim carries the settling count"
read the three committed certificates. A JSON file on disk says what it said yesterday whatever the
engine does today, so disabling the first-passage clause left the test green. It runs the three
kinds now, and the committed artifacts are checked separately — the live check cannot see what a
reader opens, and the artifact check cannot see the code.


## "Too few" is not an instruction

Two checks in this package refuse to judge a claim because its sample is too noisy: the stochastic
ensemble, and the population class's variability draw. Both ended the same way — *N trajectories is
too few to tell a reproduction from sampling noise*, *500 subjects is too few to tell a reproduction
from the draw* — and both left the author with the finding restated and nothing to do. Twice the
sample and two hundred times it are different decisions, and the sentence did not distinguish them.

The arithmetic was already here for the *judged* case. `ensemble_to_settle` sizes a run against the
margin from a claim's answer to its nearest verdict line. An abstention cannot borrow it: it is
abstaining precisely because that answer is not trustworthy, so sizing the next run by it would size
it by the number under suspicion. The abstention is sized against the **check's own bar** instead —
the half-threshold at which each of these two stops abstaining — which is a property of the check
and not of the claim.

Writing the test that re-runs the check at the size it names is what made this correct rather than
plausible. The bare `1/sqrt(n)` count for the population case is 1,034, and at 1,034 subjects the
error bar reads 2.54% against a 2.5% target: an author who did exactly what the sentence said would
be abstained on a second time. The cause is that the error bar being extrapolated is *itself* an
estimate made from the too-small sample, known to about `1/sqrt(2n)` of itself, so a count sized to
land exactly on the bar lands under it about half the time. The count carries that one standard
error as an allowance now, which says 1,100 — the size that actually resolves — and shrinks as the
sample grows, since a larger sample knows its own error bar better. It can only ever raise a count.

Two things the shape of this repeats. The rule reaches **both** branches of the ensemble abstention,
including the zero-spread one, where the 1/√n arithmetic does not apply and the bar itself is the
answer ("at 30 trajectories or more a zero spread is a measurement") — a rule that covers every case
it was written for but one is the shape this project keeps catching in itself. And it is one
function, so the certificate path, the inline linter an agent gates on, and the population certifier
cannot come to word the same arithmetic differently.


## The third one said which way, but not how far

Sweeping the "too few is not an instruction" shape across the rest of this package found a third
abstention of the same family and a variant worth naming. The spatial pattern check refuses a claim
whose domain quantizes wavelengths too coarsely to tell a pass from a fail, and it ended: *a longer
domain holds more modes and measures finer*. That is a **direction** rather than nothing, which
makes it the more comfortable version of the defect and not a different one — it is true of every
domain ever discretized, exactly as "a larger ensemble" is true of every ensemble.

The arithmetic is easier here than for a sample, and needs no allowance. The finest gap near mode
`m` is `1/(m+1)` of the wavelength under either wall — the same rule the check already computes to
decide whether to abstain — so a pass width of `w` needs a mode of at least `ceil(1/w) - 1`, exactly.
A physical wavelength is fixed by the model rather than by the box, and the mode it occupies scales
with the length, so that mode is reached at a domain longer by the ratio of the two. On the short
self-validation domain that is mode 19 and about 3.8x the length, and the test file that has
described this domain as "four times longer than the pattern it measures needs" since it was written
is where the number came from being checked rather than trusted.

The sentence is now the concrete clause **or** the direction, not both: the generic half survives
only where the arithmetic has nothing to say, which is a mode of zero. Keeping both would have left
the reader the same guess with a number beside it.


## Two facts under one sentence, and one of them false

Sweeping the same shape through the figure-reading path turned up a variant that is worse than an
unhelpful sentence: a wrong one. A reading's interpolation cost is unmeasurable for two unrelated
reasons — fewer than three points, and a judged window that falls between two read points — and the
citation line that reaches the certificate reported both as *N points, too few to measure what its
interpolation costs*. For the second, that tells the curator of a five-point reading that five is
too few. Five is not the problem, and reading a sixth point somewhere else would not fix it.

The `figure-check` command printed the window-aware sentence for both, which is right, under a
comment asserting that the two-point case "is the only unmeasurable case a series can reach" — while
`_best_cost`, thirty lines above it in the same file, exists precisely to handle the case where every
covered window is narrower than one gap of the reading. A comment claiming a property the code does
not have is a shape this project keeps finding in itself; this one was three feet from its own
counterexample.

`interpolation_cost` now says which case it hit (`unmeasurable_because`), all three results carry the
key so a consumer sees one shape, and each sentence ends in the instruction that differs between
them: read more of the curve, or read a point inside the stretch the run is judged over.


## The word the paper and the model both use

`loop-status` has one answer to "what is next": 27 entries blocked, all on the same input — a claims
file somebody has to write. Two commands each supply half of one. `claims-template` reads the model
and lists the outputs a claim can name, value blank. `claims-propose` reads the paper's tables and
lists every number they print, output blank. Nothing joined them, so a curator held two files and
matched them by eye, which is the step the whole corpus sits behind.

The join is one rule and it refuses to be clever: a row label and a model output match when they are
the **same word**, up to case and the punctuation a table's typography adds, against the output's
id, its name, or the compartment it lives in. The compartment is what does the work — a paper writes
"Liver" where the model writes `mLiver` in a compartment called `Liver` — and no prefix is stripped,
nothing is stemmed, and no synonym list exists. "Plasma" therefore does not name `mPlasmaVenous`, and
that silence is the feature rather than a shortfall: a wrong species is a certificate checking a real
number against the wrong trajectory, which costs more than the lookup it saves.

What makes it shippable is that the corpus already contains an independent answer key. The four
metformin deposits' claims were written by hand, long before this code, and each cites the table row
it came from. Run against them the rule agrees on 22 rows, is silent on 12, and is wrong on none. A
suggestion is worth having only if that last number is zero, and it was measurable rather than
arguable.

Two restraints keep it from drifting into the guess it replaced. It writes `species_suggested`
beside the blank field and never into `species`, so a claim nobody confirmed is still refused by the
loader; and it will not read a label from the row above when the paper spans a cell — that is the
row-span inference this command refuses everywhere else, and relaxing it for a suggestion only would
be relaxing it. That restraint costs real coverage: the metformin tables write "Liver" once and the
curator's own claims come off the "Fitted" row beneath it, which carries no label and gets no
suggestion. The honest version is worth more than the complete one here.


## The parameter half of the same join, built and thrown away

The claims join has an obvious sibling: `params-propose` says in its own docstring that "a curator
has both sides of the pairing in front of them and makes the join, which is the one thing neither
can do", which is the sentence the claims half had just made false. So it was built.

A parameter needs a different rule, because the same-word match finds nothing: the paper prints
"Liver" and the model calls it `Ktp_Liver`. What the model states instead is a **family** — ten ids
sharing the prefix `Ktp_`, whose remainders are the tissues — and a prefix every member carries
distinguishes none of them, so reading it cannot pair a label with the wrong member. Against the
hand-typed `datasets/pkpd_parameters.json` that rule scored 8 correct, 2 silent, 0 wrong, which
looked like the claims half's result.

It is not, and the number that says so is a different one: **115 of 169 candidates carried a
suggestion**, and most were nonsense — `Ktp_Liver` proposed for the liver's *Cmax*. The family rule
can tell a Liver from a Heart and cannot tell a partition coefficient from a peak. Gating on the
paper's own metric wording cut it to 79, of which 59 were still result columns the metric vocabulary
does not recognize ("T1/2. h", "AUC measured-fitted, %").

So it was deleted rather than shipped. The precision on the answer key was the wrong measurement to
stop at: the answer key contains only the rows a curator did pair, and says nothing about the rows a
suggester volunteers where the curator would pair nothing. **Measure what a suggester offers, not
only what it gets right about what was asked.** The claims half survives that second measurement
because a claim is a result and a table's result rows are what it reads; the parameter half does not,
and no gate available here separates a quantity from a quantity that shares its row.


## The same sentence, one class short

Two questions can be asked of a sample, and this repository had been answering only one of them per
class. *An abstention* asks how large a sample would let the check decide at all, and is sized
against the check's own bar. *A judged claim* asks how large a sample would put its noise out of the
verdict's way, and is sized against the margin from its answer to the nearest verdict line — a ruler
that is legitimate there and only there, because a judged answer is a measurement rather than the
number under suspicion.

The stochastic class had the second and the population class did not, though the two share the
abstention rule, the jackknife error bar, and the quantity being judged. It is the "covers every
case it was written for but one" shape again, this time across two modules rather than two branches
of one function — which is why it survived the pass that found the branch version on the same day.

Both live in the oracle now and the stochastic name delegates, so the two classes cannot come to size
the same question differently. On the population worked example the sentence reads: this answer sits
4.90% from its nearest verdict line, so about 28,053 subjects — 19x the sample — would put the
sampling error a tenth of the way to it. A claim sitting 1.78% out needs 231,045. Those two read
identically under the sentence they replace.


## The allowance that knew a mean's error bar and not this one

Re-reading this pass's own first slice for sentences stronger than the code found one, and it was
the sentence the slice was proudest of. The resolving count inflates a sample's error bar by
`1/sqrt(2n)` of itself before extrapolating, on the reasoning that an error bar estimated from a
too-small sample is known only to about that much — and it was shipped on that derivation plus one
agreeing data point, the population case where the corrected count of 1,100 resolves and the naive
1,034 does not.

`1/sqrt(2n)` is how well a **mean's** standard error knows itself. The bar it was applied to is a
jackknife estimate of a coefficient of variation, a resampled ratio of moments, and it does far
worse: across 200 independent log-normal draws it varies by 19% of itself at n=200, 17% at n=500 and
10% at n=1,500, against the 5.0%, 3.2% and 1.8% the allowance assumes. The one data point agreed
because the sample it was measured on is a deterministic quantile grid with no draw-to-draw variation
at all — which is exactly the kind of fixture that confirms whatever it is asked.

Nothing was re-sized. The function is handed a number, not the statistic that produced it, so sizing
for the noisiest would multiply every count for every caller by a factor earned by one of them. What
changed is that the clause promises an estimate — "is the size at which that error bar **is estimated
to** fall under half the threshold" — instead of an outcome, and the docstring carries the
measurement beside the derivation rather than the derivation alone. A run at the named size coming
back abstained is now the documented behaviour rather than a surprise.


## A fixture with no draws cannot say where a sampling bar belongs

The correction two sections up came from a fixture that agrees with anything: the population class's
`_subjects` builds its sample by inverse CDF at evenly spaced quantiles, which is a deterministic
grid with the right spread and **no draw-to-draw variation at all**. That is the right fixture for a
test that wants a known CV and no RNG, and it is the wrong one for every question about sampling —
and one such question was resting on it. The variability abstention's bar (half the pass threshold)
was justified in a docstring as covering "the regime where a correct model misses routinely and a
wrong one passes", and nothing had ever drawn twice to check.

Measured now, on genuinely random populations, 1,000 draws per size across five seeds: at 500
subjects the check abstains on 100% of correct populations; at 1,000 it abstains on 59% and falsely
accuses 2.5%; at 1,500 — the worked example's size — 6.8% and 1.6%; at 3,000, none and 0.2%. The
sentence it replaces was right about the danger and wrong about the mechanism: below a thousand
subjects the bar keeps the check *out of* that regime rather than carrying it through, and where it
does let a verdict through, a correct model passes two orders of magnitude more often than it fails.

The bar is not moved. 1.6% at the size this class actually publishes at is the same order as the 1%
the stochastic class accepted for its own guard, and moving a threshold on one afternoon's
measurement is how a number nobody can re-derive gets into a verdict.

One detail about the test rather than the finding: it aggregates five seeds rather than pinning one,
because a single seed's false-miss count at 1,500 ranges from 2 to 12 across seeds. A bound tight
enough to say anything about one of them fails on another, which is a CI flake dressed as a
measurement — and the assertions are written about the shape that holds under every seed, not about
the counts in the table.


## Why one sampled quantity names a count and its neighbour does not

Reading the population worked example as its reader, rather than as its author, put two protocol
lines three lines apart in front of me. The variability claim's ends with a subject count that would
settle it. The envelope's, for a quantity drawn from the very same run, reports its sampling error
and stops. Nothing on the certificate said whether that was a refusal or an omission, and a reader
cannot tell those apart.

It is a refusal, and the two reasons kill the arithmetic rather than the idea. The band's error is a
fraction **of the band**, while the verdict is a normalized curve distance — different units, and
converting between them is precisely where this repository has already published a figure inverted
once. And `percentile_sampling_error` is an asymptotic quantile form its own docstring holds only to
within a factor of two; a count is quadratic in the error, so that becomes a factor of four, and a
subject count wrong by four times is worse advice than no count.

The clause says so now: *a scale and not a bound, in units of the band rather than of the judged
distance, so no subject count is derived from it here*. Nothing else changed. What the pass is worth
recording for is the reading technique rather than the fix — an asymmetry between two lines of one
artifact is invisible from inside the function that writes either of them, and shows up in the first
minute of reading the finished thing straight through.


## A perfect score with nothing to survive

The estimation worked example publishes *relative error 0.0000, reproduced*. Its observations are
the model's own trajectory, generated at the very rate the fit is asked to recover, and the
certificate said so — but it said it as provenance ("the value the observations were generated
from"), never as the thing a reader should take away, which is that the data carries **no assay
noise at all**.

That matters because this repository has already measured which of the two governs a re-fit, and it
is not the optimizer. At a 20% assay CV a fit that is right about everything — correct model,
closed-form least-squares optimum — misses the same 10% pass budget about half the time; at a 5% CV
it essentially never does. So a zero here is a statement about the optimizer, and the artifact was
letting itself be read as a statement about estimation.

The protocol line carries that now, at the end where a reader arrives after the method rather than
folded into the dataset name mid-sentence, and it cites the test the numbers come from so the claim
is checkable rather than asserted. Nothing about the verdict changes: the fit is correct and the
example is the right one to ship. What changed is that it no longer overstates itself by omission.

Both of this pass's findings came from the same act — opening a finished artifact and reading it
straight through, as the scientist it is addressed to, rather than checking the function that wrote
each line. Neither is visible from inside those functions: one is an asymmetry between two lines,
and the other is a sentence that is true and lands as something stronger.


## The medium, published in the opposite direction

Still reading finished artifacts as their reader, the constraint-based worked example says:

> medium: R_EX_glc__D_e<=10.0 mmol/gDW/h

A medium entry in this package is a maximum **uptake**, and applying it sets that exchange
reaction's *lower* flux bound to its negation — uptake runs negative, the COBRA convention, which
`_apply_medium` and the inline linter both implement correctly and which the cross-validation against
COBRApy exercises on every model in the corpus. But a reaction id followed by `<=` in a flux context
reads as a flux bound, and as a flux bound that line says the opposite of the program that was
solved: secretion capped at +10, uptake unlimited. The model file's own parameter is
`R_EX_glc__D_e_lower_bound = -10`.

The certificate exists so a reader can re-derive the number, and this class names the medium as its
own first failure mode. A reader following the protocol literally would have built a different linear
program from the one it reports on. The solver was never wrong, which is exactly why nothing caught
it: a cross-validation compares numbers against bounds, and this was a sentence about them.

It reads `R_EX_glc__D_e uptake<=10.0 mmol/gDW/h (flux>=-10.0)` now — the quantity being bounded and
the constraint actually applied, on both surfaces, since the certificate path and the inline linter
had rendered the same defect identically. That identity is the good half of it: one fix reached both,
where a fix reaching one would have been the drift the inline-vs-certificate differential exists to
catch.

Three findings this pass, all from opening a finished artifact and reading it straight through, and
none visible from inside the function that wrote the line. It is the cheapest audit in this
repository and the one easiest to skip, because every line of it was written deliberately by
somebody who was looking at something else at the time.


## A headline nothing in the counts explains

Six of the certificates in this repository open like this:

```
OVERALL: partially-reproduced
  claims by verdict: reproduced=1, partial=0, failed=0, not-evaluable=0
```

A reader's first check of a headline is the line under it, and that line says every claim reproduced.
The reconciliation is real and sits one line further down — `assumption-qualified claims: ...` — and
it never said it *was* the reconciliation. Two adjacent lines that read as a contradiction, with the
resolution present and unlabelled, is worse than either an unexplained headline or a missing one: the
reader who does connect them is guessing, and the reader who does not concludes the counts are wrong.

The renderer had already met this exact problem once and solved it the same way. The selection line
exists because verdict counts "sum to what was *attempted*, so under a budget they read as the whole
of it", and its own comment says it is stated "next to them, rather than left for a reader to work
out from a section further down the page". The qualified-claims line now finishes with *— the only
reason this is not a clean pass*, and the registry card says the same thing, since a card is the one
place a reader sees a verdict with no way to ask a follow-up question.

It is derived and not asserted: every claim reproduced, at least one resting on an assumption
Reprolith supplied, and a headline short of `reproduced`. A certificate with a genuine partial says
nothing extra, because there the counts explain themselves — and a sentence calling the assumptions
"the only reason" would be false the moment a claim actually falls short.


## The sentence the whole class rests on, finally run

Comparing the six classes on one question — what does each say its number cost? — leaves the
constraint-based class alone in saying nothing. The stochastic protocol reports a standard error and
the ensemble that would settle it, spatial brackets its wall against the free-space solution, the
kinetic and PK/PD lines report grid convergence, population reports a jackknife bar. FBA reports its
medium and its objective, and stops. A reader who has just read the others cannot tell whether its
cost was measured and found negligible or never measured at all.

It was never measured. What stands in its place is a sentence in three locations — `docs/fba-oracle.md`
and two docstrings in `reprolith.fba` — saying the objective value is "well-defined regardless of
alternate optima". That sentence is what lets this class publish a growth rate as a reproduction at
all: an LP with alternate optima has many flux distributions attaining the optimum, and a number that
moved among them would be a report of whichever vertex the simplex happened to reach. An annotation
used as if it were a check, and load-bearing for eight certificates.

The lever is a **permutation of the reaction ordering** — a relabelling of the LP's columns that
leaves the feasible set and the objective untouched while freeing the solver to land somewhere else.
On a network with alternate optima confirmed by flux variability (two parallel routes of equal
yield, either free to carry the whole flux) the objective is *exactly* unchanged across twenty
permutations. On E. coli core it moves by 1.3e-16 relative at worst, against the 5% that separates a
pass from a failure.

Two things about the test rather than the result. It confirms the degeneracy is real *before*
measuring uniqueness against it — a uniqueness measured only where nothing threatened it measures
nothing, and E. coli core alone would have been that test. And the toy network's assertion is exact
equality rather than a tolerance, because the claim in the docstring is that the value is
well-defined, and a tolerance there would be conceding that it drifts.

No certificate changed. The class's cost line is still "there is nothing to report", and the
difference is that somebody has now checked.


## A parity argued from shared source, now compared

Sweeping the package for the same shape — a sentence carrying weight that nothing runs — turned up
one more, and it is the milder and more common form. `ReprolithQuery` carries a digest-to-class map
under this comment:

> Same source as the page (`milestone_certificate_dirs`), so the browser and the terminal cannot
> disagree about which class a verdict came from.

The argument is sound today and it is an argument, not a check. `model_classes` is a constructor
argument; what actually prevents the drift is that both callers happen to derive it from that one
function, and a caller that stopped would leave the sentence standing while the two surfaces
disagreed. A comment claiming a parity the code does not enforce is this repository's most frequent
self-inflicted finding, and this is the version of it where the code does enforce the parity — for
now, by convention.

The two are compared to each other now, digest by digest, over every card the committed page
publishes. There is no third source to arbitrate: the class is genuinely outside the certificate,
nothing in one says which pathway produced it, and the page has always labelled from the directory a
certificate was found in. That is the reason the check has to be a comparison rather than each
surface against a spec. The test also asserts the terminal knows every class the page publishes, so
agreement is not agreement about an empty set — which is what a label falling through would produce,
and the exact failure `recertification-due` had to be taught about once already.

Two of this pass's three findings were the same shape at different strengths: an assertion nobody
ran (the FBA objective's uniqueness, load-bearing for eight certificates) and an argument nobody
compared (this). Both were true. Neither was checked, and "true" is not the property a gate has.


## Two tests over one function, neither able to see a wrong constant

`spread_standard_error` decides whether a claim is abstained on and, since this pass, how large a
sample would settle it. Two tests stood over it. One compares the stochastic and the population
implementations **to each other**; the other checks the bar shrinks as `1/sqrt(n)`.

Neither can see a wrong constant. An implementation off by a fixed factor — the jackknife's
`(n-1)/n` scaling dropped, a population variance where a sample one belongs — agrees with itself
perfectly, obeys the square-root law exactly, and produces an abstention threshold and a settling
count that are wrong by that factor everywhere. A floor that cannot see what it never counted, over
a function two classes now rest on.

Counted now, the only way it can be: draw the same population many times, measure how far the
statistic actually moves between draws, and compare that against what the jackknife says from a
single draw. It agrees to within about a tenth for all three statistics — 0.89 to 0.99 of the truth
at 200 subjects across four independent seed families — and it is biased **low**, closing as the
sample grows.

Low is the direction worth recording, because it is the unsafe one: a bar that under-reports noise
lets a claim through where the check should have abstained. Nothing is re-scaled on the strength of
it, for two reasons. The bias is the jackknife's known behaviour on a ratio of moments rather than a
defect in this implementation, and a correction fitted to one afternoon's Monte Carlo would be a
number nobody could re-derive sitting inside a verdict. And the end-to-end consequence was already
measured from the other end: at the size this class publishes at, a correct model is falsely accused
on 1.6% of draws.

The reason to write it down at all is that the next person to read "the error bar is measured by
jackknife" will take it for a bound. It is an estimate, it runs about 5% light, and that is now on
the function rather than in somebody's head.


## The surface that most needed the number was the one without it

The inline linter and the certificate path share the abstention rule, and the reason recorded for
sharing it is general: whether an ensemble can resolve a claim is a property of the ensemble and the
threshold, not of which surface asked. That argument reaches a claim the ensemble *can* resolve too,
and there the two had quietly diverged. For one identical ensemble at one identical seed, the
certificate said

> sampling noise: the mean's standard error is 1.53% of the reported value, against a 5% pass
> threshold; this answer sits 2.73% from the nearest verdict line, so ~12,674 trajectories — 32x
> this sample — would put the sampling error a tenth of the way to it

and `lint_stochastic` said nothing at all beyond the verdict.

The asymmetry runs the wrong way round. A certificate's reader is a person, holding a document that
names its own seed and count, who can go and re-run it. A linter's caller is an agent gating a
workflow, acting on the answer in the same breath as receiving it, with no document to consult. The
surface where "how much of this verdict is sampling noise" is most consequential was the one that
did not answer it.

Both build the sentence with one function now, so they cannot come to word it differently, and the
test says so the only way that means anything: it drives that function with the ensemble's own
numbers and finds its output verbatim inside what the linter published. Two independently formatted
strings compared for equality would agree until somebody reworded one of them.

The same differential, one class over, found the milder version. `unbounded_is_honoured` holds an
unbounded spatial claim to two conditions — the wall's bracket under a tenth of the pass width, and
under a tenth of the claim's own distance to its nearest verdict line — and both surfaces gate on
its `honoured` flag, so the *rule* never diverged. The account of it did. The certificate's protocol
names both thresholds; the linter's named the budget alone, so an agent reading it was told a weaker
thing had been verified than had been. It calls the certificate's own sentence now rather than a
shorter one written beside it, which is the only version of this fix that a future rewording cannot
undo on one surface and not the other.

Finishing the sweep across every `lint_*` turned up one running the other way, which is the reason
to do it in both directions rather than auditing the linter against the certificate. `lint_steady_state`
tells its caller that a fixed point is scheme-independent — "a fact a reader should be told rather
than one they have to know", in its own comment — and the certificate said nothing. So a reader of a
logical certificate saw a pin naming *synchronous* updating, over a verdict about a network whose
paper may well update asynchronously, with nothing on the page saying the two agree here.

The engine had always acted on the fact: an unstated scheme is qualified only where it could change
the answer, and a fixed-point claim is never that case, which is stated in a comment beside the code
that decides it. Acting on a fact and publishing it are different, and only one surface did both.

The sentence is shared now and appears on fixed-point claims only — a cyclic attractor is not
scheme-independent, and printing it beside one would contradict the assumption three lines further
down the same certificate.

Three of the seven `lint_*` functions had nothing to fix, and the reason is worth recording so the
sweep is not re-run hopefully: `lint_curve`, `lint_estimation` and `lint_distribution` take fewer
inputs than their certifying counterparts (no window, no overrides, no optimizer record, no subject
count), so there is no fact they are withholding. A divergence needs both surfaces to *have* the
thing.


## The check that noticed, and filed it under the wrong heading

`claims-check --model` already caught a mistyped species. It reported it like this:

```
UNITS CHECKED AGAINST Zake2021_Metformin_Mice_PO.xml
  [c1] not checked: the model declares no species or parameter 'mLivver'
```

Every word true, and the smaller half of the truth. A curator reads that and learns their *unit* was
not compared. What they need to learn is that nothing will ever read a number off an output the
model does not declare, so this claim cannot be reproduced at all — the unit it would have been in
stopped mattering some time ago.

And it passed. The command exits non-zero for a value the cited table does not print and for a claim
in a unit the model does not read that output in, and deliberately not for an unchecked claim,
because "an absence of evidence is not evidence of absence". That rule is right about a missing unit
and wrong about a missing output, and the two had been folded into one branch — so a typo went
through a pre-submission hook green.

Reported as its own finding now, above the units because it is the larger fact, and failing the
command. It is unambiguous, which is what makes that safe: `claims-check` refuses a claims file
holding several papers unless `--accession` names one, so every claim it checks belongs to the entry
whose model was supplied, and a name that model does not declare is an error in the file or the
wrong model on the command line. Both are worth stopping for.

The detail is an instruction, and it spends the strongest evidence it has before the weakest. Where
exactly one declared name differs only in case, it says so — a case slip is the single correction
that can be made with certainty. Otherwise it says how many outputs the model declares and which
command lists them. Nothing is matched by edit distance: "did you mean" is how a curator is talked
into a plausible wrong species, which is the failure this whole module is built to avoid.

Sweeping that shape to the sibling command found the counterexample rather than another instance,
which is worth as much. `params-check` reports an absent element as a MISMATCH and exits non-zero
for it, and has since it was written — so `claims-check` was the outlier and not the convention. What
`params-check` did *not* do was offer the one correction that can be made with certainty, and after
the claims side gained it the two file checks were helping a curator differently about one kind of
mistake. One function now, and deliberately the weakest matcher there is: exactly one declared name
differing only in case, never an edit distance, and nothing at all where two names differ only in
case, since a model naming two things nearly alike is no help.

## One reading of a clock, bought three times

Claim selection scores a set as its value minus what its claims share, and what they share was
read off the model: reactions, rules, compartments, out to depth two. The spec's own sentence lists
a third thing, upstream assumptions, and nothing put one into a footprint. That mattered on the
three metformin entries: every area and every time to peak there rests on Reprolith's reading of
a deposit that declares its time unit as a hundred hours (`time-unit-of-the-deposit`), and no peak
height does.

Blind to that reading, a budget of three bought three areas on all three entries. It was not a
judgment about areas. An area and a peak of one tissue have the same model footprint, the tie
breaks on ids, and `AUC…` sorts before `Cmax…`. So the budgeted certificate rested entirely on the
one assumption that qualifies every claim it ran. Each claim now records the assumptions it rests
on, and the selector charges a shared one as it charges a shared rate constant. On the same budget
it now takes one area and two peaks on every entry.

The ids are curated, so each is checked against something other than its curator. A claim rests on
the clock exactly when the unit the *model* reads its output in carries that clock, on the salt form
exactly when it runs a converted dose, and on anything at all exactly when its certificate marks it
assumption-qualified. All 170 claims agreed on the first run.

Two ways this could have turned into the defect the gaps section already measured were each
checked with numbers rather than argued away:

- **A dependency every claim shares only pulls pairs together.** This one does not. The spread
  between the single-dose paper's most and least overlapping pairs widens from 0.955 to 0.958, and
  no budget from one to eight returns a smaller set than before.
- **A ratio over a footprint nobody measured.** The first version added assumptions to every claim,
  and a test caught what that does to one with no model footprint. The assumption becomes its whole
  footprint, so two such claims score as exact duplicates and one is dropped. The assumption is now
  charged only where the model walk ran.

Rendering the new budgeted certificate turned up an older defect. The line that reconciles a
partial headline with all-reproduced counts ("the only reason this is not a clean pass") ignored
the budget. It printed on any budgeted certificate that attempted a qualified claim, while eleven
unattempted claims were also a reason. It now requires that no claim went unattempted.

## The first published figure, read and judged

Every figure claim in this repository used to be judged against a series generated from a known
function, because no reading of a real figure existed. Figure 5 of Zake et al. 2021 is read now
(`datasets/figures/Zake2021_figure5/`). It shows the paper's own model simulations of metformin in
twelve human tissues after single oral doses of 500, 1000 and 1500 mg, one colour per dose. Ten
panels are read, which makes thirty curves. Kidney and intestine are left out for the same reason
their Table 6 rows are not claimed: the model splits each organ across three compartments.

The reading is a curator's act, kept in `scripts/digitize_figure_panels.py` so it can be re-derived
from the image. The package still reads no pixels. The script finds each panel's frame and tick
marks in the picture and fits the axis calibration through the ticks. It refuses ticks that are not
evenly spaced to half a pixel. Only the tick labels are read by eye. Each line is traced by its
colour, column by column.

**The reading is checked against the paper before any model runs.** Table 6 prints the peak of
every one of these thirty curves. Every read peak is within 2.2% of it, and 0.7% on average, while
the table rounds to one decimal place. The first version of the tracer was not: a faint edge pixel
of the blue line fitted "green over white" at a fifth of its strength, so the green and red curves
carried one-column spikes, and their peaks read up to 9.5% high. Each pixel now goes only to the
line colour it fits best. The table is what showed the defect. A reading that only looked smooth
would have kept it.

**Three things the picture forced, each a measurement and not a default:**

| What | Why | How it is bounded |
|---|---|---|
| A line under a later line takes that line's position | ggplot draws 1500 mg last, so the lower doses vanish beneath it where they coincide | Only where both strokes are thin; on a steep stretch the column is skipped and interpolated across |
| Every series starts from one measured origin at t=0 | On the opening rise the lower lines are hidden, so no reading began at 0 and the resampler extrapolates nothing | The value is measured from the stroke's lower end and lands within 0.4% of its axis from zero; the snap to the 0 tick is refused if the ink is more than 2 px from it |
| Each panel is judged over the whole hours all its curves cover | The last columns sit against the frame, so readings end at 29.2–30.0 h | 0–29 h for nine panels and 0–39 h for red blood cells |

**The deposited model reproduces all thirty curves.** Normalized distances run from 0.006 to 0.027
against a 0.20 pass line. The worst single point is 0.24 of the curve's scale, on the 500 mg liver
curve's opening rise, where the red line is hidden. `figure-check` reports what each reading's own
straight lines cost, and the largest is 36% of the pass budget, at 0.59 h on the plasma curve.

The passes are not a band too wide to miss. Run every curve at the 1500 mg arm and none of the
twenty lower-dose curves passes. Read the model's clock as the deposit declares it, one hundred
hours to the unit, and all thirty fail.

That last check bears on an open question. One of the repository's standing verification items asks
whether these deposits' time unit, declared as one hundred hours, is an error for one hour. The
tables answered it by area and time to peak. The figure answers it by shape: the paper plots this
model's output against hours, and the deposit matches all thirty curves point for point when its
clock is read as hours. `figure-check` still prints UNITS DISAGREE for every series, as it should.
The evidence is now stronger, but the question is an expert's to close, and the claims stay
assumption-qualified.

**And they are published.** The same day, the thirty curves became claims on the single-dose
entry's certificate, through a new `figure_claims` list on its claims record. `certify_model` judges
them with the same curve path `certify_curves` uses, now one shared function. The corpus carries 200
claims where it carried 170, and 185 reproduce where 155 did. The certificate is still not a clean
pass, for the reason every other claim on it is not: the clock.

## A paper with no table, and the first clean pass

The 27 blocked entries were all waiting on the same input: claims, which their papers state only in
figures. Sluka et al. 2016 is the first of them read. Its acetaminophen PBPK module
(BIOMD0000000619) is plotted once, Figure 4, as a black line over black clinical data squares.

**Reading it needed a second mode of the digitizer.** Colour separates nothing here, so the line is
followed by continuity from a column it has to itself. Every hollow square is found as two vertical
sides of one height a side's width apart, joined top and bottom, and blanked, so a column through one
is skipped rather than read off the square's edge. The first version jumped onto a square's top edge
at 0.6 h, and the next lost the line behind a square at 12 h because two equal neighbours read as
"flat". The slope is now taken over the last ten traced columns, and the tolerance grows with the
gap.

**The calibration checks itself against a label it did not use.** Grey ticks are counted up from
the frame's 0, each one unit on, so the half of them hidden under the line cost nothing. Long ticks
must land on multiples of five, which caught the first version scanning too short a band and
taking every y tick for a labelled one. The frame's printed top label,
20, is reached at 20.004. The ticks wobble by up to 1.8 px, a whole-pixel pattern from an image
scaled up from a smaller original, so evenness is bounded as a share of a step (3%) and not in
pixels.

**It is the corpus's first clean pass.** The deposit reproduces the curve at a normalized distance
of 0.0065, worst point 0.074 of scale, with no assumption: the figure is in µg/mL and the model in
mol/L, and the claim converts by the model's own `APAP_MW` and prints the factor. Twice the dose
does not pass, and the same comparison without the conversion fails. The reading spends 41% of the
band on its own straight lines, most of it in the first half hour, where four data squares sit on
the rising line. The certificate says so.

Blocked entries go from 27 to 26, and blind agreement from 0/31 to 1/31: this entry's label is
`reproduced`, and that is what it got.

## Three lines crossing, and the clock nobody checked

The same paper deposited a second model, and the figure that reads it is the other way a model's
curves are drawn. Figure 6 of Sluka et al. 2016 shows the sub-cellular metabolism module as three
black lines on white — acetaminophen falling, its glucuronide and its sulfate rising — crossing
each other twice, with no data markers at all.

**Followed one at a time, two of the three read the wrong curve.** The first version traced each
line on its own, and it worked until a crossing: where two lines meet, one stroke is both of them,
and a tracer that takes it inherits the other line's slope. The glucuronide left its crossing with
acetaminophen on acetaminophen's branch and reported its values to the end of the window — a
reading that is ordered, smooth, plausible and belongs to another curve. Tightening the search
radius fixed that one and left the sulfate doing the same thing eight minutes later. What fixes it
is not a tolerance: the three are followed **together**, each predicting where it is heading, and a
stroke that two of them both reach for is read as neither. Their traces resume on the far side and
the reading interpolates across the few columns a crossing costs — which is what the colour mode
already does for a line drawn under another.

**The thin line is never as black as the thick ones.** It peaks at 0.60 of full ink where the
others saturate, so the panel states the ink its lines are read at (0.55) rather than taking the
mode's default. That threshold is a hazard of its own: the axis ticks here are grey, inside the
frame, and a threshold low enough to catch them would hand a trace near the foot of the frame a
lattice of short strokes to follow. So the separation is measured instead of assumed — the darkest
pixel of any tick the calibration counted is reported beside the threshold (0.514 against 0.55),
and a panel that states a threshold below it is refused by name.

**The second half of it was a clock.** The figure is plotted over forty **minutes** and the deposit
states its time in **seconds**, so the reading and the run are sixtyfold apart. Nothing catches
that on its own: the window check compares numbers, and a reading that runs 0-40 covers a window of
0-39. A claim may now state a `time_scale` beside its `value_scale` — the factor, the unit it
converts to, and where the factor comes from — and the certificate prints it. All three curves
reproduce with it and all three fail without it.

**The check that should have caught it could not fire.** `time_unit_notes` compares a reading's x
axis against the model's own declared clock, and it said nothing here. A Level 2 model has no
`timeUnits` attribute: it states its clock by *redefining* the predefined `time` unit, which this
deposit does, and Reprolith read only the attribute — so every Level 2 model in the corpus was
reported as having stated nothing. It is read now, and deliberately only when the author redefined
the unit: Level 2's predefined default is the specification's statement and not the author's, and
taking it for one would put every Level 2 model in disagreement with every figure not drawn in
seconds.

**A reading has to reach the run's own start.** No column of pixels can: the leftmost one's centre
is already inside the frame. Figure 4's reading covered t=0 by luck — its least-squares calibration
happened to put the frame edge a pixel *before* zero. Here it landed a quarter of a pixel after,
and the claim could not be judged from the start of its own run. The two edges the ticks are
counted from carry their axis's zero — that is the statement the calibration is built on, read off
the picture rather than fitted — so on those two edges the statement is taken over the fit's
residual, and both numbers are printed so the gap is visible (0.00512 min and 0.0002 mmol/L here).
The other two edges stay the fit's, there being nothing stated about them.

BIOMD0000000624 reproduces all three curves at normalized distances of 0.0015 to 0.0022 with no
assumption. Blocked entries go from 26 to 25, and blind agreement from 1/31 to 2/31.

## The same defect in four more places, and what it cost

Reading a model's clock the Level 2 way was fixed above for one function. The shape of that defect
— *Level 3 moved a unit from a redefinable name onto an attribute, and only the attribute was read*
— was then swept across every reader of it, which is the habit this repository keeps because the
same shape has turned up in three modules in one day before.

It was in four more places, all inside `claim_units`, and the cost was measurable on the committed
corpus: **every timed claim on a Level 2 model had no unit at all**. An area's unit is its output's
times the run's clock and a time to peak *is* the clock, so with the clock unreadable the whole
composition came back `unstated` and no check could compare it against anything. Eight of the
deposits here are Level 2, and both Sluka ones state a clock — in the two different units their two
figures are drawn against. The model-level **substance** and **volume** defaults are the same story
in Level 2's other direction: a species that states no `substanceUnits` falls back to a model-level
attribute Level 2 does not have, so the oscillator's concentrations were unreadable too.

The carve-out is what keeps this from becoming a machine for inventing disagreements, and it is the
same one as above: Level 2 predefines `time` as the second and `substance` as the mole, and those
are the specification's defaults rather than the author's statement. Only a model that *redefined*
the name has said anything. An absence stays an absence — three of the six kinetic deposits still
report no unit after this, correctly, because they state none.

## The ensemble was a choice until somebody bought it

Every stochastic certificate this repository had published read `partially-reproduced`, and all
five said the same thing when asked why: *the mean judged here is the average of an ensemble
Reprolith sampled, not a number the paper's own run produced*. Five of the eight items in the
verification queue were that one sentence, filed under "not waiting on anyone" because no wording
in any paper clears a draw this engine made.

The queue's own note said what to look for: *what waits here can leave*. The spatial class's wall
left it when the cost of the substitution turned out to be computable. A draw's cost has been
computable here all along — the protocol line has reported the ensemble's own standard error for
months, and has told its reader how many more trajectories would make that bar small. Nobody had
bought any.

**The rule.** A draw stops being a choice the verdict rests on once its own error bar is within a
tenth of the band the claim is judged in — the same tenth the spatial class holds a finite grid
to. It is keyed on the **tolerance** and never on the claim's residual, which is the trap the
spatial class fell into first and the one that matters more here: a residual is partly *made of*
the sampling noise being measured, so a bar compared against the distance from an answer to its
verdict line would clear precisely when the draw was lucky.

**The purchase.** Four of the five ensembles were too small by the rule's own arithmetic —
`n × (bar / (0.1 × tolerance))²` — and were raised to meet it: 400 → 4,000, 1,600 → 11,000,
2,000 → 12,000, and the Fano factor's 4,000 → 85,000, which is what a spread statistic costs to
measure (its standard error is `sqrt(2/n)` of its value, so a tenth of a 5% band is eighty-five
thousand trajectories and three minutes). The fifth needed nothing: the reversible isomerization's
bar was already 0.42% of a 5% band, so that certificate had been qualified for a choice that could
not have moved it.

**All five now read `reproduced` with no assumption, and the engine-limit queue is empty.** The
cross-engine corroboration got stronger rather than weaker, which was the thing worth checking
before paying: at 400 trajectories the two Gillespie implementations agreed to 1.9 combined
standard errors and could not have seen a bias under 6.5%; at the new counts they agree to 0.5–1.0
and resolve a bias above 2.1%. A hidden disagreement would have grown with the sample; none did.

**And a ground-truth label was wrong.** Each of these entries expected `partially-reproduced`, with
`# qualified by sampling -> never clean` beside it — a label derived from how this engine happened
to behave rather than from the closed-form mathematics it cites as its source. It was wrong the day
a draw could be large enough to stop being a choice. The labels now say what the mathematics says,
`reproduced`, and a verdict that still carried the qualification would disagree with its label in
the stricter direction, which is what this class's siblings have always done.

One last thing the certificates stopped doing: saying both. A decisive draw used to print the
settling count — "~23,414 trajectories would put the sampling error a tenth of the way to the
nearest verdict line" — directly before the sentence saying nothing here needs buying. They answer
one reader's question, so now only one of them is printed.

## Re-reading the day's own diffs

Three things, all of them in work committed within the hour, which is the rate this repository's
record says to expect from re-reading a diff rather than trusting it.

**A function nothing called.** The discharge rule shipped with a companion, `sample_to_decide`,
that computed how large an ensemble would have to be to earn the discharge. Nothing in the package
called it; only its own test did. The question it answers is a good one, and it turned out to have
a better answer: the settling count the protocol line *already* advertises is conservative with
respect to the discharge rule. That count targets a tenth of the margin from the answer to its
nearest verdict line, and for a claim inside its band the margin is at most the band — so the
sample it names always brings the bar under a tenth of the tolerance too. A reader who buys the
advertised number gets the discharge. That is now an invariant with a test across the shape of
claim this class publishes, which is worth more than the function was: a line advertising a
smaller number than the rule needs would sell one thing and deliver another.

**A list whose name had stopped being true.** The stochastic front end collected `judged` claims to
build their assumptions from. A decisive draw is still judged and no longer collected, so the name
described the wrong set — the comment above it still said "only the claims a verdict was drawn
from". Renamed to what it holds.

**A check on the wrong side of a hole the day's other change opened.** `figure-check` runs before
any claim exists, so it cannot know that a claim will state a clock conversion. It compares the
reading's span against the document's run as numbers, and against a run in seconds a perfectly good
reading in minutes looks far too narrow — so the command told a curator their reading does not
cover the run, which would send them back to re-read a figure that was already right. The model is
the only file that says which unit the run is in, and the command already reads it for the clock
comparison. Where that comparison says the two files differ, a window shortfall is not a
shortfall: it is the unit question, and it now says so and names the conversion. It is still
reported, because a curator who does nothing has a claim that cannot be judged.

And one claim that was asserted and is now checked: `in_time_unit` says a positive factor is a
constant shift on a log10 axis, so which points a reading is joined between does not change. True,
and now tested — a log axis is the one a pharmacokinetic figure is most often drawn on, and a
conversion that quietly re-shaped every reference read off one would be hard to see.

## Twenty-four minutes of every run, compiling the same wheel

Not a defect in the engine, and worth writing down anyway, because it was visible on every run for
as long as anyone cared to look. CI's `engine` job takes six minutes on Python 3.11 and 3.12 and
**thirty-two** on 3.9 — and the split is not the tests, which take seven minutes there. It is the
install: twenty-four minutes of every single run compiling a dependency that ships no wheel for
that interpreter, for a result byte-identical to the last run's.

`actions/setup-python`'s pip cache keeps what pip downloads *and* what it builds, so the fix is two
lines per job keyed on `pyproject.toml`. It is on every job in all three workflows rather than only
the slow one: a cache that covers the job you noticed is a cache that stops covering the next one.
Nothing about what CI checks changes.

The reason it is in this file at all: the gates are how this repository knows anything, and a gate
that costs half an hour is one a person runs less often than one that costs six minutes. The cost
of a check is part of the check.

## The note that told a curator their file was wrong

Both unit notes — the x axis against the model's clock, the y axis against the unit the model
reads that curve in — ended with the same sentence: *so one of the two files is naming the wrong
unit*. It was true when nothing could convert a reading. It stopped being true the day a claim
could state the conversion, which was the same day the second of those notes started firing on
this corpus: Sluka et al. 2016 draw their acetaminophen curve in µg/mL against a model reading
mol/L, and their metabolism figure over forty minutes against a deposit whose clock is seconds.
Neither file is wrong in either case. A curator told one of them is goes and changes something
that was right.

So the notes name the remedy, and where the two units are commensurable they name the **factor** —
"state the conversion as the claim's `time_scale`, whose factor is 60", which is exactly what the
shipped claims state. Where they are not, the note says what the conversion needs instead of
inventing one: µg/mL against a molar concentration takes a quantity neither file carries, and
saying "a molar mass, say" is the difference between a finding and an instruction. The same
distinction this repository already drew for every "too few" abstention.

## The page nobody measured

`datasets/registry.html` is the one artifact here written to be *looked at*: the public list of
what reproduced and what did not. Its colours had never been measured against anything.

Four of them fail WCAG AA's 4.5:1 for body text, and they are not the decorative ones. The
`reproduced` green is **3.03:1**, the `partially-reproduced` amber **3.37:1**, the digest line
3.54:1, and the `blocked` grey 4.48:1 — the near-miss nobody notices and everybody squints at. The
first two are the most-read words on the page, repeated once per card for forty-one cards, and the
single thing a reader came for. Darkened to the nearest shade that passes while staying
recognisably green, amber and grey; the red was already at 5.14:1 and is unchanged.

The other half was the type scale. Left to the browser, `h3` is 1.17x body — so a card's title and
the sentence under it were the same size to within a sixth, which on a page of forty cards is the
difference between scanning and reading. Each role now steps at least 1.25x over the one below it.

Both are held by a test (`tests/test_registry_is_readable.py`) that computes relative luminance
from the generated page's own stylesheet rather than trusting the renderer's source, and measures
every colour against the *darkest* surface the page uses — the conservative reading, since a
lighter background would only flatter the numbers. Reverting one colour makes it fail with the
number: `#3a3 is 2.80:1 on #f6f6f6, under 4.5`. A colour someone nudges later reads fine to the
person who nudged it, which is the whole reason this is a test and not a note.

## A blocked entry, opened and measured instead of attempted

The twenty-five entries this repository still abstains on all carry one reason: no claim was
extracted, because their papers state their results in figures. That sentence is true and it is
not very useful — it says nothing about which of them is close and which is not reachable at all.
One was opened to find out (MODEL2301090001, Koeller et al. 2021's ICG liver-function PBPK), and
what came back was three separable facts where there had been one.

**Its model runs, and responds to its paper's own doses.** The deposit downloads per file — the
whole-archive download hands back zero-byte entries, which is worth knowing on its own — and under
the pinned engine, 0.5 mg/kg into the model's 75 kg default peaks at 16.4 µmol/l where that paper's
Figure 2G shows about 18. So this entry is blocked for want of a *claim*, not for want of a
runnable model, and the blocked list could not previously tell those apart.

**Its figure cannot be read at the resolution the publisher serves.** Figure 2 is twelve panels in
one 1084-pixel image. Panel G's plotting area is 234 pixels wide for seventy minutes, and the
2 mg/kg curve's entire rise — nought to 73.5 µmol/l, a hundred and ninety pixels of the y axis —
happens inside **one pixel** of x. The peak is what a pharmacokinetic claim is usually about. A
reading there would not be imprecise; it would have nothing to measure. The decay is coarse but
readable: eleven pixels from the peak to half of it, thirty-eight to a tenth.

**And there is a published alternative that is not a picture.** That paper's model and the code
that draws its figures are CC-BY 4.0 on GitHub, and its clinical data is in PK-DB. So the obstacle
is not a curator's afternoon; it is a resolution the journal does not serve, with a route around it
that would make this a dataset rather than a digitization.

Nothing was read and nothing was certified. The point of writing it down is that "needs figure
digitization" was doing the work of three different statements, one of which is a licensing
question (three of the remaining papers are CC BY-NC-ND, where redistributing the figure image is
the user's call and not a technical matter), one a resolution problem, and one simply a job nobody
has done yet.

## The day's own guards, put through the harness that breaks them

Eight guards were added to the package over this session's commits, and none of them was in
`mutation_check.py` — so the suite was green and nobody had asked whether it would go red. That is
the exact question this repository keeps a mutation harness to answer, and the record says adding
a day's guards to it has found them *unheld* twice before.

Not this time: all eight are killed by the tests written beside them. The ones worth naming are the
two that decide whether a certificate is qualified — `sampling_is_decisive` made always-false
(every stochastic certificate goes back to carrying an assumption) and always-true (nothing is ever
qualified again). Both are caught, in both directions, which is what makes the discharge rule
something other than a switch somebody could flip.

The harness gained a `--only <text>` filter in the same pass. Running two hundred and thirty-one
mutations to learn whether *one* new guard is held is the reason people skip asking, and the
weekly job still runs the whole list. A filter that matches nothing is an error rather than a clean
run — a check that quietly checks less is the shape this harness exists to catch, and that applies
to the harness itself.

## Counting the harness by module, and what engine.py was missing

The mutation list has two hundred and thirty-one entries and had **none at all** for `engine.py` —
the module that picks the grid, resolves the species column and decides whether a run happened,
and the one named in every class's judge revision. A guard removed there changes every number this
repository publishes. Counting guards by module is how the honesty invariants were found unheld
once before; the same count run again found this.

Six guards, and **four of them survived** — deletable with the entire suite green:

* **A run that cannot advance.** `duration <= 0` returns the initial condition and nothing else,
  and the metric layer reads that as the model's Cmax or its final value: a claim stated at its own
  starting point judges `reproduced` at relative error 0.0000 against a trajectory that never
  happened. Three classes refuse it at their own front ends; the one boundary they all pass through
  had nothing holding it. Infinity and NaN with it, which `duration <= 0` does not catch.
* **A time course with no steps**, whose grid is `duration * i / steps`.
* **`require_finite`.** The abandoned-run check catches a run the engine says it stopped; this one
  catches a run it says it finished where the numbers are not numbers — and the difference between
  the two matters to the verdict, since an intractable model is *blocked* here and not failed.
* **The bracketed spelling every published protocol uses.** Each certificate says `read=[CVen]`,
  which is the string a stranger re-running a bundle hands straight back to the engine. The
  acceptance of it was published on forty-one certificates and exercised by nothing. It is now
  tested by reading the spelling *off a committed certificate* and replaying it, rather than by
  spelling the species in the test — a test that wrote `[A]` itself would pass while the published
  form had stopped working.

The same pass turned up a **stale anchor**, which is the other half of what this harness is for:
the day's own change to the queue's engine-limit note moved the code a mutation was pointed at, and
the checker said so rather than quietly checking one fewer thing. Re-anchored onto the invariant
that replaced it — a note describing items when there are none.

## Two more guards nobody held, and one that could not be held

`estimation.py` — the re-fitting engine behind roadmap item 8 — had no mutation coverage either.
Five guards added, and the pass separated three kinds of result, which is what makes this exercise
worth repeating rather than a formality.

**Killed outright, so already held:** a fit with fewer observations than unknowns, a re-fit that
never converged publishing wherever the optimizer stopped, and a starting value the log scale
cannot take.

**Survived, so a real hole:** the divergence guard. A search that walks to e±300 around a positive
value is not converging on anything, and without the refusal the fit ends in an `OverflowError`
naming nothing — an obscure exception where a reader needs to be told which parameter left the
range. It is reached in the test deterministically, by *starting* outside the range rather than by
hoping an optimizer wanders there.

**And one that survived and should have.** The re-fit validates its overrides once before the first
objective evaluation, and the comment above that line said removing it "would let the optimizer
wander freely over a number nothing reads and report its last guess". That was never true: the
objective applies the same overrides on every evaluation, so an override that cannot reach the run
is refused with the same message from the first one either way. Measured rather than argued — the
line was removed and the identical `ValueError` came back. The line stays, because failing before
any simulation runs is worth one call; the comment now says what it actually buys; and the mutation
entry was re-aimed at the refusal that does the work, which lives in `certify.py` and had no entry
of its own.

A survivor is usually a missing test. It is sometimes a guard that cannot be the one that fires,
and the difference is worth the five minutes it takes to find out — writing a test for a redundant
guard would have left a test that passes whatever the code does.

## Every module over two hundred lines now has a guard in the harness

The count that started this is finished: `loop_notes.py` and `claims_template.py` were the last two
modules over two hundred lines with no mutation entry, and both are honesty surfaces — one audits
the record this repository keeps of its own defects, the other is what an author is handed.

The template's three refusals were all already held. The record's were not: **a note that names no
subject, and a note that cites no evidence, could both be constructed with the whole suite green.**
Those are the first two lines of the thing that makes the loop record a record rather than a
collection of assertions. A note with no subjects covers nothing and passes every audit it is put
through, because the audit asks which subjects are *uncovered* and a note claiming none makes no
claim to be wrong about.

The better find is what happened next. The first version of the second test matched on "cites no
evidence" — and passed with the refusal deleted, because the refusal one line further down says
"cites no evidence it can be held to", and the first string is a prefix of the second. The harness
caught it. *A quote that is not unique is a guard pointed at the wrong text* is a rule this
repository already applies to its loop-note citations and to the harness's own anchors; it is just
as true of a test's own pattern, and that was not written down anywhere until now.

The list is at 249 entries and every module over two hundred lines has at least one.

## The surfaces an agent and an author meet, counted the same way

Having covered every module over two hundred lines, the same count by *density* says where to look
next: `mcp_server.py` carried three guards for eighteen hundred lines and `ingest.py` one for eight
hundred. One is what an agent acts on immediately; the other is what a paper's artifact becomes
before anything is judged.

The agent surface came back clean — the length check that caps a lint request before it simulates,
the refusal of a call naming no paper, and the JSON-type check are all held. Worth knowing, and
worth the entries: a guard with a test today is a guard somebody can see is load-bearing tomorrow.

`ingest.py` had one survivor, and it is the distinction this repository works hardest to keep. Two
refusals sit one line apart: a concentration in a compartment of **unknown** size, and one in a
compartment that is not **unit**-sized. The first is a gap the author closes by stating a volume.
The second is this engine's limit — the rebuild is amount-based, and reading 4 mM in a 2 L
compartment as an amount of 4 would describe a different model. Delete the first and the second
fires in its place, because `None != 1.0` — so an author who had merely left a volume unstated was
told their model cannot be represented at all. Same exception type, same place, entirely different
instruction.

A survivor is not always a missing refusal. Sometimes the refusal happens and says the wrong thing,
and only a test that reads the message can tell.

## The judge's own band, and a test that passed for the wrong reason

`oracle.py` is named in every class's judge revision and carried five guards for thirteen hundred
lines. Five more added; four were already held, and the survivor is the one that matters most,
because it is the shape of the band every verdict is read against.

`0 <= reproduced_within <= partial_within` could be deleted with the whole suite green — and there
*was* a test for it. `test_invalid_tolerance_bounds_rejected` constructed `Tolerance(0.30, 0.10)`
with source `CLASS_DEFAULT`, which is refused for a different reason entirely: `(0.30, 0.10)` is
not one of the documented class defaults, so the thresholds guard raised and the ordering rule was
never exercised. The test passed, the guard was unheld, and nothing could tell the difference.

The consequence is not academic. A reviewer override of 0.4/0.2 is accepted with the guard gone,
and `verdict_for(0.3)` then returns **reproduced** on a claim that is not even *partially*
reproduced at that distance. The test now names the ordering in its match, uses a source that
isolates it, and asserts the verdict the inverted band would have produced — because the distance
between "a tolerance is ill-formed" and "a certificate says reproduced where it means the opposite"
is exactly one comparison in a constructor.

Three of the day's finds now share one shape: **a test that passes for a reason other than the one
it is named for.** A quote that is a prefix of a longer message, a refusal that fires in place of
its neighbour, a guard whose sibling raises first. None of them is visible in a green suite, and
all three were found by the same question — *would this fail?*

## The cache that could not have worked

The pip cache added earlier today did not help: `engine (3.9)` still spent twenty-three minutes of
its thirty-two compiling `python-copasi`, which publishes an sdist and no 3.9 wheel. The log says
why, and it is a better defect than the one it was meant to fix.

`actions/setup-python` keys its pip cache on the interpreter version and the hash of the files in
`cache-dependency-path`, and on nothing else. Every job here installs from one `pyproject.toml`, so
naming only that file gave **every job the same key** while they install different extras.
`python (3.9)` installs `[dev]` and finishes in four minutes; it saved its cache first, and
`engine (3.9)` then got a hit — on a cache with none of the wheels it needed. "Cache hit occurred
on the primary key" also means nothing new is saved, so the compile was always going to repeat.

Each job now names a file whose content is its own extras, so the hash differs. The content is also
the only place the extras each job installs are written down in one line, which is the second
reason to read it. A file whose only purpose is to be hashed drifts silently — nothing fails when
it is wrong, the cache just quietly stops being useful — so a test holds each marker to the
`pip install` line in its own job, and refuses two jobs that key on the same files.

Whether the compile actually disappears was a claim about the *next* run, and the next run made it:
`engine (3.9)` went from **32 minutes to 8**, the same tests and the same coverage, with the
twenty-three-minute build replaced by a cache restore. Two runs at 31 and 32 minutes sit either
side of it in the history, which is the comparison worth keeping — a number quoted without the
ones around it is a number nobody can check.

## The contracts the data structures are, held at last

The last batch of the coverage count reached the modules that define what a dossier element, a pin
and an evidence item *are*: `dossier.py` had one guard for four hundred and eighty lines,
`model.py` one for three hundred, `selection.py` two for five hundred. Six entries, one survivor,
and one anchor that matched two places — which the harness refuses as loudly as a survivor, because
mutating the first match silently stops checking whichever entry owns the second.

The survivor is small and exact: **an unattempted claim with no id**. A budgeted certificate lists
the claims it chose against, deliberately not as assessments carrying a spare verdict — `not-
evaluable` means Reprolith ran the claim and established nothing, while this one was never run, and
keeping the two shapes apart is what stops a counter or a badge turning "we did not look" into "we
looked and found nothing". That distinction is only usable if each row can be *named*. An anonymous
one tells a reader a claim was skipped and gives them no way to ask which.

Everything else in the batch was already held: an unstated unit presented as a value, an element
citing nowhere in the paper, a pin naming an engine with no version, an evidence item costing
nothing (so a budget bounds nothing) or worth a negative amount of evidence.

The list stands at 274 entries, up from 223 this morning. Eight guards that could be deleted with
the whole suite green are now held, across the engine, the judge, the re-fit, the intake, the loop
record and the certificate's own vocabulary.

## Two that would have published a spread that was not there

`population.py` is roadmap item 7's own engine and carried two guards for three hundred and
seventy-five lines; `footprints.py` is what claim-selection measures overlap with and carried one
for a hundred and eighty-four. Five entries, two survivors, and both are the same kind of mistake:
a thing that is *absent* being reported as a thing that is *zero*.

**A parameter that does not vary.** `simulate_population` refuses an empty variability list —
nothing varies, so every subject is the same run and that is a trajectory, not a population. A list
of entries whose CV is zero is the same population described a different way, and the refusal that
catches it could be deleted with the whole suite green. Without it the percentile bands come out as
a line and the certificate reports a spread the model does not have.

**A footprint nobody could derive.** A footprint is what a claim's value is computed from, and
overlap between footprints is the whole of how `select-claims` knows that three claims are one
piece of evidence shown three times. Hand it empty sets and every claim looks independent: a budget
that buys three overlapping claims is reported as buying three separate ones, which is precisely
the overstatement that capability exists to prevent. Returning `{}` for an artifact holding no
model is silent, and nothing downstream can tell "nothing overlaps" from "nothing was read".

Ten guards now, across eight modules, that a green suite said nothing about this morning.

## Every module that can carry a guard now carries one

The count that ran all day is finished. `revision.py`, `canonical.py`, `screening.py`, `seed.py`
and `supersession.py` were the last modules with no mutation entry, and two of them are worth the
trip on their own.

`supersession.py` describes what changed when a certificate is re-issued, and it checks four
things: the engine, its version, the algorithm, and the overall verdict. The **version** check was
tested; the **engine** check, one line above it, was not — and it is the bigger change of the two.
Numbers that move between COPASI and libRoadRunner moved because the solver did, and a lineage
reporting the verdict change without the engine change invites reading it as the model's.

Two modules will never have an entry, and that is now written down beside them rather than left to
look like a gap. `determinism.py` is two one-line digests and `enums.py` a set of names: there is no
branch a mutation could remove. And `supersession.chain`'s cycle break is excluded on purpose —
remove it and the test that injects a cycle loops forever, stalling the checker instead of
reporting anything. The invariant is real and tested; it is the *mutation* that is unusable.

**290 entries, from 223 this morning. Eleven guards that a green suite said nothing about are
held**, across the engine, the judge, the re-fit, the intake, the archive reader, the loop record,
the population engine, the selection's footprints, the certificate's own vocabulary and its
lineage.

## A third kind of figure, a licence this corpus had not met, and a model that runs but cannot be rebuilt

Benson et al. 2014 plot one thing their FAAH-inhibitor model does: brain CB1 receptor occupancy
after seven single oral doses, seven colours on one panel, no measured data anywhere on it. The
deposit (BIOMD0000000512) runs under the pin and its `Dose` parameter defaults to 10 — the figure's
own middle curve. Four of the six claimed curves reproduce, two are partial, and the entry comes off
the blocked list: 25 to 24.

**The licence was treated as a blocker and should not have been.** This paper is CC BY-NC-ND 3.0,
and that was reported as a question for the user. It is not one: this repository already
redistributes content under terms more restrictive than its own — the BiGG genome-scale models are
academic and non-profit use only — and carries each source's terms in its notices rather than
relicensing anything. An unmodified figure image, in the publisher's own bytes, is what BY-NC-ND
permits. What the licence *does* decide is a technical detail: the image is served as JPEG and must
stay that way, because re-encoding it to suit a PNG-only reader would be the one thing a
no-derivatives licence forbids. The reader takes JPEG now, and says why.

**The legend sits inside the frame**, drawn in the same seven colours as the curves, so every
column under it offered each curve a second place to be. A `blank` rectangle paints it out, and the
report says how many pixels of each colour went with it — checked first by measuring that no
saturated pixel sits above row 285 in any column right of the swatches, while every curve there
runs at row 493 or below.

**One curve is read and not claimed, and the distinction is not bookkeeping.** The 0.1 mg line is
near-black, and a colour trace gives each pixel to the line it fits best *among those listed* — so
the dark edge of a saturated curve fits "black over white" better than its own colour, and the
black trace is captured by whatever it passes under. Read, it reaches 11.1% where that curve never
exceeds 1.4%, and its own interpolation cost is 185% of the pass budget against 11–90% for the six
that are claimed. But dropping it from the manifest is *worse than leaving it*: its ink then goes
to the next-best colour and moves its neighbours — measured, the 3 mg curve's worst point goes from
0.43 to 0.73 of scale. Listed, it absorbs its own ink; unclaimed, nothing is certified from it.

**And the model runs but cannot be rebuilt.** Its species state concentrations in a 1.45 L brain
compartment, and this engine's reconstruction is amount-based in a unit compartment — the refusal
tested this morning, met in the wild the same day. Nothing about the verdict rests on it: the
claims are judged by running the file the author shipped, which is the adopt-and-verify path. What
is lost is the independent extraction, and with it the gap report and the footprints a budgeted
selection would read. That is **not** an author's omission, and it does not go in the gap report,
which reaches them under the heading *fix before you submit*; it goes on the certificate as this
engine's own limit — not load-bearing, so it withholds nothing and joins no queue, and
`author_can_close` false, because no wording in any paper clears it.

Two guards earned their keep here within hours of being written: the interpolation cost identified
the unreadable curve before any model was consulted, and the ingester's refusal said exactly which
compartment and why.

## A panel with no box, and a deposit that runs a different regimen from the one its notes said

Dwivedi et al. 2014 were blocked on one line of geometry: Figure 3a is drawn with an L of axes and
no frame, and the digitizer found panels only by their frames. It now locates one by its two axis
lines (`"axes": "open"`), measured from the picture like a frame is, and reads ticks drawn into the
panel (`"ticks": "inside"`). The four readings already committed regenerate byte-identical.

**Inward ticks are inside the plotting area, and that cost two defects before it was handled.** Their
JPEG fringe is a faint wash of colour, and the trace gives every such pixel to the line it fits
best: the week-8 tick pulled the cyan line's centre 360 rows down, a 15-point spike, and the
week-0 tick made the column where that line is covered by another look 388 pixels tall, so two
weeks of it were skipped instead of shared. Each tick is now painted out where the scan found it,
and the report counts what went with them — 77 fringe pixels of cyan, none of either other line.
A third came from the scan itself: the inward band started on the axis line's own anti-aliased
edge, and ringing where the red line crosses the axis read as a tick between two real ones. Both
regression tests were checked to go red against the code without each fix.

**The backlog's own note on this paper was wrong, and reading the event *assignments* rather than
their triggers is what showed it.** It said the deposit doses at weeks 0, 2, 4, 6, 8 and 10 and so
*is* the Q2W curve as shipped. The week-2, 6 and 10 events add `DoseQ2W`, which ships at 0: as
shipped, BIOMD0000000537 is the Q4W arm, at 300 mg and a Kd of 2.5 pmol/l. The figure is 560 mg
(BioModels' curation notes; 8 mg/kg for 70 kg) at the 1 nmol/l the paper says it assigned. Run so,
all three curves reproduce. Each override was measured rather than argued for: at the shipped Kd
the curves are 70-97 points of baseline away; at the shipped dose up to 30; at 60 or 80 kg instead
of 70 up to 10-12. Which rate constant carries the Kd change does not matter (0.04 points), so that
is stated in the claim rather than recorded as an assumption. The body weight and the deposit's
clock — it declares no time unit, which in Level 2 means seconds, while its triggers are in hours —
are recorded, load-bearing assumptions, and their stated bases are the curation notes and the
triggers, not the fit. So the certificate is partially-reproduced: placebo clean, the two antibody
arms qualified. Blocked entries go from 24 to 23.


## Faint axes, a gridline a dull line took for its own, and a third clean pass (2026-12-15)

Demin et al. 2013 (BIOMD0000000490) was the backlog's named next test: no closed box on any of its
figures. Its axes turned out to be an L, but drawn in a grey a third as dark as black, one pixel
wide, so the open-axes locator missed both lines by a hair (78 against a threshold of 87, 65.9
against 66). The fix is a measurement rather than a lower constant: sum the profile across the
line's three-pixel width, take each line's darkness along the half nearest the corner, and scale
line-following and tick detection by it. The faint band then needs its baseline taken off, because
its first row lies on the axis's own anti-aliased edge: 0.21 of ink everywhere along it, against a
scaled threshold of 0.235, and JPEG noise at one column read as a ninth tick.

The finding worth keeping is the gridline. Demin draws a grey gridline at every quarter day, and
grey over white fits the light edge of a dark, barely saturated colour. The purple 1,000 mg curve
(#5C4B78) read up to 3.6 points low at six of eight ticks while the three more saturated curves
were untouched, and the blanking report put a number on it: 1,219 pixels of gridline taken as
purple against 154-189 for each other colour. Painted out where the tick scan found them, the
errors went.

The deposit needed nothing assumed. It states its clock as a rule (`time_day = time / 1440`) and
its doses as parameters (`DOSE_zf`, `DOSE_ml`, a multiple-dose switch), so all four curves of
Figure 3a's short-scale panel reproduce at normalized distances of 0.022-0.024 as a clean pass:
blocked 23 → 22, blind agreement 2/31 → 3/31. One curve elsewhere disagrees and is not claimed:
Figure 3b's montelukast 10 mg line falls to about 4% at day 1 where the model gives 2.29, which is
the value Figure 2 shows for the same dose.

The same afternoon found why CI's 3.9 engine job had begun failing: python-libsbml 5.22.0 and
python-copasi 4.49 ship no cp39 wheel, so pip built both from source into a set that fails a dozen
tests and segfaults in libsbml's `deepCopy`, the crash 5.21.2 had been excluded for. The exclusion
named one patch release; the cap now names the last release with a 3.9 wheel, for 3.9 only.

## A log axis, an axis the curves hide, a comparison that starts late, and a deposit that restarts its fourth dose (2026-12-15)

Dwivedi et al. 2014's other three deposits were measured before anything was built. 535's Figure 4c
reads cleanly and still fails: its peaks are drawn at the model's values (about 1,140, 1,270 and 1,310
nmol/l against 1,173, 1,302 and 1,344), but each is a vertical stroke inside one pixel column, which
the trace skips and then interpolates across, a ramp the figure never shows. Letting each point match
the model anywhere within that column (11 h) still leaves a worst point of 0.63-0.73 against a 0.4
budget, so the comparison is not what is wrong; the interpolation across a skipped column is. That is
recorded in the roadmap and the certificate was not published.

534's Figure 2d had three obstacles, each now a measured capability. Its y axis is logarithmic, and
the reader already accepted `log10` while the digitizer could not calibrate one: it now fits the
ticks to the labels' logarithms. Its y axis is hidden, because every line's opening rise is drawn
straight up it and only a 14-row stub shows above the tallest curve; the corner is now measured from
the uncovered x axis, and the ticks are found over the covered column. And a log axis cannot draw the
zero each compartment starts at, so the reading begins at week 0.196. Curve claims gained
`judged_from`: the run still starts at zero, and only the comparison starts later, on one of the
run's own samples (a start between samples is refused, as SED-ML's reader already refuses a shifted
`outputStartTime`).

The liver reproduces (0.069), the GI tract is partial (0.101), and the deposit carries a defect its
curation image shows too: the week-12 dose event assigns `Metabolite_6` (the *initial* antibody,
1e-26) plus the dose, so the deposit runs a first dose again where the paper's figure adds a fourth.
Blocked 22 → 21. Every class's certificates moved revision, because `certify.py` changed, and were
regenerated.

## A dose drawn inside one pixel column, placed only as well as the picture places it (2026-12-15)

535's Figure 4c draws every dose as a vertical stroke from trough to peak inside one column. A reading of points
skips such a column and interpolates across it, a ramp the figure never shows, so its claims failed at
every peak (worst point 1.80 of scale) however right the model was. The digitizer now records each stroke
as the slice it fills and the values it covers, and a sample in that slice is judged against the range:
inside it agrees, outside it is charged the distance to the nearer end. Where the stroke sits along x is
only as precise as the picture draws it, and that is measured rather than chosen: the figure's two lines
jump for the week-8 dose two columns apart (zero at weeks 0 and 4), so a stroke is placed to two columns.

Both curves then reproduce (0.005 and 0.012) on the hours clock read for 537. The controls say what that
pass is worth. With the strokes ignored, both fail. At half the dose, or 1.4 times it, they are partial.
From 0.7 to 1.3 times the dose they pass, because the digitized-figure band is wide against tails that are
small on a 1,400 nmol/l axis. The figure checks the regimen's shape and its peaks to about 30%, and no
closer. Blocked goes from 21 to 20.

## A guard that refused a dose, and a label that was never a verdict (2026-12-15)

Koeller et al. 2021's ICG deposit gives its bolus through a **rate rule** on `IVDOSE_icg`. The override
guard refused it, on the ground that a parameter a rule determines is recomputed and the override
would not take. That is true of an *assignment* rule and false of a rate rule, whose target keeps its
own value as the rule's initial condition: the refusal rejected an override that moves the venous peak
from 18.6 to 74.3 umol/l. The guard now filters on `isAssignment()`, and the regression test checks
both directions — that the value lands in the document, and that the run moves with it, because a
guard loosened on an argument alone is how an override that does not take gets published as one that
did. The same shape sits in `_carry_state_forward`, where over-refusal only stops a run rather than
publishing something false; it is left alone and recorded here rather than changed unmeasured.

The certificate that followed is the corpus's first verdict **stronger** than its label, which the
agreement report calls a false pass and which is published under that name. The label is BioModels
curation status and this is a `MODEL` accession: it records that nobody curated the deposit, not that
the deposit fails. Ten of the thirty-one entries carry a label of that kind, and until now every one
of them was blocked, so the question never arose. The detector was not loosened to make the sentence
go away — `reprolith self-validation` still prints 'a false pass' — and the page that used to claim
'no false pass' now names the entry and states what its label is worth. A reader can check: the
certificate, the reading, the image and the controls are all committed.
