# QUANT AI — React + Vite Frontend Guide (Phase 4)

> **Paper-Trading Only:** The frontend is a dark quantitative trading terminal communicating **exclusively** with the Java 21 Spring Boot API Gateway (`http://127.0.0.1:8080`). It never calls Python FastAPI (`port 8000`), Binance, or SQLite directly, and contains no credentials or automatic order execution.

---

## 1. Architecture & Stack

- **Core:** React 19, Vite 6, JavaScript ES modules, React Router 7, Axios, Lucide React
- **Charts:** TradingView Lightweight Charts v5 (`CandlestickChart`) + Recharts (`EquityChart`, `AllocationChart`)
- **Styling:** Custom lightweight CSS design system (`theme.css`, `layout.css`, `components.css`) — zero heavy UI frameworks
- **Testing & Lint:** Vitest + Testing Library + jsdom, ESLint 9

### Source Structure (`frontend/src/`)
- `api/` — `client.js` (Axios baseURL, timeout, error extraction, zero retries), `symbolUtils.js` (`BASE/QUOTE` URL builder), `quantApi.js` (all 20 Java gateway endpoints)
- `context/` — `AppContext.jsx` (shared timeframe, refresh interval, price source, theme variant saved to `localStorage`; gateway health & updater freshness)
- `hooks/` — `usePollingQuery.js` (AbortController-aware polling paused when browser tab is hidden)
- `utils/` — `constants.js`, `formatters.js` (currency, price, quantity, P&L, RSI state, honest data freshness classification)
- `components/` — `Sidebar`, `Topbar`, `PageHeader`, `StatCard`, `StatusBadge`, `DataTable`, `CandlestickChart`, `EquityChart`, `AllocationChart`, `MarketOverview`, `IndicatorPanel`, `SignalCard`, `PositionTable`, `OrderTable`, `TradeTable`, `RiskCard`, `ConfirmDialog`, `LoadingSpinner`, `EmptyState`, `ErrorState`
- `pages/` — all 9 application routes

---

## 2. Routes

| Route | Page | Key Features |
|---|---|---|
| `/` | Dashboard | Orchestrated `/api/v1/dashboard/summary`, KPIs, equity curve, allocation donut, price candlestick chart, market overview, signals, risk snapshot, recent orders & trades. Never fabricates zeros when a section fails. |
| `/markets` | Markets | Searchable/sortable market table, TradingView candlestick chart, technical indicator panel (EMA 20/50, RSI 14, MACD, ATR 14), recent OHLCV table. |
| `/signals` | Trading Signals | Signal scanner with search/filter (`LONG`, `SHORT`, `NEUTRAL`, `INSUFFICIENT_DATA`), timeframe picker, and confirmation-gated manual `Simulate BUY` on `LONG` signals only. |
| `/portfolio` | Paper Trading | Portfolio KPIs, equity curve, allocation, manual `BUY`/`SELL` order ticket with confirmation dialog, and confirmation-gated paper portfolio reset. |
| `/positions` | Positions | Open `LONG` positions table with mark-to-market P&L and confirmation-gated 100% close action. |
| `/orders` | Orders | Filled & rejected order audit log with symbol, status, and UTC date filters. |
| `/trades` | Trade History | Closed trades table with sorting, symbol filter, and realized summary stats. |
| `/risk` | Risk Management | Utilization progress cards, configured limits (`"Not available from API"` for unexposed defaults), halt alerts, and confirmation-gated halt reset. |
| `/settings` | Settings | Gateway URL display, live connection diagnostics, default timeframe, auto-refresh interval, valuation price source, Obsidian/Slate dark theme toggle, updater status. |

---

## 3. Environment Variables & Setup

Create `frontend/.env` (optional; defaults to `http://127.0.0.1:8080`):
```env
VITE_API_BASE_URL=http://127.0.0.1:8080
```
See `frontend/.env.example`.

### Install & Run (Windows PowerShell)
```powershell
cd frontend
npm install
npm run dev -- --host 127.0.0.1
```
Open `http://127.0.0.1:5173`.

### Full Local Stack Launch Order (3 Terminals)
1. **Python FastAPI (`127.0.0.1:8000`):**
   ```powershell
   cd ai-engine
   .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
   ```
2. **Java Spring Boot Gateway (`127.0.0.1:8080`, tuned for 8 GB RAM):**
   ```powershell
   cd backend-java
   .\scripts\run-local.ps1
   ```
3. **React + Vite Frontend (`127.0.0.1:5173`):**
   ```powershell
   cd frontend
   npm run dev -- --host 127.0.0.1
   ```

### Scripts
- `npm run dev` — start Vite dev server (`127.0.0.1:5173`)
- `npm run build` — production bundle to `frontend/dist/`
- `npm run lint` — ESLint check
- `npm test` — Vitest offline unit & route safety tests

---

## 4. Safety & Data Freshness Behavior

- **Confirmation dialogs required** before every `POST` (`orders`, `from-signal`, `close`, `portfolio/reset`, `risk/reset-halt`).
- **Zero automatic `POST` requests** on page load and **zero automatic retries**.
- **Honest freshness badge:** Reads `GET /api/v1/updater/status`. When `QUANT_AI_ENABLE_UPDATER=false` (default) or `lag_candles > 4`, displays `Stale` (amber) rather than labeling historical candles as live.
- **Unexposed backend values:** Displays `"Not available from API"` for default fee rate and default slippage bps on the Risk Management page.

---

## 5. Troubleshooting

- **`GATEWAY_UNREACHABLE` (503):** Confirm Java Gateway is running on `127.0.0.1:8080` and matches `VITE_API_BASE_URL`.
- **CORS blocked:** Ensure browser URL is `http://127.0.0.1:5173` or `http://localhost:5173` (configured in `QUANT_GATEWAY_CORS_ORIGINS`).
- **`Degraded` dashboard banner:** Java Gateway is up, but FastAPI (`127.0.0.1:8000`) is stopped or timed out. Failed sections omit `data` rather than showing zeros.
- **Charts empty:** Normal if no simulated paper orders have filled yet (`Equity Curve`) or if historical candles have not been backfilled for the selected timeframe.
