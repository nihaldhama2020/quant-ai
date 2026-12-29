# QUANT AI — Real-Time Market Data Pipeline

## Architecture
- **Shared Upstream Collector (`ai-engine/realtime/ws_collector.py`):** Opens **one** public Binance combined WebSocket connection (`wss://stream.binance.com:9443/stream`) via `aiohttp` — never per-user exchange connections.
- **Bounded In-Memory Fan-Out (`ai-engine/realtime/market_hub.py`):** Thread-safe pub/sub with drop-oldest queues (max 64 msgs/subscriber), zero SQLite writes per tick.
- **Data Safety:**
  - Rejects negative, zero, NaN, inf, and future-skewed timestamps (> 60s).
  - Deduplicates `(symbol, event_type, event_time_ms)` inside a 512-entry ring cache.
  - Separates `forming_candles` (`is_closed: false`) from `completed_candles` (`is_closed: true`). Incomplete candles never pollute backtests.
  - Reconnects with bounded exponential backoff + random jitter (max 60s) and triggers REST fallback recovery on disconnects.
- **Freshness States:** `LIVE` (≤10s), `DELAYED` (10–30s), `STALE` (>30s), `UPDATING` (initial connect), `DISCONNECTED` (collector off/unreachable).
- **Gateway Relay:** Java `RealtimeController` exposes `/api/v1/realtime/status`, `/api/v1/realtime/snapshot`, and reactive Server-Sent Events `/api/v1/realtime/stream`.
- **Opt-In Flag:** `QUANT_AI_ENABLE_REALTIME=false` by default so offline environments and tests never hit external networks.
