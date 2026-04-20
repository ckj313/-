from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from app.models import Alert, KOLSignal, KOLSignalCreate


class Storage:
    def __init__(self, db_path: str):
        self.db_path = db_path
        Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self.init_db()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                '''
                CREATE TABLE IF NOT EXISTS kol_signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source TEXT NOT NULL,
                    kol_name TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    side TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    influence REAL NOT NULL,
                    text TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS alerts (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    symbol TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    category TEXT NOT NULL,
                    message TEXT NOT NULL,
                    created_at TEXT NOT NULL
                );
                '''
            )

    def add_signal(self, payload: KOLSignalCreate | KOLSignal) -> KOLSignal:
        data = payload.model_dump()
        created_at = data.get('created_at') or datetime.now(timezone.utc)
        data['created_at'] = created_at if isinstance(created_at, datetime) else datetime.fromisoformat(created_at)
        with self._connect() as conn:
            cursor = conn.execute(
                '''
                INSERT INTO kol_signals (source, kol_name, symbol, side, confidence, influence, text, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ''',
                (
                    data['source'],
                    data['kol_name'],
                    data['symbol'],
                    data['side'],
                    data['confidence'],
                    data['influence'],
                    data['text'],
                    data['created_at'].isoformat(),
                ),
            )
            signal_id = int(cursor.lastrowid)
        return KOLSignal(id=signal_id, **data)

    def list_signals(self, symbol: str | None = None, limit: int = 50) -> list[KOLSignal]:
        query = 'SELECT * FROM kol_signals'
        params: list[object] = []
        if symbol:
            query += ' WHERE symbol = ?'
            params.append(symbol.upper())
        query += ' ORDER BY datetime(created_at) DESC LIMIT ?'
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [self._signal_from_row(row) for row in rows]

    def add_alert(self, alert: Alert) -> None:
        with self._connect() as conn:
            conn.execute(
                'INSERT INTO alerts (symbol, severity, category, message, created_at) VALUES (?, ?, ?, ?, ?)',
                (alert.symbol, alert.severity, alert.category, alert.message, alert.created_at.isoformat()),
            )

    def list_alerts(self, symbol: str | None = None, limit: int = 20) -> list[Alert]:
        query = 'SELECT * FROM alerts'
        params: list[object] = []
        if symbol:
            query += ' WHERE symbol = ?'
            params.append(symbol.upper())
        query += ' ORDER BY datetime(created_at) DESC LIMIT ?'
        params.append(limit)
        with self._connect() as conn:
            rows = conn.execute(query, params).fetchall()
        return [
            Alert(
                symbol=row['symbol'],
                severity=row['severity'],
                category=row['category'],
                message=row['message'],
                created_at=datetime.fromisoformat(row['created_at']),
            )
            for row in rows
        ]

    def seed_demo_signals(self) -> None:
        if self.list_signals(limit=1):
            return
        demo_rows = [
            KOLSignalCreate(source='demo', kol_name='WhaleRadar', symbol='BTCUSDT', side='long', confidence=0.81, influence=0.9, text='BTC 有望继续强势，关注新高突破'),
            KOLSignalCreate(source='demo', kol_name='MacroTiger', symbol='ETHUSDT', side='long', confidence=0.74, influence=0.78, text='ETH beta 可能补涨'),
            KOLSignalCreate(source='demo', kol_name='ChainScope', symbol='SOLUSDT', side='short', confidence=0.68, influence=0.73, text='SOL 靠近筹码密集区，追高需谨慎'),
            KOLSignalCreate(source='demo', kol_name='BinanceSquareWatch', symbol='BNBUSDT', side='long', confidence=0.76, influence=0.72, text='BNB 生态资金回流'),
        ]
        for row in demo_rows:
            self.add_signal(row)

    def import_signals_from_json(self, json_path: str) -> int:
        path = Path(json_path)
        if not path.exists():
            return 0
        try:
            payload = json.loads(path.read_text(encoding='utf-8'))
        except json.JSONDecodeError:
            return 0
        count = 0
        if isinstance(payload, list):
            for item in payload:
                try:
                    self.add_signal(KOLSignalCreate(**item))
                    count += 1
                except Exception:
                    continue
        return count

    @staticmethod
    def _signal_from_row(row: sqlite3.Row) -> KOLSignal:
        return KOLSignal(
            id=row['id'],
            source=row['source'],
            kol_name=row['kol_name'],
            symbol=row['symbol'],
            side=row['side'],
            confidence=row['confidence'],
            influence=row['influence'],
            text=row['text'],
            created_at=datetime.fromisoformat(row['created_at']),
        )
