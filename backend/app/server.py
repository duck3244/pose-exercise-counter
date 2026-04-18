from __future__ import annotations

import argparse
import os
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from backend.app.lifecycle import manager
from backend.app.pipeline import PROJECT_ROOT
from backend.app.routes import control as control_routes
from backend.app.routes import exercises as exercises_routes
from backend.app.routes import sessions as sessions_routes
from backend.app.routes import stream as stream_routes
from backend.app.routes import videos as videos_routes

FRONTEND_DIST = PROJECT_ROOT / "frontend" / "dist"


def create_app() -> FastAPI:
    app = FastAPI(title="Pose Exercise Counter")

    if os.environ.get("PEC_DEV_CORS", "0") == "1":
        app.add_middleware(
            CORSMiddleware,
            allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
            allow_methods=["*"],
            allow_headers=["*"],
            allow_credentials=True,
        )

    app.include_router(stream_routes.router)
    app.include_router(control_routes.router)
    app.include_router(exercises_routes.router)
    app.include_router(sessions_routes.router)
    app.include_router(videos_routes.router)

    @app.on_event("shutdown")
    def _shutdown() -> None:
        manager.stop()

    if FRONTEND_DIST.exists():
        app.mount("/", StaticFiles(directory=str(FRONTEND_DIST), html=True), name="static")

    return app


app = create_app()


def main() -> int:
    ap = argparse.ArgumentParser(description="Pose Exercise Counter — FastAPI server")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--dev", action="store_true", help="enable CORS for Vite dev server")
    ap.add_argument("--autostart", default=None, help="optional exercise name to start on boot")
    ap.add_argument("--source", default="0")
    args = ap.parse_args()

    if args.dev:
        os.environ["PEC_DEV_CORS"] = "1"

    if args.autostart:
        source: int | str = int(args.source) if args.source.isdigit() else args.source
        manager.start(exercise=args.autostart, source=source)

    uvicorn.run(
        "backend.app.server:app",
        host=args.host,
        port=args.port,
        log_level="info",
        reload=False,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
