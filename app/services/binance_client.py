from __future__ import annotations

import math
from typing import Any

import httpx

from app.analysis.levels import Candle


class BinanceMarketClient:
    BASE_URL = 'https://api.binance.com/api/v3'

    def __init__(self, timeout: float = 8.0):
        self.timeout = timeout

    def fetch_klines(self, symbol: str, interval: str = '4h', limit: int = 120) -> list[Candle]:
        try:
            response = httpx.get(
                f'{self.BASE_URL}/klines',
                params={'symbol': symbol.upper(), 'interval': interval, 'limit': limit},
                timeout=self.timeout,
            )
            response.raise_for_status()
            rows = response.json()
            return [
                Candle(
                    open_time=int(row[0]),
                    open=float(row[1]),
                    high=float(row[2]),
                    low=float(row[3]),
                    close=float(row[4]),
                    volume=float(row[5]),
                )
                for row in rows
            ]
        except Exception:
            return self._fallback_candles(symbol, limit)

    def fetch_ticker(self, symbol: str) -> dict[str, float]:
        try:
            response = httpx.get(
                f'{self.BASE_URL}/ticker/24hr',
                params={'symbol': symbol.upper()},
                timeout=self.timeout,
            )
            response.raise_for_status()
            payload = response.json()
            return {
                'last_price': float(payload['lastPrice']),
                'change_percent': float(payload['priceChangePercent']),
                'quote_volume': float(payload.get('quoteVolume', 0)),
            }
        except Exception:
            candles = self._fallback_candles(symbol, 120)
            last_price = candles[-1].close
            prev_price = candles[-2].close if len(candles) > 1 else last_price
            return {
                'last_price': last_price,
                'change_percent': ((last_price - prev_price) / max(prev_price, 1e-6)) * 100,
                'quote_volume': sum(item.volume * item.close for item in candles[-24:]),
            }

    def fetch_top_symbols(self, limit: int = 8) -> list[str]:
        try:
            response = httpx.get(f'{self.BASE_URL}/ticker/24hr', timeout=self.timeout)
            response.raise_for_status()
            payload = response.json()
            ranked = sorted(
                (
                    item for item in payload
                    if isinstance(item, dict) and item.get('symbol', '').endswith('USDT')
                ),
                key=lambda item: float(item.get('quoteVolume', 0)),
                reverse=True,
            )
            return [item['symbol'] for item in ranked[:limit]]
        except Exception:
            return ['BTCUSDT', 'ETHUSDT', 'SOLUSDT', 'BNBUSDT', 'XRPUSDT', 'DOGEUSDT'][:limit]

    def _fallback_candles(self, symbol: str, limit: int) -> list[Candle]:
        seed = sum(ord(char) for char in symbol)
        base_price = 100 + (seed % 800)
        candles: list[Candle] = []
        for index in range(limit):
            wave = math.sin(index / 5) * (base_price * 0.018)
            drift = (index - limit / 2) * (base_price * 0.0007)
            close = base_price + wave + drift
            high = close * 1.015
            low = close * 0.985
            open_price = close * (0.996 + ((index + seed) % 5) * 0.002)
            candles.append(
                Candle(
                    open_time=index,
                    open=round(open_price, 4),
                    high=round(high, 4),
                    low=round(low, 4),
                    close=round(close, 4),
                    volume=round(1000 + ((index + seed) % 11) * 150, 2),
                )
            )
        return candles
