from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from pydantic import BaseModel, Field, field_validator


SignalSide = Literal['long', 'short', 'neutral']


class KOLSignalCreate(BaseModel):
    source: str
    kol_name: str
    symbol: str
    side: SignalSide
    confidence: float = Field(ge=0, le=1)
    influence: float = Field(ge=0, le=1)
    text: str
    created_at: datetime | None = None

    @field_validator('symbol')
    @classmethod
    def normalize_symbol(cls, value: str) -> str:
        return value.upper().strip()


class KOLSignal(KOLSignalCreate):
    id: int | None = None
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class TechnicalLevel(BaseModel):
    price: float
    strength: float
    touches: int = 1
    kind: Literal['support', 'resistance']


class LevelSet(BaseModel):
    supports: list[TechnicalLevel]
    resistances: list[TechnicalLevel]
    nearest_support: TechnicalLevel | None = None
    nearest_resistance: TechnicalLevel | None = None


class SentimentSnapshot(BaseModel):
    bias: Literal['bullish', 'bearish', 'neutral']
    long_score: float
    short_score: float
    composite_score: float
    signal_count: int
    top_signals: list[KOLSignal] = Field(default_factory=list)


class Alert(BaseModel):
    symbol: str
    severity: Literal['low', 'medium', 'high']
    category: str
    message: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class CandlePayload(BaseModel):
    open_time: int
    open: float
    high: float
    low: float
    close: float
    volume: float


class DashboardPayload(BaseModel):
    symbol: str
    last_price: float
    change_percent: float
    market_heat_score: float
    summary: str
    levels: LevelSet
    sentiment: SentimentSnapshot
    alerts: list[Alert]
    candles: list[CandlePayload]
    last_updated: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
