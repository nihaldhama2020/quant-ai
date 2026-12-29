# QUANT AI — Phase 3 Architecture Design (Java 21 Spring Boot API Gateway)

**Stage:** 3.1 — Audit & Design Only (**no Java code implemented yet**)  
**Base State:** Phase 2 complete (47/47 offline pytest checks passing, live GET verification passed)  
**Target Environment:** Windows, 8 GB RAM, Intel i5 / Ryzen 5  
**Trading Mode:** Paper trading only — no private exchange credentials, no live order execution, no Docker/Redis/Kafka

---

## 1. Current State Audit

### 1.1 `backend-java/` Directory
- Path: `backend-java/` (relative to repository root)
- Status: **Completely empty** (no source files, no `pom.xml` / `build.gradle`, no Maven/Gradle wrapper, no `application.yml`, no tests).

### 1.2 Toolchain Compatibility
| Tool | Status | Details |
|---|---|---|
| `java` | Installed | OpenJDK Temurin `21.0.13.1+2 LTS` (64-bit) |
| `javac` | Installed | `21.0.13.1` |
| `JAVA_HOME` | Configured | `C:\Program Files\Eclipse Adoptium\jdk-21.0.13.10002-hotspot\` |
| `mvn` (Maven) | **Not in `PATH`** | Use committed Maven Wrapper (`mvnw`, `mvnw.cmd`, `.mvn/wrapper/`) inside `backend-java/` |
| `gradle` | **Not in `PATH`** | Not required (recommend Maven + `./mvnw`) |

### 1.3 Verified FastAPI Surface (`http://127.0.0.1:8000`, `v0.4.0`)
FastAPI owns SQLite (`quant_ai.db`, WAL mode, sole writer), market data (`ccxt.binance` public API), indicators, signals, and paper-trading execution. **20 existing endpoints:**

**Core / Market / Signals (`main.py` — 9 routes):**
- `GET /`
- `GET /health`
- `GET /updater/status?timeframe=15m`
- `GET /market/{symbol:path}`
- `GET /markets`
- `GET /historical/{symbol:path}?timeframe=15m&limit=100`
- `GET /indicators/{symbol:path}?timeframe=15m`
- `GET /signals/{symbol:path}?timeframe=15m`
- `GET /scan-signals?timeframe=15m`

**Paper Trading (`paper_router.py` — 11 routes):**
- `GET /paper/portfolio?price_source=latest_candle|ticker`
- `POST /paper/portfolio/reset` (`{"confirm": true, "initial_capital": ...}`)
- `GET /paper/positions?price_source=latest_candle|ticker`
- `POST /paper/orders`
- `GET /paper/orders?limit=50&status=&symbol=`
- `GET /paper/trades?limit=50&symbol=`
- `GET /paper/equity-curve?limit=200`
- `GET /paper/risk/status?price_source=latest_candle|ticker`
- `POST /paper/risk/reset-halt?price_source=...` (`{"confirm": true}`)
- `POST /paper/positions/{symbol:path}/close`
- `POST /paper/orders/from-signal/{symbol:path}`

---

## 2. Proposed Service Architecture

Java 21 Spring Boot acts as a **stateless API Gateway and Orchestration Layer** on `http://127.0.0.1:8080`. It does **not** connect to SQLite directly and does **not** call Binance directly.

```mermaid
flowchart LR
    FE["React + Vite Frontend<br/>http://localhost:5173"]
    GW["Java 21 Spring Boot Gateway<br/>http://127.0.0.1:8080<br/>(WebFlux + WebClient)"]
    AI["Python FastAPI AI Engine<br/>http://127.0.0.1:8000<br/>(Sole SQLite Writer)"]
    DB[("SQLite quant_ai.db<br/>(WAL Mode)")]
    BIN["Binance Public API<br/>(Read-Only Market Data)"]

    FE -->|"REST /api/v1/*"| GW
    GW -->|"WebClient (HTTP JSON + Timeouts)"| AI
    AI --> DB
    AI -->|"ccxt public only"| BIN
```

### Why Pure WebFlux + WebClient (Recommended for 8 GB RAM)
- Mixing `spring-boot-starter-web` (Tomcat) **and** `spring-boot-starter-webflux` (Netty) pulls in two HTTP stacks and wastes memory.
- Pure **`spring-boot-starter-webflux`** runs a single lightweight Reactor Netty event loop (a handful of worker threads instead of Tomcat's 200-thread pool), pairs natively with `WebClient` (zero `.block()` calls), and keeps heap tuning tight:
  - Recommended local JVM flags: `-Xms128m -Xmx384m -XX:+UseSerialGC` (or default G1GC capped at `-Xmx384m`), keeping total JVM RSS roughly `~280–450 MB` alongside FastAPI (`~150–250 MB`) and React+Vite dev server (`~200–350 MB`).

---

## 3. Recommended Package Structure (`backend-java/`)

```text
backend-java/
├── mvnw
├── mvnw.cmd
├── .mvn/wrapper/
├── pom.xml
├── scripts/
│   └── run-local.ps1              # Launches with -Xms128m -Xmx384m
└── src/
    ├── main/
    │   ├── java/com/quantai/gateway/
    │   │   ├── QuantAiGatewayApplication.java
    │   │   ├── config/
    │   │   │   ├── AiEngineProperties.java      # @ConfigurationProperties(prefix="quant.ai-engine")
    │   │   │   ├── WebClientConfig.java         # Netty timeouts, baseUrl, codecs
    │   │   │   └── CorsConfig.java              # Strict localhost:5173 / 127.0.0.1:5173 origins
    │   │   ├── client/
    │   │   │   ├── AiEngineClient.java          # Typed WebClient wrapper for FastAPI routes
    │   │   │   └── SymbolPathEncoder.java       # Validated safe path builder for BTC/USDT
    │   │   ├── dto/
    │   │   │   ├── ApiErrorResponse.java        # Unified error envelope
    │   │   │   ├── DashboardSummaryDto.java     # Orchestrated aggregate view
    │   │   │   ├── MarketDtos.java              # Ticker, historical, indicators, signals
    │   │   │   ├── PaperDtos.java               # Portfolio, positions, orders, trades, risk
    │   │   │   └── SystemDtos.java              # Health, updater status
    │   │   ├── service/
    │   │   │   ├── MarketGatewayService.java
    │   │   │   ├── PaperTradingGatewayService.java
    │   │   │   └── DashboardOrchestrationService.java  # Parallel Mono.zip aggregation
    │   │   ├── controller/
    │   │   │   ├── HealthController.java        # /api/v1/health, /api/v1/updater/status
    │   │   │   ├── MarketController.java        # /api/v1/markets, /market, /historical, /indicators, /signals
    │   │   │   ├── PaperTradingController.java  # /api/v1/paper/*
    │   │   │   └── DashboardController.java     # /api/v1/dashboard/summary
    │   │   └── exception/
    │   │       ├── AiEngineException.java       # Preserves upstream HTTP status + JSON code
    │   │       ├── AiEngineUnavailableException.java
    │   │       └── GlobalExceptionHandler.java  # @RestControllerAdvice consistent mapping
    │   └── resources/
    │       ├── application.yml
    │       └── application-local.yml
    └── test/
        ├── java/com/quantai/gateway/
        │   ├── client/AiEngineClientTest.java   # Mocked responses via ExchangeFunction / MockWebServer
        │   ├── controller/PaperTradingControllerTest.java
        │   ├── controller/MarketControllerTest.java
        │   └── service/DashboardOrchestrationServiceTest.java
        └── resources/application-test.yml
```

---

## 4. Minimum Required Dependencies (`pom.xml`)

Parent: **Spring Boot `3.4.x` (or latest stable `3.x` compatible with Java 21)**, `<java.version>21</java.version>`.

**Runtime (minimal — zero DB/cache/security bloat):**
1. `spring-boot-starter-webflux` — Reactor Netty HTTP server + `WebClient`.
2. `spring-boot-starter-validation` — Jakarta Bean Validation (`@Valid`, `@NotBlank`, `@Positive`, `@Pattern`).
3. `spring-boot-starter-actuator` — `/actuator/health` and `/actuator/info` (keep `management.endpoints.web.exposure.include=health,info`).

**Testing (test scope only):**
4. `spring-boot-starter-test` — JUnit 5, `WebTestClient`, Mockito, AssertJ.
5. `io.projectreactor:reactor-test` — `StepVerifier` for reactive client tests.
6. `com.squareup.okhttp3:mockwebserver` — lightweight offline HTTP stub server verifying exact WebClient URLs, timeouts, headers, and error codes without running Python.

**Explicitly excluded:** Lombok (Java 21 `record` DTOs replace it cleanly with zero annotation-processor overhead), Spring Data JPA / SQLite JDBC (FastAPI owns SQLite), Redis, Kafka, Docker, Swagger/Springdoc (optional later if desired).

---

## 5. Java-to-Python Communication Flow (`WebClient`)

### 5.1 Configuration (`application.yml`)
```yaml
server:
  address: 127.0.0.1
  port: 8080

quant:
  ai-engine:
    base-url: ${QUANT_AI_ENGINE_URL:http://127.0.0.1:8000}
    connect-timeout-ms: 2000
    response-timeout-ms: 8000
    read-timeout-ms: 8000
    max-in-memory-size-bytes: 2097152 # 2 MB cap
  cors:
    allowed-origins:
      - http://localhost:5173
      - http://127.0.0.1:5173
```

### 5.2 Timeouts & Connection Guardrails
- Reactor Netty `HttpClient` configured with:
  - `ChannelOption.CONNECT_TIMEOUT_MILLIS = 2000`
  - `responseTimeout(Duration.ofMillis(8000))`
  - `ReadTimeoutHandler(8)` and `WriteTimeoutHandler(5)`
- `ExchangeStrategies` codec limit capped at `2 MB` to protect 8 GB RAM.
- **No blind retries on `POST` orders** (prevents duplicate simulated trades if FastAPI times out after committing!). Safe single-attempt forwarding for `POST`, optional short retry (`0` initially to keep deterministic) for idempotent `GET`.

### 5.3 Safe `{symbol:path}` Handling
FastAPI routes like `/market/BTC/USDT`, `/historical/BTC/USDT`, `/indicators/BTC/USDT`, `/signals/BTC/USDT`, `/paper/positions/BTC/USDT/close`, and `/paper/orders/from-signal/BTC/USDT` use `{symbol:path}` containing a literal `/`.
- **Important WebClient detail:** Do **not** pass `"BTC/USDT"` as a single path template variable if default URI encoding turns `/` into `%2F`.
- Use `SymbolPathEncoder` to validate `^[A-Z0-9]{2,10}/[A-Z0-9]{2,10}$`, split into `base` and `quote`, and build `uriBuilder.path("/market/{base}/{quote}").build(base, quote)` so the outgoing request always hits literal `/market/BTC/USDT` safely (preventing path-traversal injection!).

### 5.4 Error Handling Contract
| Upstream / Client Condition | Gateway HTTP Status | Error Payload |
|---|---|---|
| FastAPI `400` / `404` / `409` / `422` (e.g., `MAX_POSITION_PCT`, `DRAWDOWN_HALT`, `NO_POSITION`) | **Preserved verbatim** | Preserves FastAPI JSON fields (`detail`, `code`, `order_id`, `status`, `action`, `signal`) inside normalized `ApiErrorResponse` (plus `timestamp`, `path`, `source: "ai-engine"`) |
| Gateway Jakarta `@Valid` failure | `400 Bad Request` | `code: "VALIDATION_ERROR"`, field-level errors |
| FastAPI `502` / `5xx` | `502 Bad Gateway` | `code: "AI_ENGINE_ERROR"`, sanitized message |
| FastAPI unreachable / connection refused | `503 Service Unavailable` | `code: "AI_ENGINE_UNAVAILABLE"` |
| FastAPI timeout (`TimeoutException` / `ReadTimeoutException`) | `504 Gateway Timeout` | `code: "AI_ENGINE_TIMEOUT"` |

### 5.5 Orchestration Example (`GET /api/v1/dashboard/summary`)
High-value endpoint unique to the gateway layer so the React+Vite dashboard loads cleanly in **one** round-trip using parallel `Mono.zip(...)`:
- `GET /paper/portfolio?price_source=latest_candle`
- `GET /paper/positions?price_source=latest_candle`
- `GET /scan-signals?timeframe=15m`
- `GET /updater/status?timeframe=15m`
- `GET /paper/risk/status?price_source=latest_candle`
Returns partial-degradation flags if one non-critical sub-call fails (e.g., `scan-signals` unavailable still returns portfolio & risk state!).

### 5.6 Health Checks
- `GET /actuator/health` — Spring Boot process liveness + custom reactive `AiEngineHealthIndicator` probing FastAPI `GET /health` (2s timeout), reporting `UP` or `DOWN` with `"aiEngine": "UP|DOWN"`.
- `GET /api/v1/health` — unified JSON combining gateway status (`"mode": "paper-trading"`) and FastAPI status without crashing if FastAPI is stopped.

---

## 6. React + Vite Frontend Integration Plan

- Frontend (`http://localhost:5173`) calls **only** `http://127.0.0.1:8080/api/v1/*`.
- Vite dev proxy (`server.proxy["/api"] -> "http://127.0.0.1:8080"`) optionally removes CORS friction during dev; Gateway `CorsConfig` still explicitly allows `http://localhost:5173` and `http://127.0.0.1:5173` with methods `GET`, `POST`, `OPTIONS`.
- **Single-responsibility boundary:** React never calls port `8000` directly and never stores secrets.
- `api/v1` base path insulates the frontend from internal FastAPI route changes.
- Confirm-gated destructive paper actions (`POST /api/v1/paper/portfolio/reset`, `POST /api/v1/paper/risk/reset-halt`) forward `{"confirm": true}` explicitly.

---

## 7. Proposed Phase 3 Implementation Stages

Each stage will be independently tested offline and committed separately:

| Stage | Scope | Key Deliverables |
|---|---|---|
| **3.1** | Architecture audit & design (**current**) | `docs/phase3-architecture.md` |
| **3.2** | Spring Boot skeleton & toolchain | `backend-java/pom.xml`, `mvnw`/`mvnw.cmd`, `QuantAiGatewayApplication`, `application.yml`, `scripts/run-local.ps1`, Actuator + `GET /api/v1/health` |
| **3.3** | WebClient, error handling & market/signal proxy | `WebClientConfig`, `AiEngineClient`, `SymbolPathEncoder`, `GlobalExceptionHandler`, `MarketController`, `MockWebServer` tests |
| **3.4** | Paper-trading proxy & request validation | `PaperDtos`, `PaperTradingGatewayService`, `PaperTradingController` (all 11 `/paper/*` endpoints + `400`/`409` passthrough), offline tests |
| **3.5** | Orchestration & dashboard summary | `DashboardOrchestrationService`, `DashboardController` (`/api/v1/dashboard/summary` with parallel `Mono.zip` + partial-failure handling), tests |
| **3.6** | Integration verification & docs | Live read-only smoke check against local FastAPI (`8000`) + Gateway (`8080`), RAM footprint check, `docs/java-gateway-api.md` |

---

## 8. Risks & Missing Information

1. **No global Maven installed:** We must bootstrap Maven Wrapper (`mvnw` / `mvnw.cmd`) inside `backend-java/` during Stage 3.2 (one-time download of Maven wrapper jar + dependencies requires network approval on first build).
2. **FastAPI `limits` omits default fee & slippage:** As noted in Phase 2 live verification, `GET /paper/portfolio` and `GET /paper/risk/status` return `max_slippage_bps: 100.0` but do not currently expose `default_fee_rate` (`0.001`) or `default_slippage_bps` (`5.0`). Either expose them in a small future FastAPI enhancement or document them clearly in the frontend.
3. **Slash symbol path encoding:** Must verify in Stage 3.3 `MockWebServer` tests that `BTC/USDT` is forwarded as literal `/market/BTC/USDT` rather than `/market/BTC%2FUSDT`.
4. **No authentication yet (local dev only):** Binding explicitly to `127.0.0.1:8080` keeps both FastAPI (`127.0.0.1:8000`) and the Gateway local-only. Do not expose ports to `0.0.0.0` or public networks without adding auth.
5. **Memory pressure on 8 GB RAM:** Always run Gateway with `-Xms128m -Xmx384m` and keep FastAPI on a single worker without `--reload` when running the full stack (Java + Python + Vite + browser).
6. **POST retry safety:** Never configure automatic HTTP retries on `POST /paper/orders`, `/from-signal`, `/close`, `/reset`, or `/reset-halt` to avoid duplicate simulated executions.
