import time

from backend.core.counter.state_machine import ExerciseStateMachine, STATE_START, STATE_MIDDLE, STATE_END


def _rep(sm: ExerciseStateMachine, sequence: list[float]):
    out = None
    for a in sequence:
        ev = sm.update(a)
        if ev is not None:
            out = ev
    return out


def test_counts_full_rep_through_three_stages():
    sm = ExerciseStateMachine(
        up_threshold=160.0, down_threshold=95.0, hysteresis=10.0, min_rep_duration_s=0.1
    )
    sm.update(170.0)
    assert sm.state == STATE_START
    sm.update(120.0)
    assert sm.state == STATE_MIDDLE
    sm.update(80.0)
    assert sm.state == STATE_END
    time.sleep(0.15)
    event = sm.update(170.0)
    assert event is not None
    assert event.reached_end
    assert sm.reps == 1


def test_rejects_too_fast_rep():
    sm = ExerciseStateMachine(
        up_threshold=160.0, down_threshold=95.0, hysteresis=10.0, min_rep_duration_s=0.5
    )
    sm.update(170.0)
    sm.update(120.0)
    sm.update(80.0)
    event = sm.update(170.0)
    assert event is None
    assert sm.reps == 0


def test_partial_rep_aborted_without_reaching_end():
    sm = ExerciseStateMachine(
        up_threshold=160.0, down_threshold=95.0, hysteresis=10.0, min_rep_duration_s=0.0
    )
    sm.update(170.0)
    sm.update(130.0)
    assert sm.state == STATE_MIDDLE
    sm.update(170.0)
    assert sm.reps == 0
    assert sm.state == STATE_START


def test_hysteresis_prevents_flicker():
    sm = ExerciseStateMachine(
        up_threshold=160.0, down_threshold=95.0, hysteresis=20.0, min_rep_duration_s=0.0
    )
    sm.update(170.0)
    sm.update(120.0)
    sm.update(84.0)
    assert sm.state == STATE_END
    sm.update(100.0)
    assert sm.state == STATE_END
    sm.update(171.0)
    assert sm.reps == 1


def test_ignores_nan():
    sm = ExerciseStateMachine(up_threshold=160.0, down_threshold=95.0)
    sm.update(float("nan"))
    assert sm.state == STATE_START
    assert sm.reps == 0
