from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[2]
DATA_DIR = ROOT_DIR / "data"
WEB_DIR = ROOT_DIR / "web"


@dataclass(slots=True)
class AppConfig:
    host: str = field(default_factory=lambda: os.getenv("APP_HOST", "127.0.0.1"))
    port: int = field(default_factory=lambda: int(os.getenv("APP_PORT", "8000")))
    refresh_interval_sec: int = field(default_factory=lambda: int(os.getenv("REFRESH_INTERVAL_SEC", "300")))
    kline_interval: str = field(default_factory=lambda: os.getenv("KLINE_INTERVAL", "4h"))
    kline_limit: int = field(default_factory=lambda: int(os.getenv("KLINE_LIMIT", "120")))
    symbols: list[str] = field(
        default_factory=lambda: [s.strip().upper() for s in os.getenv("SYMBOLS", "BTCUSDT,ETHUSDT,BNBUSDT,SOLUSDT").split(",") if s.strip()]
    )
    binance_base_url: str = field(default_factory=lambda: os.getenv("BINANCE_BASE_URL", "https://api.binance.com"))
    alert_webhook_url: str | None = field(default_factory=lambda: os.getenv("ALERT_WEBHOOK_URL"))
    data_dir: Path = DATA_DIR
    web_dir: Path = WEB_DIR
    sample_signal_file: Path = DATA_DIR / "kol_signals.sample.json"
    runtime_signal_file: Path = DATA_DIR / "kol_signals.runtime.json"
    source_config_file: Path = DATA_DIR / "kol_sources.json"
    cache_file: Path = DATA_DIR / "dashboard_cache.json"
    alert_log_file: Path = DATA_DIR / "alerts.json"


def load_config() -> AppConfig:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return AppConfig()
