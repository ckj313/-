from fastapi.testclient import TestClient

from app.main import create_app


def test_dashboard_and_manual_kol_ingestion(tmp_path):
    app = create_app({
        'db_path': str(tmp_path / 'crypto_sentiment.db'),
        'enable_scheduler': False,
        'seed_demo': True,
    })
    client = TestClient(app)

    ingest_response = client.post(
        '/api/kol/signals',
        json={
            'source': 'manual',
            'kol_name': 'TestWhale',
            'symbol': 'BTCUSDT',
            'side': 'long',
            'confidence': 0.88,
            'influence': 0.91,
            'text': 'BTC ready for another leg up',
        },
    )
    assert ingest_response.status_code == 200

    dashboard_response = client.get('/api/dashboard/BTCUSDT')
    assert dashboard_response.status_code == 200

    payload = dashboard_response.json()
    assert payload['symbol'] == 'BTCUSDT'
    assert 'summary' in payload
    assert 'levels' in payload
    assert 'sentiment' in payload
    assert 'candles' in payload
    assert payload['sentiment']['signal_count'] >= 1
