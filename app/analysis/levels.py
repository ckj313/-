from __future__ import annotations

from dataclasses import dataclass

from app.models import LevelSet, TechnicalLevel


@dataclass(slots=True)
class Candle:
    open: float
    high: float
    low: float
    close: float
    volume: float
    open_time: int


@dataclass(slots=True)
class _Candidate:
    price: float
    strength: float
    touches: int
    kind: str


def _pivot_high(candles: list[Candle], index: int, window: int = 1) -> bool:
    center = candles[index]
    for offset in range(1, window + 1):
        if candles[index - offset].high >= center.high or candles[index + offset].high > center.high:
            return False
    return True


def _pivot_low(candles: list[Candle], index: int, window: int = 1) -> bool:
    center = candles[index]
    for offset in range(1, window + 1):
        if candles[index - offset].low <= center.low or candles[index + offset].low < center.low:
            return False
    return True


def _cluster(candidates: list[_Candidate], tolerance: float) -> list[_Candidate]:
    if not candidates:
        return []
    ordered = sorted(candidates, key=lambda item: item.price)
    clusters: list[list[_Candidate]] = [[ordered[0]]]
    for item in ordered[1:]:
        current = clusters[-1]
        avg_price = sum(entry.price for entry in current) / len(current)
        if abs(item.price - avg_price) <= tolerance:
            current.append(item)
        else:
            clusters.append([item])

    merged: list[_Candidate] = []
    for cluster in clusters:
        total_strength = sum(entry.strength for entry in cluster)
        weighted_price = sum(entry.price * entry.strength for entry in cluster) / max(total_strength, 1e-6)
        merged.append(
            _Candidate(
                price=weighted_price,
                strength=total_strength,
                touches=sum(entry.touches for entry in cluster),
                kind=cluster[0].kind,
            )
        )
    return merged


def detect_levels(candles: list[Candle], current_price: float) -> LevelSet:
    if not candles:
        empty: list[TechnicalLevel] = []
        return LevelSet(supports=empty, resistances=empty)

    avg_range = sum((c.high - c.low) for c in candles) / len(candles)
    tolerance = max(current_price * 0.008, avg_range * 0.8, 0.25)
    avg_volume = sum(c.volume for c in candles) / len(candles)

    support_candidates: list[_Candidate] = []
    resistance_candidates: list[_Candidate] = []
    for index in range(1, len(candles) - 1):
        candle = candles[index]
        volume_factor = 1 + (candle.volume / max(avg_volume, 1))
        if _pivot_low(candles, index):
            support_candidates.append(_Candidate(candle.low, volume_factor, 1, 'support'))
        if _pivot_high(candles, index):
            resistance_candidates.append(_Candidate(candle.high, volume_factor, 1, 'resistance'))

    if not support_candidates:
        low = min(candles, key=lambda item: item.low)
        support_candidates.append(_Candidate(low.low, 1.0, 1, 'support'))
    if not resistance_candidates:
        high = max(candles, key=lambda item: item.high)
        resistance_candidates.append(_Candidate(high.high, 1.0, 1, 'resistance'))

    clustered_supports = [
        TechnicalLevel(price=round(item.price, 4), strength=round(item.strength, 3), touches=item.touches, kind='support')
        for item in _cluster(support_candidates, tolerance)
        if item.price <= current_price * 1.01
    ]
    clustered_resistances = [
        TechnicalLevel(price=round(item.price, 4), strength=round(item.strength, 3), touches=item.touches, kind='resistance')
        for item in _cluster(resistance_candidates, tolerance)
        if item.price >= current_price * 0.99
    ]

    clustered_supports.sort(key=lambda item: item.price)
    clustered_resistances.sort(key=lambda item: item.price, reverse=True)

    nearest_support = max((item for item in clustered_supports if item.price <= current_price), key=lambda item: item.price, default=None)
    nearest_resistance = min((item for item in clustered_resistances if item.price >= current_price), key=lambda item: item.price, default=None)

    return LevelSet(
        supports=clustered_supports[:3],
        resistances=clustered_resistances[:3],
        nearest_support=nearest_support,
        nearest_resistance=nearest_resistance,
    )
