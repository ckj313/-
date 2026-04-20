from app.analysis.levels import Candle, detect_levels


def test_detect_support_and_resistance_clusters():
    candles = [
        Candle(open=100, high=101, low=99, close=100.5, volume=1000, open_time=1),
        Candle(open=100.5, high=103, low=98, close=102, volume=1200, open_time=2),
        Candle(open=102, high=105, low=100, close=104, volume=1300, open_time=3),
        Candle(open=104, high=110, low=103, close=109, volume=2000, open_time=4),
        Candle(open=109, high=107, low=101, close=102, volume=1700, open_time=5),
        Candle(open=102, high=104, low=95, close=97, volume=2200, open_time=6),
        Candle(open=97, high=100, low=96, close=99, volume=1500, open_time=7),
        Candle(open=99, high=108, low=98, close=107, volume=1600, open_time=8),
        Candle(open=107, high=109.5, low=105, close=106, volume=1400, open_time=9),
        Candle(open=106, high=107, low=97, close=98, volume=1800, open_time=10),
        Candle(open=98, high=103, low=96.5, close=102, volume=1500, open_time=11),
    ]

    levels = detect_levels(candles, current_price=102)

    assert levels.supports, 'supports should not be empty'
    assert levels.resistances, 'resistances should not be empty'
    assert abs(levels.supports[0].price - 95) < 2
    assert abs(levels.resistances[0].price - 110) < 2
    assert levels.nearest_support.price < 102
    assert levels.nearest_resistance.price > 102
