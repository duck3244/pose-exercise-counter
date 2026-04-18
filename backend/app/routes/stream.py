from __future__ import annotations

import asyncio
import json
import time

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from fastapi.responses import StreamingResponse

from backend.app.lifecycle import manager

router = APIRouter()


def _mjpeg_generator():
    while True:
        jpeg = manager.latest_jpeg()
        if jpeg is None:
            time.sleep(0.05)
            continue
        yield (b"--frame\r\nContent-Type: image/jpeg\r\n\r\n" + jpeg + b"\r\n")
        time.sleep(0.033)


@router.get("/stream")
def stream():
    return StreamingResponse(
        _mjpeg_generator(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@router.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    try:
        while True:
            snap = manager.snapshot()
            if snap is not None:
                await ws.send_text(json.dumps(snap))
            else:
                await ws.send_text(json.dumps({"running": False}))
            await asyncio.sleep(0.2)
    except WebSocketDisconnect:
        return
