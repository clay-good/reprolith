#!/usr/bin/env python3
"""Break a guard on purpose and check that a test notices (the discipline loop's 8.2 method).

A test that passes tells you nothing about whether it would fail. This runs the other direction:
each entry below removes one guard from a *copy* of the package and asserts that the named tests go
red. A guard whose removal nobody notices is a guard with no test, however green the suite looks.

Every mutation here corresponds to a defect that was real once — a term silently dropped, a schema
published and not enforced, an inert attribute read as a value — so this is also the list of things
this repository has already been wrong about.

Two ways to fail, and the second matters more than it looks:

* a mutation **survives**: the guard has no test, or the test does not reach the case that makes it
  load-bearing. One of these was found that way — the manuscript check's suppression of a
  model-computed parameter had a test that passed with the branch deleted, because it never gave
  the document a value to run;
* a mutation's **anchor is gone**: the code moved and this list did not. Reported as a failure, not
  skipped. A checker that quietly counts fewer things than it did last week is the shape of defect
  it exists to catch;
* a mutation's **anchor is ambiguous**: it matches more than one place, so the replacement lands on
  whichever comes first and the entry owning the other site stops being checked. Also a failure —
  a quote that is not unique is a guard pointed at the wrong text.

Needs the engine extra (the tests it runs do). Run from the repo root:

    python scripts/mutation_check.py
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]

#: ``(what removing it means, module, (anchor, replacement), tests that must go red)``.
#:
#: One shape does not belong here: a guard whose absence makes a test **hang** rather than fail.
#: `supersession.chain` breaks on a digest it has already seen, and `tests/test_supersession.py`
#: injects a cycle to prove it — remove the break and that test loops forever, which stalls this
#: checker instead of reporting anything. The invariant is real and tested; it is the *mutation*
#: that is unusable, because this harness runs a suite to completion to decide what a guard is
#: worth.
MUTATIONS: list[tuple[str, str, tuple[str, str], list[str]]] = [
    (
        "the certificate a person reads cannot tell this engine's limit from the paper's omission",
        "render.py",
        ('            ours = asm.get("author_can_close", True) is False',
         "            ours = False"),
        ["tests/test_verification_escalation.py"],
    ),
    (
        "the documented gap-closing route cannot say a gap is this engine's limit",
        "reconstruction.py",
        ("        author_can_close=author_can_close,\n    )", "    )"),
        ["tests/test_reconstruction.py"],
    ),
    (
        "a population's own ensemble is billed to the author as a value their paper could state",
        "certify.py",
        ("            author_can_close=False,\n        )\n        for claim in claims",
         "        )\n        for claim in claims"),
        ["tests/test_ensemble_assumptions.py"],
    ),
    (
        "the fix list's summary row asks for values the row above it says nothing can clear",
        "presubmission.py",
        ('                "fix": _rollup_fix(named),',
         '                "fix": "state the assumed values listed above explicitly, so these '
         'need not rest on them",'),
        ["tests/test_ensemble_assumptions.py"],
    ),
    (
        "a queue item id the certificate itself names is replaced by a derived hash",
        "verification.py",
        (
            "    if assumption.verification_item:\n        return assumption.verification_item",
            "    if False:\n        return assumption.verification_item",
        ),
        ["tests/test_verification_escalation.py"],
    ),
    (
        "one solver limitation asked by three claims becomes three items to answer three times",
        "verification.py",
        ('    return f"verify:{question_fingerprint(assumption)[:12]}"',
         '    return f"verify:{assumption.id}@{question_fingerprint(assumption)[:12]}"'),
        ["tests/test_verification_escalation.py"],
    ),
    (
        "this engine's own limits are ranked as questions waiting on an expert",
        "verification.py",
        ("            if assumption.author_can_close:", "            if True:"),
        ["tests/test_verification_escalation.py"],
    ),
    (
        "an assumption the certificate says is under review is left out of the queue",
        "verification.py",
        (
            "            if not assumption.load_bearing and not assumption.verification_item:\n"
            "                continue\n            item_id = _item_id(assumption)",
            "            if not assumption.load_bearing:\n"
            "                continue\n            item_id = _item_id(assumption)",
        ),
        ["tests/test_verification_escalation.py"],
    ),
    (
        "the gap report says a value is under review only where somebody wrote an id by hand",
        "render.py",
        (
            "        awaits = asm.verification_item is not None or "
            "(asm.load_bearing and asm.author_can_close)",
            "        awaits = asm.verification_item is not None",
        ),
        ["tests/test_verification_escalation.py"],
    ),
    (
        "a backlog blocker is ranked by every block in an entry's history, not its current one",
        "catalog.py",
        (
            "                (t for t in reversed(entry.history) "
            "if t.to_state is LifecycleState.BLOCKED),",
            "                (t for t in entry.history if t.to_state is LifecycleState.BLOCKED),",
        ),
        ["tests/test_backlog_blockers.py"],
    ),
    (
        "a window the run does not reach reads as an area of zero or a traceback",
        "certify.py",
        ("    if len(kept) < 2:", "    if False:"),
        ["tests/test_certify.py"],
    ),
    (
        "a limit of Reprolith's own run heads the author's fix list as their most urgent job",
        "presubmission.py",
        (
            '        if (assessment.fault_hypothesis or "") == Fault.METHOD.value:',
            "        if False:",
        ),
        ["tests/test_presubmission.py"],
    ),
    (
        "an assumption the author closes by correcting is answered with 'state it explicitly'",
        "presubmission.py",
        ("                        asm.closed_by\n", '                        "" or\n'),
        ["tests/test_presubmission.py"],
    ),
    (
        "a verdict the run's own sampling could flip is published as if the model decided it",
        "certify.py",
        (
            "        settled = settled and change <= nearest_boundary",
            "        settled = settled",
        ),
        ["tests/test_auc_convergence.py"],
    ),
    (
        "a time to peak is read in the output's unit rather than in the model's clock",
        "manuscript_values.py",
        (
            # A set since `period` joined it: both metrics are lengths of time, and keying the
            # branch on one name composed a *concentration* for the other.
            "    if metric in _CLOCK_METRICS:",
            "    if False:",
        ),
        ["tests/test_claim_units.py"],
    ),
    (
        "an area the paper took over one dosing day is judged over the whole run",
        "certify.py",
        (
            "    times, values = _window_of(times, values, window)",
            "    times, values = times, values",
        ),
        ["tests/test_certify.py", "tests/test_twice_daily_shortfalls.py"],
    ),
    (
        "an exported document states a whole-run area for a claim taken over part of it",
        "export.py",
        ("    if step.window is not None:", "    if False:"),
        ["tests/test_export.py"],
    ),
    (
        "the not-ready sentence describes one cause while the flag was set by four",
        "presubmission.py",
        (
            '    return [text for key, text in _NOT_READY_REASONS if present[key]]',
            '    return [text for key, text in _NOT_READY_REASONS if present["gaps"]]',
        ),
        ["tests/test_presubmission.py", "tests/test_surface_honesty.py"],
    ),
    (
        "the parameters check words its refusals for the other file, and names the wrong command",
        "cli.py",
        (
            '_claim_records(Path(args.parameters), args.accession, holds="parameters")',
            "_claim_records(Path(args.parameters), args.accession)",
        ),
        ["tests/test_cli.py"],
    ),
    (
        "a template replaces work the author filled in by hand and prints a plain success line",
        "cli.py",
        (
            '    return ", replacing what was there" if replaced else ""',
            '    return ""',
        ),
        ["tests/test_cli.py"],
    ),
    (
        "a budgeted certificate takes the clean pass while claims went unattempted",
        "certificate.py",
        (
            "        if qualified or load_bearing or awaiting or unattempted:",
            "        if qualified or load_bearing or awaiting:",
        ),
        ["tests/test_budgeted_certificate.py"],
    ),
    (
        "a certificate both judges a claim and says it never attempted it",
        "certificate.py",
        ("    if selection is None:\n        return", "    return"),
        ["tests/test_budgeted_certificate.py"],
    ),
    (
        "a certificate's selection is left out of the content it is digested from",
        "model.py",
        (
            '            **({} if self.selection is None else {"selection": self.selection.to_dict()}),',
            "",
        ),
        ["tests/test_budgeted_certificate.py"],
    ),
    (
        "a footprint reaches the selector without saying whether a walk or a person produced it",
        "dossier.py",
        ("        if self.footprint and self.footprint_origin is None:", "        if False:"),
        ["tests/test_claim_selection.py"],
    ),
    (
        "claims resting on one recorded assumption are counted as independent of it",
        "selection.py",
        (
            "                frozenset(ASSUMPTION_PREFIX + name for name in claim.rests_on_assumptions)",
            "                frozenset()",
        ),
        ["tests/test_claim_selection.py", "tests/test_assumption_overlap.py"],
    ),
    (
        "two uncharacterized claims become exact duplicates for sharing one assumption",
        "selection.py",
        ("                if claim.footprint\n                else frozenset()",
         "                if True\n                else frozenset()"),
        ["tests/test_claim_selection.py"],
    ),
    (
        "the assumptions a claim rests on are dropped when a dossier is loaded",
        "persistence.py",
        ('                rests_on_assumptions=frozenset(c.get("rests_on_assumptions", ())),\n', ""),
        ["tests/test_claim_selection.py"],
    ),
    (
        "a budgeted certificate says its assumptions are the only reason it is not a clean pass",
        "render.py",
        ("    if cert.selection is not None and cert.selection.unattempted:\n        return False\n",
         ""),
        ["tests/test_certificate_headline_reconciles.py"],
    ),
    (
        "an LP bound is published at the machine's own last places",
        "corroboration.py",
        ("    distance = max(measured, _LP_NOISE_FLOOR)", "    distance = measured"),
        ["tests/test_fba_corroboration.py"],
    ),
    (
        "a partial SAT model is compared against a complete state",
        "corroboration.py",
        ('    if missing:\n        raise ValueError(\n            "the independent solver returned a model that leaves "',
         '    if False:\n        raise ValueError(\n            "the independent solver returned a model that leaves "'),
        ["tests/test_logical_corroboration.py"],
    ),
    (
        "the corroboration draws report the best measurement instead of the worst",
        "corroboration.py",
        (
            "    distance = max(max(measure() for _ in range(draws)), _CURVE_NOISE_FLOOR)",
            "    distance = max(min(measure() for _ in range(draws)), _CURVE_NOISE_FLOOR)",
        ),
        ["tests/test_corroboration.py"],
    ),
    (
        "the manuscript check reads a parameter the model's own math determines",
        "manuscript.py",
        ("            if parameter in computed:", "            if False:"),
        ["tests/test_manuscript_mismatch.py"],
    ),
    (
        "the manuscript check calls an output unrecorded on a document it cannot read",
        "manuscript.py",
        (
            "elif observations_readable and claim.species not in observed:",
            "elif claim.species not in observed:",
        ),
        ["tests/test_manuscript_mismatch.py"],
    ),
    (
        "the MCP server stops enforcing the input schema it publishes",
        "mcp_server.py",
        ("            _validate_arguments(name, arguments)", "            pass"),
        ["tests/test_mcp_server.py"],
    ),
    (
        "the MCP server reaches .get on positional params",
        "mcp_server.py",
        ("        if not isinstance(params, dict):", "        if False:"),
        ["tests/test_mcp_server.py"],
    ),
    (
        "a paper lookup naming no identifier answers 'no certificates'",
        "mcp_server.py",
        ("    if not named:", "    if False:"),
        ["tests/test_mcp_server.py"],
    ),
    (
        "the archive check counts the claims it was handed as checked",
        "presubmission.py",
        ('        found["manuscript_claims_checked"] = len(claims)', "        pass"),
        ["tests/test_archive_check.py"],
    ),
    (
        "the archive check judges a constraint-based model as a time course",
        "presubmission.py",
        ("    if not targetable and not not_a_time_course:", "    if not targetable:"),
        ["tests/test_archive_check.py", "tests/test_archive_check_across_classes.py"],
    ),
    (
        "the dossier comparison forgets that an initial assignment makes a value inert",
        "sbml.py",
        (
            "        for i in range(model.getNumInitialAssignments())\n    } - rule_determined",
            "        for i in range(0)\n    } - rule_determined",
        ),
        ["tests/test_ingest.py"],
    ),
    (
        "a population publishes an envelope its ensemble cannot resolve",
        "population.py",
        ("    if subjects < _SPREAD_IS_EVIDENCE:", "    if False:"),
        ["tests/test_population_simulation.py"],
    ),
    (
        "a percentile no ensemble that size can express is reported as one",
        "population.py",
        ("        if subjects * tail <= 100.0:", "        if False:"),
        ["tests/test_population_simulation.py"],
    ),
    (
        "the figure check stops asking whether the reading is paired with a real curve",
        "cli.py",
        (
            '    faults = pairing_faults(claims, series, carrier="your document") '
            "if claims is not None else ()",
            "    faults = ()",
        ),
        ["tests/test_cli.py"],
    ),
    (
        "the figure check stops asking whether the reading covers the run",
        "cli.py",
        (
            '        short = window_faults(\n            series, windows, carrier="your document",',
            '        short = () if True else window_faults(\n            series, windows, carrier="your document",',
        ),
        ["tests/test_cli.py"],
    ),
    (
        "the template writes two of a document's plots into one file",
        "digitization.py",
        ("    if panel is None and len(panels) > 1:", "    if False:"),
        ["tests/test_cli.py"],
    ),
    (
        "a file holding two panels is read against one panel's axes",
        "cli.py",
        (
            '    faults += panel_faults(series, panels, carrier="your document")',
            "    faults += ()",
        ),
        ["tests/test_cli.py"],
    ),
    (
        "one claim read off two panels keeps whichever file was passed last",
        "digitization.py",
        (
            "    for claim_id in sorted({c for c in paired if paired.count(c) > 1}):",
            "    for claim_id in []:",
        ),
        ["tests/test_digitization.py", "tests/test_cli.py"],
    ),
    (
        "a reading is taken to cover a window it stops short of",
        "digitization.py",
        (
            "        if any(low <= start and high >= end for start, end in windows):",
            "        if True:",
        ),
        ["tests/test_digitization.py"],
    ),
    (
        "the track record page keeps a clean sheet the committed report contradicts",
        "agreement.py",
        (
            '        if actual == "blocked" and expected != actual:  # a disagreement that abstained',
            "        if expected != actual:",
        ),
        ["tests/test_self_validation_doc.py"],
    ),
    (
        "the parameter check counts only what it was handed and never what it was not",
        "manuscript_values.py",
        (
            "        sorted(name for name in declared if name not in determined and name not in paired)",
            "        sorted(name for name in [] if name not in determined and name not in paired)",
        ),
        ["tests/test_parameter_values.py"],
    ),
    (
        "a figure read in mg becomes the reference for a curve the model reads in nmol",
        "digitization.py",
        (
            "        if declared == UNSTATED_UNIT or not _units_known_to_differ(stated, declared):",
            "        if True:",
        ),
        ["tests/test_claim_units.py"],
    ),
    (
        "a figure read on one clock is placed on a run that keeps another",
        "digitization.py",
        (
            "        if not _units_known_to_differ(stated, declared):\n            continue",
            "        if True:\n            continue",
        ),
        ["tests/test_claim_units.py"],
    ),
    (
        "a claim's value is compared against a model output in another unit",
        "manuscript_values.py",
        (
            "        elif _units_differ(stated, declared):\n            results.append(UnitCheck(\n                claim_id, stated, declared, False,",
            "        elif False:\n            results.append(UnitCheck(\n                claim_id, stated, declared, False,",
        ),
        ["tests/test_claim_units.py"],
    ),
    (
        "an area under the curve is read in the unit of the peak, with no time in it",
        "manuscript_values.py",
        (
            '    over = f"{substance} * {time}" if metric in _AREA_METRICS else substance',
            "    over = substance",
        ),
        ["tests/test_claim_units.py"],
    ),
    (
        "the prefix is dropped, so a paper's millilitres read as the model's litres",
        "manuscript_values.py",
        (
            "            return (prefixed * 10.0 ** power * carried, kind)",
            "            return (prefixed * carried, kind)",
        ),
        ["tests/test_parameter_values.py"],
    ),
    (
        "a paper's litres are compared against a model's millilitres as if they were the same",
        "manuscript_values.py",
        (
            "        if stated and units != UNSTATED_UNIT and _units_differ(stated, units):",
            "        if False:",
        ),
        ["tests/test_parameter_values.py"],
    ),
    (
        "the parameters template fills in the model's own value as the paper's",
        "manuscript_values.py",
        (
            '            "reported": None,\n            "reported_units": "",',
            '            "reported": _value,\n            "reported_units": "",',
        ),
        ["tests/test_parameter_values.py"],
    ),
    (
        "an unpaired proposal reads as a model that does not carry its paper's values",
        "manuscript_values.py",
        (
            "        if not identifier:\n            # A row from `params-propose` carries",
            "        if False:\n            # A row from `params-propose` carries",
        ),
        ["tests/test_parameter_values.py"],
    ),
    (
        "the input check reads the parameter list again and not the volumes or initial conditions",
        "manuscript_values.py",
        (
            '    "compartment": ("size",),\n    "species": ("initialAmount", "initialConcentration"),\n',
            "",
        ),
        ["tests/test_parameter_values.py"],
    ),
    (
        "a claim value matched in seven cells reads exactly like one matched in one",
        "manuscript_values.py",
        (
            "        others = occurrences - 1",
            "        others = 0",
        ),
        ["tests/test_manuscript_reference_values.py"],
    ),
    (
        "a row that states no metric is judged against the peak column anyway",
        "manuscript_values.py",
        (
            "    if \"metric\" not in record:\n        return \"cmax\"",
            "    if True:\n        return \"cmax\"",
        ),
        ["tests/test_claim_units.py"],
    ),
    (
        "a claim labelled with a unit its own cited table does not print reads as checked",
        "manuscript_values.py",
        (
            "        if _units_known_to_differ(stated, printed):",
            "        if False:",
        ),
        ["tests/test_claim_units.py"],
    ),
    (
        "the exported archive leaves without saying what it is or where it came from",
        "export.py",
        (
            "    _provenance_notes(document, bundle)",
            "    pass",
        ),
        ["tests/test_export.py"],
    ),
    (
        "the linter compares an agent's reference against a model reading another quantity",
        "linter.py",
        (
            "    refusal = _units_refusal(sbml, species, reference_units)",
            "    refusal = None",
        ),
        ["tests/test_linter.py"],
    ),
    (
        "a candidate is proposed with a unit nothing could read as one",
        "claim_candidates.py",
        (
            '    return tail if tail and _canonical_composite(tail) is not None else ""',
            "    return tail",
        ),
        ["tests/test_claim_candidates.py"],
    ),
    (
        "the dossier page counts the word 'unstated' as a stated unit",
        "render.py",
        (
            '        stated = sum(1 for item in countable if item.get("unit") not in (None, "", UNSTATED_UNIT))',
            '        stated = sum(1 for item in countable if item.get("unit"))',
        ),
        ["tests/test_render.py"],
    ),
    (
        "the author-facing report is served to its author as a machine view",
        "cli.py",
        (
            "    print(render_presubmission_human(cert))",
            "    _print_json(query.presubmission(args.digest))",
        ),
        ["tests/test_cli.py"],
    ),
    (
        "a parameter an initialAssignment makes inert is ingested at the number in its attribute",
        "ingest.py",
        (
            "        elif parameter.getId() not in assignment_targets | initial_assignment_targets:",
            "        elif parameter.getId() not in assignment_targets:",
        ),
        ["tests/test_ingest.py"],
    ),
    (
        "an AUC that moves with the sample grid is certified rather than abstained on",
        "certify.py",
        (
            "            if not established:",
            "            if False:",
        ),
        ["tests/test_auc_convergence.py"],
    ),
    (
        "a load-bearing assumption no claim was flagged for still certifies a clean pass",
        "certificate.py",
        (
            "        if qualified or load_bearing or awaiting or unattempted:",
            "        if qualified or unattempted:",
        ),
        ["tests/test_certificate.py"],
    ),
    (
        "a scope statement reworded to say something else is minted without complaint",
        "scope.py",
        (
            "        if (self.machine, self.human) != (SCOPE_MACHINE, SCOPE_HUMAN):",
            "        if False:",
        ),
        ["tests/test_scope.py"],
    ),
    (
        "an archive member is decompressed however large it expands to",
        "omex.py",
        (
            "    if declared > _MAX_MEMBER_BYTES:",
            "    if False:",
        ),
        ["tests/test_omex.py"],
    ),
    (
        "the public page publishes a verdict with no measurement behind it",
        "render.py",
        (
            '            f\'<details class="claims"><summary>how close each claim came \'',
            '            f\'<details class="claims" hidden><summary>\'',
        ),
        ["tests/test_render.py"],
    ),
    (
        "the human certificate publishes a pass with no measurement behind it",
        "render.py",
        (
            '            lines.append(f"      measured: {a[\'discrepancy\']}")',
            "            pass",
        ),
        ["tests/test_render.py"],
    ),
    (
        # The branch moved to `query.corroboration_summary` when the terminal and the agent
        # surface started answering from the same computation as the page. This entry went on
        # naming render.py and reported STALE — which is the checker working, and nobody was
        # running it: the registry, the CLI and MCP all read this one branch now, so the tests it
        # is held by are the surface's rather than the renderer's alone.
        "the registry omits the classes no second engine ever checked",
        "query.py",
        (
            "            unchecked.append(model_class)",
            "            pass",
        ),
        ["tests/test_corroboration_surface.py"],
    ),
    (
        "the verdict summary names the qualified claims and not what qualified them",
        "query.py",
        (
            "                if asm.load_bearing or asm.verification_item",
            "                if False",
        ),
        ["tests/test_query.py"],
    ),
    (
        "a false pass and an over-strict verdict are reported under the same word",
        "agreement.py",
        (
            '                if _STRENGTH.index(actual) > _STRENGTH.index(expected)',
            "                if True",
        ),
        ["tests/test_agreement.py"],
    ),
    (
        "the fix list emits one assumption row per claim it withheld a pass from",
        "presubmission.py",
        (
            "    if qualified:",
            "    if False:",
        ),
        ["tests/test_presubmission.py"],
    ),
    (
        "a claim takes the figure band's widening without naming what read the figure",
        "certify.py",
        (
            "    if judged and reference_kind is ReferenceKind.DIGITIZED_FIGURE and not stated:",
            "    if False:",
        ),
        ["tests/test_certify.py"],
    ),
    (
        "the certificate quotes a reading's cost over the whole file, not the run it judged",
        "digitization.py",
        (
            '                f"{reading.source_line(window=(min(times), max(times)))}"',
            '                f"{reading.source_line()}"',
        ),
        ["tests/test_digitization.py"],
    ),
    (
        "the figure check costs a reading over the whole file, not the run it will be judged on",
        "cli.py",
        (
            "    costs = [_windowed_cost(s, windows) for s in series]",
            "    costs = [interpolation_cost(s) for s in series]",
        ),
        ["tests/test_cli.py"],
    ),
    (
        "a curve plotted from shipped data becomes a result the model must reproduce",
        "sedml.py",
        ("            if generator.data_sources:", "            if False:"),
        ["tests/test_sedml_data.py"],
    ),
    (
        "a spreadsheet's byte-order mark hides the first data column",
        "sedml.py",
        ('cell.strip().lstrip("\\ufeff")', "cell.strip()"),
        ["tests/test_sedml_data.py"],
    ),
    (
        "export answers a path it cannot write with a traceback",
        "cli.py",
        ("        replaced = _wrote(out, archive)\n    except OSError as unwritable:",
         "        replaced = _wrote(out, archive)\n    except ZeroDivisionError as unwritable:"),
        ["tests/test_cli.py"],
    ),
    (
        "the spatial reader drops a drift term",
        "sbml.py",
        ("        if parameter_plugin.isSetAdvectionCoefficient():", "        if False:"),
        ["tests/test_spatial_ingest.py"],
    ),
    (
        "the spatial reader drops a decay reaction",
        "sbml.py",
        (
            "        decay[decaying] = _mass_action_rate(reaction.getKineticLaw(), {decaying: 1})",
            "        decay[decaying] = 0.0",
        ),
        ["tests/test_spatial_ingest.py"],
    ),
    (
        "the spatial reader takes a stated domain shape as its bounding box",
        "sbml.py",
        ("    if geometry.getNumGeometryDefinitions() > 0:", "    if False:"),
        ["tests/test_spatial_ingest.py"],
    ),
    (
        "the spatial reader reads an initial value the model overrides",
        "sbml.py",
        ("        if name in overridden:", "        if False:"),
        ["tests/test_spatial_ingest.py"],
    ),
    (
        "the spatial reader spreads a species the model holds fixed",
        "sbml.py",
        (
            "        if entity.getBoundaryCondition() or entity.getConstant():",
            "        if False:",
        ),
        ["tests/test_spatial_ingest.py"],
    ),
    (
        "the band comparison names the envelope whose grid does not match",
        "oracle.py",
        ("        if expected != got:", "        if False:"),
        ["tests/test_population_end_to_end.py"],
    ),
    (
        "params-check blames the pairing for a model that names nothing",
        "cli.py",
        ("        if unnamed:", "        if False:"),
        ["tests/test_cli.py"],
    ),
    (
        "a data series the reader dropped is never mentioned to the author",
        "presubmission.py",
        ("        for message in unread:", "        for message in ():"),
        ["tests/test_archive_check.py"],
    ),
    (
        "the data reader drops a source without recording why",
        "sedml.py",
        ("    return tuple(_read_data(sedml, files)[1])", "    return ()"),
        ["tests/test_sedml_data.py"],
    ),
    (
        "a curve bound is published from digits that move between draws and machines",
        "corroboration.py",
        (
            "    distance = max(max(measure() for _ in range(draws)), _CURVE_NOISE_FLOOR)",
            "    distance = max(measure() for _ in range(draws))",
        ),
        ["tests/test_corroboration.py"],
    ),
    (
        "an unreadable SED-ML task shrinks the adoptable-run count and says nothing",
        "presubmission.py",
        ("        if unnamed_sedml:", "        if False:"),
        ["tests/test_archive_check.py"],
    ),
    (
        "the archive check passes a model that names none of its own quantities",
        "presubmission.py",
        # Anchored on the line below it too: a bare `if unnamed:` matches a second site inside
        # `_unnamed_declarations_in`, and a guard that can silently move to a different branch
        # tests whatever it lands on rather than what it names.
        (
            '        if unnamed:\n            listed = ", ".join(unnamed[:5])',
            '        if False:\n            listed = ", ".join(unnamed[:5])',
        ),
        ["tests/test_archive_check.py"],
    ),
    (
        "an unreadable archive repeats a dataclass's complaint instead of the author's fault",
        "presubmission.py",
        ("        if unnamed_by_member:", "        if False:"),
        ["tests/test_archive_check.py"],
    ),
    (
        "the model writer accepts a name SBML drops, and emits a species with no id",
        "sbml.py",
        ("    if unusable:", "    if False:"),
        ["tests/test_sbml.py"],
    ),
    (
        "the network writer accepts a species name SBML cannot hold",
        "sbml.py",
        ("    invalid = [name for name in species if not _SBML_ID.match(name)]",
         "    invalid = []"),
        ["tests/test_stochastic_corroboration.py"],
    ),
    (
        "the degenerate ensemble branch names a build string as an engine",
        "corroboration.py",
        (
            "            engines=(degenerate.engine, ROADRUNNER_SSA_ENGINE),",
            "            engines=(_reprolith_build(degenerate), ROADRUNNER_SSA_ENGINE),",
        ),
        ["tests/test_stochastic_corroboration.py"],
    ),
    (
        "the ensemble corroboration compares two samplers that model different systems",
        "corroboration.py",
        ("    if higher_order:", "    if False:"),
        ["tests/test_stochastic_corroboration.py"],
    ),
    (
        "a count of standard errors is published on the curve classes' distance scale",
        "corroboration.py",
        (
            "            return math.ceil(self.distance * 10.0) / 10.0",
            "            pass",
        ),
        ["tests/test_stochastic_corroboration.py"],
    ),
    (
        "the network handed to the second engine runs at a different rate than this one",
        "sbml.py",
        (
            "        parameter.setValue(reaction.rate / stoichiometric_factor)",
            "        parameter.setValue(reaction.rate)",
        ),
        ["tests/test_stochastic_corroboration.py"],
    ),
    (
        "the LP corroboration names scipy's build but not the code that formed the program",
        "corroboration.py",
        (
            "        versions=(_reprolith_build(pin), cobrapy_version),",
            "        versions=(pin.version, cobrapy_version),",
        ),
        ["tests/test_corroboration_contract.py"],
    ),
    (
        "the spatial reference is integrated over a window the certificate does not run",
        "corroboration.py",
        ("    operator = diags([off, main, off], [-1, 0, 1], format=\"csc\") * (diffusivity / (dx * dx))\n    duration = dt * steps",
         "    operator = diags([off, main, off], [-1, 0, 1], format=\"csc\") * (diffusivity / (dx * dx))\n    duration = dt * steps * 2"),
        ["tests/test_spatial_corroboration.py"],
    ),
    (
        "the spatial reference drops the decay term the class solves",
        "corroboration.py",
        (
            "        lambda _t, u: operator.dot(u) - decay * u,",
            "        lambda _t, u: operator.dot(u),",
        ),
        ["tests/test_spatial_corroboration.py"],
    ),
    (
        "an ensemble agreement is read out on the deterministic classes' scale",
        "query.py",
        (
            '        return f"all engine-independent within {float(bound):.1f} combined standard errors{seen}"',
            '        return f"all engine-independent to {float(bound):.0e}"',
        ),
        ["tests/test_stochastic_corroboration.py"],
    ),
    # --- measuring what the engine's own limits cost, 2026-09-06 --------------------------------
    (
        "the boundary's cost is reported from the alternative that moves it least, understating it",
        "spatial.py",
        ("    worst = max(alternatives, key=lambda name: abs(alternatives[name] - judged))",
         "    worst = min(alternatives, key=lambda name: abs(alternatives[name] - judged))"),
        ["tests/test_spatial_boundaries.py"],
    ),
    (
        "a per-claim number in the boundary basis splits one solver limit into three questions",
        "spatial.py",
        ("            basis=_BOUNDARY_BASIS,", "            basis=_BOUNDARY_BASIS + claim.claim_id,"),
        ["tests/test_spatial_boundaries.py"],
    ),
    (
        "the zero-flux wall is the only one, so a Dirichlet model runs under Neumann walls",
        "spatial.py",
        ('    if boundary == "periodic":\n        return current[i - 1], current[(i + 1) % n]',
         "    if False:\n        return current[i - 1], current[(i + 1) % n]"),
        ["tests/test_spatial_boundaries.py"],
    ),
    (
        "an absorbing wall is fed a neighbour but never actually held at its value",
        "spatial.py",
        ("            nxt[0] = nxt[-1] = boundary_value", "            pass"),
        ["tests/test_spatial_boundaries.py"],
    ),
    (
        "the ensemble's sampling noise is reported only when it is too large to decide anything",
        "stochastic.py",
        ("    sem = math.sqrt(variance / trajectories)\n    return abs(sem / reported_mean), tol.reproduced_within",
         "    return None"),
        ["tests/test_stochastic.py"],
    ),
    (
        "a claim that states its own wall is still qualified for a choice nobody made for it",
        "spatial.py",
        ("    return claim.assumption_qualified and claim.wall_is_reprolith_s",
         "    return claim.assumption_qualified"),
        ["tests/test_spatial_boundaries.py"],
    ),
    (
        "the wall a claim states is dropped and the run uses this engine's default instead",
        "spatial.py",
        ("                boundary=claim.wall, boundary_value=claim.boundary_value,", ""),
        ["tests/test_spatial_boundaries.py"],
    ),
    (
        "a stated Dirichlet wall is read from the file and its held value thrown away",
        "sbml.py",
        ('                boundary, boundary_value = "dirichlet", float(parameter.getValue())',
         '                boundary, boundary_value = "dirichlet", 0.0'),
        ["tests/test_spatial_ingest.py"],
    ),
    (
        "a file asking for two different walls is run under whichever was read last",
        "sbml.py",
        ("            if boundaries and boundaries[-1] != (boundary, boundary_value):",
         "            if False:"),
        ["tests/test_spatial_ingest.py"],
    ),
    (
        "a decay length is qualified for a boundary that is the model rather than a choice",
        "spatial.py",
        ("predicted=measured,\n        tolerance=claim.tolerance,\n        attribution=claim.shortfall or undetermined_shortfall(claim.quantity),\n    )",
         "predicted=measured,\n        tolerance=claim.tolerance,\n        attribution=claim.shortfall or undetermined_shortfall(claim.quantity),\n        assumption_qualified=True,\n    )"),
        ["tests/test_spatial_gradient_claim.py"],
    ),
    (
        "a window no exponential can be fitted over publishes a slope as a length",
        "spatial.py",
        ("    except ValueError as unfittable:\n        return replace(",
         "    except ValueError as unfittable:\n        raise unfittable from None\n    if False:\n        return replace("),
        ["tests/test_spatial_gradient_claim.py"],
    ),
    (
        "a certificate is published for a paper this class judged nothing of",
        "spatial.py",
        ("    if not assessments:\n        raise ValueError(", "    if False:\n        raise ValueError("),
        ["tests/test_spatial_gradient_claim.py"],
    ),
    (
        "the fitting window a decay length depends on is left off the certificate",
        "spatial.py",
        # The window moved into `_gradient_run`, which the abstention shares with the verdict.
        ('f"[{claim.fit_from}, {claim.fit_to})"', 'f"[a window)"'),
        ["tests/test_spatial_gradient_claim.py"],
    ),
    (
        "a front that ran out of domain is reported as a front that never existed",
        "spatial.py",
        ("        ran_out = any(profile[-1] > claim.level for profile in readings)",
         "        ran_out = False"),
        ["tests/test_spatial_front_claim.py"],
    ),
    (
        "how far a KPP front is from its asymptote is left off the certificate",
        "spatial.py",
        ('f"identical window this speed still changes by {drift:.3e} "',
         'f"identical window this speed is what it is "'),
        ["tests/test_spatial_front_claim.py"],
    ),
    (
        "a front speed is measured from the initial condition rather than between two readings",
        "spatial.py",
        ("    speed = (middle - start) / window",
         "    speed = middle / (claim.settle_steps + claim.measure_steps) / claim.dt"),
        ["tests/test_spatial_front_claim.py"],
    ),
    # --- the collaboration surface, 2026-09-06 -------------------------------------------------
    # Twelve guards from one day's work. Every one was hand-mutated when it was written and none
    # was in this list, which is the gap this file exists to close: a guard proved once by hand is
    # a guard nothing checks next week.
    (
        "an expert appears to settle a question the same report says no expert decision closes",
        "verification.py",
        ("        if item.id not in answerable:", "        if False:"),
        ["tests/test_verification_decisions.py"],
    ),
    (
        "a decision keeps applying after the question under its id was reworded",
        "verification.py",
        ("        elif current != decision.question_fingerprint:", "        elif False:"),
        ["tests/test_verification_decisions.py"],
    ),
    (
        "a decision naming nothing standing is dropped instead of reported",
        "verification.py",
        ('        if current is None:\n            orphaned.append(',
         '        if current is None:\n            [].append('),
        ["tests/test_verification_decisions.py"],
    ),
    (
        "a decided item claims its dependent certificates were re-issued",
        "verification.py",
        ('view["dependents_reissued"] = False', 'view["dependents_reissued"] = True'),
        ["tests/test_verification_decisions.py"],
    ),
    (
        "an engine limit is filed as a question for an expert who cannot close it",
        "verification.py",
        ('    if not item.get("author_can_close", True):', "    if False:"),
        ["tests/test_verification_issue.py"],
    ),
    # --- filing the queue's issues, 2026-10-10 --------------------------------------------------
    # The first code here that acts on somebody else's record. Each guard is against the one
    # direction that does harm: a second issue for a question already asked.
    (
        "a fetch cut short at its limit is trusted, and every issue past the cut is filed again",
        "issue_filing.py",
        ("    if len(issues) >= FETCH_LIMIT:", "    if False:"),
        ["tests/test_issue_filing.py"],
    ),
    (
        "a label GitHub already has under another case is created again, and the run dies on it",
        "issue_filing.py",
        ('str(label["name"]).casefold() for label', 'str(label["name"]) for label'),
        ["tests/test_issue_filing.py"],
    ),
    (
        "filing trusts a snapshot of the issues, and opens again what was opened since",
        "cli.py",
        ("    if args.apply == (args.issues is not None):", "    if False:"),
        ["tests/test_issue_filing.py"],
    ),
    # --- doses read from a paper's text, 2026-10-10 ---------------------------------------------
    # A proposer's harm is what it volunteers: each guard keeps out an amount that is not a dose,
    # or a dose the paper did not write.
    (
        "every mass in a paper is proposed as a dose, whether or not a dose word stands beside it",
        "dosing_candidates.py",
        ("if _is_a_dose(sentence, group)", "if True"),
        ["tests/test_dosing_candidates.py"],
    ),
    (
        "what was excreted is proposed as what was given",
        "dosing_candidates.py",
        (" and not _SHARE_OF.search(before[: found.start()]):", ":"),
        ["tests/test_dosing_candidates.py"],
    ),
    (
        "a range printed across two units is given one of them",
        "dosing_candidates.py",
        ('            and previous["units"] == member["units"]\n', ""),
        ["tests/test_dosing_candidates.py"],
    ),
    (
        "a figure panel label is read as a dose in grams",
        "dosing_candidates.py",
        ("        if _REFERENCE.search(sentence[:start] if start else preceding):", "        if False:"),
        ["tests/test_dosing_candidates.py"],
    ),
    (
        "repeated fruitless claims never take an entry out of the offered pool",
        "catalog.py",
        ("        return len(self.attempts_without_progress()) >= after", "        return False"),
        ["tests/test_catalog_parking.py"],
    ),
    (
        "progress does not clear the run of fruitless claims, so an entry parks despite moving",
        "catalog.py",
        ("            if attempt.progress_marker != marker:\n                break",
         "            if False:\n                break"),
        ["tests/test_catalog_parking.py"],
    ),
    (
        "the attempt record is not persisted, so the retry bound resets on every restart",
        "catalog.py",
        ('            **({"outcome": self.outcome} if self.outcome else {}),\n', ""),
        ["tests/test_catalog_parking.py"],
    ),
    (
        "only the majority reason is reported, hiding the claimant who found something different",
        "catalog.py",
        ("                for reason, count in sorted(said.items(), key=lambda kv: (-kv[1], kv[0]))",
         "                for reason, count in [said.most_common(1)[0]]"),
        ["tests/test_catalog_parking.py"],
    ),
    (
        "a saved attempt the retry bound could never compare against the record is accepted",
        "catalog.py",
        ("        if not 0 <= attempt.progress_marker <= len(history):", "        if False:"),
        ["tests/test_catalog_parking.py"],
    ),
    (
        "the stop reason names the first cause that holds rather than every one",
        "query.py",
        ("            if parked:\n                causes.append(",
         "            if parked and not causes:\n                causes.append("),
        ["tests/test_loop_status.py"],
    ),
    (
        "a superseded certificate is counted among what the repository has published",
        "query.py",
        ("                            if self.superseded_by(digest) is None",
         "                            if True"),
        ["tests/test_loop_status.py"],
    ),
    # --- reconciling the queue with its issues, 2026-09-06 -------------------------------------
    (
        "a relabelled issue disappears from the report by having drifted",
        "verification.py",
        ("if ISSUE_LABEL not in labels and fingerprint not in known:",
         "if ISSUE_LABEL not in labels:"),
        ["tests/test_issue_reconciliation.py"],
    ),
    (
        "an issue is matched on a certificate digest somebody quoted rather than on its question",
        "verification.py",
        ("        fingerprint = next(\n            (candidate for candidate in candidates if candidate in known),\n            candidates[0] if candidates else None,\n        )",
         "        fingerprint = candidates[0] if candidates else None"),
        ["tests/test_issue_reconciliation.py"],
    ),
    (
        "a fetch that left out the field the match depends on reads as every issue having drifted",
        "verification.py",
        ('for field in ("number", "state", "body"):', "for field in ():"),
        ["tests/test_issue_reconciliation.py"],
    ),
    (
        "two open issues asking one question are reported as two issues in sync",
        "verification.py",
        ('        if len(numbers) > 1 and record["state"] == "OPEN":', "        if False:"),
        ["tests/test_issue_reconciliation.py"],
    ),
    (
        "an issue closed while its question is still pending reads as in sync",
        "verification.py",
        ('            if state != "OPEN":', "            if False:"),
        ["tests/test_issue_reconciliation.py"],
    ),
    # --- what a repository owes a re-run, 2026-09-06 -------------------------------------------
    (
        "a confirmation is presented as a re-certification the repository owes",
        "verification.py",
        ('            if decision["kind"] == "confirm":', "            if False:"),
        ["tests/test_recertification_due.py"],
    ),
    (
        "the dependents of a rejected estimate are listed as re-runnable",
        "verification.py",
        ('                if decision["kind"] == "correct":', "                if True:"),
        ["tests/test_recertification_due.py"],
    ),
    (
        "a certificate naming an older revision of the judging code reads as fresh",
        "verification.py",
        ('        if algorithm is None or f"rev {revision}" not in algorithm:',
         "        if False:"),
        ["tests/test_recertification_due.py"],
    ),
    (
        "a class the freshness check cannot name passes it instead of being unchecked",
        "verification.py",
        ("        if revision is None:\n            unknown_class.append(",
         "        if revision is None:\n            [].append("),
        ["tests/test_recertification_due.py"],
    ),
    # --- the Turing wavelength claim, 2026-09-06 -----------------------------------------------
    (
        "a wavelength read while the pattern is still forming is published as the one it selects",
        "spatial.py",
        ("    if settled != dominant:", "    if False:"),
        ["tests/test_spatial_pattern_claim.py"],
    ),
    (
        "a domain that cannot tell two wavelengths apart is run anyway, then judged",
        "spatial.py",
        ("    if predicted_resolution > tolerance.reproduced_within:", "    if False:"),
        ["tests/test_spatial_pattern_claim.py"],
    ),
    (
        "a run that settled on a mode coarser than the domain was cleared for is judged",
        "spatial.py",
        ("    if resolution > tolerance.reproduced_within:", "    if False:"),
        ["tests/test_spatial_pattern_claim.py"],
    ),
    (
        "the seed's own modes are reported as a pattern the model selected",
        "spatial.py",
        ("    if amplitudes[dominant] <= 10.0 * seeded:", "    if False:"),
        ["tests/test_spatial_pattern_claim.py"],
    ),
    (
        "a reaction unstable without diffusion is certified as a Turing pattern",
        "spatial.py",
        ("    if trace >= 0.0 or det <= 0.0:", "    if False:"),
        ["tests/test_spatial_pattern_claim.py"],
    ),
    (
        "a reaction family this class does not implement is run as a neighbouring one",
        "spatial.py",
        ("        if self.kinetics not in TURING_KINETICS:", "        if False:"),
        ["tests/test_spatial_pattern_claim.py"],
    ),
    (
        "a pattern claim publishes a clean pass for modes the engine's own wall decided",
        "spatial.py",
        ("        if assessment.assumption_qualified\n    )", "        if False\n    )"),
        ["tests/test_spatial_pattern_claim.py"],
    ),
    # --- the wall a pattern is measured on, 2026-09-06 ------------------------------------------
    (
        "a periodic pattern claim is measured on the zero-flux mode set",
        "spatial.py",
        ('        return self.length / self.points if self.wall == "periodic" else self.length / (self.points - 1)',
         "        return self.length / (self.points - 1)"),
        ["tests/test_spatial_pattern_claim.py"],
    ),
    (
        "a periodic pattern that drifted a quarter wavelength is reported as absent",
        "spatial.py",
        ('    if wall == "periodic":', "    if False:"),
        ["tests/test_spatial_pattern_claim.py"],
    ),
    (
        "a two-species run accepts a wall it cannot hold a value for",
        "spatial.py",
        ('    if boundary not in ("no-flux", "periodic"):', "    if False:"),
        ["tests/test_spatial_pattern_claim.py"],
    ),
    # --- the update scheme, carried to the run and to the certificate, 2026-09-06 ---------------
    (
        "a steady-state verdict is qualified for a scheme that cannot move it",
        "logical.py",
        ("    if claim.attractors is None:\n        # The claim is judged on a *fixed point*",
         "    if False:\n        # The claim is judged on a *fixed point*"),
        ["tests/test_logical_scheme.py"],
    ),
    (
        "a reported attractor set is judged as if it were a single steady state",
        "logical.py",
        ("    if claim.attractors is not None:\n        return judge_attractor_set(",
         "    if False:\n        return judge_attractor_set("),
        ["tests/test_logical_scheme.py"],
    ),
    (
        "a certificate announces one update scheme over verdicts computed under the other",
        "logical.py",
        ('    if f"{scheme.value}-update" not in algorithm:', "    if False:"),
        ["tests/test_logical_scheme.py"],
    ),
    (
        "claims judged under two schemes share one pin, which can name only one",
        "logical.py",
        ("    if len(wanted) > 1:", "    if False:"),
        ["tests/test_logical_scheme.py"],
    ),
    (
        "an unstated scheme that changes the attractors is not qualified for",
        "logical.py",
        ('    if sensitivity is None or sensitivity.get("agree"):', "    if True:"),
        ["tests/test_logical_scheme.py"],
    ),
    # --- a population's variability metric can be certified, 2026-09-07 -------------------------
    (
        "a population too small to resolve its own spread publishes a verdict anyway",
        "certify.py",
        ("    if error_bar is not None and error_bar > tolerance.reproduced_within * claim.reported / 2.0:",
         "    if False:"),
        ["tests/test_population_variability_claim.py"],
    ),
    (
        "a spread claim is drawn from a population small enough to be its own sampling",
        "certify.py",
        ("        if len(self.values) < _SPREAD_NEEDS_SUBJECTS:", "        if False:"),
        ["tests/test_population_variability_claim.py"],
    ),
    (
        "a standard deviation is judged as though it divided by the mean",
        "oracle.py",
        ("    if statistic is SpreadStatistic.STANDARD_DEVIATION:\n        return math.sqrt(variance)",
         "    if False:\n        return math.sqrt(variance)"),
        ["tests/test_population_variability_claim.py"],
    ),
    # --- every abstention says which run it is about, 2026-09-07 --------------------------------
    (
        "a spatial abstention states a conclusion about a run it does not describe",
        "spatial.py",
        ("            protocol=_front_run(claim),", "            protocol=None,"),
        ["tests/test_every_front_end_can_publish_a_miss.py"],
    ),
    # --- an oscillator's period can be certified, 2026-09-07 ------------------------------------
    (
        "noise at the mean crossing divides the period by however many times it chattered",
        "certify.py",
        ("        elif not armed and values[i + 1] < level - margin:",
         "        elif not armed and values[i + 1] < level:"),
        ["tests/test_kinetic_period_claim.py"],
    ),
    (
        "a run that completes no cycle is given a period rather than abstained on",
        "certify.py",
        ("        if len(crossings) < 2:\n            raise NotOscillating(\n"
         '                f"this run crosses its own mean upward',
         "        if False:\n            raise NotOscillating(\n"
         '                f"this run crosses its own mean upward'),
        ["tests/test_kinetic_period_claim.py"],
    ),
    (
        "a period is read across the transient a window was stated to exclude",
        "certify.py",
        ("            if self.metric not in _WINDOWED_METRICS:", "            if False:"),
        ["tests/test_certify.py", "tests/test_kinetic_period_claim.py"],
    ),
    # --- a reported flux RANGE can be certified, 2026-09-07 -------------------------------------
    (
        "a flux range is judged by the average of its bounds rather than the worse of them",
        "fba.py",
        ("    worst = max(errors, key=lambda item: item[0])",
         "    worst = min(errors, key=lambda item: item[0])"),
        ["tests/test_fba_flux_claim.py"],
    ),
    (
        "a range reported upside down is judged as though its bounds were in order",
        "fba.py",
        ("    if reported_high < reported_low:", "    if False:"),
        ["tests/test_fba_flux_claim.py"],
    ),
    # --- a reported flux can be certified, 2026-09-07 -------------------------------------------
    (
        "a flux claim is judged against a different analysis than the one its source used",
        "constraint_based.py",
        ("        interval = _flux_interval(model, index, loopless=flux.loopless)",
         "        interval = _flux_interval(model, index, loopless=False)"),
        ["tests/test_fba_flux_claim.py"],
    ),
    (
        "a flux the model leaves free abstains without saying whether it is a loop",
        "constraint_based.py",
        ("        if assessment.verdict is Verdict.NOT_EVALUABLE:\n            # An interval",
         "        if False:\n            # An interval"),
        ["tests/test_fba_flux_claim.py"],
    ),
    (
        "a flux claim naming a reaction the model does not carry is judged anyway",
        "constraint_based.py",
        ("        if flux.reaction_id not in model.reaction_ids:", "        if False:"),
        ["tests/test_fba_flux_claim.py"],
    ),
    # --- a reported essential set can be certified, 2026-09-07 ----------------------------------
    (
        "a reported count of essential genes is published as a match of the set itself",
        "fba.py",
        ("    if reported.count is not None:\n        return assess_match(",
         "    if False:\n        return assess_match("),
        ["tests/test_fba_essentiality_claim.py"],
    ),
    (
        "a gene claim is compared against a model that carries no genes to delete",
        "fba.py",
        ("    if reported.kind is EssentialKind.GENES and not model.genes():",
         "    if False:"),
        ["tests/test_fba_essentiality_claim.py"],
    ),
    (
        "a lethality cutoff that changes the essential set is not qualified for",
        "constraint_based.py",
        ('    if sensitivity["agree"]:\n        return None', "    if True:\n        return None"),
        ["tests/test_fba_essentiality_claim.py"],
    ),
    # --- a reported noise statistic can be certified, 2026-09-07 --------------------------------
    (
        "a ratio of moments is judged against a mean's error bar instead of its own",
        "stochastic.py",
        ("    sem = math.sqrt(variance / trajectories) if standard_error is None else standard_error",
         "    sem = math.sqrt(variance / trajectories)"),
        ["tests/test_stochastic_noise_claim.py"],
    ),
    (
        "an ensemble whose noise statistic cannot decide the claim publishes a verdict anyway",
        "stochastic.py",
        ("    if reason is not None:\n        return replace(\n            not_evaluable(",
         "    if False:\n        return replace(\n            not_evaluable("),
        ["tests/test_stochastic_noise_claim.py"],
    ),
    (
        "a noise claim whose ensemble ended at zero everywhere is judged against a spread of zero",
        "stochastic.py",
        ("    except ValueError as exc:\n        return replace(\n            not_evaluable(",
         "    except ValueError as exc:\n        raise exc from None\n        return replace(\n"
         "            not_evaluable("),
        ["tests/test_stochastic_noise_claim.py"],
    ),
    (
        "the certificate does not say what the noise statistic's own error bar was",
        "stochastic.py",
        ("    if standard_error is not None:\n        tol = claim.tolerance or default_tolerance(",
         "    if False:\n        tol = claim.tolerance or default_tolerance("),
        ["tests/test_stochastic_noise_claim.py"],
    ),
    # --- a reported basin can be certified, 2026-09-07 ------------------------------------------
    (
        "a basin claim is waved through as a fixed point, whose schemes provably agree",
        "logical.py",
        ("    if claim.basin is not None:\n        # A basin claim must not reach the shortcut",
         "    if False:\n        # A basin claim must not reach the shortcut"),
        ["tests/test_logical_basin_claim.py"],
    ),
    (
        "a basin is answered under a scheme that does not define one",
        "logical.py",
        ("    if scheme is UpdateScheme.ASYNCHRONOUS:\n        return not_evaluable(",
         "    if False:\n        return not_evaluable("),
        ["tests/test_logical_basin_claim.py"],
    ),
    (
        "the state space a basin was counted in is left off the certificate",
        "logical.py",
        ("    return replace(assessment, protocol=protocol)", "    return assessment"),
        ["tests/test_logical_basin_claim.py"],
    ),
    (
        "a count of states in a finite space is judged in a tolerance band",
        "logical.py",
        ("        if self.states is not None and self.tolerance is not None:",
         "        if False:"),
        ["tests/test_logical_basin_claim.py"],
    ),
    (
        "a basin's own load-bearing reason is replaced by one written about attractor sets",
        "logical.py",
        ('    if (stated := sensitivity.get("basis")) is not None:', "    if False:"),
        ["tests/test_logical_basin_claim.py"],
    ),
    (
        "an inline unbounded abstention reports an overflow that did not happen",
        "linter.py",
        ('                _not_evaluable(ComparisonMethod.CURVE_NORMALIZED_DISTANCE, tol, reason=why),',
         '                _not_evaluable(ComparisonMethod.CURVE_NORMALIZED_DISTANCE, tol),'),
        ["tests/test_spatial.py"],
    ),
    (
        # Re-anchored 2026-11-24. It used to mutate the example the note gave — the note named the
        # spatial wall for a day after that wall left this half — and the note gives no example
        # now, because the half it describes is empty and the text says so. The invariant that
        # replaced it is the one that can go wrong the same way: a note describing items when
        # there are none.
        "the empty half of the queue is described as though it still held something",
        "verification.py",
        ("    if not engine_limits:", "    if False:"),
        ["tests/test_readme_claims.py"],
    ),
    # --- what would settle a sampled ensemble is a number, 2026-09-09 ---------------------------
    (
        "the ensemble that would settle a claim is offered without the 1/sqrt(n) it rests on",
        # The arithmetic moved to `oracle.sample_to_settle` when the population class came to
        # share it.
        "oracle.py",
        ("    return math.ceil(size * (relative_error_bar / target) ** 2), margin",
         "    return math.ceil(size * (relative_error_bar / target)), margin"),
        ["tests/test_stochastic.py"],
    ),
    (
        "a first passage and a noise statistic are left out of the settling count",
        "stochastic.py",
        ("    elif observed_mean is not None:\n        clause += _settling_clause(\n            reported=claim.reported_mean, observed=observed_mean, relative_sem=relative_sem,\n            trajectories=claim.trajectories,",
         "    elif False:\n        clause += _settling_clause(\n            reported=claim.reported_mean, observed=observed_mean, relative_sem=relative_sem,\n            trajectories=claim.trajectories,"),
        ["tests/test_stochastic.py"],
    ),
    # --- an unsolvable program is reported, not thrown, 2026-09-08 ------------------------------
    (
        "an infeasible program takes the certifying run down instead of abstaining",
        "fba.py",
        ("    except InfeasibleFba as unsolvable:", "    except ZeroDivisionError as unsolvable:"),
        ["tests/test_fba.py"],
    ),
    (
        "an inline objective abstains on an infeasible program while naming an overflow",
        "linter.py",
        ('                    "the flux-balance program is not solvable under these bounds, so it has no "',
         '                    "the run produced non-finite output, so it has no "'),
        ["tests/test_linter.py"],
    ),
    (
        "an unsolvable program hands an author the solver's status and nothing to do",
        "fba.py",
        ('                "reproduced with, so there is no optimum to compare — check that the medium your "',
         '                "reproduced with, so there is no optimum to compare. "'),
        ["tests/test_fba.py"],
    ),
    # --- every inline verdict states what it ran, 2026-09-08 ------------------------------------
    (
        "an inline curve verdict hides the window and the grid it was sampled on",
        "linter.py",
        ('    return replace(_curve_lint(reference, predicted, tol), protocol=protocol)\n\n\ndef lint_objective(',
         '    return _curve_lint(reference, predicted, tol)\n\n\ndef lint_objective('),
        ["tests/test_linter.py"],
    ),
    (
        "an inline Boolean verdict does not say which update scheme produced it",
        "linter.py",
        ('        protocol=(\n            f"synchronous update over {len(network.nodes)} nodes',
         '        protocol=(\n            f"{len(network.nodes)} nodes'),
        ["tests/test_linter.py"],
    ),
    (
        "the boundary gap tells an author what is missing and not what would close it",
        "spatial.py",
        ('                "or say the result is derived on an unbounded domain, as a closed form is: a claim "',
         '                "" '),
        ["tests/test_spatial.py"],
    ),
    (
        "a claim a hair from its verdict line is honoured on a bound that could decide it",
        "spatial.py",
        ('        "honoured": bound < budget and bound < UNBOUNDED_WALL_BUDGET * margin,',
         '        "honoured": bound < budget,'),
        ["tests/test_spatial_unbounded_claim.py"],
    ),
    # --- the inline surface honours a stated wall too, 2026-09-08 -------------------------------
    (
        "the inline linter judges under its own wall whatever the source stated",
        "linter.py",
        ("        boundary=claim.wall, boundary_value=boundary_value,",
         "        boundary=\"no-flux\", boundary_value=boundary_value,"),
        ["tests/test_spatial.py"],
    ),
    (
        "an inline unbounded verdict is published without measuring what the wall did",
        "linter.py",
        ("    if claim.states_unbounded:\n        # The wall an unbounded claim runs under",
         "    if False:\n        # The wall an unbounded claim runs under"),
        ["tests/test_spatial.py"],
    ),
    # --- the prose reader knows every class's units, 2026-09-08 ---------------------------------
    (
        "a unit is read out of the front of a longer one, relabelling the quantity",
        "claim_candidates.py",
        (r'r"(" + "|".join(_PROSE_UNITS) + r")(?![\w/²µ-])"',
         r'r"(" + "|".join(_PROSE_UNITS) + r")"'),
        ["tests/test_claim_candidates.py"],
    ),
    (
        "the other five classes' quantities leave a sentence looking unambiguous about a peak",
        "claim_candidates.py",
        ('("front", ""), ("speed", ""), ("velocity", ""),', ""),
        ["tests/test_claim_candidates.py"],
    ),
    (
        "a bare second lets a year and a figure reference in as quantities",
        "claim_candidates.py",
        ('"h", "hours?", "min", "seconds?",', '"h", "hours?", "min", "seconds?", "s",'),
        ["tests/test_claim_candidates.py"],
    ),
    (
        "a stretch of time is read as an oscillation period",
        "claim_candidates.py",
        ("    lowered = _PERIOD_OF_TIME.sub(\" \", sentence.casefold())",
         "    lowered = sentence.casefold()"),
        ["tests/test_claim_candidates.py"],
    ),
    # --- an unbounded domain can be honoured, 2026-09-08 ----------------------------------------
    (
        "an unbounded claim is judged on a finite grid without showing the wall could not matter",
        "spatial.py",
        ("        if claim.states_unbounded:\n            # The claim says its domain has no walls",
         "        if False:\n            # The claim says its domain has no walls"),
        ["tests/test_spatial_unbounded_claim.py"],
    ),
    (
        "the wall's effect is measured against the reported profile, so a wrecked one qualifies",
        "spatial.py",
        ("        worst = max(worst, normalized_curve_distance(judged, other))",
         "        worst = min(worst, normalized_curve_distance(judged, other))"),
        ["tests/test_spatial_unbounded_claim.py"],
    ),
    (
        "the substitution may account for the whole pass tolerance rather than a tenth of it",
        "spatial.py",
        ("UNBOUNDED_WALL_BUDGET = 0.1", "UNBOUNDED_WALL_BUDGET = 1000.0"),
        ["tests/test_spatial_unbounded_claim.py"],
    ),
    (
        "an unbounded claim's protocol line does not say what the wall was measured to cost",
        "spatial.py",
        ('        return "" if shown is None else unbounded_note(shown)', '        return ""'),
        ["tests/test_spatial_unbounded_claim.py"],
    ),
    # --- a class can be partly corroborated, 2026-09-06 -----------------------------------------
    (
        "a class re-run on fewer certificates than it published reads as fully corroborated",
        "query.py",
        ("        if published is not None and model_class in published:", "        if False:"),
        ["tests/test_corroboration_surface.py"],
    ),
    (
        "a class re-running each claim counts its claims as if they were certificates",
        "query.py",
        ('            covered = len({key.split(":", 1)[0] for key in record})',
         "            covered = len(record)"),
        ["tests/test_corroboration_surface.py"],
    ),
    (
        "a scalar corroboration reports agreement whatever the two engines returned",
        "corroboration.py",
        ("        distance=0.0 if scale == 0.0 else abs(mine - theirs) / scale,",
         "        distance=0.0,"),
        ["tests/test_spatial_corroboration.py"],
    ),
    (
        "a discrete mode match is published on the curve classes' distance scale",
        "corroboration.py",
        ('        versions=(_reprolith_build(pin), _scipy_version()),\n        comparison="exact-match",\n    )',
         "        versions=(_reprolith_build(pin), _scipy_version()),\n    )"),
        ["tests/test_spatial_corroboration.py"],
    ),
    (
        "a claim this class abstains on is corroborated against a number it never produced",
        "corroboration.py",
        ("    if mine.wavelength is None:", "    if False:"),
        ["tests/test_spatial_corroboration.py"],
    ),
    (
        "a front certificate reports its settling drift and hides what its time step costs",
        "spatial.py",
        ("            + _front_step_cost(moved)", "            + \"\""),
        ["tests/test_spatial_front_claim.py"],
    ),
    (
        "an unreadable step sensitivity is published as costing nothing",
        "spatial.py",
        ("    if coarse is None or fine is None or coarse == 0.0:\n        return None",
         "    if coarse is None or fine is None or coarse == 0.0:\n        return 0.0"),
        ["tests/test_spatial_front_claim.py"],
    ),
    (
        "a front speed the time step could carry across its line is published anyway",
        "spatial.py",
        ("    if moved is not None and (moved > tolerance.reproduced_within or moved > nearest):",
         "    if False:"),
        ["tests/test_spatial_front_claim.py"],
    ),
    (
        "a published grid-dependent metric hides what its sampling cost it",
        "certify.py",
        ("    if grid_change is not None:", "    if False:"),
        ["tests/test_auc_convergence.py"],
    ),
    (
        "a lethal knockout the other implementation declines to answer for is read as zero growth",
        "corroboration.py",
        ('            if str(status) != "infeasible":', "            if False:"),
        ["tests/test_frog_publication.py"],
    ),
    (
        "two fingerprints of different models are compared on the part that lines up",
        "corroboration.py",
        ('    if missing:\n        raise ValueError(\n            "these fingerprints do not describe the same model: "',
         '    if False:\n        raise ValueError(\n            "these fingerprints do not describe the same model: "'),
        ["tests/test_frog_publication.py"],
    ),
    (
        "a censored first passage is averaged in as though the run had observed an extinction",
        "stochastic.py",
        ("    if censored:", "    if False:"),
        ["tests/test_stochastic_extinction_claim.py"],
    ),
    (
        "an extinction-time ensemble too small to decide the claim publishes a verdict anyway",
        "stochastic.py",
        ("    if reason is not None:\n        return (\n            not_evaluable(",
         "    if False:\n        return (\n            not_evaluable("),
        ["tests/test_stochastic_extinction_claim.py"],
    ),
    # --- 2026-11-23/24: the day's new guards, each one a defect this session had or nearly had.
    (
        "a figure read in another unit than the model runs in is laid against it unconverted",
        "run.py",
        ("            reading = in_time_unit(\n"
         "                reading, factor=float(clock[\"factor\"]), unit=str(clock[\"unit\"])\n"
         "            )",
         "            pass"),
        ["tests/test_figure_reading_sluka2016_metabolism.py"],
    ),
    (
        "a unit conversion can be stated with no basis, so nobody can check the factor",
        "run.py",
        ('    missing = sorted({"factor", "unit", "basis"} - set(scale))',
         "    missing = []"),
        ["tests/test_figure_reading_sluka2016_metabolism.py"],
    ),
    (
        "a time conversion may reverse or collapse the axis it converts",
        "digitization.py",
        ("    if not math.isfinite(factor) or factor <= 0.0:",
         "    if False:"),
        ["tests/test_figure_reading_sluka2016_metabolism.py"],
    ),
    (
        "a reading in another unit than its run is reported as one that does not cover it",
        "digitization.py",
        ("        if reading.claim_id in unconvertible:", "        if False:"),
        ["tests/test_figure_reading_sluka2016_metabolism.py"],
    ),
    (
        "a unit note states a finding and leaves the reader nothing to do about it",
        "digitization.py",
        ('    if ratio is None:\n        return (\n            f"the two are not commensurable',
         '    if True:\n        return (\n            f"the two are not commensurable'),
        ["tests/test_figure_reading_sluka2016_metabolism.py"],
    ),
    (
        "a Level 2 model's own statement of its units is read as no statement at all",
        "manuscript_values.py",
        ("    return definitions.get(_MODEL_DEFAULT_UNITS[attribute], UNSTATED_UNIT)",
         "    return UNSTATED_UNIT"),
        ["tests/test_claim_units.py"],
    ),
    (
        "a sample's draw is a load-bearing choice however small its own error bar",
        "oracle.py",
        ("    return relative_error_bar <= SAMPLING_MARGIN_BUDGET * tolerance.reproduced_within",
         "    return False"),
        ["tests/test_stochastic_sampling_discharge.py", "tests/test_stochastic_milestone.py"],
    ),
    (
        "a draw decides its own verdict whatever its error bar is, so nothing is ever qualified",
        "oracle.py",
        ("def sampling_is_decisive(*, relative_error_bar: float, tolerance: Tolerance) -> bool:",
         "def sampling_is_decisive(*, relative_error_bar: float, tolerance: Tolerance) -> bool:\n"
         "    return True  # mutation"),
        ["tests/test_stochastic_sampling_discharge.py", "tests/test_stochastic.py"],
    ),
    # --- engine.py had no entry at all, and it is in every class's judge revision: a guard
    # removed there changes every number this repository publishes (2026-11-24).
    (
        "a time course that cannot advance is run, and judged at its own initial condition",
        "engine.py",
        ("    if not math.isfinite(duration) or duration <= 0.0:", "    if False:"),
        ["tests/test_engine.py"],
    ),
    (
        "a time course with no steps is built, dividing by zero to make its grid",
        "engine.py",
        ("    if int(steps) < 1:", "    if False:"),
        ["tests/test_engine.py"],
    ),
    (
        "an id that reads as a word is reported as a slot number, so IL6 says nothing",
        "export.py",
        ('_PLACEHOLDER_ID = re.compile(r"^_?[A-Za-z]_?[0-9]+$")',
         '_PLACEHOLDER_ID = re.compile(r"^_?[A-Za-z]{1,2}_?[0-9]+$")'),
        ["tests/test_anonymous_outputs.py"],
    ),
    (
        "a constant parameter is scored as an output, so a rate constant named k1 is reported",
        "export.py",
        ('        if kind == "parameter" and identifier not in driven:', "        if False:"),
        ["tests/test_anonymous_outputs.py"],
    ),
    (
        "only species are scored, so a model whose state is rule-driven parameters reports nothing",
        "export.py",
        ('_READABLE_KINDS = ("species", "parameter")', '_READABLE_KINDS = ("species",)'),
        ["tests/test_anonymous_outputs.py"],
    ),
    (
        "a species the author did name is still reported as meaningless",
        "export.py",
        ("        if name and name != identifier:", "        if False:"),
        ["tests/test_anonymous_outputs.py"],
    ),
    (
        "an SBO term saying what a species is no longer answers the check",
        "export.py",
        ('        if element.get("sboTerm"):\n'
         '            continue\n'
         '        if any(_localname(child.tag) == "annotation" for child in element):',
         '        if False:\n'
         '            continue\n'
         '        if any(_localname(child.tag) == "annotation" for child in element):'),
        ["tests/test_anonymous_outputs.py"],
    ),
    (
        "an annotation saying what a species is no longer answers the check",
        "export.py",
        ('        if any(_localname(child.tag) == "annotation" for child in element):',
         "        if False:"),
        ["tests/test_anonymous_outputs.py"],
    ),
    (
        "the claims template lists anonymous outputs without saying they are anonymous",
        "claims_template.py",
        ("    anonymous = _outputs_without_stated_meanings(root)", "    anonymous = ()"),
        ["tests/test_anonymous_outputs.py"],
    ),
    (
        "a run the engine abandoned is returned as a full course",
        "engine.py",
        ("        if not completed or recorded != int(steps) + 1:\n"
         "            # The time the engine actually reached",
         "        if False:\n            # The time the engine actually reached"),
        ["tests/test_rate_laws.py"],
    ),
    (
        "a diverged run's infinities are passed downstream as numbers",
        "engine.py",
        ("    if not all(math.isfinite(v) for v in values):", "    if False:"),
        ["tests/test_engine.py"],
    ),
    (
        "a species is resolved by display name first, so a reused name reads the wrong column",
        "engine.py",
        ("        if series.getSBMLId(i, datamodel) == name:", "        if False:"),
        ["tests/test_engine.py"],
    ),
    (
        "the concentration notation a published protocol uses stops resolving",
        "engine.py",
        ('    if stripped.startswith("[") and stripped.endswith("]"):', "    if False:"),
        ["tests/test_engine.py"],
    ),
    # --- estimation.py had no entry either: the re-fitting engine behind roadmap item 8, whose
    # refusals are the difference between an estimate and an optimizer's last guess (2026-11-24).
    (
        "a fit with fewer observations than unknowns is published as an estimate",
        "estimation.py",
        ("    if len(observations) < len(start):", "    if False:"),
        ["tests/test_estimation_refit.py"],
    ),
    (
        "a re-fit that never converged publishes wherever the optimizer stopped",
        "estimation.py",
        ("    raise ValueError(\n"
         "        f\"the re-fit did not converge in {max_iterations} iterations",
         "    return _estimates(names, simplex[0])  # mutation\n"
         "    raise ValueError(\n"
         "        f\"the re-fit did not converge in {max_iterations} iterations"),
        ["tests/test_estimation_refit.py"],
    ),
    (
        "a starting value the log scale cannot take is searched from anyway",
        "estimation.py",
        ("    if bad_start:", "    if False:"),
        ["tests/test_estimation_refit.py"],
    ),
    (
        # Not estimation.py's pre-check, which survived every test and should: it is redundant
        # with the objective's own application of the same overrides, measured on 2026-11-24.
        # This is the refusal that actually fires, wherever it is reached from.
        "an override aimed at a parameter the model does not declare is applied anyway",
        "certify.py",
        ('        if parameter is None:\n            raise ValueError(f"parameter {name!r} is not '
         'in the model")',
         "        if False:\n            pass"),
        ["tests/test_estimation_refit.py", "tests/test_certify.py"],
    ),
    # --- loop_notes.py and claims_template.py, the last two modules over two hundred lines with
    # no entry at all (2026-11-24). Both are honesty surfaces: one audits the record this
    # repository keeps of its own defects, the other is what an author is handed.
    (
        "a loop note's evidence may cite a line that exists only as a comment",
        "loop_notes.py",
        ("            text = \"\\n\".join(\n"
         "                line for line in text.splitlines() if not line.lstrip().startswith(\"#\")\n"
         "            )",
         "            text = text"),
        ["tests/test_loop_notes.py"],
    ),
    (
        "a loop note may cite a file that is not there",
        "loop_notes.py",
        ("        if not target.exists():", "        if False:"),
        ["tests/test_loop_notes.py"],
    ),
    (
        "a loop note may explain nothing and name no subject",
        "loop_notes.py",
        ("        if not self.subjects:", "        if False:"),
        ["tests/test_loop_notes.py"],
    ),
    (
        "a loop note may cite no evidence at all",
        "loop_notes.py",
        ("        if not self.evidence:", "        if False:"),
        ["tests/test_loop_notes.py"],
    ),
    (
        "a claims template hands back a stub with no number in it and calls it filled",
        "claims_template.py",
        ('        if record.get("reported") is None:', "        if False:"),
        ["tests/test_claims_template.py"],
    ),
    (
        "a claims template accepts a claim that says nowhere in the paper it came from",
        "claims_template.py",
        ('        if not str(record.get("source_location") or "").strip():', "        if False:"),
        ["tests/test_claims_template.py"],
    ),
    (
        "a claims template accepts a claim naming no model output to read",
        "claims_template.py",
        ('        if not str(record.get("species") or "").strip():', "        if False:"),
        ["tests/test_claims_template.py"],
    ),
    # --- mcp_server.py is the agent-facing surface — three guards for eighteen hundred lines, and
    # its caller acts on the answer immediately rather than reading it (2026-11-24).
    (
        "a lint request's reference and its sample count may disagree, after the run",
        "mcp_server.py",
        ("        if len(reference) != steps + 1:", "        if False:"),
        ["tests/test_mcp_server.py"],
    ),
    (
        "a tool call may name no paper by any identifier",
        "mcp_server.py",
        ("    if not named:", "    if False:"),
        ["tests/test_mcp_server.py"],
    ),
    (
        "a tool argument of the wrong JSON type is passed through to the engine",
        "mcp_server.py",
        ("        if not isinstance(value, expected):", "        if False:"),
        ["tests/test_mcp_server.py"],
    ),
    # --- ingest.py had one guard for eight hundred lines, and it is the way *in*: what a paper's
    # artifact becomes before anything is judged (2026-11-24).
    (
        "a concentration in a compartment of unknown size is read as an amount",
        "ingest.py",
        ("    if size is None:\n        raise ValueError(\n"
         "            f\"species {species.getId()!r} states an initial concentration but its "
         "compartment \"",
         "    if False:\n        raise ValueError(\n"
         "            f\"species {species.getId()!r} states an initial concentration but its "
         "compartment \""),
        ["tests/test_ingest.py"],
    ),
    (
        "a concentration in a compartment that is not unit-sized is read as an amount",
        "ingest.py",
        ("    if size != 1.0:\n        raise ValueError(\n"
         "            f\"species {species.getId()!r} states an initial concentration in "
         "compartment \"",
         "    if False:\n        raise ValueError(\n"
         "            f\"species {species.getId()!r} states an initial concentration in "
         "compartment \""),
        ["tests/test_ingest.py"],
    ),
    # --- export.py writes the archive a stranger re-runs, and had two guards for nine hundred
    # lines: a run it emits with no duration is a document that runs nothing.
    (
        "an exported run may carry no duration",
        "export.py",
        ('        raise ValueError(f"a run needs a positive duration; got {duration}")',
         "        pass"),
        ["tests/test_export.py"],
    ),
    (
        "an exported run may carry no steps",
        "export.py",
        ('        raise ValueError(f"a run needs a positive number of steps; got {steps}")',
         "        pass"),
        ["tests/test_export.py"],
    ),
    # --- the small honesty modules with no coverage at all: what a certificate's pin means, and
    # what an expert decision has to say to be actionable by someone who was not there (2026-11-24).
    (
        "a revision may be taken of no modules at all, and reads as the revision of some code",
        "pins.py",
        ("    if not modules:", "    if False:"),
        ["tests/test_pins.py"],
    ),
    (
        "an expert decision may leave out the fields that make it actionable",
        "decisions.py",
        ("        if missing:", "        if False:"),
        ["tests/test_verification_decisions.py"],
    ),
    (
        "a decision may name a kind this repository has no meaning for",
        "decisions.py",
        ("        if kind not in KINDS:", "        if False:"),
        ["tests/test_verification_decisions.py"],
    ),
    (
        "a correction may supply no corrected value, so nothing can be re-issued against it",
        "decisions.py",
        ('        if kind == "correct" and not str(corrected or "").strip():', "        if False:"),
        ["tests/test_verification_decisions.py"],
    ),
    # --- persistence.py: whether the pin a certificate carries names the path that actually ran.
    (
        "a pin may name both search paths, so the certificate records what was available",
        "persistence.py",
        ("    if names_sat and names_enumeration:", "    if False:"),
        ["tests/test_persistence.py"],
    ),
    (
        "a SAT search may be recorded with no solver named in the pin",
        "persistence.py",
        ('    if "SAT search" in protocol and not names_sat:', "    if False:"),
        ["tests/test_persistence.py"],
    ),
    (
        "an exhaustive enumeration may be recorded with a pin that does not say so",
        "persistence.py",
        ('    if "exhaustive enumeration of all" in protocol and not names_enumeration:',
         "    if False:"),
        ["tests/test_persistence.py"],
    ),
    # --- oracle.py is the judge, named in every class's revision, and carried five guards for
    # thirteen hundred lines (2026-11-24).
    (
        "a tolerance may pass more widely than it partially passes",
        "oracle.py",
        ("        if not 0.0 <= self.reproduced_within <= self.partial_within:", "        if False:"),
        ["tests/test_oracle.py"],
    ),
    (
        "a tolerance that is not a class default may be used without stating why",
        "oracle.py",
        ("        if self.source is not ToleranceSource.CLASS_DEFAULT and not (self.rationale or \"\").strip():",
         "        if False:"),
        ["tests/test_oracle.py"],
    ),
    (
        "a tolerance may call itself a class default while being any width at all",
        "oracle.py",
        ("        if self.source is ToleranceSource.CLASS_DEFAULT and thresholds not in _DEFAULT_THRESHOLDS:",
         "        if False:"),
        ["tests/test_oracle.py"],
    ),
    (
        "a reported value of zero is judged against a magnitude nobody stated",
        "oracle.py",
        ("        if zero_scale is None or zero_scale == 0.0:", "        if False:"),
        ["tests/test_oracle.py"],
    ),
    (
        "a percentile band may be judged at a percentile outside the interval it lives in",
        "oracle.py",
        ("        if not 0.0 < self.percentile < 100.0:", "        if False:"),
        ["tests/test_population.py"],
    ),
    # --- the core data structures: what a dossier element must say to be one, and what the
    # selection's arithmetic refuses before it bounds anything (2026-11-24).
    (
        "an extracted parameter may carry an unstated unit as though it were a value",
        "dossier.py",
        ('        if not self.unit.strip():\n            raise ValueError("a stated unit is required',
         '        if False:\n            raise ValueError("a stated unit is required'),
        ["tests/test_dossier.py"],
    ),
    (
        "an extracted parameter may cite nowhere in the paper it came from",
        "dossier.py",
        ('            raise ValueError("a stated unit is required; an unstated unit is a Gap, not '
         'a value")\n        if not self.source_location.strip():',
         '            raise ValueError("a stated unit is required; an unstated unit is a Gap, not '
         'a value")\n        if False:'),
        ["tests/test_dossier.py"],
    ),
    (
        "an engine pin may name an engine with no version, or a version with no engine",
        "model.py",
        ("        if not self.engine.strip() or not self.version.strip():", "        if False:"),
        ["tests/test_model.py", "tests/test_certify.py"],
    ),
    (
        "an unattempted claim may have no id, so nobody can ask about it",
        "model.py",
        ("        if not self.claim_id.strip():\n"
         '            raise ValueError("an unattempted claim needs an id',
         '        if False:\n            raise ValueError("an unattempted claim needs an id'),
        ["tests/test_model.py"],
    ),
    (
        "an evidence item may cost nothing, so a budget bounds nothing",
        "selection.py",
        ("        if self.cost <= 0.0:", "        if False:"),
        ["tests/test_selection.py"],
    ),
    (
        "an evidence item may be worth a negative amount of evidence",
        "selection.py",
        ("        if self.value < 0.0:", "        if False:"),
        ["tests/test_selection.py"],
    ),
    # --- omex.py reads the archive a paper ships, which is the adopt-and-verify fast path: one
    # guard for four hundred and fifty lines, and three of them decide what "the paper's run"
    # means (2026-11-24).
    (
        "an archive member may expand to gigabytes and be read anyway",
        "omex.py",
        ("    if declared > _MAX_MEMBER_BYTES:", "    if False:"),
        ["tests/test_omex.py"],
    ),
    (
        "a zip of model files with no manifest is read as a COMBINE archive",
        "omex.py",
        ('        raise ValueError(\n            "not a COMBINE archive: no manifest.xml',
         '        raise RuntimeError(\n            "not a COMBINE archive: no manifest.xml'),
        ["tests/test_omex.py"],
    ),
    (
        "an archive with several experiments has one guessed for it",
        "omex.py",
        ('    raise ValueError(\n        f"the archive does not single out one simulation experiment',
         '    return ambiguous[0]  # mutation\n'
         '    raise ValueError(\n        f"the archive does not single out one simulation experiment'),
        ["tests/test_omex.py"],
    ),
    (
        "an experiment running several models has one of them picked for it",
        "omex.py",
        ("        if len(resolved) != 1:", "        if False:"),
        ["tests/test_omex.py"],
    ),
    # --- population.py is roadmap item 7's own engine, and carried two guards for 375 lines. Its
    # refusals are what keep a single trajectory from being published as a spread (2026-11-24).
    (
        "a population with no varying parameter is published as a spread it does not have",
        "population.py",
        ("    if not variability:", "    if False:"),
        ["tests/test_population_simulation.py", "tests/test_population.py"],
    ),
    (
        "a population run may report no percentile band at all",
        "population.py",
        ("    if not percentiles:", "    if False:"),
        ["tests/test_population_simulation.py", "tests/test_population.py"],
    ),
    (
        "a variability model may vary a parameter by nothing and still be one",
        "population.py",
        ("        if not math.isfinite(self.cv) or self.cv <= 0.0:", "        if False:"),
        ["tests/test_population_simulation.py", "tests/test_population.py"],
    ),
    (
        "an ensemble of one subject is run, and its own spread reported as the population's",
        "population.py",
        ("    if subjects < 2:\n        raise ValueError(\n"
         '            f"a population needs at least two subjects to have an envelope',
         '    if False:\n        raise ValueError(\n'
         '            f"a population needs at least two subjects to have an envelope'),
        ["tests/test_population_simulation.py", "tests/test_population.py"],
    ),
    (
        "a footprint is derived from an artifact that holds no model at all",
        "footprints.py",
        ('        raise ValueError("this artifact holds no model, so nothing states what a claim rests on")',
         "        return {}"),
        ["tests/test_footprints.py", "tests/test_selection.py"],
    ),
    # --- the last modules with no entry at all: a tracked revision, canonical serialization, and
    # the screening gate that decides what becomes work (2026-11-24).
    (
        "a tracked revision may record no reason for the correction it makes",
        "revision.py",
        ("    if not rationale.strip():", "    if False:"),
        ["tests/test_revision.py"],
    ),
    (
        "a correction that changes nothing supersedes itself, and the lineage self-loops",
        "revision.py",
        ("    if dossier_digest(corrected) == dossier_digest(prior):", "    if False:"),
        ["tests/test_revision.py"],
    ),
    (
        "a non-finite number is canonicalized into a token no JSON reader accepts",
        "canonical.py",
        ("            allow_nan=False,", "            allow_nan=True,"),
        ["tests/test_canonical.py"],
    ),
    (
        "a candidate with a model and no targetable claim is accepted as work",
        "screening.py",
        ("    if not candidate.has_targetable_claim:", "    if False:"),
        ["tests/test_screening.py"],
    ),
    # --- supersession.py tells a reader what changed when a certificate is re-issued. Its `chain`
    # walk is the one guard this harness deliberately has no entry for: remove the cycle break and
    # the test that injects a cycle loops forever, which stalls the checker instead of reporting.
    # `determinism.py` and `enums.py` have no entry for the opposite reason — two one-line digests
    # and a set of names, with no branch a mutation could remove (2026-11-24).
    (
        "a re-issued certificate whose verdict changed is described as unchanged",
        "supersession.py",
        ("    if prior.overall is not new.overall:", "    if False:"),
        ["tests/test_supersession.py"],
    ),
    (
        "a certificate re-issued under a different engine does not say so",
        "supersession.py",
        ("    if old.engine != cur.engine:", "    if False:"),
        ["tests/test_supersession.py"],
    ),
    (
        "a missing dataset is reported as a bare file error, with nothing to do about it",
        "seed.py",
        ('        raise FileNotFoundError(\n            f"no labelled test set at {path}',
         '        raise FileNotFoundError(\n            f"missing: {path}"\n        ) from exc\n'
         '        raise FileNotFoundError(\n            f"no labelled test set at {path}'),
        ["tests/test_seed.py"],
    ),
    (
        "a search that walked off the log scale ends in an overflow naming nothing",
        "estimation.py",
        ("        if diverged:", "        if False:"),
        ["tests/test_estimation_refit.py"],
    ),
]


def main() -> int:
    # `--only <text>` runs the entries whose meaning contains that text. The weekly job runs all of
    # them and must keep doing so; this is for the half-hour after writing a guard, when the
    # question is whether *this* one is held and running two hundred others to find out is the
    # reason people skip asking. A filter that matches nothing is an error rather than a clean run
    # — the shape this checker exists to catch is a check that quietly checks less.
    only = None
    if len(sys.argv) > 1:
        if sys.argv[1] != "--only" or len(sys.argv) != 3:
            print("usage: mutation_check.py [--only <text in the mutation's meaning>]")
            return 2
        only = sys.argv[2]
    selected = [m for m in MUTATIONS if only is None or only in m[0]]
    if not selected:
        print(f"no mutation's meaning contains {only!r}; nothing would have been checked")
        return 2
    survivors: list[str] = []
    stale: list[str] = []
    ambiguous: list[str] = []
    with tempfile.TemporaryDirectory() as scratch:
        for meaning, module, (anchor, replacement), tests in selected:
            package = Path(scratch) / "python"
            shutil.rmtree(package, ignore_errors=True)
            shutil.copytree(REPO / "python", package)
            target = package / "reprolith" / module
            source = target.read_text(encoding="utf-8")
            found = source.count(anchor)
            if found == 0:
                stale.append(f"{module}: {meaning}")
                print(f"STALE     {meaning}")
                continue
            if found > 1:
                # `str.replace(anchor, repl, 1)` mutates the *first* match, so an anchor that
                # appears twice silently mutates whichever site comes first — and the entry that
                # owns the other one stops being checked at all. That happened on 2026-09-07:
                # `if missing:\n        raise ValueError(` was written for the SAT check and a new
                # function further up the same module came to contain it, so a guard reported
                # SURVIVED while another entry "passed" by mutating code its tests never cover.
                # A quote that is not unique is a guard pointed at the wrong text, which this
                # repository already refuses in its loop-note citations.
                ambiguous.append(f"{module}: {meaning} ({found} matches)")
                print(f"AMBIGUOUS {meaning} — the anchor matches {found} places")
                continue
            target.write_text(source.replace(anchor, replacement, 1), encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "-m", "pytest", *tests, "-q", "--no-header", "-x"],
                capture_output=True,
                text=True,
                cwd=REPO,
                env={**os.environ, "PYTHONPATH": str(package)},
            )
            if result.returncode:
                print(f"killed    {meaning}")
            else:
                survivors.append(meaning)
                print(f"SURVIVED  {meaning}")

    if ambiguous:
        print(f"\n{len(ambiguous)} anchor(s) match more than one place, so the entry that owns the")
        print("other site is not being checked at all. Make each anchor unique — include the line")
        print("under it, or the message it raises.")
        for entry in ambiguous:
            print(f"  - {entry}")
    if stale:
        print(f"\n{len(stale)} mutation(s) no longer apply — the code moved and this list did not.")
        print("Update the anchor or delete the entry; a checker that quietly checks less is the")
        print("defect it exists to catch.")
    if survivors:
        print(f"\n{len(survivors)} guard(s) can be removed with every test still passing:")
        for meaning in survivors:
            print(f"  - {meaning}")
    if not stale and not survivors and not ambiguous:
        print(f"\nall {len(selected)} guards are held by a test that fails without them")
    return 1 if (stale or survivors or ambiguous) else 0


if __name__ == "__main__":
    raise SystemExit(main())
