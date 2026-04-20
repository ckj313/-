# Crypto Sentiment & Technical Signal System Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** Build a runnable full-stack crypto sentiment system that merges external KOL call signals with Binance market data, calculates support/resistance levels, produces AI-style summaries, and serves a dashboard plus alert-ready APIs.

**Architecture:** Use a lightweight Python backend with standard-library HTTP serving, background refresh jobs, local JSON persistence, and a static frontend dashboard. External KOL input is ingested through pluggable adapters (sample JSON, RSS, webhook/manual ingestion), while market structure uses Binance public market data and local technical analysis.

**Tech Stack:** Python 3.13, standard library (`http.server`, `threading`, `urllib`, `json`, `dataclasses`), vanilla HTML/CSS/JavaScript, Chart.js CDN, `unittest`.

---

### Task 1: Define red tests for core analysis logic

**Files:**
- Create: `tests/test_analysis.py`

**Step 1: Write the failing test**
- Add tests for:
  - support/resistance extraction from synthetic candles
  - KOL sentiment scoring by direction, confidence, influence, and recency
  - AI summary generation from trend + technical + sentiment inputs

**Step 2: Run test to verify it fails**
Run: `PYTHONPATH=src python3 -m unittest tests.test_analysis -v`
Expected: FAIL because analysis module/functions do not exist yet.

**Step 3: Write minimal implementation**
- Create `src/market_watch/analysis.py` and supporting models.

**Step 4: Run test to verify it passes**
Run: `PYTHONPATH=src python3 -m unittest tests.test_analysis -v`
Expected: PASS.

### Task 2: Define red tests for snapshot assembly service

**Files:**
- Create: `tests/test_service.py`

**Step 1: Write the failing test**
- Add tests for merging market snapshot + technical levels + KOL signals into dashboard-ready output.

**Step 2: Run test to verify it fails**
Run: `PYTHONPATH=src python3 -m unittest tests.test_service -v`
Expected: FAIL because service module does not exist yet.

**Step 3: Write minimal implementation**
- Create `src/market_watch/service.py`, `models.py`, `storage.py`.

**Step 4: Run test to verify it passes**
Run: `PYTHONPATH=src python3 -m unittest tests.test_service -v`
Expected: PASS.

### Task 3: Implement external data adapters

**Files:**
- Create: `src/market_watch/binance_client.py`
- Create: `src/market_watch/kol_sources.py`
- Create: `data/kol_signals.sample.json`

**Step 1: Write focused failing tests or fixture-driven checks where practical**
- Validate parsing of local KOL source records.
- Keep Binance HTTP client defensive and injectable for later tests.

**Step 2: Implement minimal code**
- Fetch ticker and kline data from Binance public endpoints.
- Support KOL signals from sample JSON, RSS feeds, and webhook/manual ingestion.

**Step 3: Verify**
Run: `PYTHONPATH=src python3 -m unittest -v`
Expected: existing tests remain green.

### Task 4: Build API and scheduler

**Files:**
- Create: `src/market_watch/server.py`
- Create: `src/market_watch/scheduler.py`
- Create: `src/market_watch/cli.py`
- Create: `app.py`

**Step 1: Write the failing test**
- Prefer service-level tests for endpoint payload shapes rather than full socket tests.

**Step 2: Implement minimal code**
- Serve static frontend.
- Add endpoints:
  - `GET /api/dashboard`
  - `GET /api/coins/<symbol>`
  - `GET /api/signals`
  - `POST /api/ingest/kol`
  - `POST /api/alerts/test`

**Step 3: Verify**
Run: `PYTHONPATH=src python3 -m unittest -v`
Expected: PASS.

### Task 5: Build dashboard UI

**Files:**
- Create: `web/index.html`
- Create: `web/styles.css`
- Create: `web/app.js`

**Step 1: Implement UI**
- Overview cards, hot list, KOL feed, support/resistance table, AI summary panel, refresh button.

**Step 2: Verify manually**
Run: `PYTHONPATH=src python3 app.py`
Expected: local server serves dashboard and API JSON.

### Task 6: Document and validate end-to-end flow

**Files:**
- Create: `README.md`

**Step 1: Document configuration**
- Explain Binance public data usage, KOL source configuration, webhook ingestion, refresh loop, and risk disclaimer.

**Step 2: Final verification**
Run:
- `PYTHONPATH=src python3 -m unittest -v`
- `PYTHONPATH=src python3 app.py & sleep 3; curl -s http://127.0.0.1:8000/api/dashboard | python3 -m json.tool | sed -n '1,80p'`
Expected: tests pass and dashboard JSON is returned.
