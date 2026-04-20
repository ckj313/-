from __future__ import annotations

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any


@dataclass(slots=True)
class MarketSnapshot:
    symbol: str
    last_price: float
    price_change_pct: float
    high_price: float
    low_price: float
    quote_volume: float
    weighted_avg_price: float


@dataclass(slots=True)
class KOLSignal:
    symbol: str
    source: str
    direction: str
    confidence: float
    influence: float
    created_at: str
    note: str = ""
    price_target: float | None = None
    tags: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(slots=True)
class AlertEvent:
    title: str
    message: str
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    status: str = "queued"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
