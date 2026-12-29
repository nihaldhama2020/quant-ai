# Detailed Architecture

## Tier Responsibilities

### 1. Presentation Tier (`frontend/`)
- React 19 + Vite SPA with React Router 7.
- Dual-mode UX: `Simple Mode` (default) and `Advanced Mode`, persisted in browser `localStorage`.
- Centralized Axios client (`src/api/client.js`) attaches `Authorization: Bearer <token>` when signed in and enforces zero retries.
- SSE consumer (`src/hooks/useRealtimeMarket.js`) connects to Java `/api/v1/realtime/stream` and pauses when `document.hidden` is true.

### 2. Gateway & SaaS Control Plane (`backend-java/`)
- Spring Boot `3.4.5` pure WebFlux running on Netty (`-Xms128m -Xmx384m` locally).
- **Proxying:** `AiEngineClient` enforces `2s` connect, `8s` read/response timeout, `2 MB` buffer cap, safe `BASE/QUOTE` splitting (`SymbolPathEncoder`), and centralized error mapping (`400`/`404`/`409` preserved; `5xx` → `502`; unreachable → `503`; timeout → `504`).
- **Orchestration:** `DashboardOrchestrationService` aggregates 6 upstream sources in parallel with Reactor `Mono.zip` and controlled partial degradation (never fabricates zero values).
- **SaaS Services:** `AuthService`, `SecurityCrypto`, `EntitlementService`, `PaymentProviderService`, `SecurityHeadersFilter`, `SaasController`, and `SaasStore`.

### 3. Quantitative Engine (`ai-engine/`)
- FastAPI (`main.py`) owning SQLite (`database.py`: `WAL`, `busy_timeout=5000`, `synchronous=NORMAL`, `foreign_keys=ON`).
- **Market Data:** Public CCXT ticker cache (`5s` TTL), gap backfill & disabled-by-default updater (`market_updater.py`), opt-in shared Binance WS collector + bounded `MarketHub` (`realtime/`).
- **Indicators & Signals:** `indicators.py` and `signals.py` (strict completed-candle timing contract).
- **Paper Trading:** `paper_risk.py` (pure rules), `paper_service.py` (serialized write lock), `paper_router.py` (strict regex-validated `X-Quant-Portfolio` tenant scoping).
- **AI Research Agent:** `ai_agent/` (14 modular pure-CPU files + single-job background `ResearchScheduler`).

Related: [`component-architecture.md`](component-architecture.md) · [`data-flow.md`](data-flow.md)
