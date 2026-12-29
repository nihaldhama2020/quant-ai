# Data Flow

## 1. Dashboard Summary (Parallel Read)
```mermaid
sequenceDiagram
    participant UI as React Home/Dashboard
    participant GW as Java Gateway
    participant PY as FastAPI Engine
    UI->>GW: GET /api/v1/dashboard/summary?timeframe=15m
    par Parallel Mono.zip
        GW->>PY: GET /paper/portfolio
        GW->>PY: GET /paper/positions
        GW->>PY: GET /paper/risk/status
        GW->>PY: GET /markets
        GW->>PY: GET /scan-signals
        GW->>PY: GET /updater/status
    end
    PY-->>GW: Individual responses (or error)
    GW-->>UI: Aggregated JSON (ok / degraded per section)
```

## 2. Authenticated Paper Order Flow (Tenant-Isolated, Zero Retries)
```mermaid
sequenceDiagram
    participant UI as React Portfolio
    participant GW as Java PaperTradingController
    participant Auth as AuthService
    participant PY as FastAPI paper_router
    UI->>GW: POST /api/v1/paper/orders (Bearer JWT)
    Note over UI: User must confirm modal first
    GW->>Auth: resolveTenantPortfolioHeader(JWT)
    Auth-->>GW: "user:<jwt-sub>" (ignores client header)
    GW->>PY: POST /paper/orders + X-Quant-Portfolio: user:<jwt-sub>
    Note over PY: Single attempt; risk rules + lock + SQLite tx
    PY-->>GW: 200 FILLED or 400/409 REJECTED (audit row saved)
    GW-->>UI: Exact upstream status & payload
```

## 3. Candle Timing Contract
- **Raw exchange ingestion** (`market_updater.py`, `save_market_data.py`): drops the forming candle (`iloc[:-1]`).
- **DB-backed endpoints** (`/indicators`, `/signals`, `/scan-signals`): pass `latest_is_completed=True` (reading `iloc[-1]`).
- **Backtests**: signals computed from completed bar `i - 1` execute strictly at bar `i` **OPEN**.
