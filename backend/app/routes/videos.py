from __future__ import annotations

from fastapi import APIRouter

from backend.app.pipeline import PROJECT_ROOT
from backend.app.schemas import VideoInfo

router = APIRouter(prefix="/api/videos")

VIDEO_DIR = PROJECT_ROOT / "videos"
VIDEO_EXTS = {".mp4", ".mov", ".avi", ".mkv", ".webm", ".m4v"}


@router.get("", response_model=list[VideoInfo])
async def list_videos() -> list[VideoInfo]:
    if not VIDEO_DIR.exists():
        return []
    out: list[VideoInfo] = []
    for f in sorted(VIDEO_DIR.iterdir()):
        if not f.is_file() or f.suffix.lower() not in VIDEO_EXTS:
            continue
        st = f.stat()
        out.append(VideoInfo(file=f.name, size_bytes=st.st_size, modified_at=st.st_mtime))
    return out
