<div align="center">

# QUANT AI

**Full-Stack Cryptocurrency Market Intelligence, Quantitative Research, and Paper-Trading Platform**

[![Java 21](https://img.shields.io/badge/Java-21-0284c7?style=flat-square)](https://adoptium.net/)
[![Spring Boot 3.4.5](https://img.shields.io/badge/Spring%20Boot-3.4.5-6db33f?style=flat-square)](https://spring.io/projects/spring-boot)
[![Python 3.13](https://img.shields.io/badge/Python-3.13-3776ab?style=flat-square)](https://www.python.org/)
[![FastAPI 0.169.1](https://img.shields.io/badge/FastAPI-0.169.1-009688?style=flat-square)](https://fastapi.tiangolo.com/)
[![React 19](https://img.shields.io/badge/React-19-61dafb?style=flat-square)](https://react.dev/)
[![Vite 6](https://img.shields.io/badge/Vite-6-646cff?style=flat-square)](https://vite.dev/)
[![SQLite WAL](https://img.shields.io/badge/SQLite-WAL%20Mode-003b57?style=flat-square)](https://www.sqlite.org/)
[![Paper Trading Only](https://img.shields.io/badge/Mode-Paper%20Trading%20Only-f59e0b?style=flat-square)](#disclaimer)

[Repository](https://github.com/nihaldhama2020/quant-ai) · [Architecture](#system-architecture) · [Local Setup](#installation-and-local-setup) · [API Reference](#api-documentation) · [Testing](#testing-and-quality) · [Documentation Index](#documentation-index)

</div>

> **Paper Trading Only:** QUANT AI is a simulated spot cryptocurrency research and paper-trading platform built for software engineering, quantitative research, and education. It contains **no private exchange credentials**, **no live order execution**, and **no real-money trading**. Current status: local development MVP (`127.0.0.1`).

QUANT AI brings together a **React 19 + Vite** web interface, a reactive **Java 21 Spring Boot WebFlux** API gateway and SaaS control plane, and a **Python 3.13 FastAPI** quantitative research and simulation engine backed by **SQLite** — designed to run comfortably on an **8 GB RAM Windows workstation** without Docker, Kubernetes, or heavy ML frameworks.

---

## Table of Contents

- [Product Overview](#product-overview)
- [Key Features](#key-features)
- [Screenshots](#screenshots)
- [System Architecture](#system-architecture)
- [Technology Stack](#technology-stack)
- [Project Structure](#project-structure)
- [How the Platform Works](#how-the-platform-works)
- [Installation and Local Setup](#installation-and-local-setup)
- [API Documentation](#api-documentation)
- [Testing and Quality](#testing-and-quality)
- [Current Limitations](#current-limitations)
- [Roadmap](#roadmap)
- [Contribution and License](#contribution-and-license)
- [Disclaimer](#disclaimer)
- [Documentation Index](#documentation-index)

---

## Product Overview

QUANT AI explores how retail-friendly financial UX and disciplined quantitative engineering can coexist in one cohesive full-stack system.

### Problems Addressed *(Product Hypotheses — Not Yet Interview-Validated)*
- Market data, indicator outputs, backtest metrics, and portfolio risk state are typically scattered across separate tools.
- Beginners often struggle to interpret technical terminology (`RSI`, `MACD`, `EMA`, `ATR`, drawdown, profit factor).
- Naive strategy backtests frequently hide trading fees, slippage, look-ahead bias, or overfitting across short windows.
- Portfolio exposure and drawdown limits are rarely tracked transparently alongside strategy research.

### Intended Users & Dual Experience Modes
- **Beginners & Casual Users — Simple Mode *(Default)*:** Presents **Home**, **Markets**, **AI Insights**, **My Portfolio**, and **Learn** using plain-language explanations (e.g., *"Price may be overheated"* alongside underlying metrics), icon + text trend labels, a 5-step skippable onboarding tour, Light/Dark themes, and expandable **Technical details** panels.
- **Traders, Researchers & Engineers — Advanced Mode:** Unlocks the full terminal with **Trading Signals**, the **AI Research Agent** lab, **Positions**, **Orders**, **Trade History**, **Risk Management**, gateway diagnostics, and account/SaaS controls — without losing user state or settings when switching modes.

### Core Capabilities at a Glance
- **Market Analysis:** Public Binance spot market data for `BTC/USDT`, `ETH/USDT`, `BNB/USDT`, `SOL/USDT`, and `XRP/USDT`, historical OHLCV candles, technical indicators, cross-symbol correlations, and causal market-regime classification.
- **Quantitative Research:** Reproducible chronological backtesting, bounded seeded parameter exploration, walk-forward validation, and an explicit 4-tier acceptance gate that rejects weak or under-sampled strategies.
- **Deterministic AI Research Agent:** Tool-grounded analytical assistant with 10 strictly read-only, allowlisted tools and no required external LLM API key.
- **Simulated Paper Trading:** Spot `LONG`-only virtual portfolio accounting with configurable fees, adverse slippage, exposure/drawdown halts, and server-derived multi-tenant isolation.

---

## Key Features

Every item below reflects verified repository code, with its current maturity labeled honestly.

| Area | Status | Verified Capabilities |
|---|---|---|
| **Market Data & Monitoring** | Implemented & locally verified | Public Binance REST tickers & candles (`BTC`, `ETH`, `BNB`, `SOL`, `XRP`/USDT), startup gap detection with bounded backfill (`QUANT_AI_MAX_BACKFILL_DAYS=7`), disabled-by-default background updater (`QUANT_AI_ENABLE_UPDATER=false`), and honest data-freshness indicators (`STALE` when lagged or updater off). |
| **Real-Time Streaming (Opt-In)** | Implemented & locally verified (off by default) | Shared public Binance WebSocket collector (`aiohttp`) feeding an in-memory bounded `MarketHub`, FastAPI `WS /ws/market`, Java SSE `GET /api/v1/realtime/stream`, and React `useRealtimeMarket` hook (`QUANT_AI_ENABLE_REALTIME=false` by default). |
| **Technical Indicators & Signals** | Implemented & locally verified | `EMA_20`, `EMA_50`, `RSI_14`, `MACD` (with signal line), and `ATR_14`. Raw exchange fetches exclude the forming candle; SQLite-backed reads pass `latest_is_completed=True` to avoid double exclusion. Signals emit `LONG`, `SHORT`, `NEUTRAL`, or `INSUFFICIENT_DATA`. |
| **Quantitative Strategy Research** | Implemented & locally verified | `10` documented strategy families in `ai_agent/strategy_researcher.py`, causal trend/volatility regime detector (EMA spread/slope, 20-bar Kaufman Efficiency Ratio, rolling `ATR%` quartiles), SHA-256 experiment deduplication, and persistent SQLite research tables separated from trading records. |
| **Backtesting & Walk-Forward** | Implemented & locally verified | Chronological `50% / 25% / 25%` In-Sample / Validation / Out-of-Sample split, `3`-window walk-forward evaluation, next-bar-open fills, fee/slippage deduction, conservative intra-bar stop-loss-first ordering, and `12` read-only baseline CSV files preserved in `ai-engine/`. |
| **AI Research Agent & Tools** | Implemented & locally verified | `5` modes (`ANALYSIS`, `RESEARCH`, `OPTIMIZATION`, `MONITORING`, `REPORT`), single-job daemon thread scheduler with duplicate-job `409` rejection plus pause/resume/cancel, hard cap of `60` experiments/run, and `10` read-only allowlisted tools (`analyze_market`, `detect_regime`, `get_correlations`, `get_best_strategies`, `get_rejected_strategies`, `compare_strategies`, `explain_baseline`, `get_latest_research_run`, `get_paper_monitoring`, `suggest_next_research`). |
| **Paper Portfolio & Simulated Orders** | Implemented & locally verified | Virtual spot `LONG`-only portfolio (`500 USDT` default capital), `0.1%` fee/side, `5 bps` default adverse slippage/side (`max 100 bps`), manual `POST /api/v1/paper/orders`, manual signal-triggered `from-signal` (executes `LONG` only; never auto-executes `NEUTRAL`/`SHORT`), and server-derived `X-Quant-Portfolio` tenant scoping. |
| **Position, Order & Trade Management** | Implemented & locally verified | Dedicated `/portfolio`, `/positions`, `/orders`, and `/trades` views with filtering/sorting, explicit close-position action, recorded rejection reasons, zero auto-POSTs on page load, zero automatic retries, and confirmation dialogs before every mutating `POST`. |
| **Risk Management & Monitoring** | Implemented & locally verified | Server-enforced guardrails: `10 USDT` min order, `1,000 USDT` / `20%` per-symbol cap, `5` max open positions, `60%` max total exposure, `3%` daily UTC loss halt, and `10%` persistent peak-to-trough drawdown halt. Closing existing positions remains permitted even when halted. |
| **Dashboard, Academy & Analytics** | Implemented & locally verified | Parallel `Mono.zip` dashboard aggregation (`GET /api/v1/dashboard/summary`) with partial-failure degradation (omits failed sections instead of fabricating zeros), Recharts equity/allocation charts, TradingView Lightweight Charts candlesticks, **Learn Academy** (`12` lessons, interactive RSI slider, quiz, glossary), and real-records `/admin` analytics (`ADMIN` role only). |
| **SaaS Auth, RBAC & Control Plane** | Implemented (in-memory runtime store) | PBKDF2-HMAC-SHA256 (`120,000` iterations), HS256 JWT with unique `jti`, refresh-token rotation, `5`-attempt lockout, anti-enumeration password reset, organisations, watchlists, notifications, OWASP response headers, per-IP sliding-window rate limits, and sandbox-only Razorpay/Stripe webhook verification (HMAC + idempotency). |
| **Price Alerts & External Infra** | Partially implemented / Planned | Alert CRUD, ownership checks, and plan-limit enforcement exist; background live-alert evaluator loop, SMTP email delivery, and runtime PostgreSQL (`V1`–`V3` SQL migrations ready) / Redis wiring are not yet connected. |

---

## Screenshots

Captured directly from the locally running application (no mockups or stock images):

| Simple Mode Home (`/`) | AI Research Agent (`/ai-agent`) |
|---|---|
| ![QUANT AI Simple Mode Home](docs/assets/screenshots/home-simple-mode.png) | ![QUANT AI Research Agent](docs/assets/screenshots/ai-research-agent.png) |
| *Beginner-friendly dashboard showing market direction, volatility, deterministic summary, watchlist, virtual portfolio card, and honest `STALE` data badge.* | *Research lab displaying baseline vs. eligible out-of-sample metrics, metric-separation policy, and manual-only research run controls.* |

| Settings & Gateway Diagnostics (`/settings`) |
|---|
| ![QUANT AI Settings and Diagnostics](docs/assets/screenshots/settings-diagnostics.png) |
| *Local preferences (`localStorage`), paper-trading-only notice, gateway URL (`127.0.0.1:8080`), upstream FastAPI health, and updater status.* |

> Additional captures for `/markets`, the expanded Strategy Research Matrix, `/portfolio`, `/risk`, `/learn`, and `/pricing` are not yet included in `docs/assets/screenshots/`.

---

## System Architecture

QUANT AI enforces a strict three-tier architecture so UI presentation, API gateway/security orchestration, and numeric/database ownership remain cleanly separated.

```mermaid
flowchart TB
    Browser["React 19 + Vite Frontend<br/>http://127.0.0.1:5173"]
    GW["Java 21 Spring Boot WebFlux<br/>API Gateway & SaaS Control Plane<br/>http://127.0.0.1:8080"]
    SaasMem["In-Memory SaasStore<br/>(Current Local Runtime)"]
    PG[("PostgreSQL (Planned Runtime)<br/>V1-V3 SQL Migrations Ready")]
    Py["Python 3.13 + FastAPI<br/>Quant Engine, Research Agent & Paper Engine<br/>http://127.0.0.1:8000"]
    SQLite[("SQLite quant_ai.db (WAL Mode)<br/>Sole Writer: FastAPI")]
    BinREST["Binance Public REST API"]
    BinWS["Binance Public WebSocket<br/>(Opt-In Collector)"]

    Browser -->|"HTTP / SSE (Port 8080 only)"| GW
    GW --> SaasMem
    GW -.->|"Planned JDBC wiring"| PG
    GW -->|"WebClient HTTP<br/>+ Server-Derived X-Quant-Portfolio"| Py
    Py --> SQLite
    Py -->|"Public OHLCV & Tickers"| BinREST
    BinWS -.->|"QUANT_AI_ENABLE_REALTIME=true"| Py
```

### Layer Responsibilities

| Layer | Address | Responsibilities |
|---|---|---|
| **React + Vite Frontend** | `127.0.0.1:5173` | Responsive UI (`Simple` & `Advanced` modes), routing, charts, client-side form validation, confirmation modals, `Bearer` token attachment via centralized Axios client. **Communicates exclusively with Java (`8080`).** |
| **Java 21 Spring Boot WebFlux Gateway** | `127.0.0.1:8080` | Reactive proxy (`WebClient`, `2s` connect / `8s` response+read timeout, `2 MB` buffer cap), safe `SymbolPathEncoder` (`BTC/USDT` literals preserved), `Mono.zip` dashboard aggregation with partial-failure degradation, centralized error mapping (`4xx` preserved, `5xx → 502`, unreachable → `503`, timeout → `504`), CORS, security headers, rate limiting, JWT/RBAC, entitlements, sandbox billing, and SSE relay. **Never accesses `quant_ai.db`.** |
| **Python FastAPI Quant Engine** | `127.0.0.1:8000` | Market-data ingestion & gap backfill, opt-in Binance WS collector (`MarketHub`), indicator & signal computation, backtesting, AI Research Agent, deterministic chat tools, paper-trading execution, and risk guardrails. **Sole writer to SQLite (`quant_ai.db`).** |
| **SQLite (`WAL` Mode)** | `ai-engine/quant_ai.db` | Stores historical `market_candles`, `paper_*` trading tables, and additive `agent_*` research-memory tables. Isolated from SaaS user/billing records. |

### Core Architectural Invariants
1. **Frontend → Java only:** React never calls FastAPI (`8000`) or Binance directly.
2. **Sole SQLite writer:** Only Python FastAPI opens and writes `quant_ai.db`, avoiding multi-process SQLite locking on Windows.
3. **Server-derived tenant scoping:** `PaperTradingController` derives `X-Quant-Portfolio` from the verified JWT subject and ignores client-supplied `X-Quant-Portfolio` headers.
4. **No automatic POST retries:** Neither Axios nor Spring `WebClient` retries mutating requests, protecting simulated order execution from duplicate fills.

---

## Technology Stack

Versions below are verified directly from `frontend/package.json`, `backend-java/pom.xml`, `ai-engine/requirements.txt` (exact `==` pins matching the local `.venv`), `ai-engine/requirements-dev.txt` (version ranges), and locally installed Python packages where noted.

| Category | Technologies & Verified Versions |
|---|---|
| **Frontend** | React `^19.0.0`, React DOM `^19.0.0`, Vite `^6.2.3`, React Router `^7.4.0`, Axios `^1.8.4`, TradingView Lightweight Charts `^5.0.0`, Recharts `^2.15.1`, Lucide React `^0.487.0`, Vanilla CSS |
| **Backend Gateway** | Java `21` (OpenJDK / Eclipse Temurin), Spring Boot `3.4.5` (`spring-boot-starter-webflux`, `spring-boot-starter-validation`, `spring-boot-starter-actuator`), Reactor Netty, JDK 21 `PBKDF2WithHmacSHA256` / `HmacSHA256` (`SecurityCrypto`), Maven Wrapper (`mvnw` / `mvnw.cmd`) |
| **Quantitative Engine** | Python `3.13` (`3.13.3` installed), exact pins in `requirements.txt`: FastAPI `0.169.1`, Uvicorn `0.58.0`, Pydantic `2.14.4`, SQLAlchemy `2.1.10`, Pandas `3.1.2`, NumPy `2.5.5`, CCXT `4.5.99`, Requests `2.34.2`, `python-dotenv` `1.2.5`; unpinned local package: `aiohttp` `3.14.5` *(used by opt-in `realtime/ws_collector.py`; present in local `.venv` via environment, not yet explicitly pinned in `requirements.txt`)* |
| **Database & Storage** | SQLite (`WAL` mode) for quantitative/paper/agent data; PostgreSQL Flyway-style SQL migrations (`V1`–`V3`) prepared in `backend-java/src/main/resources/db/migration/` for future SaaS persistence; browser `localStorage` for UI preferences & Academy progress |
| **Testing & Dev Tools** | Python (`requirements-dev.txt` ranges): `pytest` `>=8.0,<9.0` (`8.4.2` installed), `httpx` `>=0.27,<1.0` (`0.29.0` installed) · Java: `spring-boot-starter-test` (JUnit 5), `reactor-test`, OkHttp `mockwebserver` (`4.12.0`) · Frontend: Vitest (`^3.1.1`), Testing Library (`@testing-library/react` `^16.3.0`, `@testing-library/jest-dom` `^6.6.3`), `jsdom` (`^26.0.0`), ESLint (`^9.22.0`) |

---

## Project Structure

```text
quant-ai/
├── .github/                              # Bug/feature/docs issue templates & PR template
├── ai-engine/                            # Python 3.13 FastAPI Quant Engine (sole SQLite writer)
│   ├── ai_agent/                         # Modular CPU-first AI Quant Research Agent (14 modules)
│   │   ├── agent_core.py                 # 5-mode orchestrator & deterministic tool-grounded chat
│   │   ├── agent_memory.py               # Thread-locked SQLite research history
│   │   ├── agent_models.py               # Additive agent_* SQLAlchemy tables
│   │   ├── agent_router.py               # FastAPI /agent/* endpoints (incl. /export)
│   │   ├── agent_scheduler.py            # Single-job daemon runner (pause/resume/cancel)
│   │   ├── agent_tools.py                # 10 read-only allowlisted research tools
│   │   ├── market_analyzer.py            # 15m loader, 1h/4h resampling, data quality, correlations
│   │   ├── performance_evaluator.py      # Chronological simulator with fee/slippage & SL-first fills
│   │   ├── regime_detector.py            # Causal trend & volatility classifier
│   │   ├── risk_analyst.py               # Overfitting checks & 4-tier acceptance gate
│   │   ├── strategy_optimizer.py         # Bounded seeded parameter sampler (IS + Val ranking only)
│   │   └── strategy_researcher.py        # 10 strategy families, 50/25/25 split, 3-window walk-forward
│   ├── realtime/                         # Opt-in public Binance WS collector, MarketHub, WS route
│   ├── reports/                          # Output directory for new exports (.gitkeep tracked)
│   ├── tests/                            # 9 offline pytest test modules
│   ├── config.py                         # Centralized env-overridable paper & risk defaults
│   ├── database.py                       # SQLAlchemy SQLite engine (WAL mode)
│   ├── indicators.py / signals.py        # Core technical indicators & completed-candle signals
│   ├── market_updater.py                 # Gap detection, bounded backfill & opt-in updater
│   ├── paper_models.py / paper_risk.py / paper_service.py / paper_router.py / paper_schemas.py
│   ├── backtest*.py / compare_*.py       # Historical backtest & diagnostic scripts
│   ├── *.csv                             # 12 preserved read-only historical baseline CSV files
│   ├── main.py                           # FastAPI app entrypoint & lifespan wiring
│   └── requirements.txt / requirements-dev.txt / .env.example
├── backend-java/                         # Java 21 Spring Boot 3.4.5 WebFlux API Gateway
│   ├── scripts/run-local.ps1             # Local JVM launcher (-Xms128m -Xmx384m)
│   ├── src/main/java/com/quantai/gateway/
│   │   ├── client/                       # AiEngineClient & SymbolPathEncoder
│   │   ├── config/                       # WebClientConfig, CorsConfig, typed properties
│   │   ├── controller/                   # Health, Market, PaperTrading, Dashboard, Agent, Realtime
│   │   ├── dto/                          # Java 21 record DTOs
│   │   ├── exception/                    # Centralized GlobalExceptionHandler & typed exceptions
│   │   ├── saas/                         # Auth, JWT/PBKDF2, SaasStore, RBAC, billing, headers
│   │   └── service/                      # Gateway & Mono.zip dashboard orchestration services
│   ├── src/main/resources/
│   │   ├── application.yml               # Local bind (127.0.0.1:8080), timeouts, Actuator config
│   │   └── db/migration/                 # V1, V2, V3 PostgreSQL SQL migrations (not wired yet)
│   ├── src/test/java/                    # 12 offline JUnit 5 / MockWebServer test classes
│   ├── mvnw / mvnw.cmd / pom.xml / .env.example
├── frontend/                             # React 19 + Vite 6 single-page application
│   ├── src/
│   │   ├── api/                          # Centralized Axios client (port 8080 only), quant/saas APIs
│   │   ├── components/                   # Charts, tables, ConfirmDialog, Onboarding, agent panels
│   │   ├── context/                      # AppContext (Simple/Advanced, theme) & AuthContext
│   │   ├── hooks/                        # usePollingQuery & useRealtimeMarket (SSE)
│   │   ├── pages/                        # 17 route pages (Dashboard, Markets, AI Insights, etc.)
│   │   ├── styles/                       # Modular CSS theme & layout stylesheets
│   │   ├── test/                         # 5 offline Vitest test suites + setup.js
│   │   └── utils/                        # Constants, formatters, plain-language translations
│   └── package.json / vite.config.js / .env.example
├── docs/                                 # Architecture, technical, product, research & API docs
│   └── assets/screenshots/               # 3 verified PNG screenshots
├── CHANGELOG.md
├── CODE_OF_CONDUCT.md
├── CONTRIBUTING.md
├── README.md
└── SECURITY.md
```

---

## How the Platform Works

```mermaid
sequenceDiagram
    actor User
    participant UI as React Frontend (5173)
    participant GW as Java Gateway (8080)
    participant PY as FastAPI Engine (8000)
    participant DB as SQLite quant_ai.db

    User->>UI: Open Dashboard / Markets
    UI->>GW: GET /api/v1/dashboard/summary
    par Parallel Mono.zip Calls
        GW->>PY: GET /paper/portfolio & /paper/risk/status
        GW->>PY: GET /markets & /scan-signals
        GW->>PY: GET /updater/status & /paper/positions
    end
    PY->>DB: Read completed candles & paper state
    PY-->>GW: JSON responses
    GW-->>UI: Aggregated summary (status: ok or degraded)

    User->>UI: Submit manual paper order (confirms dialog)
    UI->>GW: POST /api/v1/paper/orders (Bearer JWT, no retry)
    GW->>GW: Derive X-Quant-Portfolio from JWT (ignore spoofed header)
    GW->>PY: Forward POST (single attempt, zero retry)
    PY->>PY: Validate risk limits, fee (0.1%) & slippage (5 bps)
    PY->>DB: Record filled or rejected order + updated equity
    PY-->>GW: Order response (200/400/409 preserved)
    GW-->>UI: Result & clear rejection reason if blocked
```

1. **Market-Data Flow:** Completed `15m` candles for 5 Binance spot pairs live in SQLite (`market_candles`). When `QUANT_AI_ENABLE_UPDATER=true`, FastAPI runs bounded startup gap backfill and periodic polling; when `QUANT_AI_ENABLE_REALTIME=true`, `ws_collector.py` shares a single public Binance WebSocket connection through `MarketHub`, relayed to the browser via Java SSE (`/api/v1/realtime/stream`).
2. **API Communication:** `frontend/src/api/client.js` targets only `VITE_API_BASE_URL` (`http://127.0.0.1:8080`) with zero automatic retries and attaches a `Bearer` token when signed in. Java validates symbols with `SymbolPathEncoder`, forwards requests over Reactor Netty `WebClient`, and maps upstream failures cleanly without leaking stack traces.
3. **Quantitative Research Flow:** Completed `15m` bars are loaded read-only and resampled in memory into completed `1h`/`4h` bars. Each candidate runs through a `50/25/25` chronological split and `3`-window walk-forward evaluation (`strategy_optimizer.py` ranks strictly on IS + Validation, never untouched OOS). On the ~90-day local dataset, **`0/30` experiments passed `VALIDATED FOR PAPER TRADING`** (`2` reached `RESEARCH CANDIDATE`: `macd_confirmation 1h` OOS PF `1.29` [55 trades], `ema_crossover 15m` OOS PF `1.05` [159 trades]; historical baseline PF is `0.356`).
4. **AI Agent Operation:** The agent executes manually triggered jobs on a single daemon thread (never auto-starting on boot or page load), persists results in `agent_*` SQLite tables, and answers chat questions deterministically using only the `10` allowlisted read-only tools — zero `eval`/`exec`, shell commands, raw SQL, or filesystem access.
5. **Paper-Trading Flow:** Every `POST` requires explicit user confirmation in the UI. FastAPI validates minimum notional, position caps, max open positions, total exposure, daily loss halt, and persistent drawdown halt before recording either a simulated fill or a rejected order with its reason. Closing positions stays available even while halted.

---

## Installation and Local Setup

**Prerequisites (Windows PowerShell — no Docker required):**
- **Python** `3.13`
- **OpenJDK / Eclipse Temurin** `21` (`JAVA_HOME` configured)
- **Node.js & npm** (for Vite 6)
- **Git** *(global Maven is **not** required; `backend-java\mvnw.cmd` is included)*

### 1. Clone and Install Dependencies

```powershell
# Clone repository
git clone https://github.com/nihaldhama2020/quant-ai.git
cd quant-ai

# Python quantitative engine (.venv)
cd ai-engine
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env

# Java 21 API Gateway (Maven Wrapper downloads Maven automatically on first run)
cd ..\backend-java
Copy-Item .env.example .env
.\mvnw.cmd -B test

# React + Vite frontend
cd ..\frontend
Copy-Item .env.example .env
npm install
```

### 2. Start All Three Services (3 PowerShell Terminals)

```powershell
# Terminal 1 — Python FastAPI Quant Engine (http://127.0.0.1:8000)
cd ai-engine
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

```powershell
# Terminal 2 — Java 21 Spring Boot Gateway (http://127.0.0.1:8080, tuned for 8 GB RAM)
cd backend-java
.\mvnw.cmd -B -o clean package
.\scripts\run-local.ps1
# (Equivalent: java -Xms128m -Xmx384m -jar target\quant-ai-gateway-0.1.0.jar)
```

```powershell
# Terminal 3 — React + Vite Frontend (http://127.0.0.1:5173)
cd frontend
npm run dev -- --host 127.0.0.1
```

Open **`http://127.0.0.1:5173/`** in your browser. All services bind strictly to `127.0.0.1`.

### Key Environment Variables *(Placeholder Templates in `*/.env.example`)*

| Service | Variable | Default | Purpose |
|---|---|---|---|
| Python | `QUANT_AI_DB_PATH` | `quant_ai.db` | SQLite database path |
| Python | `QUANT_AI_PAPER_INITIAL_CAPITAL` | `500.0` | Default virtual capital (`USDT`) |
| Python | `QUANT_AI_PAPER_FEE_RATE` | `0.001` | Fee rate per side (`0.1%`) |
| Python | `QUANT_AI_PAPER_SLIPPAGE_BPS` | `5.0` | Default adverse slippage per side (`bps`) |
| Python | `QUANT_AI_PAPER_MAX_POSITION_USDT` / `_PCT` | `1000.0` / `20.0` | Per-symbol exposure cap |
| Python | `QUANT_AI_PAPER_MAX_OPEN_POSITIONS` | `5` | Max simultaneous open positions |
| Python | `QUANT_AI_PAPER_MAX_TOTAL_EXPOSURE_PCT` | `60.0` | Portfolio exposure cap (`%`) |
| Python | `QUANT_AI_PAPER_MAX_DAILY_LOSS_PCT` / `_DRAWDOWN_PCT` | `3.0` / `10.0` | Daily UTC loss & persistent drawdown halts |
| Python | `QUANT_AI_ENABLE_UPDATER` | `false` | Opt-in background candle polling/backfill |
| Python | `QUANT_AI_ENABLE_REALTIME` | `false` | Opt-in public Binance WebSocket collector |
| Java | `QUANT_GATEWAY_HOST` / `QUANT_GATEWAY_PORT` | `127.0.0.1` / `8080` | Gateway bind address & port |
| Java | `QUANT_AI_ENGINE_URL` | `http://127.0.0.1:8000` | Upstream FastAPI base URL |
| Java | `QUANT_GATEWAY_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed frontend origins |
| Java | `QUANT_JWT_SECRET` | *(ephemeral locally)* | HS256 signing secret (`>= 32` bytes required in production) |
| Frontend | `VITE_API_BASE_URL` | `http://127.0.0.1:8080` | Java gateway endpoint |

---

## API Documentation

All browser requests go through the **Java 21 Spring Boot Gateway** (`http://127.0.0.1:8080`).

### Verified Java Gateway Endpoints

| Group | Method & Path | Purpose |
|---|---|---|
| **Health & Updater** | `GET /`, `GET /health`, `GET /actuator/health`, `GET /api/v1/health`, `GET /api/v1/updater/status` | Gateway & FastAPI health, updater lag/freshness |
| **Realtime Stream** | `GET /api/v1/realtime/status`, `GET /api/v1/realtime/snapshot`, `GET /api/v1/realtime/stream` | Opt-in WS collector status, snapshot & SSE stream |
| **Markets & Signals** | `GET /api/v1/markets`, `GET /api/v1/market/{base}/{quote}`, `GET /api/v1/historical/{base}/{quote}`, `GET /api/v1/indicators/{base}/{quote}`, `GET /api/v1/signals/{base}/{quote}`, `GET /api/v1/signals/scan` | Public prices, OHLCV candles, indicators & completed-candle signals |
| **Dashboard Aggregation** | `GET /api/v1/dashboard/summary` | Parallel `Mono.zip` summary with partial-failure degradation |
| **Paper Trading** | `GET /api/v1/paper/portfolio`, `POST /api/v1/paper/portfolio/reset`, `GET /api/v1/paper/positions`, `POST /api/v1/paper/orders`, `GET /api/v1/paper/orders`, `GET /api/v1/paper/trades`, `GET /api/v1/paper/equity-curve`, `GET /api/v1/paper/risk/status`, `POST /api/v1/paper/risk/reset-halt`, `POST /api/v1/paper/orders/from-signal/{base}/{quote}`, `POST /api/v1/paper/positions/{base}/{quote}/close` | Simulated spot `LONG`-only portfolio, risk status, manual orders & closes (tenant-scoped via JWT) |
| **AI Research Agent** | `GET /api/v1/agent/status`, `GET /api/v1/agent/analysis`, `POST /api/v1/agent/research/start`, `GET /api/v1/agent/research/jobs/{runId}`, `POST /api/v1/agent/research/{pause,resume,cancel}`, `GET /api/v1/agent/history`, `GET /api/v1/agent/strategies`, `GET /api/v1/agent/strategies/compare`, `GET /api/v1/agent/strategies/{strategyId}`, `GET /api/v1/agent/monitoring`, `GET /api/v1/agent/report`, `POST /api/v1/agent/chat`, `GET /api/v1/agent/chat/history` | Research job lifecycle, experiment retrieval, monitoring, reports & deterministic chat |
| **SaaS Control Plane** | `POST /api/v1/auth/{register,verify-email,login,refresh,logout,forgot-password,reset-password}`, `GET/PUT /api/v1/profile`, `DELETE /api/v1/account`, `GET/POST /api/v1/orgs`, `GET /api/v1/orgs/{orgId}`, `GET/POST /api/v1/watchlists`, `DELETE /api/v1/watchlists/{id}`, `GET/POST /api/v1/alerts`, `DELETE /api/v1/alerts/{id}`, `GET /api/v1/notifications`, `POST /api/v1/notifications/{id}/read`, `GET /api/v1/billing/{plans,subscription,history}`, `POST /api/v1/billing/{checkout,cancel,webhooks/{provider}}`, `GET /api/v1/admin/analytics` | Auth, RBAC, orgs, watchlists, alert rules, notifications, sandbox billing & admin analytics |

> **FastAPI-only note:** Python `agent_router.py` also implements `GET /agent/strategies/{strategy_id}/export`, which is not yet proxied in Java's `AgentController.java`.

Detailed contracts: [`docs/java-gateway-api.md`](docs/java-gateway-api.md) · [`docs/paper-trading-api.md`](docs/paper-trading-api.md) · [`docs/phase5-api-reference.md`](docs/phase5-api-reference.md) · [`docs/technical/api-reference.md`](docs/technical/api-reference.md).

---

## Testing and Quality

All automated tests run **offline** without calling Binance or a live backend:
- **Python (`ai-engine/tests/`, 9 files):** Temporary SQLite databases and mocked exchange data verifying completed-candle timing, gap backfill, schema migrations, paper accounting & risk halts, agent research & read-only tools, WS parsing, and tenant isolation.
- **Java 21 (`backend-java/src/test/java/`, 12 classes):** Spring Boot context/config, `SymbolPathEncoder`, OkHttp `MockWebServer` integration tests, zero-retry POST checks, `Mono.zip` partial failure degradation, JWT/PBKDF2/lockout/webhook HMAC verification, and tenant header enforcement.
- **Frontend (`frontend/src/test/`, 5 test suites):** Formatting & API URL safety, route rendering proving **zero automatic `POST`s on load**, confirmation dialog gates, Simple/Advanced mode toggle, pricing currency switch, Academy progress, and anti-enumeration forgot-password UX.

### Run the Suites

```powershell
# Python offline suite
cd ai-engine
.\.venv\Scripts\python.exe -m pytest -v

# Java 21 offline suite
cd backend-java
.\mvnw.cmd -B -o test

# Frontend lint, unit/route tests, and production build
cd frontend
npm run lint
npm test
npm run build
```

### Latest Verified Results
- **Python (`pytest -v`):** **`62/62` passed** *(1 preexisting Starlette `httpx2` deprecation warning)*
- **Java 21 (`.\mvnw.cmd -B -o test`):** **`47/47` passed** (`BUILD SUCCESS`) *(non-fatal JDK 21 Mockito dynamic-agent notice)*
- **Frontend:** ESLint **`0` errors / `0` warnings**, Vitest **`29/29` passed** (`5` test files), Vite production build **succeeded**
- **Data Integrity:** All **`12/12`** historical baseline CSV SHA-256 hashes verified unchanged
- **Docs & Repo Hygiene:** All `56` Markdown files verified with `0` broken relative links; `.env`, `*.db`, `.venv`, `node_modules`, `target`, and `dist` excluded via `.gitignore`

---

## Current Limitations

- **Paper trading only:** No live order execution, exchange API keys, margin, shorting, or order-book depth simulation.
- **Experimental quantitative results:** **`0` of `30`** Phase 5 experiments reached `VALIDATED FOR PAPER TRADING` (`2` reached `RESEARCH CANDIDATE`). Historical 15m baseline Profit Factor is **`0.356`**. No strategy is claimed to be profitable or validated for live use.
- **Short candle horizon & high friction:** Local data covers ~90 days (`2026-09-29` → `2026-12-28`); `0.1%` fee + `5 bps` slippage per side (`~0.30%` round-trip) dominates small `15m` price swings.
- **In-memory SaaS persistence:** `SaasStore` currently stores users, sessions, orgs, watchlists, alerts, billing records, and audits in memory. PostgreSQL `V1`–`V3` SQL migrations are written, **not** yet wired at runtime.
- **Missing external integrations:** Redis caching/distributed rate limiting, SMTP email delivery, and a live background price-alert evaluator are not yet implemented. Billing is **sandbox-only**.
- **Minor packaging/proxy gaps:** `aiohttp` (`3.14.5`, used by opt-in `ws_collector.py`) is not yet explicitly pinned in `ai-engine/requirements.txt`, and FastAPI's `GET /agent/strategies/{strategy_id}/export` is not yet proxied by Java's `AgentController.java`.
- **Local-only runtime:** Services bind to `127.0.0.1`. Cloud deployment, TLS termination, external penetration testing, and legal/regulatory reviews have not been performed.

---

## Roadmap

*All items below are planned future work and are not yet implemented.*

1. Wire PostgreSQL (`V1`–`V3` migrations) and Redis behind `SaasStore` and distributed rate limiting.
2. Pin `aiohttp` explicitly in `ai-engine/requirements.txt` and proxy `GET /agent/strategies/{strategy_id}/export` through Java's `AgentController`.
3. Add SMTP integration for verification, password-reset, and alert emails.
4. Implement a background real-time evaluator for saved price/volatility alert rules.
5. Expand historical OHLCV storage from ~90 days to ≥ 12–24 months and re-run bounded walk-forward strategy research.
6. Complete security hardening, legal/compliance review, TLS cloud deployment, and merchant onboarding if ever moving beyond local simulation.

---

## Contribution and License

### Contributing
Contributions are welcome for bug fixes, documentation improvements, and offline test coverage. Please read [`CONTRIBUTING.md`](CONTRIBUTING.md), [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md), and [`SECURITY.md`](SECURITY.md) before opening a pull request.
- Branch off `main` using short-lived feature branches (e.g., `feature/<topic>`).
- Keep the three-tier boundary intact (`React → Java → Python → SQLite`) and preserve paper-trading-only safeguards.
- Never commit secrets, `.env` files, SQLite databases, build outputs, or overwrite the `12` baseline CSVs.
- Run the Python, Java, and frontend offline suites before submitting a PR.

### License
**No open-source license is currently provided.** All rights are reserved by the repository owner unless an explicit `LICENSE` file is added. Viewing this repository does not grant permission to copy, modify, redistribute, or use the code commercially.

---

## Disclaimer

QUANT AI is provided strictly for **software development, quantitative research, and educational purposes**. It does **not** execute real-money trades, does **not** guarantee profits or returns, and does **not** constitute financial, investment, tax, or legal advice. Historical backtests and simulated paper-trading results have inherent limitations and do not guarantee future performance.

---

### Documentation Index

- **Architecture:** [`docs/architecture/system-overview.md`](docs/architecture/system-overview.md) · [`docs/architecture/database-design.md`](docs/architecture/database-design.md) · [`docs/architecture/realtime-market-data.md`](docs/architecture/realtime-market-data.md)
- **Technical Guides:** [`docs/technical/local-setup.md`](docs/technical/local-setup.md) · [`docs/technical/api-reference.md`](docs/technical/api-reference.md) · [`docs/technical/security-guide.md`](docs/technical/security-guide.md) · [`docs/technical/testing-and-verification.md`](docs/technical/testing-and-verification.md)
- **Module References:** [`docs/java-gateway-api.md`](docs/java-gateway-api.md) · [`docs/paper-trading-api.md`](docs/paper-trading-api.md) · [`docs/phase5-ai-agent.md`](docs/phase5-ai-agent.md) · [`docs/frontend-guide.md`](docs/frontend-guide.md)
- **Quantitative Research:** [`docs/research/research-results.md`](docs/research/research-results.md) · [`docs/research/backtesting-methodology.md`](docs/research/backtesting-methodology.md) · [`docs/research/known-limitations.md`](docs/research/known-limitations.md) · [`docs/baseline-results.md`](docs/baseline-results.md)
- **Product:** [`docs/product/feature-status.md`](docs/product/feature-status.md) · [`docs/product/product-roadmap.md`](docs/product/product-roadmap.md)
