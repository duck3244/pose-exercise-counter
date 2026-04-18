from backend.core.counter.rules import Violation
from backend.core.counter.scorer import ScoringConfig, score_rep
from backend.core.counter.state_machine import RepEvent


def _cfg():
    return ScoringConfig(angle_target_min=85.0, angle_target_max=170.0, tempo_target_s=2.0, tempo_tolerance_s=0.8)


def test_perfect_rep_scores_high():
    ev = RepEvent(rep_index=1, duration_s=2.0, min_angle=85.0, max_angle=170.0)
    s = score_rep(ev, [], _cfg())
    assert s.angle >= 95.0
    assert s.tempo == 100.0
    assert s.rules == 100.0
    assert s.total >= 95.0


def test_shallow_rep_loses_points():
    ev = RepEvent(rep_index=1, duration_s=2.0, min_angle=120.0, max_angle=170.0)
    s = score_rep(ev, [], _cfg())
    assert s.angle < 80.0


def test_rules_penalty_applied():
    ev = RepEvent(rep_index=1, duration_s=2.0, min_angle=85.0, max_angle=170.0)
    v = [Violation(rule_id="lean", description="lean", severity="warn", observed=50.0, expected_op=">", expected_value=45.0)]
    s = score_rep(ev, v, _cfg())
    assert s.rules == 80.0


def test_tempo_over_tolerance_penalized():
    ev = RepEvent(rep_index=1, duration_s=5.0, min_angle=85.0, max_angle=170.0)
    s = score_rep(ev, [], _cfg())
    assert s.tempo < 100.0
