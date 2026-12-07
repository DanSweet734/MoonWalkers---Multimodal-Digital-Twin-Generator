"""Pipeline D's catalog facts as a CadQuery template's parameters (decision 0044).

It reads a ``PipelineResult`` and stores nothing. A catalog fact's citation quotes its line as
"Label ... value" (``catalog_facts.LabelledValue.quote``); a template's cited parameter names the
labels it reads. Every fact whose label matches is read, so a value printed twice (the T33901's
"Base Length ... 18 in." and "Footprint (Length x Width) ... 18 x 10-1/2 in.") is checked against
itself. Values that disagree, values that cannot be read, and missing required values stop the
mapping with every problem named; nothing is guessed.
"""

from __future__ import annotations

import math
import re
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, Literal

from moonwalkers.contracts.pipeline_result import Citation, Fact, PipelineResult

from .printed_values import COUNT, PrintedValueError, read_printed
from .templates import Template

AGREEMENT = 0.005  # two numbers agree within 0.5%, as the orchestrator's facts do (decision 0021)
QUOTE_SPLIT = " ... "  # between a label and its value in a catalog fact's quote

Kind = Literal["cited", "derived", "stand_in"]


class MappingError(ValueError):
    """The facts cannot fill the template; each line of the message is one problem."""


@dataclass
class Parameter:
    """One named number of a template, with where it came from."""

    name: str
    value: float
    unit: str
    kind: Kind
    meaning: str
    citations: list[Citation] = field(default_factory=list)
    printed: list[str] = field(default_factory=list)  # the quoted lines, as printed
    formula: str | None = None
    inputs: list[str] = field(default_factory=list)
    reason: str | None = None

    def to_json(self) -> dict[str, Any]:
        data: dict[str, Any] = {
            "name": self.name,
            "value": self.value,
            "unit": self.unit,
            "kind": self.kind,
            "meaning": self.meaning,
        }
        if self.citations:
            data["citations"] = [
                c.model_dump(mode="json", exclude_none=True) for c in self.citations
            ]
        if self.printed:
            data["printed"] = self.printed
        if self.formula is not None:
            data["formula"] = self.formula
            data["inputs"] = self.inputs
        if self.reason is not None:
            data["reason"] = self.reason
        return data


@dataclass
class Filled:
    """A template filled from one result: its parameters, checks and what was left out."""

    template: Template
    parameters: dict[str, Parameter]
    checks: list[str]
    left_out: list[str]

    def values(self) -> dict[str, float]:
        return {name: p.value for name, p in self.parameters.items()}

    def of_kind(self, kind: Kind) -> list[Parameter]:
        return [p for p in self.parameters.values() if p.kind == kind]

    def to_json(self) -> dict[str, Any]:
        return {
            "template": self.template.name,
            "title": self.template.title,
            "part_ids": list(self.template.part_ids),
            "frame": "metres, +Z up, front towards +X, the operator's right towards +Y, the "
            "origin on the floor under the spindle (decision 0012)",
            "parameters": [p.to_json() for p in self.parameters.values()],
            "checks": self.checks,
            "left_out": self.left_out,
            "notes": list(self.template.notes),
        }


@dataclass(frozen=True)
class _Reading:
    value: float
    fact: Fact
    citation: Citation
    printed: str


def _label(citation: Citation) -> str | None:
    if not citation.quote or QUOTE_SPLIT not in citation.quote:
        return None
    return citation.quote.split(QUOTE_SPLIT, 1)[0].strip()


def _agree(a: float, b: float, unit: str) -> bool:
    return a == b if unit == COUNT else math.isclose(a, b, rel_tol=AGREEMENT)


def _where(reading: _Reading) -> str:
    return f"{reading.printed!r} ({reading.citation.locator}, fact {reading.fact.key})"


def fill(result: PipelineResult, template: Template) -> Filled:
    """Fill ``template`` from ``result``'s facts; raise ``MappingError`` naming every problem."""
    problems: list[str] = []
    parameters: dict[str, Parameter] = {}
    left_out: list[str] = []

    for spec in template.cited:
        readings: list[_Reading] = []
        for fact in result.facts:
            if not isinstance(fact.value, str):
                continue
            for citation in fact.citations:
                label = _label(citation)
                if label is None:
                    continue
                for where in spec.labels:
                    if not re.fullmatch(where.pattern, label, re.IGNORECASE):
                        continue
                    printed = citation.quote or fact.value
                    try:
                        value = read_printed(fact.value)
                        number = value.pick(where.item, where.end)
                    except PrintedValueError as exc:
                        problems.append(f"{spec.name}: cannot read {printed!r}: {exc}")
                        continue
                    if value.unit != spec.unit:
                        problems.append(
                            f"{spec.name}: {printed!r} is in {value.unit}, not {spec.unit}"
                        )
                        continue
                    if spec.unit != COUNT and number <= 0:
                        problems.append(f"{spec.name}: {printed!r} is not a positive size")
                        continue
                    readings.append(_Reading(number, fact, citation, printed))
        if not readings:
            if spec.fallback is not None:
                parameters[spec.name] = Parameter(
                    spec.name,
                    spec.fallback,
                    spec.unit,
                    "stand_in",
                    spec.meaning,
                    reason=spec.fallback_reason,
                )
            elif spec.required:
                patterns = " or ".join(f"'{label.pattern}'" for label in spec.labels)
                problems.append(f"{spec.name}: no catalog fact is labelled {patterns}")
            else:
                left_out.append(f"{spec.name}: not printed ({spec.meaning})")
            continue
        first = readings[0]
        others = [r for r in readings[1:] if not _agree(first.value, r.value, spec.unit)]
        if others:
            listed = "; ".join(f"{r.value:.6g} {spec.unit} from {_where(r)}" for r in readings)
            problems.append(f"{spec.name}: the catalog disagrees with itself: {listed}")
            continue
        citations: list[Citation] = []
        printed: list[str] = []
        for reading in readings:
            if reading.citation not in citations:
                citations.append(reading.citation)
            if reading.printed not in printed:
                printed.append(reading.printed)
        parameters[spec.name] = Parameter(
            spec.name, first.value, spec.unit, "cited", spec.meaning, citations, printed
        )

    if problems:
        raise MappingError("\n".join(problems))

    values: dict[str, float] = {name: p.value for name, p in parameters.items()}
    for derived in template.derived:
        missing = [name for name in derived.inputs if name not in values]
        if missing:
            left_out.append(f"{derived.name}: needs {', '.join(missing)}")
            continue
        values[derived.name] = derived.compute(values)
        parameters[derived.name] = Parameter(
            derived.name,
            values[derived.name],
            derived.unit,
            "derived",
            derived.meaning,
            formula=derived.formula,
            inputs=list(derived.inputs),
            reason=derived.reason,
        )
    for stand_in in template.stand_ins:
        parameters[stand_in.name] = Parameter(
            stand_in.name,
            stand_in.value,
            stand_in.unit,
            "stand_in",
            stand_in.meaning,
            reason=stand_in.reason or template.stand_in_reason,
        )
    return Filled(template, parameters, _checks(template, values), left_out)


def _checks(template: Template, values: Mapping[str, float]) -> list[str]:
    lines = []
    for check in template.checks:
        missing = [name for name in check.inputs if name not in values]
        if missing:
            lines.append(f"not checked: {check.description} (no {', '.join(missing)})")
            continue
        a, b = check.compute(values)
        verdict = "agrees" if math.isclose(a, b, rel_tol=AGREEMENT) else "DISAGREES"
        lines.append(f"{verdict}: {check.description}: {a:.4f} vs {b:.4f}")
    return lines
