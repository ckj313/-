from __future__ import annotations

import math
from datetime import datetime, timezone
from statistics import mean


def _clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def _to_float(value: float | int | str | None, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _ema(values: list[float], period: int) -> float:
    if not values:
        return 0.0
    alpha = 2 / (period + 1)
    ema = values[0]
    for value in values[1:]:
        ema = (value * alpha) + ema * (1 - alpha)
    return ema


def _rsi(values: list[float], period: int = 14) -> float:
    if len(values) < 2:
        return 50.0
    gains: list[float] = []
    losses: list[float] = []
    for previous, current in zip(values[:-1], values[1:]):
        delta = current - previous
        gains.append(max(delta, 0.0))
        losses.append(abs(min(delta, 0.0)))
    avg_gain = mean(gains[-period:]) if gains else 0.0
    avg_loss = mean(losses[-period:]) if losses else 0.0
    if avg_loss == 0:
        return 100.0 if avg_gain > 0 else 50.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def calculate_trend(candles: list[dict]) -> dict:
    closes = [_to_float(item.get("close")) for item in candles]
    if not closes:
        return {"direction": "neutral", "score": 0.0, "ema_fast": 0.0, "ema_slow": 0.0, "rsi": 50.0}

    ema_fast = _ema(closes[-34:], 9)
    ema_slow = _ema(closes[-55:], 21)
    rsi = _rsi(closes, 14)
    price = closes[-1]
    trend_score = 0.0
    if price:
        trend_score += _clamp((ema_fast - ema_slow) / price * 10, -1, 1) * 0.6
    trend_score += _clamp((rsi - 50) / 50, -1, 1) * 0.4
    direction = "bullish" if trend_score > 0.15 else "bearish" if trend_score < -0.15 else "neutral"
    return {
        "direction": direction,
        "score": round(_clamp(trend_score, -1, 1), 4),
        "ema_fast": round(ema_fast, 4),
        "ema_slow": round(ema_slow, 4),
        "rsi": round(rsi, 2),
    }


def _collect_candidates(candles: list[dict], current_price: float) -> tuple[list[dict], list[dict]]:
    supports: list[dict] = []
    resistances: list[dict] = []
    for idx, candle in enumerate(candles):
        low = _to_float(candle.get("low"))
        high = _to_float(candle.get("high"))
        volume = _to_float(candle.get("volume"), 1.0)
        prev_low = _to_float(candles[idx - 1].get("low")) if idx > 0 else low
        next_low = _to_float(candles[idx + 1].get("low")) if idx + 1 < len(candles) else low
        prev_high = _to_float(candles[idx - 1].get("high")) if idx > 0 else high
        next_high = _to_float(candles[idx + 1].get("high")) if idx + 1 < len(candles) else high
        if low <= prev_low and low <= next_low and low <= current_price:
            supports.append({"price": low, "weight": volume})
        if high >= prev_high and high >= next_high and high >= current_price:
            resistances.append({"price": high, "weight": volume})

    if candles:
        absolute_low = min(_to_float(item.get("low")) for item in candles)
        absolute_high = max(_to_float(item.get("high")) for item in candles)
        supports.append({"price": absolute_low, "weight": 1.0})
        resistances.append({"price": absolute_high, "weight": 1.0})
    return supports, resistances


def _cluster_levels(candidates: list[dict], current_price: float, reverse: bool) -> list[dict]:
    if not candidates:
        return []
    candidates = sorted(candidates, key=lambda item: item["price"])
    threshold = max(current_price * 0.015, 0.5)
    clusters: list[list[dict]] = []
    for candidate in candidates:
        if not clusters or abs(candidate["price"] - clusters[-1][-1]["price"]) > threshold:
            clusters.append([candidate])
        else:
            clusters[-1].append(candidate)

    levels = []
    for cluster in clusters:
        total_weight = sum(item["weight"] for item in cluster) or 1.0
        price = sum(item["price"] * item["weight"] for item in cluster) / total_weight
        touches = len(cluster)
        distance_pct = abs(price - current_price) / current_price * 100 if current_price else 0.0
        strength = _clamp((touches / 4) + min(total_weight / 5000, 1.0) * 0.4, 0, 1)
        levels.append(
            {
                "price": round(price, 4),
                "touches": touches,
                "distance_pct": round(distance_pct, 4),
                "strength": round(strength, 4),
            }
        )

    if reverse:
        levels.sort(key=lambda item: (-item["strength"], item["distance_pct"], -item["price"]))
    else:
        levels.sort(key=lambda item: (-item["strength"], item["distance_pct"], item["price"]))
    return levels[:3]


def find_support_resistance(candles: list[dict], current_price: float) -> dict:
    supports, resistances = _collect_candidates(candles, current_price)
    support_levels = _cluster_levels(supports, current_price, reverse=True)
    resistance_levels = _cluster_levels(resistances, current_price, reverse=False)
    return {
        "supports": support_levels,
        "resistances": resistance_levels,
    }


def score_kol_sentiment(symbol: str, signals: list[dict], now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    relevant = [signal for signal in signals if signal.get("symbol", "").upper() == symbol.upper()]
    if not relevant:
        return {"score": 0.0, "bias": "neutral", "bullish_signals": 0, "bearish_signals": 0, "coverage": 0}

    bullish = 0
    bearish = 0
    weighted_score = 0.0
    weight_sum = 0.0
    for signal in relevant:
        direction = str(signal.get("direction", "neutral")).lower()
        confidence = _clamp(_to_float(signal.get("confidence"), 0.5), 0, 1)
        influence = _clamp(_to_float(signal.get("influence"), 0.5), 0, 1)
        created_at_raw = signal.get("created_at")
        try:
            created_at = datetime.fromisoformat(created_at_raw)
            if created_at.tzinfo is None:
                created_at = created_at.replace(tzinfo=timezone.utc)
        except Exception:
            created_at = now
        age_hours = max((now - created_at).total_seconds() / 3600, 0.0)
        decay = math.exp(-age_hours / 12)
        signal_weight = max(confidence * 0.6 + influence * 0.4, 0.05) * decay
        sign = 1 if direction in {"long", "buy", "bullish"} else -1 if direction in {"short", "sell", "bearish"} else 0
        bullish += 1 if sign > 0 else 0
        bearish += 1 if sign < 0 else 0
        weighted_score += sign * signal_weight
        weight_sum += signal_weight

    normalized = weighted_score / weight_sum if weight_sum else 0.0
    normalized = round(_clamp(normalized, -1, 1), 4)
    bias = "bullish" if normalized > 0.15 else "bearish" if normalized < -0.15 else "neutral"
    return {
        "score": normalized,
        "bias": bias,
        "bullish_signals": bullish,
        "bearish_signals": bearish,
        "coverage": len(relevant),
    }


def build_ai_summary(symbol: str, last_price: float, trend: dict, levels: dict, kol: dict) -> dict:
    support = levels.get("supports", [{}])[0] if levels.get("supports") else {}
    resistance = levels.get("resistances", [{}])[0] if levels.get("resistances") else {}
    trend_score = _to_float(trend.get("score"))
    kol_score = _to_float(kol.get("score"))
    near_support = _to_float(support.get("distance_pct"), 100) <= 2.5
    near_resistance = _to_float(resistance.get("distance_pct"), 100) <= 2.5

    combined = _clamp(trend_score * 0.55 + kol_score * 0.45, -1, 1)
    if combined >= 0.45 and near_resistance:
        stance = "突破观察"
        headline = f"{symbol} 多头偏强，接近关键压力位，关注是否放量突破。"
    elif combined >= 0.45:
        stance = "看多偏强"
        headline = f"{symbol} 情绪与趋势同步偏多，短线延续概率较高。"
    elif combined >= 0.12:
        stance = "中性偏多"
        headline = f"{symbol} 整体偏多，但尚未形成绝对趋势优势。"
    else:
        stance = "观望"
        headline = f"{symbol} 暂未形成高胜率方向，等待更明确的结构确认。"

    reasons = [
        f"趋势评分 {trend_score:.2f}，EMA 快线 {trend.get('ema_fast', 0):.2f} / 慢线 {trend.get('ema_slow', 0):.2f}。",
        f"KOL 情绪 {kol.get('bias', 'neutral')}，净评分 {kol_score:.2f}。",
    ]
    if support:
        reasons.append(f"最近支撑位约 {support.get('price')}，距离现价 {support.get('distance_pct')}%。")
    if resistance:
        reasons.append(f"最近压力位约 {resistance.get('price')}，距离现价 {resistance.get('distance_pct')}%。")

    risks = []
    if near_resistance:
        risks.append("临近压力位，若量能不足容易冲高回落。")
    if near_support:
        risks.append("处于支撑位附近，跌破后可能触发加速回撤。")
    if trend.get("rsi", 50) >= 70:
        risks.append("RSI 偏高，需警惕短线过热。")
    if trend.get("rsi", 50) <= 35:
        risks.append("RSI 偏低，反弹与继续下跌都需量价确认。")
    if not risks:
        risks.append("当前结构尚可，但仍需结合仓位管理与止损纪律。")

    return {
        "stance": stance,
        "headline": headline,
        "confidence": round(abs(combined), 4),
        "reasons": reasons[:4],
        "risks": risks[:3],
        "support_price": support.get("price"),
        "resistance_price": resistance.get("price"),
        "last_price": round(last_price, 4),
    }
