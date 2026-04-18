from __future__ import annotations

import yaml
from fastapi import APIRouter

from backend.app.pipeline import BACKEND_ROOT
from backend.app.schemas import ExerciseInfo

router = APIRouter(prefix="/api/exercises")

EX_DIR = BACKEND_ROOT / "configs" / "exercises"


@router.get("", response_model=list[ExerciseInfo])
async def list_exercises() -> list[ExerciseInfo]:
    if not EX_DIR.exists():
        return []
    out: list[ExerciseInfo] = []
    for f in sorted(EX_DIR.glob("*.yaml")):
        try:
            data = yaml.safe_load(f.read_text(encoding="utf-8"))
            out.append(
                ExerciseInfo(
                    name=data["name"],
                    angle_key=data["angle_key"],
                    up_threshold=float(data["up_threshold"]),
                    down_threshold=float(data["down_threshold"]),
                    hysteresis=float(data.get("hysteresis", 10.0)),
                    min_rep_duration_s=float(data.get("min_rep_duration_s", 0.5)),
                )
            )
        except (yaml.YAMLError, KeyError, OSError):
            continue
    return out
