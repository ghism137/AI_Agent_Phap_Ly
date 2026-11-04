"""Object model of a legal calculation tool.

A tool is: typed parameters (Param), the cases it refuses to compute (decline), one call to a pure rule in rules/
(compute), and the answer sentences built by code (render). The run order is fixed here (template method), so the
runner and the renderer stay generic; adding a tool means one subclass registered in legal_tools/specs.py.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from decimal import Decimal
from functools import cached_property
from typing import Any

from legal_tools.parsing import ERRORS, parse_fact

# Choice -> (regex the user's words must match, regex that must be absent). "no" needs a negation word.
NEGATION_EVIDENCE = {"yes": (r"thỏa thuận", r"không|chưa"), "no": (r"\b(không|chưa)\b", None)}


@dataclass(frozen=True)
class Param:
    """One fact read from the user's own words; nothing here is a legal default.

    kind: money (VND > 0), count (number with min/max), rate (annual interest), choice (closed list), flag (yes/no),
    config (set by code from an approved table, never asked).
    """

    kind: str
    ask: str | None = None
    unit: str | None = None
    min: int | None = None
    max: int | None = None
    exclusive_min: bool = False
    choices: dict[str, str] | None = None
    fact_only: bool = False  # decides declines/notes but is not passed to the rule
    evidence: dict[str, tuple[str, str | None]] | None = None  # the quoted words must support the choice
    required_if: tuple[str, Any] | None = None  # asked only when another fact has this value
    hint: str | None = None

    def as_dict(self) -> dict[str, Any]:
        """Plain view for the tool-selector prompt, the validator corpus and the API (only the fields set)."""
        return {k: v for k, v in vars(self).items() if v is not None and v is not False}


class LegalTool(ABC):
    """Base of every legal calculation tool; subclasses set name, description, params and the abstract methods."""

    name: str
    description: str
    params: dict[str, Param]
    in_menu = True  # listed when a computation request names no tool (D43 layer 0)

    @cached_property
    def spec(self) -> dict[str, Any]:
        return {"description": self.description, "params": {n: p.as_dict() for n, p in self.params.items()}}

    def asked(self) -> dict[str, Param]:
        """Parameters the user can be asked for (config ones come from code)."""
        return {n: p for n, p in self.params.items() if p.kind != "config"}

    def conflicts(self, raw_facts: dict | None, user_texts: list[str]) -> dict[str, list[str]]:
        """Facts the user gave two different values for (TOOL_CONSOLIDATE): the quoted phrases, checked by code."""
        found = {}
        for name in self.asked():
            raw = (raw_facts or {}).get(name) or {}
            values = {}
            for text in raw.get("conflict") or []:
                value = parse_fact(self.spec["params"][name], {"text": text, "choice": raw.get("choice")}, user_texts)
                if not (isinstance(value, str) and value in ERRORS):
                    values.setdefault(str(value) if self.params[name].kind not in ("choice", "flag") else text, text)
            if len(values) >= 2:
                found[name] = list(values.values())
        return found

    def parse(self, raw_facts: dict | None, user_texts: list[str]) -> tuple[dict, dict]:
        """(facts parsed by code from the user's words, error code per fact that failed)."""
        facts, problems = {}, {}
        for name in self.asked():
            value = parse_fact(self.spec["params"][name], (raw_facts or {}).get(name), user_texts)
            if isinstance(value, str) and value in ERRORS:
                problems[name] = value
            else:
                facts[name] = value
        return facts, problems

    def asked_params(self, facts: dict) -> list[str]:
        """Parameters the user must supply, in schema order; conditional ones only when their condition holds."""
        return [n for n, p in self.asked().items() if not p.required_if or facts.get(p.required_if[0]) == p.required_if[1]]

    def cross_check(self, facts: dict) -> dict[str, str]:
        """Facts that contradict each other: {name: error code}; they are asked again."""
        return {}

    def context(self, facts: dict) -> tuple[list[str], dict[str, str]]:
        """(lines shown before an ask-back, the numbers they show) — what code already worked out for the user."""
        return [], {}

    def decline(self, facts: dict) -> dict | None:
        """A case outside the approved scope, answered with its legal basis; None = compute."""
        return None

    def inputs(self, facts: dict) -> dict[str, Any]:
        """Rule arguments: every parsed fact except fact_only ones, numbers as exact strings."""
        return {n: (str(v) if isinstance(v, Decimal) else v) for n, v in facts.items()
                if n in self.params and not self.params[n].fact_only and self.params[n].kind != "config"}

    @abstractmethod
    def compute(self, inputs: dict[str, Any]) -> dict[str, Any]:
        """Call the pure rule in rules/; returns {rule_id, rule_version, result, legal_bases}."""

    def annotate(self, facts: dict, output: dict) -> tuple[list[dict], list[str]]:
        """(legal bases beyond the rule's own, notes) shown with the result."""
        return [], []

    @abstractmethod
    def render(self, inputs: dict[str, Any], result: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
        """(answer sentences, every number they show) for one rule result; numbers come from code only."""

    def run(self, raw_facts: dict | None, user_texts: list[str]) -> dict:
        """Outcome: tool_result (with tool_call), need_more_info (missing/invalid facts) or tool_declined."""
        facts, problems = self.parse(raw_facts, user_texts)
        conflicts = self.conflicts(raw_facts, user_texts)
        for name in conflicts:  # two different values: ask which one, never pick
            facts.pop(name, None)
            problems[name] = "conflict"
        for name, problem in self.cross_check(facts).items():
            facts.pop(name, None)
            problems[name] = problem
        declined = self.decline(facts)
        if declined:
            return declined
        needed = [n for n in self.asked_params(facts) if n in problems]
        if needed:
            outcome = {"status": "need_more_info", "tool": self.name, "missing": needed,
                       "problems": {n: problems[n] for n in needed}, "facts": plain(facts)}
            lines, display = self.context(facts)
            if lines:  # tools without context keep the old outcome shape
                outcome.update(context=lines, display=display)
            if conflicts:
                outcome["conflicts"] = {n: c for n, c in conflicts.items() if n in needed}
            return outcome
        return {"status": "tool_result", "tool_call": self.call(facts)}

    def call(self, facts: dict) -> dict:
        """tool_call {name, inputs, output, extra_bases, notes}."""
        inputs = self.inputs(facts)
        output = {"tool": self.name, **self.compute(inputs)}
        extra_bases, notes = self.annotate(facts, output)
        return {"name": self.name, "inputs": inputs, "output": output, "extra_bases": extra_bases, "notes": notes}

    def declined(self, reason: str, message: str, bases: list[dict], facts: dict, display: dict | None = None) -> dict:
        return {"status": "tool_declined", "tool": self.name, "reason": reason, "message": message,
                "legal_bases": bases, "facts": plain(facts), "display": display or {}}


def plain(facts: dict) -> dict:
    return {k: str(v) if isinstance(v, Decimal) else v for k, v in facts.items()}
