from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException

from backend.app.lifecycle import manager
from backend.app.pipeline import PROJECT_ROOT
from backend.app.schemas import (
    ControlStartRequest,
    ControlStartResponse,
    ControlStatus,
    ControlStopResponse,
    ControlSwitchRequest,
    ControlSwitchResponse,
)

router = APIRouter(prefix="/api/control")

VIDEO_DIR = (PROJECT_ROOT / "videos").resolve()


def _resolve_source(raw: str | int) -> int | str:
    if isinstance(raw, int):
        return raw
    if raw.isdigit():
        return int(raw)
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = PROJECT_ROOT / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(VIDEO_DIR)
    except ValueError as e:
        raise HTTPException(
            status_code=400,
            detail=f"Video source must be inside {VIDEO_DIR}",
        ) from e
    if not resolved.is_file():
        raise HTTPException(status_code=404, detail=f"Video file not found: {resolved.name}")
    return str(resolved)


@router.get("/status", response_model=ControlStatus)
async def get_status() -> ControlStatus:
    return ControlStatus(**manager.status())


@router.post("/start", response_model=ControlStartResponse)
async def start(req: ControlStartRequest) -> ControlStartResponse:
    source = _resolve_source(req.source)
    try:
        manager.start(
            exercise=req.exercise,
            source=source,
            calibration_s=req.calibration_s,
        )
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    return ControlStartResponse(running=True, exercise=req.exercise)


@router.post("/stop", response_model=ControlStopResponse)
async def stop() -> ControlStopResponse:
    path = manager.stop()
    return ControlStopResponse(
        running=False,
        saved_log=path.name if path is not None else None,
    )


@router.post("/switch", response_model=ControlSwitchResponse)
async def switch(req: ControlSwitchRequest) -> ControlSwitchResponse:
    try:
        count = manager.switch(req.exercise)
    except RuntimeError as e:
        raise HTTPException(status_code=409, detail=str(e)) from e
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    return ControlSwitchResponse(exercise=req.exercise, count=count)
