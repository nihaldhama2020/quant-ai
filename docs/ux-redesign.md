# QUANT AI — Product UX/UI Redesign (`docs/ux-redesign.md`)

## Overview
QUANT AI has been redesigned around **progressive disclosure**: *simple on the surface for complete beginners, full quantitative power underneath for experienced traders and researchers*.

All backend services remain unchanged:
`React + Vite (127.0.0.1:5173) → Java 21 Spring Boot (127.0.0.1:8080) → Python FastAPI (127.0.0.1:8000) → SQLite`.

---

## Experience Modes (Persistent via `localStorage`)
- **Simple Mode (Default):** Clean cards, plain-English explanations, icon + text trend labels (never color-only), beginner-friendly AI Insights, simplified paper-trading guidance, and expandable `"Technical details"` sections.
- **Advanced Mode:** Full quantitative workspace including technical indicator grids, OHLCV tables, Trading Signals scanner, AI Research Lab (controls, walk-forward audits, 30-experiment comparison matrix, paper monitoring, run history), Positions, Orders, Trade History, and Risk Management.
- Users switch seamlessly anytime using the **Simple / Advanced** toggle in the top bar or in **Settings**.

---

## Navigation Structure
### Primary Navigation (Always Visible)
1. **Home** (`/`) — Answers the 5 core questions: market status, direction, Bitcoin & Ethereum prices, plain-language AI Market Summary (computed strictly from real API data), and simulated portfolio summary + watchlist + recent insights.
2. **Markets** (`/markets`) — Searchable coin list with full names, prices, 24h change, icon+text trend badges, interactive chart, timeframe picker, plain-language movement summary, and expandable Technical Details (indicators + OHLCV).
3. **AI Insights** (`/ai-insights`) — Friendly conversational AI assistant with suggested questions, plain-language market mood, honest research summary, and expandable Technical Details. Full quant lab remains at `/ai-agent` (or when Advanced Mode is active).
4. **My Portfolio** (`/portfolio`) — Virtual balance, current value, profit/loss, equity/allocation charts, plain-English order helper, estimated fee display, and explicit confirmation dialog before every simulated order.
5. **Learn** (`/learn`) — Interactive beginner academy covering crypto basics, candles, trends, RSI, MACD, volatility, paper trading, stop loss, AI insights, an interactive **RSI Slider Explainer**, a **3-question Knowledge Check**, and a searchable **Plain-Language Glossary**.

### Advanced Workspace (Expanded in Advanced Mode, Collapsible in Simple Mode)
- `Trading Signals` (`/signals`)
- `AI Research Lab` (`/ai-agent`)
- `Positions` (`/positions`)
- `Orders` (`/orders`)
- `Trade History` (`/trades`)
- `Risk Management` (`/risk`)
- `Settings` (`/settings`)

All original routes remain preserved and backward compatible.

---

## Onboarding
First-time users see a skippable **5-step Onboarding Tour** explaining:
1. What QUANT AI does
2. Real market data & honest connection labels
3. How AI insights work (no guaranteed predictions)
4. Paper trading safety (virtual money only)
5. Navigating Simple & Advanced modes

Users can replay the tour anytime from **Settings → Replay Welcome Tour**.

---

## Design System & Accessibility
- **Themes:** `Obsidian Dark` (default), `Clean Light`, and `Slate Dark` — switchable from the top bar or Settings.
- **Accessibility:** Keyboard focus-visible rings, ARIA labels on tooltips/toggles/dialogs, icon + text direction badges (`Moving Up`, `Moving Down`, `Sideways`), high-contrast typography, and responsive breakpoints for desktop, laptop, tablet, and mobile.
- **Plain-Language Translation Layer (`src/utils/plainLanguage.js`):** Translates RSI, EMA, MACD, ATR/volatility, regimes, drawdown, Profit Factor, and win rate without removing underlying values.

---

## Live-Data Transparency & Remaining Limitations
- Connection pill accurately reflects: **`Live`**, **`Updating`**, **`Delayed`**, **`Stale`**, or **`Disconnected`** — paired with the last successful update timestamp.
- **HTTP Polling (no WebSocket streaming yet):** Prices and health checks poll via HTTP at the user's configured interval (default 60s). Real-time WebSocket streaming and automatic candle updating require separate future backend infrastructure work and are intentionally not simulated.
- Historical candle updater stays disabled by default (`QUANT_AI_ENABLE_UPDATER=false`), so stale local candles are honestly labeled **`Stale`** or **`Delayed`**.
