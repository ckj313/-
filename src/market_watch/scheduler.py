from __future__ import annotations

import threading
import time


class RefreshScheduler:
    def __init__(self, service, interval_sec: int):
        self.service = service
        self.interval_sec = interval_sec
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._thread = threading.Thread(target=self._run, name="refresh-scheduler", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1)

    def _run(self) -> None:
        while not self._stop.is_set():
            try:
                self.service.refresh()
            except Exception:
                pass
            self._stop.wait(self.interval_sec)
