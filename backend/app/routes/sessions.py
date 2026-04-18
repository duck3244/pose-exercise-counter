from __future__ import annotations

import json

from fastapi import APIRouter, HTTPException

from backend.app.pipeline import PROJECT_ROOT
from backend.app.schemas import SessionDetail, SessionListItem

router = APIRouter(prefix="/api/sessions")

LOG_DIR = PROJECT_ROOT / "logs"


@router.get("", response_model=list[SessionListItem])
async def list_sessions() -> list[SessionListItem]:
    if not LOG_DIR.exists():
        return []
    files = sorted(LOG_DIR.glob("session_*.json"), key=lambda f: f.stat().st_mtime, reverse=True)
    out: list[SessionListItem] = []
    for f in files[:50]:
        try:
            data = json.loads(f.read_text(encoding="utf-8"))
            out.append(
                SessionListItem(
                    file=f.name,
                    exercise=data.get("exercise", "unknown"),
                    started_at=float(data.get("started_at", 0.0)),
                    summary=data.get("summary"),
                )
            )
        except (json.JSONDecodeError, OSError):
            continue
    return out


@router.get("/{name}", response_model=SessionDetail)
async def session_detail(name: str) -> SessionDetail:
    if "/" in name or ".." in name:
        raise HTTPException(status_code=400, detail="invalid session name")
    path = LOG_DIR / name
    if not path.exists() or not path.is_file():
        raise HTTPException(status_code=404, detail="session not found")
    return SessionDetail(**json.loads(path.read_text(encoding="utf-8")))
