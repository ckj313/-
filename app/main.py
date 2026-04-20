from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from app.config import load_config
from app.models import KOLSignalCreate
from app.scheduler import RefreshScheduler
from app.services.binance_client import BinanceMarketClient
from app.services.dashboard_service import DashboardService
from app.services.kol_sources import KOLSourceManager
from app.storage import Storage


STATIC_DIR = Path(__file__).parent / 'static'


def create_app(overrides: dict | None = None) -> FastAPI:
    config = load_config(overrides)
    storage = Storage(config.db_path)
    if config.seed_demo:
        storage.seed_demo_signals()
    market_client = BinanceMarketClient()
    kol_manager = KOLSourceManager(config, storage)
    service = DashboardService(config, storage, market_client, kol_manager)
    scheduler = RefreshScheduler(service, config.refresh_interval_seconds)

    app = FastAPI(title='Crypto Sentiment AI Dashboard', version='0.1.0')
    app.state.config = config
    app.state.storage = storage
    app.state.dashboard_service = service
    app.state.scheduler = scheduler

    @app.on_event('startup')
    async def _startup() -> None:
        if config.enable_scheduler:
            await scheduler.start()

    @app.on_event('shutdown')
    async def _shutdown() -> None:
        await scheduler.stop()

    @app.get('/api/health')
    def health() -> dict[str, object]:
        return {'status': 'ok', 'symbols': config.refresh_symbols}

    @app.get('/api/overview')
    def overview() -> list[dict[str, object]]:
        return service.get_overview()

    @app.get('/api/dashboard/{symbol}')
    def dashboard(symbol: str):
        return service.get_dashboard(symbol)

    @app.post('/api/kol/signals')
    def add_kol_signal(payload: KOLSignalCreate):
        signal = service.ingest_signal(payload)
        return {'status': 'ok', 'signal': signal}

    @app.get('/api/kol/signals')
    def list_kol_signals(symbol: str | None = Query(default=None)):
        return service.list_signals(symbol)

    @app.get('/api/alerts')
    def list_alerts(symbol: str | None = Query(default=None)):
        return service.list_alerts(symbol)

    @app.post('/api/refresh')
    def refresh(symbol: str | None = None):
        if symbol:
            return service.get_dashboard(symbol, force_refresh=True)
        return [payload.model_dump() for payload in service.refresh_all()]

    app.mount('/static', StaticFiles(directory=STATIC_DIR), name='static')

    @app.get('/')
    def index() -> FileResponse:
        return FileResponse(STATIC_DIR / 'index.html')

    return app


app = create_app()
