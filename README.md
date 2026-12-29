# QUANT AI

**AI-Powered Cryptocurrency Intelligence, Quantitative Research and Paper-Trading Platform**

![Java 21](https://img.shields.io/badge/Java-21-0284c7?style=flat-square)
![Spring Boot 3.4.5](https://img.shields.io/badge/Spring%20Boot-3.4.5-6db33f?style=flat-square)
![Python 3.13](https://img.shields.io/badge/Python-3.13-3776ab?style=flat-square)
![FastAPI](https://img.shields.io/badge/FastAPI-0.169.1-009688?style=flat-square)
![React 19](https://img.shields.io/badge/React-19-61dafb?style=flat-square)
![Mode: Paper Trading Only](https://img.shields.io/badge/Mode-Paper%20Trading%20Only-f59e0b?style=flat-square)

> **Status:** Local technical & commercial MVP (not publicly deployed, not accepting live payments, **zero real-money trading**).

---

## Overview

QUANT AI is a full-stack cryptocurrency fintech platform combining **plain-language market intelligence**, **reproducible quantitative research**, **simulated spot paper trading**, **risk analytics**, **beginner education**, and a **multi-user SaaS control plane**.

It is engineered around a strict three-tier local architecture (`React + Vite → Java 21 Spring Boot WebFlux → Python FastAPI → SQLite`) designed to stay lightweight on an **8 GB RAM Windows PC** (~475 MB combined runtime working set measured locally).

## Problem Statement *(Product Hypotheses — Not Yet Interview-Validated)*

The following hypotheses motivate QUANT AI (no formal customer interviews have been conducted yet):
- Cryptocurrency market data and risk metrics are fragmented across tools.
- Beginners struggle to interpret technical indicators (RSI, MACD, EMA, ATR).
- Strategy backtests in retail trading tools often hide transaction costs, slippage, or look-ahead bias.
- Portfolio exposure and drawdown risks are hard to track cleanly alongside research results.
- Professional charting terminals can intimidate non-technical users.

## Solution: Simple Mode & Advanced Mode

QUANT AI applies **progressive disclosure** without sacrificing quantitative depth:
- **Simple Mode (Default):** Clean **Home**, **Markets**, **AI Insights**, **My Portfolio**, and **Learn** views using plain language (e.g., *"Price may be overheated"* instead of bare RSI values), icon + text trend labels, a 5-step skippable Onboarding tour, Light/Dark themes, and expandable **Technical details** toggles.
- **Advanced Mode:** Full quantitative terminal exposing Trading Signals, the AI Research Lab (10 strategy families, walk-forward windows, JSON exports, run controls), Positions, Orders, Trade History, Risk Management, and Gateway diagnostics.

Users switch seamlessly between modes without losing data or preferences.

## Main Features & Actual Implementation Status

| Feature | Status | Notes |
|---|---|---|
| Market Dashboard (Simple & Advanced) | Implemented and locally verified | Real public Binance tickers + SQLite candles; partial-failure degradation in Java `Mono.zip` |
| Binance Public REST Market Data | Implemented and locally verified | Public endpoints only (`BTC`, `ETH`, `BNB`, `SOL`, `XRP` / `USDT`) |
| Real-Time Binance Public WS Collector + SSE Relay | Implemented and locally verified (opt-in) | `QUANT_AI_ENABLE_REALTIME=false` by default; `aiohttp` WS + `MarketHub` + Java SSE `/api/v1/realtime/stream` |
| AI Quant Research Agent (Deterministic) | Implemented and locally verified | 10 read-only allowlisted tools; zero external LLM key required |
| Market-Regime Analysis | Implemented and locally verified | Causal trend + volatility classifier (`BULLISH_TREND`, `BEARISH_TREND`, `SIDEWAYS`, `HIGH/LOW_VOLATILITY`) |
| Strategy Comparisons & Backtesting | Implemented and locally verified | 10 strategy families, 30 stored experiments, chronological 50/25/25 IS/Val/OOS + 3-window Walk-Forward |
| Reproducible Research Exports | Implemented and locally verified | `GET /agent/strategies/{id}/export` + client-side JSON download with provenance & assumptions |
| Simulated Paper Trading & Risk Engine | Implemented and locally verified | 500 USDT default virtual capital, 0.1% fee/side, 5 bps slippage/side, drawdown & daily-loss halts |
| Multi-Tenant Paper Portfolio Isolation | Implemented and locally verified | Server-derived `X-Quant-Portfolio: user:<jwtSub>` header forwarded from Java to FastAPI (spoofed headers ignored) |
| Auth, Password Reset, Orgs & RBAC | Implemented, in-memory local store | PBKDF2-HMAC-SHA256, HS256 JWT with `jti`, refresh rotation, 5-attempt lockout, anti-enumeration reset |
| Watchlists & Price Alert Rules | Partially implemented | CRUD + ownership + plan-limit checks verified; background live alert evaluator not yet built |
| Subscriptions & Payment Provider Abstraction | Implemented (sandbox-only) | `FREE`/`STARTER`/`PRO`/`EXPERT`/`BUSINESS` (INR & USD hypotheses); webhook HMAC + idempotency; **live payments disabled** |
| Email Verification & Alert Delivery (SMTP) | Planned | Requires external SMTP credentials; dev verification token returned in sandbox registration only |
| PostgreSQL & Redis Persistence | Implemented as migrations only | `V1`–`V3` PostgreSQL SQL migrations exist; runtime control plane currently uses in-memory `SaasStore` |
| QUANT AI Academy (`/learn`) | Implemented and locally verified | 12 beginner lessons, interactive RSI slider, 3-question quiz, searchable glossary, `localStorage` progress |
| Admin Analytics (`/admin`) | Implemented (real records only) | `ADMIN` role only (`403` otherwise); zero fake users or revenue |
| Live Public Deployment & Pen-Test | Planned | Not deployed publicly; requires cloud infra, TLS, legal review, and security testing |

## Product Modules

1. **QUANT AI Intelligence** — Deterministic market summaries, indicators, correlations, and regime explanations.
2. **QUANT AI Research** — Chronological backtesting, bounded seeded optimization, walk-forward validation, and JSON report exports. *(Status: 0 strategies currently validated for paper trading.)*
3. **QUANT AI Academy** — Plain-language crypto, market-mechanics, risk, and quantitative research learning centre.
4. **QUANT AI Portfolio** — Simulated spot LONG-only paper-trading portfolio, risk limits, positions, orders, and trade history.
5. **QUANT AI Developer** *(Planned)* — Future metered B2B/API access and organisation workspaces (`V3` schema & org endpoints seeded).

## Screenshots

Captured directly from the running local application (no mockups or stock images):

| Simple Mode Home (`/`) | AI Research Agent (`/ai-agent`) |
|---|---|
| ![QUANT AI Simple Mode Home](docs/assets/screenshots/home-simple-mode.png) | ![QUANT AI Research Agent](docs/assets/screenshots/ai-research-agent.png) |

| Settings & Gateway Diagnostics (`/settings`) |
|---|
| ![QUANT AI Settings and Diagnostics](docs/assets/screenshots/settings-diagnostics.png) |

> **Screenshots still needed:** Markets (`/markets`), Strategy Research Comparisons table (expanded), Paper Portfolio (`/portfolio`), Risk Dashboard (`/risk`), Learn (`/learn`), and Pricing (`/pricing`). To add them, run the stack locally and save PNG captures into `docs/assets/screenshots/`.

## Technology Stack

| Layer | Technologies (Verified From Project Files) | Why Chosen |
|---|---|---|
| Frontend | React `19.0.0`, Vite `6.2.3`, React Router `7.4.0`, Axios `1.8.4`, Lightweight Charts `5.0.0`, Recharts `2.15.1`, Lucide React `0.487.0` | Fast dev server, low RAM usage, clean candlestick + portfolio charts |
| Backend Gateway | Java `21`, Spring Boot `3.4.5` (`webflux`, `validation`, `actuator`), Maven Wrapper | Non-blocking reactive gateway, auth/RBAC, entitlements, SSE relay, `-Xms128m -Xmx384m` |
| Quantitative Engine | Python `3.13`, FastAPI `0.169.1`, Uvicorn `0.58.0`, Pydantic `2.14.4`, SQLAlchemy `2.1.10`, Pandas `3.1.2`, NumPy `2.5.5`, CCXT `4.5.99`, `aiohttp` `3.14.5` | Strong numeric/data ecosystem, async WS client, sole SQLite writer |
| Databases | SQLite (`WAL`, `quant_ai.db`) for quant/paper data; PostgreSQL `V1`–`V3` SQL migrations for future SaaS persistence | Avoids heavy DB server locally while preparing scalable SaaS storage |
| Testing & Tooling | `pytest` `8.4.2`, `httpx` `0.29.0`, JUnit 5 / `reactor-test` / `mockwebserver` `4.12.0`, Vitest `3.1.1`, Testing Library, ESLint `9.22.0` | Fast offline automated verification across all three tiers |

## Architecture

```mermaid
flowchart LR
    User["Browser (React 19 + Vite)\n127.0.0.1:5173"]
    GW["Java 21 Spring Boot WebFlux\nAPI Gateway & SaaS Control Plane\n127.0.0.1:8080"]
    SaasMem["In-Memory SaasStore\n(Current Local Runtime)"]
    PG[("PostgreSQL (Planned Runtime)\nV1-V3 SQL Migrations Ready")]
    PY["Python FastAPI Quant Engine\nResearch Agent + Paper Engine\n127.0.0.1:8000"]
    DB[("SQLite quant_ai.db\nSole Writer: FastAPI")]
    BinREST["Binance Public REST API"]
    BinWS["Binance Public WebSocket\n(Opt-in Collector)"]

    User -->|"HTTP / SSE (never port 8000)"| GW
    GW --> SaasMem
    GW -.->|"Planned JDBC wiring"| PG
    GW -->|"HTTP + Server-Derived\nX-Quant-Portfolio"| PY
    PY --> DB
    PY -->|"Public Market Data"| BinREST
    BinWS -->|"Shared Stream"| PY
```

- **Frontend → Java only:** React never calls Python port `8000` or Binance directly.
- **Python is the sole SQLite writer:** Java never opens `quant_ai.db`.
- **SaaS business data boundary:** Users, sessions, orgs, watchlists, alerts, billing, and audits are separated from quantitative SQLite data.

See full details in [`docs/architecture/system-overview.md`](docs/architecture/system-overview.md).

## Installation (Windows PowerShell)

**Prerequisites:** Python `3.13`, Eclipse Temurin / OpenJDK `21`, Node.js & npm (Maven Wrapper `./mvnw.cmd` is included; global Maven is not required).

```powershell
# 1. Clone and enter project directory
git clone <your-repo-url>
cd quant-ai

# 2. Python quantitative engine virtual environment
cd ai-engine
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env

# 3. Java gateway environment template (Maven Wrapper auto-downloads Maven)
cd ..\backend-java
Copy-Item .env.example .env
.\mvnw.cmd -B test

# 4. React + Vite frontend
cd ..\frontend
Copy-Item .env.example .env
npm install
```

## Running Locally

Open three PowerShell terminals:

```powershell
# Terminal 1 — Python FastAPI Quant Engine (http://127.0.0.1:8000)
cd ai-engine
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
# Optional: set $env:QUANT_AI_ENABLE_REALTIME="true" for live public Binance WS

# Terminal 2 — Java 21 Spring Boot Gateway (http://127.0.0.1:8080)
cd backend-java
.\mvnw.cmd -B -o clean package
java -Xms128m -Xmx384m -jar target\quant-ai-gateway-0.1.0.jar

# Terminal 3 — React + Vite Frontend (http://127.0.0.1:5173)
cd frontend
npm run dev -- --host 127.0.0.1
```

> Restart the Python and Java processes after backend source edits (Java requires rebuilding the JAR with `.\mvnw.cmd -B -o clean package`).

## API Documentation

Primary frontend gateway route groups (`http://127.0.0.1:8080`):
- **Health & Realtime:** `/health`, `/actuator/health`, `/api/v1/health`, `/api/v1/updater/status`, `/api/v1/realtime/{status,snapshot,stream}`
- **Markets & Signals:** `/api/v1/markets`, `/api/v1/market/{base}/{quote}`, `/api/v1/historical/{base}/{quote}`, `/api/v1/indicators/{base}/{quote}`, `/api/v1/signals/{base}/{quote}`, `/api/v1/signals/scan`
- **Paper Trading:** `/api/v1/paper/{portfolio,positions,orders,trades,equity-curve,risk/status}`, `POST /api/v1/paper/orders`, `POST /api/v1/paper/orders/from-signal/{base}/{quote}`, `POST /api/v1/paper/positions/{base}/{quote}/close`
- **Dashboard Aggregation:** `/api/v1/dashboard/summary`
- **AI Research Agent:** `/api/v1/agent/{status,analysis,history,strategies,strategies/compare,strategies/{id},monitoring,report}`, `POST /api/v1/agent/{chat,research/start,research/pause,research/resume,research/cancel}`
- **SaaS Control Plane:** `/api/v1/auth/*`, `/api/v1/profile`, `/api/v1/account`, `/api/v1/orgs`, `/api/v1/watchlists`, `/api/v1/alerts`, `/api/v1/notifications`, `/api/v1/billing/*`, `/api/v1/admin/analytics`

Full references: [`docs/technical/api-reference.md`](docs/technical/api-reference.md), [`docs/java-gateway-api.md`](docs/java-gateway-api.md), [`docs/paper-trading-api.md`](docs/paper-trading-api.md), [`docs/phase5-api-reference.md`](docs/phase5-api-reference.md).

## Testing & Verification

Latest verified suite results:
- **Python (`pytest -v`):** `62/62` passed *(1 preexisting Starlette `httpx2` warning)*
- **Java 21 (`.\mvnw.cmd -B -o test`):** `47/47` passed (`BUILD SUCCESS`)
- **Frontend (`npm run lint`, `npm test -- --run`, `npm run build`):** ESLint `0` errors / `0` warnings, Vitest `29/29` passed, Vite production build succeeded
- **Historical Data Integrity:** All `12/12` original baseline CSV SHA-256 hashes verified unchanged

```powershell
# Python
cd ai-engine; .\.venv\Scripts\python.exe -m pytest -v
# Java
cd backend-java; .\mvnw.cmd -B -o test
# Frontend
cd frontend; npm run lint; npm test -- --run; npm run build
```

## Security

Implemented controls: PBKDF2-HMAC-SHA256 password hashing (120,000 iterations), HMAC-SHA256 JWTs with unique `jti`, refresh-token rotation, 5-attempt lockout, anti-enumeration password reset, server-derived `X-Quant-Portfolio` tenant scoping, `403` ownership checks, OWASP response headers, per-IP sliding-window rate limits, HMAC webhook verification + idempotency, placeholder-only `.env.example` templates, and strictly read-only allowlisted AI chat tools. See [`docs/technical/security-guide.md`](docs/technical/security-guide.md).

## Current Limitations

- SaaS control-plane persistence currently uses **in-memory storage** (`SaasStore`); PostgreSQL `V1`–`V3` migrations are written but not yet wired at runtime.
- Redis is **not** yet integrated (in-memory rate limits & event hub are used locally).
- SMTP email delivery is **not** configured (verification/reset emails are not sent).
- Price-alert CRUD exists, but a background live-alert evaluator loop is **not** yet built.
- Payment integration is **sandbox-only** (no live merchant credentials, zero real charges).
- **Zero strategies have been validated for paper trading** (`2` of `30` experiments reached `RESEARCH CANDIDATE`, `0` reached `VALIDATED FOR PAPER TRADING`; historical 15m baseline Profit Factor is `0.356`).
- Public cloud deployment, TLS termination, external penetration testing, and regulatory/legal reviews have **not** been completed.

## Roadmap

1. Wire PostgreSQL (`V1`–`V3`) and Redis behind `SaasStore` and rate-limiting filters.
2. Add SMTP delivery for email verification, password reset, and alerts.
3. Expand historical candle storage from ~90 days to ≥ 12–24 months and re-run walk-forward validation.
4. Implement the background real-time alert evaluator loop.
5. Complete legal/compliance reviews and sandbox-to-live billing onboarding.
6. Launch staged cloud deployment, monitoring, and Developer API tier.

## License

**No open-source license has been selected yet.** A public GitHub repository without a `LICENSE` file defaults to *all rights reserved* (others may view it where hosted, not reuse/redistribute it). The project owner should intentionally choose between a permissive license (e.g., MIT / Apache-2.0) and a proprietary/source-available license before publishing.

## Disclaimer

QUANT AI is strictly for **research, education, and simulated paper trading**. It does **not** execute real-money orders, does **not** guarantee profits, and is **not** financial, investment, tax, or legal advice. Historical backtest results and simulated paper trades do not guarantee future performance.

---

### Documentation Index

- **Architecture:** [`docs/architecture/system-overview.md`](docs/architecture/system-overview.md)
- **Technical Guides:** [`docs/technical/local-setup.md`](docs/technical/local-setup.md) · [`docs/technical/api-reference.md`](docs/technical/api-reference.md) · [`docs/technical/security-guide.md`](docs/technical/security-guide.md)
- **Product:** [`docs/product/feature-status.md`](docs/product/feature-status.md) · [`docs/product/product-roadmap.md`](docs/product/product-roadmap.md)
- **Quantitative Research:** [`docs/research/research-results.md`](docs/research/research-results.md) · [`docs/research/backtesting-methodology.md`](docs/research/backtesting-methodology.md)
