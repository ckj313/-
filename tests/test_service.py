from __future__ import annotations

import importlib
import unittest


class ServiceTests(unittest.TestCase):
    def _service(self):
        try:
            return importlib.import_module("market_watch.service")
        except ModuleNotFoundError:
            return None

    def test_snapshot_merges_market_kol_and_ai_summary(self):
        service = self._service()
        self.assertIsNotNone(service, "market_watch.service module should exist")

        market_payload = {
            "symbol": "BTCUSDT",
            "lastPrice": "102.0",
            "priceChangePercent": "3.1",
            "quoteVolume": "250000000",
            "highPrice": "105.0",
            "lowPrice": "97.0",
            "weightedAvgPrice": "101.3",
        }
        candles = [
            {"open_time": i, "open": 100, "high": 103 + (i % 3), "low": 97 - (i % 2), "close": 100 + (i % 4), "volume": 1000 + i * 10}
            for i in range(30)
        ]
        kol_signals = [
            {
                "symbol": "BTCUSDT",
                "source": "TestKOL",
                "direction": "long",
                "confidence": 0.86,
                "influence": 0.7,
                "created_at": "2026-04-20T10:00:00+00:00",
            }
        ]

        snapshot = service.build_coin_snapshot("BTCUSDT", market_payload, candles, kol_signals)
        self.assertEqual(snapshot["symbol"], "BTCUSDT")
        self.assertIn("ai_summary", snapshot)
        self.assertIn("technical_levels", snapshot)
        self.assertIn("kol_sentiment", snapshot)
        self.assertGreaterEqual(snapshot["scores"]["composite"], -1.0)
        self.assertLessEqual(snapshot["scores"]["composite"], 1.0)


if __name__ == "__main__":
    unittest.main()
