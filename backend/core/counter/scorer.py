from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from backend.core.counter.rules import Violation
from backend.core.counter.state_machine import RepEvent


@dataclass(frozen=True)
class ScoringConfig:
    angle_target_min: float
    angle_target_max: float
    tempo_target_s: float
    tempo_tolerance_s: float = 0.8
    weight_angle: float = 0.4
    weight_tempo: float = 0.3
    weight_rules: float = 0.3
    severity_penalty: dict[str, float] = field(default_factory=lambda: {"warn": 20.0, "error": 40.0})


@dataclass
class RepScore:
    total: float
    angle: float
    tempo: float
    rules: float
    violations: list[Violation]


def _clip(x: float, lo: float = 0.0, hi: float = 100.0) -> float:
    return max(lo, min(hi, x))


def _angle_score(event: RepEvent, cfg: ScoringConfig) -> float:
    rom = event.max_angle - event.min_angle
    target_rom = cfg.angle_target_max - cfg.angle_target_min
    if target_rom <= 0:
        return 0.0
    depth_excess = max(0.0, event.min_angle - cfg.angle_target_min)
    top_short = max(0.0, cfg.angle_target_max - event.max_angle)
    rom_ratio = _clip(100.0 * rom / target_rom)
    depth_penalty = min(50.0, depth_excess * 2.0)
    top_penalty = min(30.0, top_short * 1.5)
    return _clip(rom_ratio - depth_penalty - top_penalty)


def _tempo_score(event: RepEvent, cfg: ScoringConfig) -> float:
    diff = abs(event.duration_s - cfg.tempo_target_s)
    if diff <= cfg.tempo_tolerance_s:
        return 100.0
    over = diff - cfg.tempo_tolerance_s
    return _clip(100.0 - over * 50.0)


def _rules_score(violations: list[Violation], cfg: ScoringConfig) -> float:
    penalty = 0.0
    for v in violations:
        penalty += cfg.severity_penalty.get(v.severity, 20.0)
    return _clip(100.0 - penalty)


def score_rep(event: RepEvent, violations: list[Violation], cfg: ScoringConfig) -> RepScore:
    a = _angle_score(event, cfg)
    t = _tempo_score(event, cfg)
    r = _rules_score(violations, cfg)
    total = cfg.weight_angle * a + cfg.weight_tempo * t + cfg.weight_rules * r
    return RepScore(total=round(total, 1), angle=round(a, 1), tempo=round(t, 1), rules=round(r, 1), violations=violations)
