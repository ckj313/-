from __future__ import annotations

from datetime import datetime, timezone
from math import exp

from app.models import KOLSignal, SentimentSnapshot


def _hours_since(created_at: datetime, now: datetime) -> float:
    return max((now - created_at).total_seconds() / 3600, 0)


def aggregate_sentiment(signals: list[KOLSignal], now: datetime | None = None) -> SentimentSnapshot:
    now = now or datetime.now(timezone.utc)
    long_score = 0.0
    short_score = 0.0
    ranked: list[tuple[float, KOLSignal]] = []

    for signal in signals:
        recency = exp(-_hours_since(signal.created_at, now) / 12)
        weight = signal.confidence * signal.influence * recency * 100
        ranked.append((weight, signal))
        if signal.side == 'long':
            long_score += weight
        elif signal.side == 'short':
            short_score += weight
        else:
            long_score += weight * 0.2
            short_score += weight * 0.2

    total = long_score + short_score
    composite = 0.0 if total == 0 else ((long_score - short_score) / total) * 100
    if composite > 10:
        bias = 'bullish'
    elif composite < -10:
        bias = 'bearish'
    else:
        bias = 'neutral'

    top_signals = [signal for _, signal in sorted(ranked, key=lambda item: item[0], reverse=True)[:5]]
    return SentimentSnapshot(
        bias=bias,
        long_score=round(long_score, 2),
        short_score=round(short_score, 2),
        composite_score=round(composite, 2),
        signal_count=len(signals),
        top_signals=top_signals,
    )
