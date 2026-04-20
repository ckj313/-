from __future__ import annotations

import asyncio
import contextlib

from app.services.dashboard_service import DashboardService


class RefreshScheduler:
    def __init__(self, service: DashboardService, interval_seconds: int):
        self.service = service
        self.interval_seconds = interval_seconds
        self._task: asyncio.Task | None = None
        self._running = False

    async def start(self) -> None:
        if self._task is not None:
            return
        self._running = True
        self._task = asyncio.create_task(self._loop())

    async def stop(self) -> None:
        self._running = False
        if self._task is None:
            return
        self._task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await self._task
        self._task = None

    async def _loop(self) -> None:
        while self._running:
            try:
                self.service.refresh_all()
            except Exception:
                pass
            await asyncio.sleep(self.interval_seconds)
