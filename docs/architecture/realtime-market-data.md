# Real-Time Market Data Architecture

## Current Implementation (`ai-engine/realtime/` + Java `RealtimeController`)
- **Opt-In Collector (`ws_collector.py`):** Opens **one** shared public Binance combined WebSocket connection (`wss://stream.binance.com:9443/stream`) via `aiohttp` (`QUANT_AI_ENABLE_REALTIME=false` by default).
- **In-Memory Hub (`market_hub.py`):** Bounded pub/sub with drop-oldest queues (`maxsize=64`), rejects invalid/non-finite/future-skewed (>60s) events, deduplicates `(symbol, event_type, event_time_ms)` in a 512-entry ring cache, and separates `forming_candles` (`is_closed: false`) from `completed_candles` (`is_closed: true`).
- **Resilience:** Exponential backoff + random jitter (capped at 60s), 20s heartbeat, and public REST fallback recovery callback on disconnect.
- **Freshness States:** `LIVE` (≤10s), `DELAYED` (10–30s), `STALE` (>30s), `UPDATING` (initial connect), `DISCONNECTED` (collector off/unreachable).
- **Gateway Fan-Out:** Java `RealtimeController` exposes `/api/v1/realtime/status`, `/api/v1/realtime/snapshot`, and reactive Server-Sent Events `/api/v1/realtime/stream` (no extra Maven deps).
- **Frontend Hook:** `useRealtimeMarket.js` consumes Java SSE only (never port `8000`) and closes the stream automatically when the tab is hidden.

## Scaling Target (30–50 Pairs & Multi-Instance)
- Replace in-memory `MarketHub` pub/sub with Redis Pub/Sub or NATS so multiple stateless Java/Python instances share one collector pool.
- Verify exchange commercial data redistribution licensing before serving paying customers.
