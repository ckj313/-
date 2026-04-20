from datetime import datetime, timedelta, timezone

from app.analysis.sentiment import aggregate_sentiment
from app.models import KOLSignal


def test_aggregate_sentiment_prefers_recent_high_confidence_longs():
    now = datetime.now(timezone.utc)
    signals = [
        KOLSignal(
            source='x',
            kol_name='Alpha',
            symbol='BTCUSDT',
            side='long',
            confidence=0.9,
            influence=0.95,
            text='BTC breaks out',
            created_at=now - timedelta(minutes=20),
        ),
        KOLSignal(
            source='telegram',
            kol_name='Beta',
            symbol='BTCUSDT',
            side='long',
            confidence=0.7,
            influence=0.8,
            text='BTC looking strong',
            created_at=now - timedelta(hours=2),
        ),
        KOLSignal(
            source='x',
            kol_name='Gamma',
            symbol='BTCUSDT',
            side='short',
            confidence=0.5,
            influence=0.6,
            text='BTC may reject',
            created_at=now - timedelta(hours=6),
        ),
    ]

    result = aggregate_sentiment(signals)

    assert result.bias == 'bullish'
    assert result.signal_count == 3
    assert result.long_score > result.short_score
    assert result.composite_score > 15
