# QUANT AI — Java 21 Spring Boot API Gateway Reference (Phase 3)

> **Paper-Trading Only:** The Java gateway is a **stateless REST gateway and orchestration layer** in front of Python FastAPI. It contains **no SQLite access, no Binance client, no private exchange credentials, no authentication layer yet, and no live order execution**.

**Artifact:** `com.quantai:quant-ai-gateway:0.1.0`  
**Runtime:** Java 21 (OpenJDK Temurin `21.0.13.1`), Spring Boot `3.4.5` (`spring-boot-starter-webflux`, `spring-boot-starter-validation`, `spring-boot-starter-actuator`)  
**Gateway Address:** `http://127.0.0.1:8080`  
**Upstream FastAPI Address:** `http://127.0.0.1:8000`

---

## 1. Architecture Overview

```text
React + Vite (http://localhost:5173)
        │  REST /api/v1/* (CORS restricted)
        ▼
Java 21 Spring Boot Gateway (http://127.0.0.1:8080)
  - Pure WebFlux (Reactor Netty) + non-blocking WebClient
  - Zero automatic retries on upstream calls (safe for POST orders)
  - Timeouts: 2s connect, 8s response/read, 5s write, 2 MB codec cap
        │  HTTP JSON (literal /base/quote paths)
        ▼
Python FastAPI AI Engine (http://127.0.0.1:8000)
  - Sole SQLite writer (quant_ai.db, WAL mode)
  - Public Binance market data (read-only), indicators, signals, paper trading
```

### Package Layout (`backend-java/src/main/java/com/quantai/gateway`)
- `config/` — `AiEngineProperties`, `CorsProperties`, `CorsConfig` (`CorsWebFilter`), `WebClientConfig`
- `client/` — `AiEngineClient`, `SymbolPathEncoder` (validates `^[A-Z0-9]{2,10}/[A-Z0-9]{2,10}$` and preserves literal `/`)
- `dto/` — Java 21 `record` DTOs: `ServiceStatusDto`, `ApiErrorResponse`, `SystemDtos`, `MarketDtos`, `PaperDtos`, `DashboardSummaryDto`
- `service/` — `MarketGatewayService`, `PaperTradingGatewayService`, `DashboardOrchestrationService`
- `controller/` — `HealthController`, `MarketController`, `PaperTradingController`, `DashboardController`
- `exception/` — `AiEngineException`, `AiEngineTimeoutException`, `AiEngineUnavailableException`, `GlobalExceptionHandler`

---

## 2. Startup & Configuration

### Build & Run (Windows PowerShell, 8 GB RAM tuned)
```powershell
cd backend-java
.\mvnw.cmd -B -o clean package          # Offline build & tests (after initial cache)
.\scripts\run-local.ps1                 # Runs JAR with -Xms128m -Xmx384m
```

### Environment Variables
| Variable | Default | Description |
|---|---|---|
| `QUANT_GATEWAY_HOST` | `127.0.0.1` | Local bind address |
| `QUANT_GATEWAY_PORT` | `8080` | Gateway HTTP port |
| `QUANT_AI_ENGINE_URL` | `http://127.0.0.1:8000` | Upstream FastAPI base URL |
| `QUANT_AI_ENGINE_CONNECT_TIMEOUT_MS` | `2000` | Reactor Netty connect timeout |
| `QUANT_AI_ENGINE_RESPONSE_TIMEOUT_MS` | `8000` | WebClient response timeout |
| `QUANT_AI_ENGINE_READ_TIMEOUT_MS` | `8000` | Netty read timeout |
| `QUANT_AI_ENGINE_MAX_MEMORY_BYTES` | `2097152` | Max in-memory codec buffer (`2 MB`) |
| `QUANT_GATEWAY_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Allowed CORS origins (comma-separated) |

Actuator exposes `health` and `info` only (`management.endpoint.health.show-details: never`).

---

## 3. Implemented Endpoints

### 3.1 Gateway Self-Health
| Method | Java Path | Upstream | Notes |
|---|---|---|---|
| `GET` | `/` | Local | Service metadata (`quant-ai-gateway`, `status: "running"`, `mode: "paper-trading"`, `version: "0.1.0"`) |
| `GET` | `/health` | Local | Gateway process liveness (`status: "healthy"`) |
| `GET` | `/actuator/health` | Local | Spring Boot Actuator status (`{"status":"UP"}`) |
| `GET` | `/api/v1/health` | `GET /health` | Combined health; degrades gracefully (`status: "degraded"`) if FastAPI is unreachable/timeout |

### 3.2 Market, Indicators, Signals & Updater (Read-Only)
| Method | Java Path | Upstream Path | Query / Validation |
|---|---|---|---|
| `GET` | `/api/v1/updater/status` | `GET /updater/status` | `?timeframe=15m` |
| `GET` | `/api/v1/markets` | `GET /markets` | All configured ticker entries |
| `GET` | `/api/v1/market/{base}/{quote}` | `GET /market/{base}/{quote}` | Literal slash path (e.g., `/BTC/USDT`) |
| `GET` | `/api/v1/historical/{base}/{quote}` | `GET /historical/{base}/{quote}` | `?timeframe=15m&limit=100` (`limit` 1..500) |
| `GET` | `/api/v1/indicators/{base}/{quote}` | `GET /indicators/{base}/{quote}` | `?timeframe=15m` |
| `GET` | `/api/v1/signals/{base}/{quote}` | `GET /signals/{base}/{quote}` | `?timeframe=15m` |
| `GET` | `/api/v1/signals/scan` | `GET /scan-signals` | `?timeframe=15m` |

### 3.3 Paper-Trading Proxy (Stateless Pass-Through)
All accounting, fee/slippage calculations, risk checks, and SQLite writes remain exclusively in FastAPI. **Zero retries are performed on any `POST` request.**

| Method | Java Path | Upstream Path | Query / Body |
|---|---|---|---|
| `GET` | `/api/v1/paper/portfolio` | `GET /paper/portfolio` | `?price_source=latest_candle\|ticker` |
| `POST` | `/api/v1/paper/portfolio/reset` | `POST /paper/portfolio/reset` | `{"confirm": true, "initial_capital": 500.0}` |
| `GET` | `/api/v1/paper/positions` | `GET /paper/positions` | `?price_source=latest_candle\|ticker` |
| `POST` | `/api/v1/paper/orders` | `POST /paper/orders` | `PaperOrderRequest` (`notional_usdt` OR `quantity`, optional `slippage_bps`, SL/TP, `price_source`, `source`) |
| `GET` | `/api/v1/paper/orders` | `GET /paper/orders` | `?limit=50&status=&symbol=` (`limit` 1..500) |
| `GET` | `/api/v1/paper/trades` | `GET /paper/trades` | `?limit=50&symbol=` (`limit` 1..500) |
| `GET` | `/api/v1/paper/equity-curve` | `GET /paper/equity-curve` | `?limit=200` (`limit` 1..1000) |
| `GET` | `/api/v1/paper/risk/status` | `GET /paper/risk/status` | `?price_source=latest_candle\|ticker` |
| `POST` | `/api/v1/paper/risk/reset-halt` | `POST /paper/risk/reset-halt` | `?price_source=latest_candle\|ticker`, `{"confirm": true}` |
| `POST` | `/api/v1/paper/orders/from-signal/{base}/{quote}` | `POST /paper/orders/from-signal/{base}/{quote}` | Optional `PaperSignalOrderRequest` (manual-trigger only) |
| `POST` | `/api/v1/paper/positions/{base}/{quote}/close` | `POST /paper/positions/{base}/{quote}/close` | Optional `PaperClosePositionRequest` (empty body supported) |

### 3.4 Dashboard Summary Orchestration
- `GET /api/v1/dashboard/summary?timeframe=15m&price_source=latest_candle`
- Executes 6 upstream `GET` calls in parallel using Reactor `Mono.zip` (no blocking calls, no duplicate requests):
  1. `sections.portfolio` → `/paper/portfolio`
  2. `sections.positions` → `/paper/positions`
  3. `sections.risk_status` → `/paper/risk/status`
  4. `sections.markets` → `/markets`
  5. `sections.signals` → `/scan-signals`
  6. `sections.updater_status` → `/updater/status`
- **Empty vs. Unavailable contract (`SectionResult<T>`):**
  - Successful empty data: `{"status": "ok", "data": []}` (no error fields).
  - Failed section: `{"status": "timeout"|"unavailable"|"error", "error_code": "...", "error_detail": "..."}` with `data` omitted (never fabricated zeros).
- **Overall status:** `"ok"` (6/6 succeeded), `"degraded"` (1..5 succeeded).
- **Total failure (0/6 succeeded):** returns `504` (all timeout), `503` (any unavailable), or `502` (all upstream `5xx`).

---

## 4. Error Mapping & CORS

| Condition | HTTP Status | Code / Body |
|---|---|---|
| FastAPI `4xx` (`400`, `404`, `409`, `422`) | Preserved verbatim | Upstream JSON object preserved (`detail`, `code`, `order_id`, `status`, `action`, `signal`) |
| Local validation failure (invalid symbol, `limit` out of range) | `400 Bad Request` | `VALIDATION_ERROR` |
| FastAPI `5xx` | `502 Bad Gateway` | `AI_ENGINE_ERROR` (sanitized message; no stack traces/paths) |
| FastAPI unreachable / connection refused | `503 Service Unavailable` | `AI_ENGINE_UNAVAILABLE` |
| Upstream timeout | `504 Gateway Timeout` | `AI_ENGINE_TIMEOUT` |
| Unexpected gateway error | `500 Internal Server Error` | `GATEWAY_INTERNAL_ERROR` (sanitized) |

**CORS (`CorsWebFilter`):** Allows `http://localhost:5173` and `http://127.0.0.1:5173`, methods `GET, POST, OPTIONS`, headers `*`, `allowCredentials: false`, `maxAge: 3600`. Unconfigured origins receive `403 Forbidden`.

---

## 5. Safety Restrictions
- Paper trading only — no live exchange trading or private API credentials anywhere.
- No authentication yet: both services bind to `127.0.0.1` only.
- FastAPI remains the sole SQLite writer; Java never accesses `quant_ai.db` directly.
- Signal-based order execution remains manual-trigger only; market updater stays disabled by default (`QUANT_AI_ENABLE_UPDATER=false`).
