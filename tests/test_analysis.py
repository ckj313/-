from __future__ import annotations

import importlib
import unittest
from datetime import datetime, timedelta, timezone


class AnalysisTests(unittest.TestCase):
    def _analysis(self):
        try:
            return importlib.import_module("market_watch.analysis")
        except ModuleNotFoundError:
            return None

    def test_support_and_resistance_are_ranked_near_price(self):
        analysis = self._analysis()
        self.assertIsNotNone(analysis, "market_watch.analysis module should exist")

        candles = [
            {"open_time": i, "open": 100, "high": high, "low": low, "close": close, "volume": volume}
            for i, (high, low, close, volume) in enumerate(
                [
                    (102, 99, 101, 1000),
                    (103, 98, 100, 1100),
                    (104, 97, 99, 1200),
                    (103, 96, 98, 1300),
                    (102, 97, 101, 1250),
                    (105, 99, 104, 1500),
                    (104, 100, 103, 1350),
                    (106, 101, 105, 1600),
                    (105, 100, 102, 1200),
                ]
            )
        ]

        levels = analysis.find_support_resistance(candles, current_price=102.0)
        self.assertGreaterEqual(len(levels["supports"]), 1)
        self.assertGreaterEqual(len(levels["resistances"]), 1)
        self.assertAlmostEqual(levels["supports"][0]["price"], 96.0, delta=2.0)
        self.assertAlmostEqual(levels["resistances"][0]["price"], 104.0, delta=2.0)

    def test_kol_sentiment_prefers_recent_high_confidence_bullish_calls(self):
        analysis = self._analysis()
        self.assertIsNotNone(analysis, "market_watch.analysis module should exist")

        now = datetime.now(timezone.utc)
        signals = [
            {
                "symbol": "BTCUSDT",
                "source": "Alpha",
                "direction": "long",
                "confidence": 0.9,
                "influence": 0.8,
                "created_at": (now - timedelta(minutes=10)).isoformat(),
            },
            {
                "symbol": "BTCUSDT",
                "source": "Beta",
                "direction": "short",
                "confidence": 0.4,
                "influence": 0.2,
                "created_at": (now - timedelta(hours=10)).isoformat(),
            },
        ]

        score = analysis.score_kol_sentiment("BTCUSDT", signals, now=now)
        self.assertGreater(score["score"], 0)
        self.assertEqual(score["bias"], "bullish")
        self.assertGreaterEqual(score["bullish_signals"], 1)

    def test_ai_summary_contains_actionable_label(self):
        analysis = self._analysis()
        self.assertIsNotNone(analysis, "market_watch.analysis module should exist")

        summary = analysis.build_ai_summary(
            symbol="BTCUSDT",
            last_price=102.0,
            trend={"direction": "bullish", "score": 0.72, "ema_fast": 101.0, "ema_slow": 98.0, "rsi": 61.0},
            levels={
                "supports": [{"price": 99.0, "touches": 3, "distance_pct": 2.94}],
                "resistances": [{"price": 104.0, "touches": 4, "distance_pct": 1.96}],
            },
            kol={"score": 0.68, "bias": "bullish", "bullish_signals": 3, "bearish_signals": 1},
        )
        self.assertIn(summary["stance"], {"看多偏强", "突破观察", "中性偏多", "观望"})
        self.assertTrue(summary["headline"])
        self.assertGreaterEqual(len(summary["reasons"]), 2)


if __name__ == "__main__":
    unittest.main()
