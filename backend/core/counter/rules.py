from __future__ import annotations

import operator
from dataclasses import dataclass
from typing import Callable, Optional

from backend.core.counter.state_machine import RepEvent

_OPS: dict[str, Callable[[float, float], bool]] = {
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
    "==": operator.eq,
    "!=": operator.ne,
}


@dataclass(frozen=True)
class Rule:
    rule_id: str
    description: str
    check: str
    operator: str
    value: float
    severity: str = "warn"


@dataclass
class Violation:
    rule_id: str
    description: str
    severity: str
    observed: float
    expected_op: str
    expected_value: float


def parse_rules(raw_rules: list[dict]) -> list[Rule]:
    rules: list[Rule] = []
    for r in raw_rules or []:
        op = r.get("operator", ">")
        if op not in _OPS:
            raise ValueError(f"Unsupported operator in rule {r.get('id')}: {op}")
        rules.append(
            Rule(
                rule_id=r["id"],
                description=r.get("description", r["id"]),
                check=r["check"],
                operator=op,
                value=float(r["value"]),
                severity=r.get("severity", "warn"),
            )
        )
    return rules


def evaluate_rules(
    rules: list[Rule],
    event: RepEvent,
    angles: dict[str, float],
) -> list[Violation]:
    context: dict[str, float] = {
        "min_angle": event.min_angle,
        "max_angle": event.max_angle,
        "duration_s": event.duration_s,
    }
    context.update(angles)

    violations: list[Violation] = []
    for rule in rules:
        observed = context.get(rule.check)
        if observed is None or observed != observed:
            continue
        cmp = _OPS[rule.operator]
        if cmp(observed, rule.value):
            violations.append(
                Violation(
                    rule_id=rule.rule_id,
                    description=rule.description,
                    severity=rule.severity,
                    observed=float(observed),
                    expected_op=rule.operator,
                    expected_value=rule.value,
                )
            )
    return violations
