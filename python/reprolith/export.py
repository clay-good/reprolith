"""Writing a COMBINE archive: the reconstruction as a file another tool can run.

Reprolith *reads* a shipped archive (:func:`reprolith.ingest_omex`) and *builds* SBML from a
dossier (:func:`reprolith.build_model_sbml`). What it could not do was hand the result back in
the same standard form it accepts: a certificate travelled as Reprolith's own JSON, and the model
as a bare SBML string with the run conditions written down nowhere a simulator can read. Anyone
re-running a reproduction had to reconstruct "for how long, at what resolution, recording what"
from prose (spec: ``certificate-publication`` — standard, runnable artifacts).

This module closes that: :func:`build_experiment_sedml` writes the run as a SED-ML document, and
:func:`build_omex_archive` packages model and document as an OMEX archive with the manifest that
says what each file is. Both use only the standard library, and neither touches the filesystem —
the archive is returned as bytes for the caller to write where it wants.

**The exported document reports; it does not plot.** SED-ML has two ways to name the quantities a
run records: a ``plot``, and a ``report``. Reprolith reads a *paper's* plots as the paper's own
statement of which curves it published (:func:`reprolith.enumerate_sedml_claims`), and reads a
report as an export format — "write these columns" — that asserts nothing about what was
published. An exported reproduction is the second thing. It says how to run the model and which
variables to record; it does not know which of them a paper displayed, and emitting a plot would
make a document that, read back by Reprolith's own reader, manufactures one published result per
state variable. Which results a paper staked lives in the dossier's claims and the certificate,
which SED-ML has no vocabulary for. So: a report, and re-ingesting an exported archive yields
structure and no targetable claims — an honest silence, not an invented checklist.

Archives are written deterministically — fixed member order, fixed timestamps — so the same model
and run conditions produce byte-identical bytes, and an archive can be digested like any other
artifact this repository publishes.
"""

from __future__ import annotations

import posixpath
import re
import xml.etree.ElementTree as ET
import zipfile
from collections.abc import Mapping
from dataclasses import dataclass
from io import BytesIO
from types import MappingProxyType

from .reconstruction import RecipeStep, ReconstructionBundle
from .sedml import sedml_model_sources

#: The COMBINE specifications namespace the manifest names each format by, as
#: :mod:`reprolith.omex` reads them back.
_COMBINE_SPECIFICATIONS = "http://identifiers.org/combine.specifications/"

#: The SED-ML dialect written here: L1V4, which is what BioModels ships and what the parser in
#: :mod:`reprolith.sedml` reads. The choice is load-bearing, not cosmetic — a uniform time course
#: says how finely to sample with ``numberOfSteps`` only from L1V4 onward (L1V3 spells it
#: ``numberOfPoints``), and the parser reads ``numberOfSteps``. Declaring L1V3 over a
#: ``numberOfSteps`` attribute writes a document that fails schema validation and whose sampling a
#: strict reader cannot see: libSEDML rejected exactly that before this was fixed.
_SEDML_NAMESPACE = "http://sed-ml.org/sed-ml/level1/version4"
_SEDML_LEVEL, _SEDML_VERSION = 1, 4

_MATHML_NAMESPACE = "http://www.w3.org/1998/Math/MathML"

#: SED-ML names the independent variable with this symbol; the report's first column is it.
_TIME_SYMBOL = "urn:sedml:symbol:time"

#: A deterministic ODE solver, so an exported run says which kind of solver it expects rather than
#: leaving it to the reader. KISAO:0000019 is CVODE — the algorithm Reprolith's own pinned engine
#: integrates with. It is a statement of the method, not a pin: the *pin* (engine and version) is
#: the certificate's, and a document cannot carry it.
_CVODE = "KISAO:0000019"

#: Zip entries are stamped with this fixed date so the same inputs give the same bytes. 1980-01-01
#: is the earliest a zip can represent.
_FIXED_TIMESTAMP = (1980, 1, 1, 0, 0, 0)

#: A SED-ML identifier: the SBML ``SId`` production, which SED-ML adopts.
_SID = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _localname(tag: str) -> str:
    return tag.split("}", 1)[1] if "}" in tag else tag


def _namespace(tag: str) -> str:
    return tag[1:].split("}", 1)[0] if tag.startswith("{") else ""


#: SBML packages that change what *running* the model means, mapped to what they make it. A model
#: declaring one of these is not run as a time course at all, so writing it a ``uniformTimeCourse``
#: would describe a run nobody performs — and the document would look perfectly valid doing it.
#: Packages that only annotate (``layout``, ``render``, ``distrib``, ``comp``) are not here: they
#: leave the run a time course.
_NOT_A_TIME_COURSE = {
    "fbc": "a constraint-based model, solved at steady state rather than integrated",
    "qual": "a qualitative (logical) model, advanced in discrete update steps",
    "spatial": "a spatially-resolved model, not a single well-mixed trajectory",
    "multi": "a multi-component species model, whose species are not the ones a course records",
}

#: The namespace an SBML Level 3 package declares, e.g.
#: ``http://www.sbml.org/sbml/level3/version1/fbc/version2``.
_PACKAGE_NAMESPACE = re.compile(
    r"^http://www\.sbml\.org/sbml/level\d+/version\d+/([a-z]+)/version\d+$"
)


def packages_no_time_course_describes(model_sbml: str) -> tuple[str, ...]:
    """The SBML packages this model declares that mean it is not run as a uniform time course.

    ``fbc``, ``qual``, ``spatial`` and ``multi``: a constraint-based model is solved at steady
    state, a logical one advances in discrete update steps. Empty for a model a time course does
    describe, including one carrying packages that only annotate (``layout``, ``comp``).

    Namespace *declarations* are not visible through ElementTree, so this reads the namespaces the
    document actually uses — on any element or attribute — which is what a package's presence
    amounts to in practice: an fbc model carries ``fbc:required`` on its root and an fbc objective
    inside its model. Raises ``ValueError`` if the text is not parseable XML.
    """
    return _packages_no_time_course_describes(_model_root(model_sbml))


def _packages_no_time_course_describes(root: ET.Element) -> tuple[str, ...]:
    used = {_namespace(root.tag)}
    for element in root.iter():
        used.add(_namespace(element.tag))
        used.update(_namespace(key) for key in element.attrib if key.startswith("{"))
    found = []
    for namespace in sorted(used):
        match = _PACKAGE_NAMESPACE.match(namespace)
        package = match.group(1) if match else ""
        if package in _NOT_A_TIME_COURSE and package not in found:
            found.append(package)
    return tuple(found)


def reactions_without_rate_laws(model_sbml: str) -> tuple[str, ...]:
    """The reactions in this model that state no rate, in document order.

    A reaction states a rate through a ``kineticLaw`` holding ``math``. Both ways of missing one
    are reported, because the author's fix is the same. What none of the engines does is *say so*,
    and that is why this is a check rather than an engine's error message. On a model where one
    reaction of three states no rate:

    * **COPASI** imports the file either way, starts the run, and abandons it partway — 2 of 5
      requested samples, every one of them finite. It is Reprolith's own completion check that
      turns that into an error; read as-is it is a short trajectory, not a refusal.
    * **libRoadRunner** refuses a ``kineticLaw`` whose ``math`` is empty, with an LLVM message
      about AST nodes — and integrates one that is simply *absent* to completion, that reaction's
      rate taken as zero: the species downstream of it sits at 0.0 for the whole run, no warning,
      no failed step.

    So one reproducer gets a truncated course, the next an error about compilers, and the next a
    complete and plausible curve with a transport step missing from it. None of them is told that a
    reaction states no rate, which is the one fact that explains all three.

    Only meaningful for a model a time course describes. A constraint-based or logical model has
    no rate laws by construction and every reaction would be reported — callers gate on
    :func:`packages_no_time_course_describes` first. Raises ``ValueError`` if the text is not
    parseable SBML.
    """
    return _reactions_without_rate_laws(_model_root(model_sbml))


def _reactions_without_rate_laws(root: ET.Element) -> tuple[str, ...]:
    without = []
    for reaction in root.iter():
        if _localname(reaction.tag) != "reaction":
            continue
        law = next((c for c in reaction if _localname(c.tag) == "kineticLaw"), None)
        math = (
            None if law is None else next((c for c in law if _localname(c.tag) == "math"), None)
        )
        # An empty `math` is as rate-less as an absent one, and this is not hypothetical: 114 of
        # the 118 reactions in BioModels MODEL1711210003 carry `<kineticLaw><math/></kineticLaw>`,
        # which libSBML reports as 114 "container must not be empty" errors and still hands back
        # as a model. `len(math)` — not `math is None` — is what separates them.
        if math is None or len(math) == 0:
            without.append(reaction.get("id") or reaction.get("name") or "(unnamed reaction)")
    return tuple(without)



#: What each kind of element is required to name, and the attribute that names it. A rule points
#: at its target through `variable`; everything else identifies itself through `id`.
_MUST_NAME = {
    "species": "id",
    "parameter": "id",
    "compartment": "id",
    "reaction": "id",
    "rateRule": "variable",
    "assignmentRule": "variable",
    "initialAssignment": "symbol",
}


def declarations_without_identifiers(model_sbml: str) -> tuple[str, ...]:
    """The elements in this model that do not say what they are, in document order.

    A species that states no ``id``, or a rate rule that states no ``variable``, is not a small
    formatting slip: the model no longer says which quantity it means. libSBML reports both as
    *errors* and still hands the document back as a model, so any reader that gates on **fatal**
    severity — which is the right gate for real-world SBML, since the curated corpus is full of
    non-fatal complaints — passes it straight through.

    What the two engines then do, measured on one model with an unnamed species and an unnamed
    rate rule beside a named pair:

    * **COPASI** refuses the import outright, throwing with libSBML's raw error code and a line
      number. An author is told a line, not what is wrong with their model.
    * **libRoadRunner** *runs it to completion*, having invented a binding for both anonymous
      elements: the unnamed species started at 5 and finished at 10 under the unnamed rate rule,
      alongside the correct decay of the named one. A complete, plausible trajectory of a model
      nobody wrote, with nothing printed.

    So one reproducer gets a refusal quoting a line number and the next gets a curve — and neither
    is told the model does not name its own quantities. That is why this is a check.

    Reprolith itself emitted such a file until its writers began refusing the names that cause it,
    which is the strongest evidence available that ordinary tooling produces them: libSBML's
    setters reject an invalid identifier by returning a code rather than raising, and the code is
    easy to ignore.

    Each entry names the element by kind and by whatever else it carries — a ``name``, or its
    position among its siblings — because by construction it has no id to name it with. Raises
    ``ValueError`` if the text is not parseable SBML.
    """
    return _declarations_without_identifiers(_model_root(model_sbml))


def _declarations_without_identifiers(root: ET.Element) -> tuple[str, ...]:
    return _declarations_missing(root, _MUST_NAME)


def _declarations_missing(root: ET.Element, required_by_kind: Mapping[str, str]) -> tuple[str, ...]:
    """Elements of the named kinds that do not carry the attribute that names them."""
    unnamed: list[str] = []
    seen: dict[str, int] = {}
    for element in root.iter():
        kind = _localname(element.tag)
        required = required_by_kind.get(kind)
        if required is None:
            continue
        seen[kind] = seen.get(kind, 0) + 1
        # An attribute present but empty names nothing either, and `get` returning "" is falsy for
        # exactly the right reason — SBML has no zero-length identifier.
        if element.get(required):
            continue
        # It has no id, so it is named by the only two things left: what it calls itself, and
        # where it sits. The ordinal is per kind and one-based, which is how a reader counts down
        # a listOf to find it.
        called = element.get("name")
        described = f"{kind} #{seen[kind]}"
        unnamed.append(f"{described} ({called!r})" if called else described)
    return tuple(unnamed)



#: An identifier that is a position in a list rather than a statement about a quantity: **one**
#: letter and a number, with the optional leading and separating underscores SBML's `SId` allows.
#: `x_1`, `S12`, `_s3`. Deliberately narrow — `Glucose`, `ALDOB`, `C1q` and `pIRS1` all have to
#: pass it.
#:
#: Two letters are *not* allowed, and the reason is the very domain this check was written on: a
#: rule reading `[A-Za-z]{1,2}` reports `IL6` — an interleukin, a quantity an immune-response
#: model names exactly that way and the author is entitled to leave at that. Missing a `sp1` is
#: cheap; telling an author that `IL6` says nothing is the failure this check cannot afford.
_PLACEHOLDER_ID = re.compile(r"^_?[A-Za-z]_?[0-9]+$")

#: The elements a claim can read a value from, which is what makes this check's scope the right
#: one rather than an arbitrary one: `reprolith.claims_template` lets a claim's `species` field
#: name a species or a parameter and nothing else.
_READABLE_KINDS = ("species", "parameter")

#: What makes a quantity vary, and therefore an output rather than an input. A constant parameter
#: is a *setting* — `k1` and `V1` are what a rate constant is conventionally called, and an author
#: naming one that way has said everything a rate constant needs to say. Measured: scoring every
#: parameter would report `k1`, `k3`, `V1`, `K1`, `r2` and `R5` across six of the models committed
#: here. Restricted to the ones a rule drives, it reports none of them.
_RULES_THAT_DRIVE = ("rateRule", "assignmentRule")


def outputs_without_stated_meanings(model_sbml: str) -> tuple[str, ...]:
    """The outputs this model gives a position but never a meaning, in document order.

    An output whose id is a slot number — `x_1` — and whose `name` repeats that id or is absent,
    carrying neither an `sboTerm` nor an annotation, is a quantity the file does not identify.
    Every reader can run it; none can say what it is. That is a different failure from the one
    :func:`declarations_without_identifiers` reports, and it fails later: the model imports
    cleanly, integrates to completion, and produces curves that cannot be matched to anything a
    paper plots.

    Measured on BioModels BIOMD0000000608 (Palsson et al. 2013's fully-integrated immune response
    model): it runs under this repository's own pin in under a second, and **140 of its 163
    outputs are `x_1`, `c2`, and the like** — every one of its 52 species among them — with no
    name, no SBO term and no annotation in the document. Its paper's figures are 600-pixel BMC
    images with up to nine separable colours — readable, by this repository's own measurements
    (`datasets/manuscripts/figure_survey.json`) — so what blocks a claim on this entry is not the
    picture and not the engine. It is that there is no output to point a claim at. Nothing else in
    the repository could say that: the model loads, runs, and returns finite trajectories for
    every one of them.

    **An output, not every declaration.** A species is always one. A parameter is one only when a
    rate rule or an assignment rule drives it: BioModels BIOMD0000000238 carries its whole state
    in three rule-driven parameters called `X1`, `X2` and `X3`, which a species-only check cannot
    see, while a *constant* `k1` is an input whose conventional name says everything it needs to.
    Both halves were measured against the committed corpus, and each is load-bearing: without the
    rules, three real findings are missed; without the constancy, six of the models here are
    reported for naming a rate constant `k1`.

    The rule is narrow on purpose, because the cost of a false positive is sending an author to
    repair a file that is already right. An id that reads as a word is never reported, however
    terse — across the twenty-one models committed here, one output is flagged: a boundary species
    named `X1`, fixed at zero, that its file never explains. An id that *is* a slot number is not
    reported either if anything else in the element says what it means: `sboTerm="SBO:0000247"` or
    an RDF annotation is a statement, and a `name` that differs from the id is the author's own.

    Raises ``ValueError`` if the text is not parseable SBML.
    """
    return _outputs_without_stated_meanings(_model_root(model_sbml))


def _outputs_without_stated_meanings(root: ET.Element) -> tuple[str, ...]:
    driven = {
        element.get("variable")
        for element in root.iter()
        if _localname(element.tag) in _RULES_THAT_DRIVE and element.get("variable")
    }
    anonymous: list[str] = []
    for element in root.iter():
        kind = _localname(element.tag)
        if kind not in _READABLE_KINDS:
            continue
        identifier = element.get("id") or ""
        # A parameter nothing drives is a setting the author chose, not a curve anybody reads.
        if kind == "parameter" and identifier not in driven:
            continue
        if not _PLACEHOLDER_ID.match(identifier):
            continue
        name = element.get("name") or ""
        if name and name != identifier:
            continue
        if element.get("sboTerm"):
            continue
        if any(_localname(child.tag) == "annotation" for child in element):
            continue
        anonymous.append(identifier)
    return tuple(anonymous)


#: The SED-ML elements that must name themselves, and what names them. A document's tasks, its
#: simulations, its data generators and its outputs are all referred to *by id* from elsewhere in
#: the same document, so one that states none is unreachable rather than merely untidy.
_SEDML_MUST_NAME = {
    "model": "id",
    "uniformTimeCourse": "id",
    "steadyState": "id",
    "oneStep": "id",
    "task": "id",
    "repeatedTask": "id",
    "dataGenerator": "id",
    "plot2D": "id",
    "plot3D": "id",
    "report": "id",
}


def sedml_declarations_without_identifiers(sedml: str) -> tuple[str, ...]:
    """The SED-ML elements that do not name themselves, in document order.

    The same shape as :func:`declarations_without_identifiers`, one format over, and it produces a
    quieter failure. A task with no ``id`` is not reported by anything: the reader skips it — every
    other element refers to a task by id, so a task without one cannot be referred to — and the
    author's archive check goes from "1 run a reproducer can adopt verbatim" to "0", with no line
    anywhere saying which task went missing or why. Measured on a document with one task, whose id
    attribute was the only thing changed.

    That zero is the shape this repository keeps being caught by: a number standing in for a check
    nobody made. Raises ``ValueError`` if the text is not parseable XML.
    """
    try:
        root = ET.fromstring(sedml)
    except ET.ParseError as broken:
        raise ValueError(f"the experiment is not parseable XML: {broken}") from broken
    if _localname(root.tag) != "sedML":
        raise ValueError(f"the root element is <{_localname(root.tag)}>, not <sedML>")
    return _declarations_missing(root, _SEDML_MUST_NAME)


def what_a_package_means(package: str) -> str:
    """How a model carrying this package is actually run, in a phrase."""
    return _NOT_A_TIME_COURSE[package]


def _refuse_a_model_no_time_course_describes(root: ET.Element) -> None:
    """Refuse a model whose SBML package means it is not run as a uniform time course."""
    for package in _packages_no_time_course_describes(root):
        raise ValueError(
            f"the model uses the SBML '{package}' package, so it is "
            f"{_NOT_A_TIME_COURSE[package]}; a uniform time course would describe a run "
            "nobody performs, and would look valid doing it"
        )


def _model_root(model_sbml: str) -> ET.Element:
    try:
        root = ET.fromstring(model_sbml)
    except ET.ParseError as exc:
        raise ValueError(f"not parseable SBML: {exc}") from exc
    if _localname(root.tag) != "sbml":
        raise ValueError(
            f"not an SBML document: its root element is '{_localname(root.tag)}', not 'sbml'"
        )
    return root


def _elements_by_id(root: ET.Element) -> dict[str, tuple[str, str]]:
    """Each identified model element as ``id -> (containing list name, element name)``.

    Only the direct children of the model's ``listOf…`` containers are indexed, because that is
    what a SED-ML target addresses by nesting: ``/sbml:sbml/sbml:model/sbml:listOfSpecies/
    sbml:species[@id='S']``. An id deeper in the tree — a local parameter inside a reaction — is
    reachable only through the reaction that contains it and is not addressable by this shape.
    """
    model = next((c for c in root if _localname(c.tag) == "model"), None)
    if model is None:
        raise ValueError("the SBML document contains no model element")
    found: dict[str, tuple[str, str]] = {}
    for container in model:
        container_name = _localname(container.tag)
        if not container_name.startswith("listOf"):
            continue
        for element in container:
            element_id = element.get("id")
            if element_id and element_id not in found:
                found[element_id] = (container_name, _localname(element.tag))
    return found


def _species_ids(root: ET.Element) -> tuple[str, ...]:
    model = next((c for c in root if _localname(c.tag) == "model"), None)
    if model is None:
        return ()
    return tuple(
        element.get("id", "")
        for container in model
        if _localname(container.tag) == "listOfSpecies"
        for element in container
        if element.get("id")
    )


def _target(element_id: str, index: dict[str, tuple[str, str]]) -> str:
    container, element = index[element_id]
    return (
        f"/sbml:sbml/sbml:model/sbml:{container}/sbml:{element}[@id='{element_id}']"
    )


def build_experiment_sedml(
    model_sbml: str,
    *,
    duration: float,
    steps: int,
    model_location: str = "model.xml",
    observables: tuple[str, ...] | None = None,
) -> str:
    """Write the run of ``model_sbml`` as a SED-ML document: how long, how finely, recording what.

    ``duration`` and ``steps`` are the run verbatim — the same pair
    :func:`reprolith.parse_sedml_recipes` reads back out of a document and Reprolith's engines take
    as ``simulate(duration=…, steps=…)``. The time course starts at zero, because a document whose
    output starts later is one the recipe parser deliberately refuses to adopt, and exporting one
    would write a document Reprolith itself will not read.

    ``model_location`` is the model's path *as the document names it*, and a reader resolves it
    relative to the document — so a model stored at ``models/m.xml`` beside an experiment at
    ``experiments/e.sedml`` is ``../models/m.xml`` here. :func:`build_omex_archive` checks the two
    agree rather than shipping an archive whose experiment runs a file that is not in it. ``observables`` names the
    model elements to record; by default every species, in model order. Each named observable must
    be a top-level identified element of the model — a species, a parameter, a compartment — and
    one that is not is refused rather than written, because a document observing an element the
    model does not have plots a column that cannot exist (the same mismatch
    :func:`reprolith.archive_mismatches` reports when reading an archive).

    The observables become a ``report``, not a ``plot``, and the module docstring says why: this
    document records columns, it does not assert published results.

    Raises ``ValueError`` if the model is not parseable SBML, if the run is not a positive duration
    over a positive number of steps, or if an observable names nothing in the model.
    """
    if not (duration > 0):
        raise ValueError(f"a run needs a positive duration; got {duration}")
    if steps <= 0:
        raise ValueError(f"a run needs a positive number of steps; got {steps}")

    root = _model_root(model_sbml)
    _refuse_a_model_no_time_course_describes(root)
    index = _elements_by_id(root)
    recorded = _species_ids(root) if observables is None else tuple(observables)
    if not recorded:
        raise ValueError(
            "the model declares no species and no observables were named, so the document would "
            "record nothing but time"
        )
    unknown = [name for name in recorded if name not in index]
    if unknown:
        raise ValueError(
            "the model has no top-level element named: " + ", ".join(sorted(unknown))
            + ". A document observing an element the model does not have records a column that "
            "cannot exist."
        )
    unusable = [name for name in recorded if not _SID.match(name)]
    if unusable:
        # An SBML id is an SId already, so this can only fire on a hand-passed observable.
        raise ValueError(
            "not usable as a SED-ML identifier: " + ", ".join(sorted(unusable))
        )

    sbml_namespace = _namespace(root.tag)
    attributes = {
        "xmlns": _SEDML_NAMESPACE,
        "xmlns:sbml": sbml_namespace,
        "level": str(_SEDML_LEVEL),
        "version": str(_SEDML_VERSION),
    }
    document = ET.Element("sedML", attributes)

    models = ET.SubElement(document, "listOfModels")
    ET.SubElement(models, "model", {
        "id": "model", "language": _model_language(root), "source": model_location,
    })

    simulations = ET.SubElement(document, "listOfSimulations")
    course = ET.SubElement(simulations, "uniformTimeCourse", {
        "id": "simulation",
        "initialTime": "0",
        "outputStartTime": "0",
        "outputEndTime": repr(float(duration)),
        "numberOfSteps": str(int(steps)),
    })
    ET.SubElement(course, "algorithm", {"kisaoID": _CVODE})

    tasks = ET.SubElement(document, "listOfTasks")
    ET.SubElement(tasks, "task", {
        "id": "task", "modelReference": "model", "simulationReference": "simulation",
    })

    generators = ET.SubElement(document, "listOfDataGenerators")
    _add_generator(generators, generator_id="time_generator", variable_id="time", symbol=_TIME_SYMBOL)
    for name in recorded:
        _add_generator(
            generators,
            generator_id=f"{name}_generator",
            variable_id=name,
            target=_target(name, index),
        )

    outputs = ET.SubElement(document, "listOfOutputs")
    report = ET.SubElement(outputs, "report", {
        "id": "recorded", "name": "the columns this run records",
    })
    columns = ET.SubElement(report, "listOfDataSets")
    ET.SubElement(columns, "dataSet", {
        "id": "time_column", "label": "time", "dataReference": "time_generator",
    })
    for name in recorded:
        ET.SubElement(columns, "dataSet", {
            "id": f"{name}_column", "label": name, "dataReference": f"{name}_generator",
        })

    ET.indent(document, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(
        document, encoding="unicode"
    ) + "\n"


def _add_generator(
    parent: ET.Element,
    *,
    generator_id: str,
    variable_id: str,
    target: str | None = None,
    symbol: str | None = None,
    task: str = "task",
) -> None:
    """One data generator over one variable: the value itself, with no transformation applied."""
    generator = ET.SubElement(parent, "dataGenerator", {"id": generator_id, "name": variable_id})
    variables = ET.SubElement(generator, "listOfVariables")
    attributes = {"id": variable_id, "taskReference": task}
    if target is not None:
        attributes["target"] = target
    if symbol is not None:
        attributes["symbol"] = symbol
    ET.SubElement(variables, "variable", attributes)
    math = ET.SubElement(generator, "math", {"xmlns": _MATHML_NAMESPACE})
    ET.SubElement(math, "ci").text = f" {variable_id} "


def _model_language(root: ET.Element) -> str:
    """The SED-ML language URN for an SBML model, at the level and version it declares."""
    level, version = root.get("level"), root.get("version")
    if level and version:
        return f"urn:sedml:language:sbml.level-{level}.version-{version}"
    return "urn:sedml:language:sbml"


@dataclass(frozen=True)
class ExportedExperiment:
    """A SED-ML document written from a reconstruction recipe, and what it could not express."""

    sedml: str
    #: The claim ids that became a task in the document, in recipe order.
    expressed: tuple[str, ...]
    #: One line per recipe step the document could not state, naming the step and the reason —
    #: the same shape :func:`reprolith.archive_mismatches` reports a disagreement in. A step that
    #: cannot be written is listed here rather than dropped, because an archive silently short of
    #: a claim reads as a reconstruction that never had one.
    unexpressed: tuple[str, ...]


#: A recipe's ``time_span`` is a record of the window that was run, written as free text: the
#: committed bundles say ``0-24.0`` and the tests say ``0-24 h``. Only a window starting at zero is
#: expressible — a uniform time course that starts later is one this repository's own recipe parser
#: refuses to adopt — and the trailing unit, when there is one, is prose: the number is in the
#: model's own time unit, which is how the certified run used it.
_TIME_SPAN = re.compile(r"^\s*0(?:\.0*)?\s*-\s*([0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)\s*[A-Za-z]*\s*$")

#: A recipe's ``output`` is written in the concentration notation the certificate prints,
#: ``[species]``. SED-ML addresses the species itself; whether a tool reads it as an amount or a
#: concentration is the tool's business, and the same is true of the engines this repository runs.
_BRACKETED = re.compile(r"^\[(.+)\]$")


def _output_id(output: str) -> str:
    match = _BRACKETED.match(output.strip())
    return (match.group(1) if match else output).strip()


#: What an exported document says about itself. Deterministic on purpose — no timestamp, no run
#: id — because the export is byte-reproducible and a clock in it would end that.
def _provenance_notes(document: ET.Element, bundle: ReconstructionBundle) -> None:
    """Say what this document is, inside the document.

    An exported archive left a reproducer holding a model and an experiment with nothing saying
    where either came from: not that Reprolith wrote it, not which entry it is, not which engine
    pin its recipe was published under. Provenance is first-class everywhere else in this
    repository, and this is the one artifact that leaves the repository.

    It states a *run*, never a verdict — and says so, because an archive that arrives with a
    reproducibility tool's name on it is exactly the thing a reader might take as a finding.

    The **engine pin stays out**, as :doc:`docs/sedml-fast-path` says it does: SED-ML names a
    solver method, and the pinned engine and version that computed a verdict belong to the
    certificate, which is what expires when a solver changes. The entry is named instead, which is
    how a reader reaches that certificate and the pin on it.
    """
    origin = bundle.origin
    notes = ET.SubElement(document, "notes")
    body = ET.SubElement(notes, "p", {"xmlns": "http://www.w3.org/1999/xhtml"})
    body.text = (
        "Written by Reprolith from the published reconstruction of "
        f"{bundle.entry} ({origin.value if hasattr(origin, 'value') else origin}). "
        "This archive states a run, not a verdict: it makes no claim about biological "
        "correctness, model appropriateness, or fitness for any clinical or therapeutic "
        "decision. The engine and version a verdict was computed under belong to that entry's "
        "certificate, not to this document."
    )


def build_bundle_sedml(
    bundle: ReconstructionBundle,
    model_sbml: str,
    *,
    model_location: str = "model.xml",
) -> ExportedExperiment:
    """Write a published reconstruction's recipe as a SED-ML document.

    A :class:`reprolith.ReconstructionBundle` is Reprolith's own answer to "how do I re-run this":
    per claim, a window, a sample count, the output to read, and the parameter values that claim
    sets. All of that is expressible in SED-ML, and until it was, the one part that distinguishes
    two claims on one model — the **overrides** — lived only in Reprolith's JSON. In the published
    metformin bundle that is the 779.9 mg free-base dose, without which both claims run the 500 mg
    arm; writing it as a ``changeAttribute`` puts it in a file any simulator can act on.

    Each step becomes a task over the base model, or over a model derived from it by the step's
    overrides, and a ``report`` recording time and the step's output. Simulations are shared by
    window and sample count, so two claims run the same way name the same one. Identifiers are
    generated (``task1``, ``report1``), never built from the claim id — a claim id is free text and
    ``Cmax-500mg`` is not a valid SED-ML identifier — and each element carries the claim id it came
    from as its ``name``.

    A step the document cannot state is **listed, not dropped**: its reason goes in
    :attr:`ExportedExperiment.unexpressed`. That covers a step with no sample count, a window that
    is not a number starting at zero, an output the model does not have, and an override naming a
    parameter the model does not declare — which is the "override that overrides nothing" failure
    :func:`reprolith.archive_mismatches` exists to catch, and writing one would ship an archive
    that quietly runs the unmodified model.

    Not checked here: whether an override that *does* name a model parameter takes effect — one
    fixed by a rule, or shadowed by a kinetic law's own local parameter, is written as given. That
    check needs the model's math read, not its element names, and certification already applies it
    to every override before a bundle can carry one.

    Raises ``ValueError`` if the model is not parseable SBML, or if no step at all is expressible,
    since an experiment with no task describes no run.
    """
    root = _model_root(model_sbml)
    _refuse_a_model_no_time_course_describes(root)
    index = _elements_by_id(root)
    parameters = {name for name, (container, _) in index.items() if container == "listOfParameters"}

    document = ET.Element("sedML", {
        "xmlns": _SEDML_NAMESPACE,
        "xmlns:sbml": _namespace(root.tag),
        "level": str(_SEDML_LEVEL),
        "version": str(_SEDML_VERSION),
    })
    _provenance_notes(document, bundle)
    models = ET.SubElement(document, "listOfModels")
    ET.SubElement(models, "model", {
        "id": "model", "language": _model_language(root), "source": model_location,
    })
    simulations = ET.SubElement(document, "listOfSimulations")
    tasks = ET.SubElement(document, "listOfTasks")
    generators = ET.SubElement(document, "listOfDataGenerators")
    outputs = ET.SubElement(document, "listOfOutputs")

    expressed: list[str] = []
    unexpressed: list[str] = []
    known_runs: dict[tuple[float, int, float], str] = {}
    known_tasks: dict[tuple[str, str], str] = {}
    known_models: dict[tuple[tuple[str, float], ...], str] = {}

    for step in bundle.recipe:
        plan, reason = _plan(step, index=index, parameters=parameters)
        if plan is None:
            unexpressed.append(f"claim '{step.claim_id}': {reason}")
            continue
        duration, count, start = plan.duration, plan.steps, plan.start
        ordinal = len(expressed) + 1

        run = known_runs.get((duration, count, start))
        if run is None:
            run = f"simulation{len(known_runs) + 1}"
            known_runs[(duration, count, start)] = run
            course = ET.SubElement(simulations, "uniformTimeCourse", {
                "id": run,
                "initialTime": "0",
                "outputStartTime": repr(start) if start else "0",
                "outputEndTime": repr(duration),
                "numberOfSteps": str(count),
            })
            ET.SubElement(course, "algorithm", {"kisaoID": _CVODE})

        model_ref = "model"
        if step.parameter_overrides:
            # Same rule as the task below, one level down: ten claims setting the same dose are
            # one modified model, not ten identical ones. Keyed on the overrides themselves, so
            # two claims that set anything differently still get their own.
            model_ref = known_models.get(step.parameter_overrides, "")
            if not model_ref:
                model_ref = f"model{ordinal}"
                known_models[step.parameter_overrides] = model_ref
                derived = ET.SubElement(models, "model", {
                    "id": model_ref,
                    "name": step.claim_id,
                    "language": _model_language(root),
                    "source": "#model",
                })
                changes = ET.SubElement(derived, "listOfChanges")
                for name, value in step.parameter_overrides:
                    ET.SubElement(changes, "changeAttribute", {
                        "target": _target(name, index) + "/@value",
                        "newValue": repr(float(value)),
                    })

        # A task is a run, so two claims that read different outputs of the *same* run are one
        # task with two data generators, not two identical tasks. Written per claim, the metformin
        # bundle's thirty claims produced thirty tasks over three distinct runs — a document
        # telling a reproducer to integrate the same model ten times to read ten of its species.
        # Shared only on the pair that defines the run: the model (overrides included, since a
        # derived model is minted per claim that has any) and the time course.
        task = known_tasks.get((model_ref, run))
        if task is None:
            task = f"task{ordinal}"
            known_tasks[(model_ref, run)] = task
            ET.SubElement(tasks, "task", {
                "id": task, "name": step.claim_id,
                "modelReference": model_ref, "simulationReference": run,
            })

        output_id = plan.output
        _add_generator(
            generators, generator_id=f"time{ordinal}", variable_id="time",
            symbol=_TIME_SYMBOL, task=task,
        )
        _add_generator(
            generators, generator_id=f"output{ordinal}", variable_id=output_id,
            target=_target(output_id, index), task=task,
        )
        report = ET.SubElement(outputs, "report", {
            "id": f"report{ordinal}",
            "name": f"{step.claim_id}: {step.protocol}" if step.protocol else step.claim_id,
        })
        columns = ET.SubElement(report, "listOfDataSets")
        ET.SubElement(columns, "dataSet", {
            "id": f"time{ordinal}_column", "label": "time", "dataReference": f"time{ordinal}",
        })
        ET.SubElement(columns, "dataSet", {
            "id": f"output{ordinal}_column", "label": output_id,
            "dataReference": f"output{ordinal}",
        })
        expressed.append(step.claim_id)

    if not expressed:
        raise ValueError(
            f"no recipe step of '{bundle.entry}' is expressible as a simulation experiment, so "
            "the document would describe no run: " + "; ".join(unexpressed or ["the recipe is empty"])
        )

    ET.indent(document, space="  ")
    sedml = '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(
        document, encoding="unicode"
    ) + "\n"
    return ExportedExperiment(
        sedml=sedml, expressed=tuple(expressed), unexpressed=tuple(unexpressed)
    )


@dataclass(frozen=True)
class _Runnable:
    """A recipe step reduced to what a uniform time course needs: how long, how finely, what."""

    duration: float
    steps: int
    output: str
    #: Where the output starts, for a curve compared from some time in: SED-ML's
    #: ``outputStartTime``, with ``steps`` then counting the intervals from it to the end.
    start: float = 0.0


def _plan(
    step: RecipeStep,
    *,
    index: dict[str, tuple[str, str]],
    parameters: set[str],
) -> tuple[_Runnable | None, str]:
    """This step as a runnable plan, or why it cannot be written. Exactly one of the two is set.

    The two answers come from one function on purpose: a version that only reported *whether* a
    step was expressible left the caller to re-derive the window and the output it had just
    validated, and a re-derivation that disagrees with its own check is how a step gets dropped
    with no reason recorded.
    """
    if step.schedule[:-1]:
        # A prior administration is a second run of the model started from where the first ended,
        # and a uniform time course cannot say that. Written as one anyway, the document would run
        # the reported window alone — a neighbouring arm that produces a plausible number and
        # flags nothing, which is the failure `archive_mismatches` and `manuscript_mismatches`
        # both exist to catch. Listed rather than dropped, and rather than guessed at.
        return None, (
            f"the claim runs after {len(step.schedule) - 1} prior administration(s) — the model "
            "restarted from the state each one ended in — and a uniform time course cannot state "
            "a run that begins from another run's end"
        )
    curve_from: float = 0.0
    if step.window is not None and step.metric == "curve":
        # A curve compared from some time in is still a run from zero: only its output starts
        # later, which is exactly what SED-ML's ``outputStartTime`` states. Written that way the
        # document samples the same times the comparison did, and refusing it — as an area over
        # part of a run is refused below — would drop a claim the format can say exactly.
        curve_from = float(step.window[0])
    elif step.window is not None:
        # The claim's area is over part of the run, and a report of the whole time course does not
        # say which part. Written as one anyway it would be adopted as a whole-run area — the same
        # model, a plausible number, and nothing to say it answers a different question. The
        # metformin twice-daily model gives 84.3 over the day its paper reports and 162.1 over the
        # run. Listed rather than dropped, like a prior administration, and for the same reason.
        start, end = step.window
        return None, (
            f"the claim's area is taken over [{start!r}, {end!r}] of a run of '{step.time_span}', "
            "and a uniform time course report states the whole run — adopting it would compare "
            "the paper's number against an area over a different interval"
        )
    if step.steps is None or step.steps <= 0:
        return None, (
            f"the recipe states no sample count, so how finely to sample "
            f"'{step.time_span}' is not written down"
        )
    span = _TIME_SPAN.match(step.time_span)
    if span is None:
        return None, (
            f"the window '{step.time_span}' is not a numeric span starting at zero, and a "
            "uniform time course that starts later is not adoptable as (duration, steps)"
        )
    duration = float(span.group(1))
    if duration <= 0.0:
        return None, f"the window '{step.time_span}' does not advance, so there is nothing to run"
    output_id = _output_id(step.output)
    if output_id not in index:
        return None, f"the model has no top-level element '{output_id}' to record"
    missing = sorted(name for name, _ in step.parameter_overrides if name not in parameters)
    if missing:
        return None, (
            "the model declares no parameter named " + ", ".join(missing)
            + "; an override aimed at a parameter that is not there runs the unmodified model"
        )
    if curve_from > 0.0:
        first = curve_from * int(step.steps) / duration
        if abs(first - round(first)) > 1e-9 * max(1.0, first) or round(first) >= int(step.steps):
            return None, (
                f"the curve is compared from {curve_from!r}, which is not one of the run's "
                f"{int(step.steps)} samples over '{step.time_span}'"
            )
        return _Runnable(
            duration=duration, steps=int(step.steps) - round(first), output=output_id,
            start=curve_from,
        ), ""
    return _Runnable(duration=duration, steps=int(step.steps), output=output_id), ""


def _sbml_format(root: ET.Element) -> str:
    """The manifest format URI for an SBML document, at the level and version it declares."""
    level, version = root.get("level"), root.get("version")
    if level and version:
        return f"{_COMBINE_SPECIFICATIONS}sbml.level-{level}.version-{version}"
    return f"{_COMBINE_SPECIFICATIONS}sbml"


def build_omex_archive(
    model_sbml: str,
    experiment_sedml: str,
    *,
    model_location: str = "model.xml",
    experiment_location: str = "experiment.sedml",
    data_files: Mapping[str, str] = MappingProxyType({}),
) -> bytes:
    """Package a model and its experiment as a COMBINE archive, returned as bytes.

    The archive holds three files: the model as given, the SED-ML document as given — from
    :func:`build_experiment_sedml` for a plain run, or :func:`build_bundle_sedml` for a published
    reconstruction's recipe — and the ``manifest.xml`` that says what each one is. The experiment
    is marked ``master``, which is how an archive singles out the one simulation it describes;
    :func:`reprolith.ingest_omex` refuses an archive that does not.

    ``model_location`` must be the location the *document* names as its model source, since that is
    what a reader resolves. Nothing is written to disk. The bytes are deterministic: members are
    stored in a fixed order with a fixed timestamp, so the same model and experiment give the same
    archive every time, and two exports can be compared by digest.

    ``data_files`` are the data files the document's ``dataDescription`` elements name — the
    paper's own recorded values — keyed by the ``source`` the document writes and stored where
    that source resolves to, so a reader follows the same path it would in the author's own
    directory. They are listed in the manifest as ``text/csv``, the one data format the reader
    reads; a source that resolves outside the archive, or onto the model or the experiment, is
    refused for the same reason their own locations are.

    Raises ``ValueError`` if the model is not parseable SBML, or if the model and the experiment
    would be stored at the same location.
    """
    if model_location == experiment_location:
        raise ValueError(
            f"the model and the experiment cannot both be '{model_location}': "
            "an archive stores one file per location"
        )
    # A member name is written into the zip verbatim, so a location that climbs out of the archive
    # root — or one an extractor would resolve to a different name than the manifest lists — is
    # refused. Whoever unpacks it decides where `../x.xml` lands, and that is not a decision an
    # exported artifact gets to make on their machine.
    for role, location in (("model", model_location), ("experiment", experiment_location)):
        if not location or posixpath.normpath(location) != location or location.startswith(("/", "..")):
            raise ValueError(
                f"the {role} location {location!r} is not a plain relative path inside the "
                "archive; an archive member name is stored verbatim, and a path that climbs out "
                "of the root is unpacked wherever the extractor decides"
            )
    # The document's `source` is resolved relative to the document, and that is the only thing a
    # reader follows to find the model. A caller that moved the model without telling the writer
    # would ship an archive whose experiment runs a file the archive does not contain — which
    # `ingest_omex` refuses, so refusing it here names the mistake where it was made.
    base = posixpath.dirname(experiment_location)
    named = {
        posixpath.normpath(posixpath.join(base, source))
        for source in sedml_model_sources(experiment_sedml)
    }
    if named != {posixpath.normpath(model_location)}:
        raise ValueError(
            f"the experiment runs {sorted(named) or ['no model']}, but the archive stores the "
            f"model at '{model_location}'; the document's source is what a reader follows"
        )
    stored_data: dict[str, str] = {}
    for source, text in data_files.items():
        location = posixpath.normpath(posixpath.join(base, source))
        if not source or location != posixpath.normpath(location) or location.startswith(("/", "..")):
            raise ValueError(
                f"the data source {source!r} resolves to {location!r}, which is not a plain "
                "relative path inside the archive"
            )
        if location in (model_location, experiment_location):
            raise ValueError(
                f"the data source {source!r} resolves onto '{location}'; an archive stores one "
                "file per location"
            )
        stored_data[location] = text

    manifest = _manifest(
        model_location=model_location,
        model_format=_sbml_format(_model_root(model_sbml)),
        experiment_location=experiment_location,
        data_locations=tuple(sorted(stored_data)),
    )

    buffer = BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, text in (
            ("manifest.xml", manifest),
            (model_location, model_sbml),
            (experiment_location, experiment_sedml),
            *sorted(stored_data.items()),
        ):
            info = zipfile.ZipInfo(name, date_time=_FIXED_TIMESTAMP)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            archive.writestr(info, text)
    return buffer.getvalue()


def _manifest(
    *,
    model_location: str,
    model_format: str,
    experiment_location: str,
    data_locations: tuple[str, ...] = (),
) -> str:
    """The archive's manifest: the archive itself, the manifest, the model, and the experiment."""
    root = ET.Element("omexManifest", {"xmlns": f"{_COMBINE_SPECIFICATIONS}omex-manifest"})
    for location, format_uri, master in (
        (".", f"{_COMBINE_SPECIFICATIONS}omex", False),
        ("./manifest.xml", f"{_COMBINE_SPECIFICATIONS}omex-manifest", False),
        (f"./{model_location}", model_format, False),
        (
            f"./{experiment_location}",
            f"{_COMBINE_SPECIFICATIONS}sed-ml.level-{_SEDML_LEVEL}.version-{_SEDML_VERSION}",
            True,
        ),
        # A data file is named by media type, not by a COMBINE specification URI: the manifest
        # says what each file *is*, and a CSV of recorded values is not a specification.
        *((f"./{location}", "text/csv", False) for location in data_locations),
    ):
        attributes = {"location": location, "format": format_uri}
        if master:
            attributes["master"] = "true"
        ET.SubElement(root, "content", attributes)
    ET.indent(root, space="  ")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + ET.tostring(root, encoding="unicode") + "\n"


__all__ = [
    "ExportedExperiment",
    "build_bundle_sedml",
    "build_experiment_sedml",
    "build_omex_archive",
    "packages_no_time_course_describes",
    "what_a_package_means",
]
