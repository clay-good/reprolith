# Reading a figure's values in

Seven of the ten open-access papers in this repository's PK/PD test set state their results in
**figures** and nowhere else. Reading a paper's tables closes the rest, and reading its prose was
built and measured to close nothing further ([`findings-note.md`](findings-note.md)). Figures are
the whole of the remaining reach, and until now a claim whose values live in one abstained: the
oracle had the wider tolerance a figure deserves, ingestion had the claims — a shipped SED-ML
document says exactly which curves a paper shows — and nothing could supply a value.

This page is the intake half of that. **Reprolith does not digitize anything.** No pixels are read
here. A curator reads the curve off the picture with a plot digitizer, and what this handles is the
part the digitizer cannot: saying whether the reading is usable as a reference, and putting it on
the grid the run is sampled at.

## The file

One file is one figure panel: the axes are stated once, and every series in it was read off them.

```json
{
  "figure": "Figure 3A",
  "digitizer": "WebPlotDigitizer 4.7",
  "x_axis": {"minimum": 0, "maximum": 24, "unit": "h"},
  "y_axis": {"minimum": 0.01, "maximum": 10, "unit": "nmol/mL", "scale": "log10"},
  "series": [
    {"claim": "fig3a-plasma", "curve": "plasma", "points": [[0, 0.05], [2, 4.0], [24, 0.05]]}
  ]
}
```

Start from a template rather than a blank file, because the one mechanical part of this is also
the one nobody can guess — a claim id read off a SED-ML document is
`plot_0__plot_0_0_0__plot_0_0_1`, it has to match exactly, and a digitization paired with an id the
dossier does not carry is refused:

```bash
reprolith figure-template --sedml experiment.sedml --out figure3a.json
reprolith figure-template model.omex --out figure3a.json      # or straight from the archive
reprolith figure-template model.omex --plot plot_1 --out figure3b.json   # one panel of several
reprolith figure-template model.omex --out-dir figures/                  # ...or all of them at once
```

A document plotting more than one figure has to be told which panel this file is, and it lists
them rather than choosing. That is not fussiness: the axes are stated once per file, so two plots'
curves in one file means the second panel was read against the first panel's calibration —
ordered, smooth, plausible, and wrong by a constant factor. It is the failure the axis-range
refusal exists to catch, and it cannot see it once it is written into the file.

`--out-dir` writes one file per panel in a single command, each named for the plot it reads. The
boundary is the point, not the number of invocations — a four-figure paper is still four files, and
one that was already filled in is reported as replaced rather than quietly overwritten.

The template also carries the one piece of guidance that has to arrive *before* the reading — read
about twenty points per curve, and more where it bends — because a reading already taken cannot be
made finer without taking it again. The number comes from the measurement below.

It writes the ids and the curve each one plots, and leaves blank everything that is a *reading*:
the figure, the tool, both axis ranges, and every point. None of those can be derived from a
document, and a template that filled in an axis range would be stating what a picture shows.
Handed straight back, `figure-check` names every blank still left rather than refusing on whichever
one it reaches first.

`claim` is the dossier claim these values are the reference for. That pairing is the curator's:
no rule here decides that the upper curve of Figure 3A is the plasma claim rather than the liver
one, exactly as no rule decides which table cell a reported Cmax came from.

```bash
reprolith figure-check --series figure3a.json                          # the reading, on its own
reprolith figure-check --series figure3a.json --sedml experiment.sedml # ...and its pairing
reprolith figure-check --series figure3a.json model.omex               # or straight from the archive
reprolith figure-check --series figure3a.json --series figure3b.json model.omex   # every panel
reprolith figure-check --series figure3a.json --sedml experiment.sedml --model model.xml  # + clock
```

It reads the file, says what each series carries, and exits non-zero when it cannot trust one. It
runs no model and judges no claim, and it says so.

Handed the document as well, it checks the pairing itself against the curves that document plots.
That matters because the pairing is the half of the file a curator did not write freehand and
cannot verify by looking at it: the ids came out of a template, and a typo, a renamed model output,
or a digitization filled in against an older document produces a file that is internally perfect
and paired with nothing. The three refusals below that are *about the pairing* — an unknown claim,
a claim that already has values, a claim that is not a target — were reachable only from
`attach_digitized_values`, which is to say only from Python, and only once somebody else ran the
join. `figure-check` and the join now ask the same function, so the way in and the way out cannot
disagree about what a bad pairing is, and every fault is named at once rather than the first one
reached.

The document also states the *window* each curve is plotted over, and that is the second thing a
curator cannot see in their own file. Nothing here is extrapolated, so a reading that starts after
the run does — 0.5 h against a run from 0 — is internally perfect and cannot be used: the join
refuses it rather than padding the gap with the nearest value. Both numbers are on disk while the
curator is still at the terminal, so the refusal is made there instead of in Python afterwards. A
document running several time courses is one figure per window, so covering any one of them is
covering the one this panel was read off.

**And a reading states two units, neither of which anything compared.**

The y axis is the one a curator is likelier to get wrong, and no other check here can see it. This
paper's own document plots every tissue *twice* — once in mg on one panel and once in nmol on
another — so a reading of one panel paired with the other's curve is internally perfect, paired
with a curve the document really plots, covering the run, and off by six orders of magnitude. Given
the document and a model, each reading's y axis is compared against the unit the model reads *that
curve's own output* in: which element a curve reads is what the document says, and a species is
read as a concentration, so the unit is its substance unit over its compartment's. A curve plotting a *parameter* is read in that parameter's own unit instead, since a
time course carries both and either can be what a curve plots. Nothing is said about a curve
plotting an expression over several elements — no one declared unit is the unit of that.

**The x axis is the same question about the clock.** A reading is put on the run's
sample grid by its x values, so a figure read in minutes against a model running in hours produces
a reference that is ordered, smooth, plausible, and aligned to the wrong places. The window check
cannot see it: 0-120 covers 0-24 as numbers. Given a model — packaged in the archive, or `--model`
— each reading's x axis is compared against the unit the model states its time in, and the answer
names the factor between them.

Neither says anything it cannot establish. A unit this cannot parse is not evidence that two files
disagree — the opposite of how the same question is answered where *refusing* to compare is the
safe answer — so `nM`, `µM` and their neighbours are read as molar, and an axis labelled
"arbitrary units" is passed over in silence rather than accused.

Both are **reported, never a refusal**. Which of the two files names the wrong unit is not this
command's to decide, and there is a live example of the other one being wrong: every deposited
metformin model declares its time as `multiplier="3600" scale="2"`, which SBML reads as 360000
seconds, while the paper's figures and the shipped recipe are in hours. Refusing there would reject
a correct reading on the strength of a wrong declaration.

`figure-template` will not write two plots into one file, and a file written by hand or by an
older template still can — so the check reads it from the other side too: a file whose readings
come from two of the document's plots is refused there, because by then the axis ranges are filled
in and there is nothing left to notice.

One file is one panel and a paper is several, so `--series` repeats. Checked one at a time each
file reads as "the other three curves are unread", which is true of the file and false of the
paper — and one thing is invisible entirely: a file cannot pair two curves with one claim, but two
files can, and the join keys readings by claim id, so the second panel's curve replaced the first's
and one of the two readings was never used. Across panels that is a refusal now, on both sides of
the join.

Beside each series it prints what the document plots on that curve, next to the curator's own
label for it. Nothing compares the two — renaming `MAPK_PP` to "the upper curve" is ordinary — but
a reading of the *wrong curve of the right figure* is valid in every mechanical sense and passes
everything on this page, and those two words side by side are the only place a curator can see it.

Two things it reports rather than refuses. The curves the document plots that this file does not
read: a curator reads one panel at a time, and a partial digitization is the ordinary case — but a
report that said "clean" over one of four curves would read as four. And, when no document is
given, that the ids were **not checked** — a clean report standing in for a check nobody made is
the shape this repository has been caught by before.

## What it refuses, and why each one earns its place

| Refused | Why |
| --- | --- |
| A series naming no figure or no digitizer | A digitized point is a *measurement of a picture*. A reference value with no statement of where it came from is the defect this repository was already caught by once, in the other direction: a claim's Cmax recorded as a number its paper does not print. |
| A point outside the axes the curator states | Every digitizer works by calibrating two axis points and mapping pixels through them. Get that wrong and the values come out ordered, smooth, plausible and wrong by a constant factor — the most confident wrong answer available, and invisible to every check downstream. A reading off the top of its own axis is the cheapest evidence it happened. |
| Two readings at one x, or a single point | Two values for one place is not a curve, and one point is not one either. |
| Two curves paired with one claim | Which curve a claim reads is the curator's statement, and two of them is not one. Within a panel the reader refuses it; across two panels the pairing check does, since the join would otherwise keep whichever file it saw last. |
| Resampling outside the digitized span | Past the last point that was read there is no reference. Returning the last read value there compares the model against the edge of a picture. Given the document, `figure-check` says this while the curator can still act on it: a reading that does not cover a window the document runs is named there rather than at the join. |
| Giving values to a claim that has them | A curve plotted from a data file the archive ships carries the paper's own recorded series. Replacing that with a reading off a picture of it is a downgrade performed silently. |
| Giving values to a non-targetable claim | A `report`'s data set is retained non-targetable on purpose; handing it values promotes it into a result the paper never staked. That is a [tracked revision](../openspec/specs/paper-ingestion/spec.md), not a side effect of attaching a figure. |

## Onto the run's grid

A curve claim is judged point against point, so the reference has to sit on the run's own
`steps + 1` uniform samples over `[0, duration]`.

```python
from reprolith import read_digitized_figure, attach_digitized_values, curve_reference

series = read_digitized_figure(Path("figure3a.json").read_text())
claims = attach_digitized_values(dossier.claims, series, times=[24.0 * i / 100 for i in range(101)])
```

Between two read points the reference is a straight line **in the axis's own scale**. That matters
and is not cosmetic: an exponential decay is a straight line on a log axis and is recovered
exactly, while reading the same two points linearly puts the midpoint of a decade-wide gap 81%
high — and half of pharmacokinetic figures are drawn on log axes.

What is left uncovered is stated rather than fixed. A claim judged on a grid far finer than the
reading is being judged partly against the curator's interpolation, and the digitized-figure
tolerance — 0.20 pass against a printed number's 0.10 — is what covers it. So `figure-check`
reports the widest gap between readings as a fraction of the span, and does not judge it: how much
of a comparison rests on a straight line is the curator's to weigh, not a threshold this command
invented. The gap alone was shape-blind, though: it says how *much* of the comparison is
interpolated and nothing about how *wrong* the interpolation is, so a straight line read at three
points drew the same warning as a peak read at three. That term is now measured from the reading
itself — see [what the reading says about its own cost](#what-the-reading-says-about-its-own-cost)
below. Given the document `figure-check` says the same thing in the units
that decide it — a curve read at
three points and judged on a run sampled a thousand times has 998 samples resting on the straight
line between readings, and that sentence is the whole of the uncovered part made visible.

The reference kind is always `digitized-figure`. A value read off a picture cannot be recorded as a
printed number, so the wider band it must be judged in is not escapable by attaching it.

It does not run free in the other direction either, which is the direction that flatters a
reconstruction. A claim is a record with a `reference_kind` field, and writing `digitized-figure`
beside a value cited to a paragraph used to take a scalar's pass threshold from 5% to 15% with no
picture, no tool and no reading anywhere behind it — and the certificate then marked it
`[figure-reading]` and gave its reader nothing to weigh. A claim judged in the figure band now has
to name what read the figure. A reading that came through the join needs no extra field, because
the citation it carries already says it; a record typed by hand states a `digitizer`, and the
certificate cites it. A claim with **no** reference is untouched: the band is never consulted where
there is nothing to consult it against, and a document's plotted curve with no values is the
abstention this repository publishes rather than a reading nobody took.

## When the cost cannot be measured, which of the two reasons it is

A reading's interpolation cost is unmeasurable for two unrelated reasons, and the citation line the
certificate carries used to state them as one: *N points, too few to measure what its interpolation
costs*. That is right for a reading of two points, which is one straight line with nothing interior
to check it against. It is false for the other case — a reading of any length judged over a window
that happens to fall between two of its points — where the curator is told their five points are too
few, when five is not the problem and reading a sixth somewhere else would not fix it.

They are separated now, on the citation line and in `interpolation_cost`'s own result
(`unmeasurable_because`), and each says what to do: read more of the curve (three points are the
fewest that can check a join), or read a point inside the stretch the run is judged over. The
`figure-check` command says the same two things, and the comment there claiming the two-point case
was "the only unmeasurable case a series can reach" was false about the function directly above it.

## What a flawless reading costs

The reference between two read points is a straight line, so a reading is not free even when it is
perfect. That part is measurable with no paper and no picture: read a function whose value is known
everywhere at K points, resample it onto the run's grid, and compare it against the function itself
(`tests/test_digitization_interpolation_cost.py`). Nothing is wrong with the model in that
comparison, because there is no model.

| Curve, as read | K=5 | K=10 | K=20 | K=40 |
| --- | --- | --- | --- | --- |
| exponential decay, log axis | 0.0000 | 0.0000 | 0.0000 | 0.0000 |
| the same decay, read linearly | 0.0526 | 0.0114 | 0.0026 | 0.0006 |
| oral PK (absorption up, elimination down) | 0.2518 | 0.0916 | 0.0253 | 0.0063 |

Two things follow, and both are about the curator rather than the engine. An exponential read off a
log axis is recovered **exactly**, at five points or forty — the interpolation scale is not a
refinement. And a *flawless* five-point reading of the shape most of this literature plots misses
the curve it was read off by **0.25 against a 0.20 pass budget**: it would fail on its own, with no
model involved. At ten points the average is inside the budget and the worst point, rescaled the
way `judge_curve` rescales it, is at 94% of it.

This is about the **curve** band. A single value read off a picture — a peak height, a reported
Cmax — is judged in the scalar digitized band, and it has no interpolation for any of this to
measure. Its pixel-resolution half is measured separately, and it says something a curator can act
on before reading anything:

| One value read off a 600 px tall axis, half a pixel out | at the peak | at 1/20 of it | at 1/100 of it |
| --- | --- | --- | --- |
| linear axis, share of the 0.15 pass budget | 0.6% | 11% | 56% |
| log axis over three decades, same share | 3.9% | 3.9% | 3.9% |

On a linear axis a pixel is a constant *absolute* error, so what it costs depends on where in the
axis the value sits: below 0.56% of the span, half a pixel has spent the whole budget with no model
involved, and one pixel — a drawn line's width — does it below 1.1%. On a log axis a pixel is a
constant *ratio* and costs the same everywhere. So a single value read low on a linear axis is not
readable inside this band, and the same value on a log axis is
(`tests/test_digitization_scalar_cost.py`). The tolerance itself still stays declared: the
digitizer's *calibration* error is the other half of it, is not computed anywhere, and is what the
axis-range refusal exists to catch instead.

So the guidance is a number: read the bends, not the ends. By twenty points the cost is a seventh
of the budget and by forty it is a thirtieth. This measures the *interpolation* component only —
the tolerance itself stays declared rather than measured, because no certified claim has used a
digitized reference yet.

## What the reading says about its own cost

Every number above needs a function whose value is known everywhere, which is exactly what a
curator does not have. The same quantity can be estimated from the reading alone: drop each interior
point, rejoin its two neighbours the way the reference is joined, and measure how far that line
falls from the point the curator actually read. That residual is the curve's own curvature,
expressed in the units the verdict is expressed in, with no model, no paper and no assumed shape.
`interpolation_cost` computes it and `figure-check` prints it, as a share of the pass budget after
the same rescaling `judge_curve` applies to a worst point.

| Curve, as read | K=5 | K=10 | K=20 | K=40 |
| --- | --- | --- | --- | --- |
| oral PK — estimated share of the pass budget | 1.89 | 1.48 | 0.87 | 0.35 |
| the same curve's true share, measured against the function | 1.82 | 0.95 | 0.36 | 0.11 |
| exponential decay on a log axis, estimated | 0.00 | 0.00 | 0.00 | 0.00 |

It **over-states, in the safe direction**, and by a factor that is not constant: a leave-one-out
join spans two gaps where the reference spans one, so a smooth curve predicts 4x, and a coarse
reading does not get it — the doubled gap covers a different shape. Measured, the over-statement
runs from 1.0x at five points to 3.9x at forty. That is why nothing divides it down: a fixed
correction would under-state the cost four-fold exactly where the reading is worst.

That over-statement is about the curvature the reading *resolved*. What it cannot see at all is
curvature the reading never resolved: a spike falling entirely between two read points leaves no
residual at any read point, and no statistic computed from the reading can find it. So this is not
a bound on the true cost in general — it is a measurement of how much a reading disagrees with
itself, generous about what it can see and blind to what it cannot.

There was one more fence and it ran the other way; it is now closed by being told the run. The
residual is divided by the range of everything the curator read, while the claim is judged over the
run's window — which a reading is required to *cover* and so permitted to exceed. A reading
spanning 0-24 h judged on a run over 0-12 h was normalized by a range the verdict never uses, and
measured on a curve that barely moves over the judged half and swings over the unjudged one, that
divided the number by 2.3x too much. So the window is now a parameter: only the bends inside it are
measured, and only the reference inside it sets the scale.

Both places that report the cost have the window and neither guesses it. `figure-check` reads the
runs off the document it is given, and where a reading covers more than one it reports the **worst**
of them rather than picking one — which run a figure was read off is not something the file says,
and taking the worst cannot under-state. The join has no such ambiguity: the grid it resamples onto
*is* the window, so a certificate quotes the cost of the comparison it published. Without a
document there is no window at all, and the whole reading is measured with the report saying so —
inventing a window would state what a run does from a picture of it.

The table above was measured with the two windows equal, which is what `figure-template` produces.

Three things it buys that the gap could not. A straight line and a log-axis exponential score
exactly zero however coarsely they are read, so the false alarm goes away. The false *reassurance*
goes with it, and that is the larger half: ten evenly spaced points span 11% each, below the 20%
gap the old warning fired at, and a ten-point reading of an oral PK curve spends about one and a
half times the whole pass budget — geometry could not see it, because the cost is in the bend. And
when a reading does cost too much, the report names the **x where it bends most** — the place to
add points — rather than only saying that more are needed.

The published guidance then falls out of the curator's own data rather than an assumed shape: an
oral PK curve clears the budget at twenty points and not at ten, which is what the known-function
table above already said.

## What the certificate then says

The join runs end to end: a SED-ML document says which curve the paper plots, the curator's file
says what that curve read, and the certificate carries a verdict where it used to carry an
abstention. The claim line names both halves and marks itself, so a reader can see the number was
read off a picture rather than printed:

```
  [c0] A: reproduced [figure-reading] (source SED-ML plot2D 'plot_0' (Figure 1), curve 'c0';
      values from Figure 1, A (digitized from the figure with WebPlotDigitizer 4.7;
      7 points, its own interpolation spending 0% of the pass budget)
      via curve-normalized-distance, tol=reproduced<=0.2, partial<=0.4 (class-default))
```

The marker earns its place because the widened band was previously invisible as a *reason*: the
human form printed `<=0.2` and nothing said it is `<=0.2` because the reference is a measurement of
a picture. Only figure-read claims carry it, so no certificate already published renders
differently.

The cost travels with it, and for the same reason. `figure-check` measures it for the **curator**,
and the curator is not who the certificate is for: a reader saw `[figure-reading]` and a band twice
as wide, and could not see whether the reading itself had already spent that band or none of it. A
`reproduced` at 0.20 against a reading whose own straight lines cost 0.15 is a different fact from
one against a reading that costs 0.001, and the certificate said the same thing for both. It says
both now, because the source line is the only part of a reading that reaches a certificate.

The 0% above is real and not a placeholder: that curve is an exponential decay read off a **log**
axis, where the reference's own interpolation is exact at any spacing. Seven points would have cost
38% of the budget read flat, and the certificate now distinguishes the two.

It is the cost over the grid this claim was judged on, not over the file the reading came from. A
reading may extend past the run, and a bend out there — with the range it adds to the scale — is
not part of what the certificate is reporting on. Measured on a reading that bends inside the run
and climbs after it, the two differ by 2.1x, in the direction that quotes a cheaper reading than the
one judged.

`tests/test_digitized_figure_end_to_end.py` walks that path with nothing hand-written between the
document and the certificate — and shows the other side of it, which is worth stating plainly: the
figure band is **wide**. A model decaying half as fast as the curve it is judged against still
passes it (normalized distance 0.18 against a 0.20 budget), because the distance is measured
against the reference's own range and a decay's disagreement lives in a tail that range dwarfs. The
[loop record](discipline-loop.md) already calls that tolerance declared rather than measured. This
is the first thing to exercise it, and it is a test rather than a certificate.

## The other side of it, told to the author

The same fact is worth saying before a paper is published rather than after. `archive-check` lists
every curve a document plots with no values behind it, says what that costs a reproducer, and names
the cheap way out — ship the series as a data file the document points at. It is reported and never
gated on: a document that plots its curves is doing what SED-ML is for, and an archive marked "not
ready" for it would tell almost every honest author their work is broken. See
[`author-check.md`](author-check.md).

## The limit that remains

**Four published figures are in this corpus now, and all four are on published certificates.**
Figure 5 of Zake et al. 2021 is read: thirty curves, the paper's own model simulations of ten
tissues at three doses (`datasets/figures/Zake2021_figure5/`). The reading is a curator's, taken
with `scripts/digitize_figure_panels.py`, which locates the frame, ticks and lines in the image and
takes only the tick labels by eye. Nothing under `python/` reads a pixel. Before any model runs it
is checked against the paper itself: every read peak is within 2.2% of the peak Table 6 prints for
that curve. Then the deposited model reproduces all thirty, at normalized distances of 0.006 to
0.027 against the 0.20 figure band. The same readings fail at the wrong dose and under the clock
the deposit declares (`tests/test_figure_reading_zake2021.py`, and the findings note's
"The first published figure, read and judged").

All thirty are claims on the BIOMD0000001028 certificate now, beside the table's numbers. An entry
states them as `figure_claims` in `datasets/pkpd_claims.json`, each naming its digitization file
and the window it is judged on, and `reprolith.figure_claims` turns one into a curve claim with
`digitized-figure` pinned as its reference kind.

The second is the first that took an entry off the blocked list. Sluka et al. 2016 print no table
of what their acetaminophen PBPK module does; Figure 4 is its one curve, drawn as a black line over
black data squares (`datasets/figures/Sluka2016_figure4/`). Colour cannot separate those, so the
digitizer's dark-line mode follows the line by continuity and blanks every square, skipping a column
that runs through one rather than reading the square's edge as the line. Its calibration counts
grey ticks up from the frame's 0, so ticks hidden under the line cost nothing, and it lands the
frame's printed top label of 20 at 20.004 without having used it. The figure is in µg/mL and the
model in mol/L: the claim states the factor that converts one to the other and where it comes from
(the model's own molar mass), and the certificate prints it. The deposit reproduces the curve at a
normalized distance of 0.0065 with no assumption, so this certificate is the corpus's first clean
pass, marked `[figure-reading]`. The reading's own straight lines spend 41% of the band, most of it
in the first half hour, where the data squares sit on the rising line and hide it.

The third is the other deposit of that same paper, and the figure that reads it is the other way
three curves get drawn: **three black lines on white, crossing twice, with no markers at all**
(`datasets/figures/Sluka2016_figure6/`). Colour cannot separate them and continuity alone cannot
either — where two lines meet, one stroke is both of them, and a tracer that takes it inherits the
other line's slope and leaves on the wrong branch. That is not a hypothetical: traced one at a
time, two of these three ended up on the acetaminophen curve, reading its values under their own
names. The digitizer's dark-lines mode follows them **together** instead: every line predicts where
it is heading, a stroke two lines both reach for is read as neither, and the reading interpolates
across the few columns a crossing costs — the same thing the colour mode does for a line drawn
under another. The thin curve of the three never reaches the ink the thick ones are read at, so the
panel states its own threshold, and a threshold low enough to swallow the axis ticks is refused by
measuring them rather than assuming the separation.

That figure also needs the **other** axis converted, and it is the axis a reader is least likely to
check. It is plotted over forty minutes and the deposit states its time in seconds, so reading and
run are sixtyfold apart until something says so — and the window check cannot see it, because a
reading that runs 0-40 does cover a window of 0-39 as numbers. A claim may state a `time_scale`
beside its `value_scale`: the factor, the unit it converts to, and where the factor comes from,
printed on the certificate. All three curves reproduce with it (normalized distances 0.0015 to
0.0022) and all three fail without it, which is what the conversion is worth. The check that would
have caught the mistake unaided fires now too: a Level 2 model states its clock by redefining the
predefined `time` unit rather than through a `timeUnits` attribute, and until this entry Reprolith
read only the attribute — so every Level 2 model was reported as having stated nothing.

One thing the conversion needed on the *curator's* side, because `figure-check` runs before any
claim exists and cannot know a factor is coming: a reading in minutes against a run in seconds
looks far too narrow for it, and being told so would send a curator back to re-read a figure that
is already right. Where the model says the two files are in different units, the command reports
the unit question instead of a short reading — and still reports it, since a curator who does
nothing has a claim that cannot be judged.

**The third is seven curves in seven colours, and the first under a licence more restrictive than
CC BY.** Benson et al. 2014 plot brain CB1 receptor occupancy at seven single oral doses
(`datasets/figures/Benson2014_figure5/`), with no measured data on the panel at all. Three things
it needed. Its **legend sits inside the frame**, drawn in the curves' own colours, so a `blank`
rectangle paints it out and the report says how many pixels of each colour went with it. Its
**0.1 mg curve is read and not claimed**: near-black, it cannot be told from the dark edge of a
saturated line — its own interpolation cost says 185% of the pass budget against 11–90% for the
six that are claimed — but *removing* it from the manifest is worse than leaving it, because every
pixel goes to the colour it fits best among those listed and its ink would move its neighbours
instead. And the image is **JPEG**, kept in the publisher's own bytes: re-encoding it to suit a
PNG-only reader is the one thing a no-derivatives licence forbids.

Four of the six claimed curves reproduce and two are partial — both on the steep descent, where
the worst *point* crosses the band while the distance over the whole curve is a twentieth of it.
That model also runs without being rebuildable: its species state concentrations in a 1.45 L
compartment and this engine's reconstruction is amount-based, so the certificate carries a stated
limit of its own and no gap report, because being unable to re-extract an artifact is not the
author's omission.

**The fourth has no box at all.** Dwivedi et al. 2014's Figure 3a (`datasets/figures/Dwivedi2014_figure3/`)
plots simulated serum CRP under placebo and two antibody regimens on a panel drawn with only a y
axis and an x axis, and the digitizer could locate a panel only by its frame. With `"axes": "open"`
it locates one by those two lines instead, still from the picture: the leftmost column inked down
most of the crop, the lowest row inked across it, and where each line ends. Its ticks are drawn
*into* the panel (`"ticks": "inside"`), so each is painted out where the scan found it before the
trace — their JPEG fringe is colour a line would otherwise be given, and unpainted the week-8 tick
put a 15-point spike in one curve. Two labelled ticks cannot be seen, one under the placebo line
and one in the corner, and the labels leave them out; the calibration still checks that, because
the gap is uneven where a wrong label set would be even (refused at 43-71% of a step). The lines
are drawn from the y axis, a sixth of a week before week 0, so the reading keeps those columns
rather than snapping an origin onto the tick — the snap was tried, and its own check refused it.

All three curves reproduce, at settings the deposit does not ship: as shipped it is the Q4W arm at
300 mg and a Kd of 2.5 pmol/l, while the figure is 560 mg at the 1 nmol/l the paper states. Each
override is measured to matter, and the two the paper does not state outright — the body weight
behind 560 mg, and the hours the deposit's clock runs in — are recorded assumptions, so the
certificate is partially-reproduced with a clean placebo beside two qualified passes.

**The fifth has axes a third as dark as black.** Demin et al. 2013's Figure 3a
(`datasets/figures/Demin2013_figure3/`) draws its short-scale panel on an L of light grey lines, one
pixel wide, with a grey gridline at every quarter day and coloured dosing arrows above the curves.
The manifest says so (`"axes": "open-faint"`, `"gridlines": "at x ticks"`), and the digitizer
measures the rest: each line's darkness (0.29 and 0.43 of black), the ticks against thresholds
scaled to it, each gridline where the tick scan found it. Painting the gridlines out was not
cosmetic. Before it, the purple 1,000 mg curve, the least saturated of the four, took 1,219 pixels of
gridline grey for its own and read up to 3.6 points low at six of the eight ticks. The four lines
leave the origin together, so the panel states a common origin at day 0.

All four reproduce with no assumption. The deposit states its own clock as a rule
(`time_day = time / 1440`) and doses through its own `DOSE_zf`, so the claims state settings the
model already names. This is the third clean pass in the PK/PD set.

What remains is the other twenty-two blocked entries' papers, whose results are only in figures
and still unread.
