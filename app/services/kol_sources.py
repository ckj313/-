from __future__ import annotations

from typing import Iterable

import httpx

from app.config import AppConfig
from app.models import KOLSignalCreate
from app.storage import Storage


class KOLSourceManager:
    def __init__(self, config: AppConfig, storage: Storage):
        self.config = config
        self.storage = storage

    def hydrate(self) -> int:
        total = self.storage.import_signals_from_json(self.config.external_kol_json_path)
        total += self._pull_remote_json_feeds(self.config.external_kol_json_urls)
        return total

    def _pull_remote_json_feeds(self, urls: Iterable[str]) -> int:
        count = 0
        for url in urls:
            try:
                response = httpx.get(url, timeout=6)
                response.raise_for_status()
                payload = response.json()
            except Exception:
                continue
            if not isinstance(payload, list):
                continue
            for item in payload:
                try:
                    self.storage.add_signal(KOLSignalCreate(**item))
                    count += 1
                except Exception:
                    continue
        return count
