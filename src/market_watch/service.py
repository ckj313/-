from __future__ import annotations

import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from typing import Any
from urllib.request import Request, urlopen

from .analysis import build_ai_summary, calculate_trend, find_support_resistance, score_kol_sentiment
from .config import AppConfig
from .models import AlertEvent, MarketSnapshot
from .storage import JSONFileStore


def _to_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _derive_market_from_candles(symbol: str, candles: list[dict]) -> dict:
    closes = [_to_float(item.get("close")) for item in candles if item.get("close") is not None]
    highs = [_to_float(item.get("high")) for item in candles if item.get("high") is not None]
    lows = [_to_float(item.get("low")) for item in candles if item.get("low") is not None]
    volumes = [_to_float(item.get("volume")) for item in candles if item.get("volume") is not None]
    last_price = closes[-1] if closes else 0.0
    first_price = closes[0] if closes else 0.0
    change_pct = ((last_price - first_price) / first_price * 100) if first_price else 0.0
    weighted_avg = (sum(price * volume for price, volume in zip(closes, volumes)) / sum(volumes)) if closes and sum(volumes) else last_price
    quote_volume = sum(price * volume for price, volume in zip(closes, volumes))
    return {
        "symbol": symbol,
        "lastPrice": last_price,
        "priceChangePercent": change_pct,
        "highPrice": max(highs) if highs else last_price,
        "lowPrice": min(lows) if lows else last_price,
        "quoteVolume": quote_volume,
        "weightedAvgPrice": weighted_avg,
    }


def _normalize_market_payload(symbol: str, market_payload: dict, candles: list[dict]) -> dict:
    if not candles:
        return market_payload
    derived = _derive_market_from_candles(symbol, candles)
    ticker_last = _to_float(market_payload.get("lastPrice"))
    candle_last = _to_float(derived.get("lastPrice"))
    if not ticker_last or not candle_last:
        return derived
    divergence = abs(ticker_last - candle_last) / max(abs(candle_last), 1.0)
    if divergence > 0.3:
        return derived
    merged = dict(market_payload)
    for key, value in derived.items():
        merged.setdefault(key, value)
    return merged


def build_coin_snapshot(symbol: str, market_payload: dict, candles: list[dict], kol_signals: list[dict]) -> dict:
    market_payload = _normalize_market_payload(symbol, market_payload, candles)
    market = MarketSnapshot(
        symbol=symbol,
        last_price=_to_float(market_payload.get("lastPrice")),
        price_change_pct=_to_float(market_payload.get("priceChangePercent")),
        high_price=_to_float(market_payload.get("highPrice")),
        low_price=_to_float(market_payload.get("lowPrice")),
        quote_volume=_to_float(market_payload.get("quoteVolume")),
        weighted_avg_price=_to_float(market_payload.get("weightedAvgPrice")),
    )
    trend = calculate_trend(candles)
    levels = find_support_resistance(candles, market.last_price)
    kol = score_kol_sentiment(symbol, kol_signals)
    ai_summary = build_ai_summary(symbol, market.last_price, trend, levels, kol)
    composite = max(-1.0, min(1.0, round(trend["score"] * 0.55 + kol["score"] * 0.45, 4)))
    return {
        "symbol": symbol,
        "last_price": market.last_price,
        "daily_change_pct": market.price_change_pct,
        "high_price": market.high_price,
        "low_price": market.low_price,
        "quote_volume": market.quote_volume,
        "weighted_avg_price": market.weighted_avg_price,
        "trend": trend,
        "technical_levels": levels,
        "kol_sentiment": kol,
        "ai_summary": ai_summary,
        "scores": {
            "trend": trend["score"],
            "kol": kol["score"],
            "composite": composite,
        },
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "candles": candles[-40:],
    }


class DashboardService:
    def __init__(self, config: AppConfig, market_client, kol_manager):
        self.config = config
        self.market_client = market_client
        self.kol_manager = kol_manager
        self.cache_store = JSONFileStore(config.cache_file, {"coins": [], "signals": [], "generated_at": None})
        self.alert_store = JSONFileStore(config.alert_log_file, [])
        self._last_dashboard = self.cache_store.read()

    def refresh(self) -> dict:
        signals = self.kol_manager.load_all_signals()
        with ThreadPoolExecutor(max_workers=max(1, min(4, len(self.config.symbols)))) as pool:
            coin_snapshots = list(pool.map(lambda symbol: self._build_symbol_snapshot(symbol, signals), self.config.symbols))

        coin_snapshots.sort(key=lambda item: item["scores"]["composite"], reverse=True)
        bullish = sum(1 for item in coin_snapshots if item["scores"]["composite"] > 0.2)
        bearish = sum(1 for item in coin_snapshots if item["scores"]["composite"] < -0.2)
        market_bias = "偏多" if bullish > bearish else "偏空" if bearish > bullish else "震荡"
        dashboard = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "market_overview": {
                "tracked_symbols": len(coin_snapshots),
                "bullish_count": bullish,
                "bearish_count": bearish,
                "market_bias": market_bias,
                "top_focus": coin_snapshots[:3],
            },
            "coins": coin_snapshots,
            "signals": signals[:30],
            "alerts": self.alert_store.read()[-20:][::-1],
        }
        self.cache_store.write(dashboard)
        self._last_dashboard = dashboard
        return dashboard

    def _build_symbol_snapshot(self, symbol: str, signals: list[dict]) -> dict:
        market = self.market_client.fetch_24hr_ticker(symbol)
        candles = self.market_client.fetch_klines(symbol, interval=self.config.kline_interval, limit=self.config.kline_limit)
        return build_coin_snapshot(symbol, market, candles, signals)

    def get_dashboard(self, force_refresh: bool = False) -> dict:
        if force_refresh or not self._last_dashboard.get("coins"):
            return self.refresh()
        return self._last_dashboard

    def get_coin(self, symbol: str) -> dict | None:
        dashboard = self.get_dashboard()
        symbol = symbol.upper()
        return next((coin for coin in dashboard.get("coins", []) if coin["symbol"] == symbol), None)

    def list_signals(self) -> list[dict]:
        return self.get_dashboard().get("signals", [])

    def ingest_kol_signal(self, payload: dict) -> dict:
        signal = self.kol_manager.append_runtime_signal(payload)
        self.refresh()
        return signal

    def send_test_alert(self, payload: dict | None = None) -> dict:
        payload = payload or {}
        event = AlertEvent(
            title=str(payload.get("title", "Test Alert")),
            message=str(payload.get("message", "Dashboard alert pipeline check")),
            status="logged",
        )
        logs = self.alert_store.read()
        logs.append(event.to_dict())
        self.alert_store.write(logs[-100:])

        delivered = False
        if self.config.alert_webhook_url:
            try:
                request = Request(
                    self.config.alert_webhook_url,
                    data=json.dumps(event.to_dict()).encode("utf-8"),
                    headers={"Content-Type": "application/json"},
                    method="POST",
                )
                with urlopen(request, timeout=8):
                    delivered = True
            except Exception:
                delivered = False
        response = event.to_dict()
        response["delivered"] = delivered
        self.refresh()
        return response
