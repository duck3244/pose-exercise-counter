from __future__ import annotations

import logging
import queue
import threading
import time
from typing import Optional

logger = logging.getLogger(__name__)


class AsyncTTS:
    def __init__(self, cooldown_s: float = 2.0, rate: int = 180):
        self.cooldown_s = cooldown_s
        self._engine = None
        self._init_error: Optional[Exception] = None
        self._queue: "queue.Queue[Optional[str]]" = queue.Queue()
        self._last_said: dict[str, float] = {}
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

        try:
            import pyttsx3

            self._engine = pyttsx3.init()
            self._engine.setProperty("rate", rate)
        except Exception as e:
            self._init_error = e
            self._engine = None
            logger.warning("TTS engine unavailable: %s", e)

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    def _worker(self) -> None:
        while not self._stop.is_set():
            try:
                msg = self._queue.get(timeout=0.1)
            except queue.Empty:
                continue
            if msg is None:
                break
            if self._engine is None:
                continue
            try:
                self._engine.say(msg)
                self._engine.runAndWait()
            except Exception:
                logger.exception("TTS say/runAndWait failed for message=%r", msg)

    def say(self, message: str, key: Optional[str] = None) -> bool:
        if self._engine is None:
            return False
        k = key or message
        now = time.monotonic()
        with self._lock:
            last = self._last_said.get(k, 0.0)
            if now - last < self.cooldown_s:
                return False
            self._last_said[k] = now
        self._queue.put(message)
        return True

    def stop(self) -> None:
        self._stop.set()
        self._queue.put(None)
        if self._thread is not None:
            self._thread.join(timeout=1.0)

    @property
    def available(self) -> bool:
        return self._engine is not None
