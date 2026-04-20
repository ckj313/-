from __future__ import annotations

from dataclasses import asdict
from datetime import datetime, timedelta, timezone

from app.analysis.levels import detect_levels
from app.analysis.sentiment import aggregate_sentiment
from app.analysis.summary import build_ai_summary
from app.config import AppConfig
from app.models import Alert, CandlePayload, DashboardPayload, KOLSignalCreate
from app.services.binance_client import BinanceMarketClient
from app.services.kol_sources import KOLSourceManager
from app.storage import Storage


class DashboardService:
    def __init__(self, config: AppConfig, storage: Storage, market_client: BinanceMarketClient, kol_manager: KOLSourceManager):
        self.config = config
        self.storage = storage
        self.market_client = market_client
        self.kol_manager = kol_manager
        self._cache: dict[str, DashboardPayload] = {}
        self._cache_expiry: dict[str, datetime] = {}

    def ingest_signal(self, payload: KOLSignalCreate):
        self._cache.pop(payload.symbol, None)
        self._cache_expiry.pop(payload.symbol, None)
        return self.storage.add_signal(payload)

    def get_dashboard(self, symbol: str, force_refresh: bool = False) -> DashboardPayload:
        symbol = symbol.upper()
        now = datetime.now(timezone.utc)
        if not force_refresh and symbol in self._cache and self._cache_expiry.get(symbol, now) > now:
            return self._cache[symbol]

        self.kol_manager.hydrate()
        ticker = self.market_client.fetch_ticker(symbol)
        candles = self.market_client.fetch_klines(symbol, interval=self.config.kline_interval, limit=self.config.kline_limit)
        levels = detect_levels(candles, current_price=ticker['last_price'])
        signals = self.storage.list_signals(symbol=symbol, limit=50)
        sentiment = aggregate_sentiment(signals)
        summary = build_ai_summary(symbol, ticker['last_price'], ticker['change_percent'], levels, sentiment)
        alerts = self._build_alerts(symbol, ticker['last_price'], sentiment.composite_score, levels)
        payload = DashboardPayload(
            symbol=symbol,
            last_price=round(ticker['last_price'], 4),
            change_percent=round(ticker['change_percent'], 4),
            market_heat_score=round(min(max((abs(sentiment.composite_score) * 0.55) + abs(ticker['change_percent']) * 3, 0), 100), 2),
            summary=summary,
            levels=levels,
            sentiment=sentiment,
            alerts=alerts,
            candles=[CandlePayload(**asdict(candle)) for candle in candles[-40:]],
        )
        self._cache[symbol] = payload
        self._cache_expiry[symbol] = now + timedelta(seconds=self.config.cache_ttl_seconds)
        return payload

    def get_overview(self) -> list[dict[str, object]]:
        symbols = self.market_client.fetch_top_symbols(limit=len(self.config.refresh_symbols))
        if not symbols:
            symbols = self.config.refresh_symbols
        rows = []
        for symbol in symbols[: len(self.config.refresh_symbols)]:
            payload = self.get_dashboard(symbol)
            rows.append(
                {
                    'symbol': payload.symbol,
                    'last_price': payload.last_price,
                    'change_percent': payload.change_percent,
                    'market_heat_score': payload.market_heat_score,
                    'sentiment_bias': payload.sentiment.bias,
                    'summary': payload.summary,
                }
            )
        return rows

    def list_signals(self, symbol: str | None = None):
        return self.storage.list_signals(symbol=symbol, limit=50)

    def list_alerts(self, symbol: str | None = None):
        return self.storage.list_alerts(symbol=symbol, limit=20)

    def refresh_all(self) -> list[DashboardPayload]:
        payloads = []
        for symbol in self.config.refresh_symbols:
            payload = self.get_dashboard(symbol, force_refresh=True)
            payloads.append(payload)
            for alert in payload.alerts:
                self.storage.add_alert(alert)
        return payloads

    @staticmethod
    def _build_alerts(symbol: str, price: float, composite_score: float, levels) -> list[Alert]:
        alerts: list[Alert] = []
        if levels.nearest_resistance:
            distance = (levels.nearest_resistance.price - price) / max(price, 1e-6) * 100
            if distance <= 1.2:
                alerts.append(Alert(symbol=symbol, severity='medium', category='resistance', message=f'{symbol} 靠近压力位 {levels.nearest_resistance.price:.2f}，谨防冲高回落'))
        if levels.nearest_support:
            distance = (price - levels.nearest_support.price) / max(price, 1e-6) * 100
            if distance <= 1.2:
                alerts.append(Alert(symbol=symbol, severity='medium', category='support', message=f'{symbol} 靠近支撑位 {levels.nearest_support.price:.2f}，关注承接力度'))
        if composite_score >= 35:
            alerts.append(Alert(symbol=symbol, severity='high', category='sentiment', message=f'{symbol} KOL 多头情绪过热，注意追涨风险'))
        elif composite_score <= -35:
            alerts.append(Alert(symbol=symbol, severity='high', category='sentiment', message=f'{symbol} KOL 空头情绪过热，注意恐慌性下杀'))
        return alerts
