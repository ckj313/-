from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable
from urllib.request import urlopen
from xml.etree import ElementTree

from .models import KOLSignal

BULLISH_KEYWORDS = {"long", "buy", "bull", "看多", "做多", "突破", "抄底"}
BEARISH_KEYWORDS = {"short", "sell", "bear", "看空", "做空", "跌破", "止盈"}
SYMBOL_HINTS = {
    "BTC": "BTCUSDT",
    "ETH": "ETHUSDT",
    "BNB": "BNBUSDT",
    "SOL": "SOLUSDT",
    "XRP": "XRPUSDT",
    "DOGE": "DOGEUSDT",
}


def normalize_signal(payload: dict) -> dict:
    symbol = str(payload.get("symbol", "BTCUSDT")).upper()
    direction = str(payload.get("direction", "neutral")).lower()
    if direction in {"bull", "bullish", "buy"}:
        direction = "long"
    elif direction in {"bear", "bearish", "sell"}:
        direction = "short"
    created_at = payload.get("created_at") or datetime.now(timezone.utc).isoformat()
    note = str(payload.get("note", ""))
    tags = payload.get("tags") or []
    return KOLSignal(
        symbol=symbol,
        source=str(payload.get("source", "unknown")),
        direction=direction,
        confidence=max(0.0, min(float(payload.get("confidence", 0.55)), 1.0)),
        influence=max(0.0, min(float(payload.get("influence", 0.5)), 1.0)),
        created_at=created_at,
        note=note,
        price_target=float(payload["price_target"]) if payload.get("price_target") is not None else None,
        tags=list(tags),
    ).to_dict()


def load_local_json_signals(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []
    if not isinstance(raw, list):
        return []
    return [normalize_signal(item) for item in raw]


def _infer_symbol(text: str) -> str | None:
    upper = text.upper()
    for hint, symbol in SYMBOL_HINTS.items():
        if hint in upper:
            return symbol
    return None


def _infer_direction(text: str) -> str:
    lower = text.lower()
    if any(word in lower for word in BULLISH_KEYWORDS):
        return "long"
    if any(word in lower for word in BEARISH_KEYWORDS):
        return "short"
    return "neutral"


def load_rss_signals(url: str) -> list[dict]:
    try:
        with urlopen(url, timeout=10) as response:
            payload = response.read()
    except Exception:
        return []

    try:
        root = ElementTree.fromstring(payload)
    except ElementTree.ParseError:
        return []

    signals = []
    for item in root.findall(".//item")[:20]:
        title = item.findtext("title", default="")
        description = item.findtext("description", default="")
        text = f"{title} {description}"
        symbol = _infer_symbol(text)
        if not symbol:
            continue
        direction = _infer_direction(text)
        if direction == "neutral":
            continue
        signals.append(
            normalize_signal(
                {
                    "symbol": symbol,
                    "source": f"rss:{url}",
                    "direction": direction,
                    "confidence": 0.58,
                    "influence": 0.45,
                    "created_at": datetime.now(timezone.utc).isoformat(),
                    "note": re.sub(r"<[^>]+>", " ", text).strip()[:180],
                    "tags": ["rss", "external"],
                }
            )
        )
    return signals


class KOLSourceManager:
    def __init__(self, sample_file: Path, runtime_file: Path, source_config_file: Path):
        self.sample_file = sample_file
        self.runtime_file = runtime_file
        self.source_config_file = source_config_file

    def load_all_signals(self) -> list[dict]:
        signals = []
        signals.extend(load_local_json_signals(self.sample_file))
        signals.extend(load_local_json_signals(self.runtime_file))
        signals.extend(self._load_external_sources())
        signals.sort(key=lambda item: item.get("created_at", ""), reverse=True)
        return signals

    def append_runtime_signal(self, payload: dict) -> dict:
        signal = normalize_signal(payload)
        existing = load_local_json_signals(self.runtime_file)
        existing.insert(0, signal)
        self.runtime_file.write_text(json.dumps(existing[:300], ensure_ascii=False, indent=2), encoding="utf-8")
        return signal

    def _load_external_sources(self) -> list[dict]:
        if not self.source_config_file.exists():
            return []
        try:
            config = json.loads(self.source_config_file.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return []
        urls: Iterable[str] = config.get("rss", []) if isinstance(config, dict) else []
        signals = []
        for url in urls:
            signals.extend(load_rss_signals(url))
        return signals
