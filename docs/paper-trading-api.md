# QUANT AI — Paper-Trading Core API Reference (Phase 2)

> **Paper-Trading Only Disclaimer:** QUANT AI strictly simulates cryptocurrency spot `LONG` trades against local SQLite state and public Binance market data (`ccxt.binance` without API keys). It contains **no private exchange credentials, no wallet access, and no live order execution**. Simulated results do not guarantee future profitability.

**Engine Version:** `0.4.0`  
**Base URL (local):** `http://localhost:8000`  
**Target Environment:** Windows, 8 GB RAM, Intel i5 / Ryzen 5

---

## 1. Architecture & Component Responsibilities

FastAPI is the **sole SQLite writer** (WAL mode, `busy_timeout=5000`, `synchronous=NORMAL`, `foreign_keys=ON`). All paper-trading writes are serialized inside an in-process `threading.Lock` in `paper_service.py` to prevent race conditions under concurrent requests.

| Module | Responsibility |
|---|---|
| `ai-engine/config.py` | Env-overridable defaults for DB path, symbols, CORS origins, paper capital/fees/slippage, risk limits, and updater flags (`ENABLE_UPDATER = False`). |
| `ai-engine/database.py` | SQLAlchemy engine, SQLite pragmas, `MarketCandle` model, and additive `initialize_database()` (lazily imports `paper_models`). |
| `ai-engine/paper_models.py` | Additive ORM tables: `paper_portfolios`, `paper_positions`, `paper_orders`, `paper_trades`, `paper_equity_snapshots`. |
| `ai-engine/paper_risk.py` | Pure, dependency-free risk rules: `RiskLimits`, drawdown/daily-loss math, `evaluate_halt_state()`, `validate_buy_order()`, `validate_sell_order()`. |
| `ai-engine/paper_service.py` | Atomic simulated spot `LONG` execution engine, reference-price resolution, accounting, equity snapshots, halt/portfolio resets. |
| `ai-engine/paper_schemas.py` | Pydantic request/response validation schemas for `/paper/*`. |
| `ai-engine/paper_router.py` | FastAPI `/paper` router wired with `Depends(get_db)` and `Depends(get_price_provider)`. |
| `ai-engine/market_updater.py` | Timeframe boundary math, startup gap detection, bounded paginated backfill (`MAX_BACKFILL_DAYS = 7`), optional daemon updater thread, and status tracker. |
| `ai-engine/main.py` | FastAPI app (`0.4.0`), `lifespan` startup/shutdown hooks, CORS (`GET`, `POST`), existing market/indicator/signal endpoints, `/updater/status`, and mounted `paper_router`. |

Existing `signals.py` and `indicators.py` remain unchanged from Phase 1.

---

## 2. Environment Variables & Local Setup

| Variable | Default | Description |
|---|---|---|
| `QUANT_AI_DB_PATH` | `ai-engine/quant_ai.db` | Absolute SQLite database path. |
| `QUANT_AI_CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,http://127.0.0.1:8080` | Allowed frontend / gateway CORS origins. |
| `QUANT_AI_TICKER_CACHE_TTL` | `5.0` | Public ticker cache TTL in seconds. |
| `QUANT_AI_PAPER_PORTFOLIO_NAME` | `default` | Default paper portfolio name. |
| `QUANT_AI_PAPER_INITIAL_CAPITAL` | `500.0` | Starting simulated USDT capital. |
| `QUANT_AI_PAPER_FEE_RATE` | `0.001` | Trading fee rate per side (`0.1%`). |
| `QUANT_AI_PAPER_SLIPPAGE_BPS` | `5.0` | Default adverse slippage per side (`0.05%`; max `100.0` bps). |
| `QUANT_AI_PAPER_MIN_ORDER_USDT` | `10.0` | Minimum simulated order notional. |
| `QUANT_AI_PAPER_MAX_POSITION_USDT` | `1000.0` | Absolute per-symbol exposure cap (USDT). |
| `QUANT_AI_PAPER_MAX_POSITION_PCT` | `20.0` | Per-symbol exposure cap (% of equity). |
| `QUANT_AI_PAPER_MAX_OPEN_POSITIONS` | `5` | Maximum simultaneously open symbols. |
| `QUANT_AI_PAPER_MAX_TOTAL_EXPOSURE_PCT` | `60.0` | Total deployed exposure cap (% of equity). |
| `QUANT_AI_PAPER_MAX_DAILY_LOSS_PCT` | `3.0` | Daily UTC loss halt threshold (%). |
| `QUANT_AI_PAPER_MAX_DRAWDOWN_PCT` | `10.0` | Persistent peak-to-trough drawdown halt threshold (%). |
| `QUANT_AI_ENABLE_UPDATER` | `false` | Opt-in flag to start the background candle updater thread on boot. |
| `QUANT_AI_UPDATER_INTERVAL_SECONDS` | `60` | Polling interval for recent completed candles. |
| `QUANT_AI_MAX_BACKFILL_DAYS` | `7` | Maximum days backfilled automatically on startup gap detection. |

### Run Locally (Windows PowerShell)
```powershell
cd ai-engine
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```
To opt in to background market-data updates inside FastAPI (single lightweight process):
```powershell
$env:QUANT_AI_ENABLE_UPDATER = "true"
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```
To run offline verification tests:
```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

---

## 3. API Endpoints

All routes under `/paper/*` enforce spot `LONG`-only simulation. `fee_rate` cannot be overridden by HTTP clients (always uses server-configured `PAPER_DEFAULT_FEE_RATE`).

| Method | Path | Query / Body | Description |
|---|---|---|---|
| `GET` | `/updater/status` | `?timeframe=15m` | Returns `enabled`, `running`, `interval_seconds`, `max_backfill_days`, and per-symbol `latest_candle_ts`, `lag_candles`, `empty_db`, `backfilled_candles`, `last_new_candles`, `last_sync_at`, `last_error`. Returns `400` on unsupported timeframe. |
| `GET` | `/paper/portfolio` | `?price_source=latest_candle\|ticker` | Auto-creates the default `500 USDT` portfolio if absent; returns cash, positions value, equity, peak equity, realized/unrealized P&L, fees, exposure %, daily loss %, drawdown %, halt state, and active `limits`. |
| `POST` | `/paper/portfolio/reset` | `{"confirm": true, "initial_capital": 500.0}` | Resets **only** `paper_*` tables for the portfolio (never touches `market_candles` or CSVs). Returns `400` if `confirm` is `false`. |
| `GET` | `/paper/positions` | `?price_source=latest_candle\|ticker` | Lists open `LONG` positions enriched with `mark_price`, `market_value`, `gross_unrealized_pnl`, `unrealized_pnl` (net of entry fee), `unrealized_pnl_percent`, and optional SL/TP. |
| `POST` | `/paper/orders` | `PaperOrderRequest` | Executes a simulated `BUY` or `SELL` order (`price_source` defaults to `"ticker"`). Requires **exactly one** of `notional_usdt` or `quantity`. |
| `POST` | `/paper/orders/from-signal/{symbol:path}` | `PaperSignalOrderRequest` | Manual-trigger endpoint: evaluates existing `signals.py` on latest completed SQLite candles. Only `LONG` opens a simulated `BUY`. |
| `POST` | `/paper/positions/{symbol:path}/close` | Optional `PaperClosePositionRequest` | Closes 100% of an open `LONG` position (empty body supported). Allowed even while trading is halted. |
| `GET` | `/paper/orders` | `?limit=50&status=FILLED\|REJECTED&symbol=` | Returns order audit history (newest first), including all `REJECTED` orders with `rejection_reason`. |
| `GET` | `/paper/trades` | `?limit=50&symbol=` | Returns closed round-trip / partial-close trades (newest first) with fees, `gross_pnl`, `net_pnl`, `return_percent`, `exit_reason`. |
| `GET` | `/paper/equity-curve` | `?limit=200` | Returns chronological equity snapshots persisted after every filled order. |
| `GET` | `/paper/risk/status` | `?price_source=latest_candle\|ticker` | Returns `trading_halted`, `daily_loss_halted`, `halt_reason`, utilization metrics, and `limits`. |
| `POST` | `/paper/risk/reset-halt` | `{"confirm": true}` (+ `?price_source=`) | Clears persistent drawdown halt and re-baselines `peak_equity` and `daily_start_equity` to current total equity. Returns `400` if `confirm` is `false`. |

### Error Status Codes
- `400 Bad Request` — malformed business input, unsupported symbol/timeframe, `INVALID_SLIPPAGE`, `MIN_ORDER_NOTIONAL`, insufficient candles for signal execution, missing `confirm: true`.
- `409 Conflict` — risk guardrail or position conflict (`MAX_POSITION_PCT`, `MAX_POSITION_USDT`, `MAX_OPEN_POSITIONS`, `MAX_TOTAL_EXPOSURE_PCT`, `INSUFFICIENT_CASH`, `DAILY_LOSS_HALT`, `DRAWDOWN_HALT`, `NO_POSITION`, `INSUFFICIENT_POSITION`).
- `422 Unprocessable Entity` — Pydantic schema validation failure (e.g., invalid `side`, providing both `notional_usdt` and `quantity`).
- `404 Not Found` / `502 Bad Gateway` — missing SQLite candle for `latest_candle` pricing or Binance public ticker unavailable.

Every `400`/`409` order rejection persists a `REJECTED` audit row in `paper_orders` and returns:
```json
{
  "detail": "Symbol exposure 20.00% of equity exceeds cap 20.00%",
  "code": "MAX_POSITION_PCT",
  "order_id": 4,
  "status": "REJECTED"
}
```

### Example `POST /paper/orders` Request
```json
{
  "symbol": "BTC/USDT",
  "side": "BUY",
  "notional_usdt": 50.0,
  "slippage_bps": 5.0,
  "price_source": "ticker"
}
```

---

## 4. Portfolio Accounting Rules

- **Adverse slippage:**
  - `BUY`: `execution_price = reference_price * (1 + slippage_bps / 10000)`
  - `SELL`: `execution_price = reference_price * (1 - slippage_bps / 10000)`
- **Fees:** `fee_amount = notional_value * fee_rate` (`0.1%` default per side).
- **BUY / scale-in:**
  - `total_debit = notional_value + fee_amount`
  - `cash_balance -= total_debit`
  - `avg_entry_price = (old_cost_basis + notional_value) / (old_qty + filled_qty)`
  - `entry_fee_paid += fee_amount`
- **SELL / partial close:**
  - Residual quantities `<= 1e-10` close 100% of the position to avoid dust.
  - `fraction = close_qty / position.quantity`
  - `entry_cost_alloc = position.cost_basis * fraction`
  - `entry_fee_alloc = position.entry_fee_paid * fraction`
  - `gross_pnl = exit_value - entry_cost_alloc`
  - `net_pnl = gross_pnl - entry_fee_alloc - exit_fee`
  - `return_percent = (net_pnl / entry_cost_alloc) * 100`
  - `cash_balance += exit_value - exit_fee`
- **Exact equity invariant (verified by tests):**
  - `total_equity == cash_balance + positions_value`
  - `total_equity == initial_capital + realized_pnl + gross_unrealized_pnl - open_entry_fees`

---

## 5. Risk Guardrails & Halt Behavior

All limits are enforced before every simulated `BUY`. **`SELL` and `/paper/positions/{symbol}/close` always bypass halts** so open risk can always be reduced.

- **Per-coin cap:** Enforces both `PAPER_MAX_POSITION_USDT` (`1000.0`) and `PAPER_MAX_POSITION_PCT` (`20.0%`). At the default `500 USDT` capital, `20%` (`100 USDT`) binds first. Note that after buying `100 USDT`, fees/slippage lower equity slightly below `500 USDT` (e.g., `~499.85`), so a subsequent `100 USDT` buy on another coin is rejected as `> 20.0%`.
- **Max open positions:** `5` distinct symbols.
- **Max total exposure:** `60.0%` of total equity deployed.
- **Daily loss halt (`3.0%`):** Evaluated against `daily_start_equity` for the current UTC date (`YYYY-MM-DD`). Blocks new `BUY` orders with `DAILY_LOSS_HALT` and **auto-resets on the next UTC day**.
- **Maximum drawdown halt (`10.0%`):** Evaluated against `peak_equity`. Persists `trading_halted = true` in SQLite across restarts and UTC day rollovers. Requires explicit `POST /paper/risk/reset-halt` with `{"confirm": true}`, which re-baselines both `peak_equity` and `daily_start_equity` to current total equity so trading can resume cleanly on the same day.

---

## 6. Manual Signal Execution Workflow

`POST /paper/orders/from-signal/{symbol:path}` never runs automatically in the background:

1. Loads up to `250` completed candles from SQLite (`market_candles`). Returns `400` if fewer than `60` exist or if symbol is disallowed.
2. Runs unchanged `calculate_indicators(df)` and `generate_signal(df, latest_is_completed=True)`.
3. Signal handling:
   - **`LONG`:** Requires `notional_usdt` or `quantity` (`400` if omitted). Calls `paper_service.execute_order(..., source="SIGNAL", signal_snapshot=signal_result)`. Returns `200` `BUY_EXECUTED`, or `400`/`409` `BUY_REJECTED` with `signal`, `code`, `detail`, and audited `order_id`.
   - **`NEUTRAL` / `SHORT` / `INSUFFICIENT_DATA`:** By default (`close_on_non_long: false`), returns `200` `SKIPPED` (`executed: false`) without creating any order. If `close_on_non_long: true` and an open `LONG` position exists for `NEUTRAL`/`SHORT`, closes it with `exit_reason="SIGNAL"` (`CLOSED_POSITION`).

---

## 7. Market Updater & Startup Gap Backfill

- **Disabled by default:** `QUANT_AI_ENABLE_UPDATER` defaults to `false`. During FastAPI `lifespan` startup, `database.initialize_database()` ensures additive tables exist, and the updater daemon thread starts **only** when `QUANT_AI_ENABLE_UPDATER=true`.
- **Startup gap detection:** Queries `MAX(timestamp)` per symbol.
  - If a symbol has **no rows**, logs a warning and skips auto-download (run `backfill_historical_data.py` manually for full 90-day history).
  - If a gap exists, paginates `fetch_ohlcv(limit=1000)` with a `0.15s` pause, capped at `MAX_BACKFILL_DAYS = 7`, skipping any candle at or after the current forming candle boundary, and upserts with `ON CONFLICT DO NOTHING`.
- **Errors are isolated per symbol** and surfaced via `GET /updater/status` (`last_error`).
- **Shutdown:** Signals a `threading.Event` and joins cleanly so Ctrl+C does not hang.
