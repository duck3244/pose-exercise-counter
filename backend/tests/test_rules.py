from backend.core.counter.rules import Rule, evaluate_rules, parse_rules
from backend.core.counter.state_machine import RepEvent


def _event(min_a=80.0, max_a=175.0, dur=1.2):
    return RepEvent(rep_index=1, duration_s=dur, min_angle=min_a, max_angle=max_a)


def test_parse_and_match():
    rules = parse_rules([
        {"id": "shallow", "description": "더 깊게", "check": "min_angle", "operator": ">", "value": 100.0},
    ])
    assert len(rules) == 1
    assert rules[0].operator == ">"


def test_triggers_when_min_angle_too_high():
    rules = parse_rules([{"id": "shallow", "description": "x", "check": "min_angle", "operator": ">", "value": 100.0}])
    violations = evaluate_rules(rules, _event(min_a=120.0), angles={})
    assert len(violations) == 1
    assert violations[0].rule_id == "shallow"


def test_no_violation_when_within_limits():
    rules = parse_rules([{"id": "shallow", "description": "x", "check": "min_angle", "operator": ">", "value": 100.0}])
    violations = evaluate_rules(rules, _event(min_a=80.0), angles={})
    assert violations == []


def test_angles_context():
    rules = parse_rules([{"id": "lean", "description": "x", "check": "torso_tilt", "operator": ">", "value": 45.0}])
    violations = evaluate_rules(rules, _event(), angles={"torso_tilt": 60.0})
    assert len(violations) == 1


def test_rejects_unknown_operator():
    try:
        parse_rules([{"id": "x", "check": "min_angle", "operator": "~~", "value": 1.0}])
    except ValueError:
        return
    raise AssertionError("should have raised ValueError")
