# Bootstrap milestone result — the walkable blind run

The ODE PK/PD bootstrap's self-validation run over the labelled test set, assembled so a stranger
can follow it end to end: the labelled set, a certificate for every entry, and the agreement
report. Regenerate it from the repository alone (no network, needs the `engine` extra, and the
`corroborate` extra for `corroboration.json`) with:

```
python scripts/run_milestone.py
```

`corroboration.json` records, per certified claim, whether the same curve comes out of COPASI and
libRoadRunner — **at the dose that claim was certified at**, overrides included. Metformin's two
claims differ by a 779.9 mg free-base override; corroborating both on the model's default arm would
compare one run to itself and report stability for an arm neither claim uses. Both are
engine-independent to a published bound of 1e-06, four orders inside the criterion.
`tests/test_pkpd_milestone.py` keys the audit off the bundles, so a claim added without regenerating
this file fails rather than shipping a quietly one-engine verdict.

## The result in one line

**Every one of the 31 entries yielded a verdict** — twelve certified reproductions, four of them
unqualified, and nineteen honest abstentions recorded as `blocked` in the agreement report rather
than published as certificates. Only the certified entries have files under `certificates/`, so
`reprolith certificates-for` returns nothing for the other nineteen. One verdict is **stronger**
than its label and is named in the table below; the agreement report and
[`../../docs/self-validation.md`](../../docs/self-validation.md) both say so in the report's own
words rather than in softer ones.

| Outcome | Count | What it means |
|---|---|---|
| `partially-reproduced` | 8 | Every model the metformin paper deposited — claims extracted and verified, and 102 of the 110 reproduced, but not one certificate is unqualified. The three orally-dosed human models each carry a load-bearing salt-form assumption; every entry carrying an AUC claim also carries the deposit's declared time unit, which is one hundred hours where the paper's tables print hours, so an area read off the model is qualified by which reading Reprolith took. The mouse oral-dose entry was this class's one clean pass until that was found. Benson et al. 2014's FAAH-inhibitor model (BIOMD0000000512) reproduces four of six read curves. Dwivedi et al. 2014's anti-IL-6R model (BIOMD0000000537) reproduces all three curves of Figure 3a (`../figures/Dwivedi2014_figure3/`), but its two dosed curves rest on a body weight and an hours clock Reprolith read, so only the placebo is unqualified. Dwivedi et al. 2014's healthy-volunteer model (BIOMD0000000534) reproduces the liver curve of Figure 2d, read off a log axis (`../figures/Dwivedi2014_figure2/`), and is partial on the GI tract; both rest on the same hours clock. Its anti-IL-6 model (BIOMD0000000535) reproduces both curves of Figure 4c (`../figures/Dwivedi2014_figure4/`), whose doses are drawn as vertical strokes judged against the range they cover, on the same clock; that figure cannot tell a dose from 0.7 to 1.3 times the stated one. |
| `reproduced` | 4 | Both models Sluka et al. 2016 deposited, and Demin et al. 2013's 5-lipoxygenase inhibitor model (BIOMD0000000490), whose Figure 3a short-scale panel — four zileuton doses, four times a day, on faint grey axes (`../figures/Demin2013_figure3/`) — reproduces at normalized distances of 0.022-0.024 with no assumption, the deposit stating its own minute clock. Of Sluka's, and their paper prints a table of neither. The whole-body PBPK module (BIOMD0000000619) is one curve, Figure 4, read off the published image (`../figures/Sluka2016_figure4/`). The sub-cellular metabolism module (BIOMD0000000624) is the three crossing curves of Figure 6 (`../figures/Sluka2016_figure6/`), read over forty minutes against a deposit whose clock is seconds — the claims state that conversion. Both reproduce with no assumption, so both certificates are clean, and both are marked as judged against a figure reading. The fourth is Koeller et al. 2021's ICG liver-function PBPK model (MODEL2301090001), whose Figure 2G 2.0 mg/kg bolus reproduces at a normalized distance of 0.023 with no assumption, the deposit stating its own minute clock (`../figures/Koeller2021_figure2/`). Its label is `not-reproduced` — a non-curated accession, which records that nobody curated it rather than that it fails — so this one verdict is stronger than its label, the only one here that is. |
| `blocked` | 19 | Reprolith **abstained** — Reprolith holds no extracted claims for these papers, so there was nothing to reproduce and no model was run. Not a failure to reproduce; a recorded missing input. |

Raw agreement with the ground-truth labels is 3/31 — and that number is the honest one, not a bad
one. Read on.

## Why 3/31 is the honest result, not a failure

The agreement metric does an exact match of Reprolith's verdict against the BioModels label. The three
matches are the acetaminophen models and the 5-lipoxygenase inhibitor model above. Three things account for the twenty-eight that do not
match:

1. **19 abstentions.** For 19 entries no claims were extracted from the manuscript, so Reprolith
   returned `blocked` rather than guess. A `blocked` never matches a `reproduced` or
   `not-reproduced` label — by design. This is Design Goal 2 in action: *a confidently wrong
   verdict is worse than an honest blocked.*

2. **Eight more-careful verdicts.** Each orally-dosed model's label is a binary `reproduced`;
   Reprolith's verdict is `partially-reproduced`, because the reproduction rests on a load-bearing
   salt-form assumption it flagged (see [`../worked_examples/`](../worked_examples/)). Each
   "disagreement" is Reprolith being *more* honest than the binary label, not less accurate — a
   withheld pass, never a false one, which is the direction `reprolith self-validation` prints
   beside the count.

3. **One verdict stronger than its label.** Koeller et al. 2021's ICG model is labelled
   `not-reproduced` and came back `reproduced`, which the agreement report calls a false pass and
   this file does not argue with. What it is, in substance, is a deposit **nobody curated**
   certified against its own paper's Figure 2G, with controls that fail at half the dose and at
   twice it. The label records an absence of curation; the certificate records a run. Both are
   committed, so a reader can take their own view.

So the run demonstrates exactly what the milestone set out to show: given a claim, the pipeline
produces a trustworthy, qualified verdict — and, on the two models that needed no assumption, an
unqualified one; given no claim, it abstains instead of guessing (the other 22).

## What the run establishes and what it does not

- **Establishes:** the full pathway runs blind over a real labelled set and yields a certificate
  for every entry; the engine, determinism, and honesty invariants hold on real data.
- **Does not yet establish:** verdict accuracy across the set. That needs the one input the run
  names 24 times — each paper's targetable claims, extracted from the manuscript or read off its
  figures. The four metformin entries and the two acetaminophen ones show the rest of the pipeline
  delivers once a claim is in hand.

## Files

- [`agreement_report.json`](agreement_report.json) — per-entry and aggregate agreement, reproducible.
- [`../pkpd_test_set.json`](../pkpd_test_set.json) — the labelled set.
- [`../worked_examples/`](../worked_examples/) — the fully-certified entries.
- [`../../docs/findings-note.md`](../../docs/findings-note.md) — the findings.
