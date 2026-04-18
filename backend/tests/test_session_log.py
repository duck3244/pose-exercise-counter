import json
from pathlib import Path

from backend.core.counter.rules import Violation
from backend.core.counter.scorer import RepScore
from backend.core.counter.state_machine import RepEvent
from backend.core.io.session_log import SessionLog


def test_summary_and_save(tmp_path: Path):
    log = SessionLog(exercise="squat")
    ev = RepEvent(rep_index=1, duration_s=1.5, min_angle=85.0, max_angle=175.0)
    v = [Violation(rule_id="shallow", description="deeper", severity="warn", observed=110.0, expected_op=">", expected_value=100.0)]
    score = RepScore(total=85.5, angle=95.0, tempo=100.0, rules=80.0, violations=v)
    log.add_rep(ev, score, v)
    log.close()
    out = log.save(tmp_path)
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["exercise"] == "squat"
    assert len(data["reps"]) == 1
    assert data["summary"]["total_reps"] == 1
    assert data["summary"]["violation_counts"]["shallow"] == 1
    assert data["reps"][0]["score_total"] == 85.5


def test_empty_session_summary():
    log = SessionLog(exercise="squat")
    s = log.summary()
    assert s["total_reps"] == 0
    assert s["avg_score"] is None
