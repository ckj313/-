from __future__ import annotations

from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field


class AppConfig(BaseModel):
    db_path: str = 'data/crypto_sentiment.db'
    enable_scheduler: bool = True
    seed_demo: bool = True
    refresh_symbols: list[str] = Field(
        default_factory=lambda: ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'DOGEUSDT']
    )
    refresh_interval_seconds: int = 900
    kline_interval: str = '4h'
    kline_limit: int = 120
    cache_ttl_seconds: int = 300
    external_kol_json_urls: list[str] = Field(default_factory=list)
    external_kol_json_path: str = 'data/kol_signals.json'

    def ensure_dirs(self) -> None:
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        Path(self.external_kol_json_path).parent.mkdir(parents=True, exist_ok=True)


def load_config(overrides: dict[str, Any] | None = None) -> AppConfig:
    config = AppConfig(**(overrides or {}))
    config.ensure_dirs()
    return config
