"""Safe single-job background research runner for FastAPI.

Guarantees:
- Only one research/optimization job runs at a time (409 on duplicate start).
- Explicit start / pause / resume / cancel controls via threading.Event.
- Never auto-starts on server boot or website refresh.
- Uses a daemon thread so process shutdown is never blocked.
"""

from __future__ import annotations

import logging
import threading
from typing import Any, Callable

logger = logging.getLogger(__name__)


class JobAlreadyRunningError(Exception):
    """Raised when attempting to start a second concurrent research job."""


class ResearchScheduler:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._active_run_id: str | None = None
        self._active_mode: str = "IDLE"
        self._status: str = "IDLE"
        self._progress_pct: float = 0.0
        self._current_step: str | None = None
        self._last_error: str | None = None
        self._pause_event = threading.Event()
        self._pause_event.set()  # set = not paused
        self._stop_event = threading.Event()

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            alive = self._thread is not None and self._thread.is_alive()
            return {
                "running": alive,
                "active_run_id": self._active_run_id if alive else None,
                "current_mode": self._active_mode if alive else "ANALYSIS",
                "job_status": self._status,
                "progress_pct": round(self._progress_pct, 1),
                "current_step": self._current_step,
                "paused": not self._pause_event.is_set() if alive else False,
                "last_error": self._last_error,
            }

    def start_job(
        self,
        *,
        run_id: str,
        mode: str,
        worker: Callable[[threading.Event, threading.Event, Callable[[float, str], None]], None],
    ) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                raise JobAlreadyRunningError(
                    f"Research job '{self._active_run_id}' is already {self._status}"
                )
            self._pause_event.set()
            self._stop_event.clear()
            self._active_run_id = run_id
            self._active_mode = mode
            self._status = "RUNNING"
            self._progress_pct = 0.0
            self._current_step = "Starting"
            self._last_error = None

            def _progress_cb(pct: float, step: str) -> None:
                with self._lock:
                    self._progress_pct = max(0.0, min(100.0, float(pct)))
                    self._current_step = step

            def _runner() -> None:
                try:
                    worker(self._pause_event, self._stop_event, _progress_cb)
                    with self._lock:
                        if self._stop_event.is_set():
                            self._status = "CANCELLED"
                            self._current_step = "Cancelled by user"
                        else:
                            self._status = "COMPLETED"
                            self._progress_pct = 100.0
                            self._current_step = "Completed"
                except Exception as exc:
                    logger.exception("Agent research job %s failed", run_id)
                    with self._lock:
                        self._status = "FAILED"
                        self._last_error = str(exc)
                        self._current_step = "Failed"

            self._thread = threading.Thread(
                target=_runner,
                name=f"quant-agent-{run_id[:8]}",
                daemon=True,
            )
            self._thread.start()

    def pause(self) -> dict[str, Any]:
        with self._lock:
            if self._thread is None or not self._thread.is_alive():
                return {"changed": False, "status": self._status}
            self._pause_event.clear()
            self._status = "PAUSED"
            self._current_step = "Paused by user"
            return {"changed": True, "run_id": self._active_run_id, "status": "PAUSED"}

    def resume(self) -> dict[str, Any]:
        with self._lock:
            if self._thread is None or not self._thread.is_alive():
                return {"changed": False, "status": self._status}
            self._pause_event.set()
            self._status = "RUNNING"
            self._current_step = "Resumed"
            return {"changed": True, "run_id": self._active_run_id, "status": "RUNNING"}

    def stop(self) -> dict[str, Any]:
        with self._lock:
            if self._thread is None or not self._thread.is_alive():
                return {"changed": False, "status": self._status}
            self._stop_event.set()
            self._pause_event.set()  # wake paused worker so it exits cleanly
            self._status = "CANCELLING"
            self._current_step = "Cancellation requested"
            return {"changed": True, "run_id": self._active_run_id, "status": "CANCELLING"}


# Module-level singleton owned by FastAPI process.
scheduler = ResearchScheduler()
