from __future__ import annotations

import json
import math
import time
from urllib.parse import urlencode
from urllib.request import urlopen


class BinancePublicClient:
    def __init__(self, base_url: str, timeout_sec: float = 3.0):
        self.base_url = base_url.rstrip("/")
        self.timeout_sec = timeout_sec

    def _get_json(self, path: str, **params):
        query = urlencode(params)
        url = f"{self.base_url}{path}"
        if query:
            url = f"{url}?{query}"
        with urlopen(url, timeout=self.timeout_sec) as response:
            return json.loads(response.read().decode("utf-8"))

    def fetch_24hr_ticker(self, symbol: str) -> dict:
        try:
            return self._get_json("/api/v3/ticker/24hr", symbol=symbol)
        except Exception:
            return self._demo_ticker(symbol)

    def fetch_klines(self, symbol: str, interval: str = "4h", limit: int = 120) -> list[dict]:
        try:
            payload = self._get_json("/api/v3/klines", symbol=symbol, interval=interval, limit=limit)
            return [
                {
                    "open_time": item[0],
                    "open": float(item[1]),
                    "high": float(item[2]),
                    "low": float(item[3]),
                    "close": float(item[4]),
                    "volume": float(item[5]),
                    "close_time": item[6],
                }
                for item in payload
            ]
        except Exception:
            return self._demo_klines(symbol, limit)

    def _demo_ticker(self, symbol: str) -> dict:
        seed = sum(ord(char) for char in symbol)
        last_price = 20 + seed % 2000 / 10
        return {
            "symbol": symbol,
            "lastPrice": f"{last_price:.4f}",
            "priceChangePercent": f"{((seed % 11) - 5) * 1.6:.2f}",
            "quoteVolume": f"{(seed % 300 + 50) * 1_000_000:.2f}",
            "highPrice": f"{last_price * 1.04:.4f}",
            "lowPrice": f"{last_price * 0.96:.4f}",
            "weightedAvgPrice": f"{last_price * 0.995:.4f}",
        }

    def _demo_klines(self, symbol: str, limit: int) -> list[dict]:
        seed = sum(ord(char) for char in symbol)
        base = 20 + seed % 2000 / 10
        candles = []
        now = int(time.time() * 1000)
        for idx in range(limit):
            wave = math.sin(idx / 5) * base * 0.03
            drift = (idx - limit / 2) * base * 0.0007
            close = base + wave + drift
            high = close * 1.015
            low = close * 0.985
            candles.append(
                {
                    "open_time": now - (limit - idx) * 4 * 3600 * 1000,
                    "open": close * 0.997,
                    "high": high,
                    "low": low,
                    "close": close,
                    "volume": 1000 + idx * 14,
                    "close_time": now - (limit - idx - 1) * 4 * 3600 * 1000,
                }
            )
        return candles
