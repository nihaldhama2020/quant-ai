# Database Design

QUANT AI strictly separates **quantitative/paper-trading storage** from **SaaS business/user storage**.

## 1. Quantitative SQLite (`ai-engine/quant_ai.db`) — *Implemented & Live*
Sole writer: Python FastAPI (`WAL`, `busy_timeout=5000`, `synchronous=NORMAL`, `foreign_keys=ON`).

| Table Group | Tables | Purpose |
|---|---|---|
| Market Data | `market_candles` (`43,210` rows locally) | Completed OHLCV candles (`UNIQUE(exchange, symbol, timeframe, timestamp)`) |
| Paper Trading | `paper_portfolios`, `paper_positions`, `paper_orders`, `paper_trades`, `paper_equity_snapshots` | Simulated spot LONG-only portfolios (`default` or `user:<id>` via `PaperPortfolio.name`) |
| AI Research Memory | `agent_research_runs`, `agent_strategy_results`, `agent_chat_history`, `agent_monitoring_snapshots` | Persistent experiment provenance, SHA-256 dedup hashes, chat history, monitoring snapshots |

## 2. SaaS Control Plane (`PostgreSQL` Migrations `V1`–`V3`) — *Migrations Written; Runtime Currently In-Memory*
Location: `backend-java/src/main/resources/db/migration/`

- **`V1__initial_saas_schema.sql`:** `users`, `user_profiles`, `auth_sessions`, `user_watchlists`, `saved_research`, `notifications`, `audit_logs`.
- **`V2__billing_and_analytics.sql`:** `subscription_plans`, `user_subscriptions`, `payment_events` (with unique `provider_event_id` idempotency).
- **`V3__orgs_alerts_and_global_pricing.sql`:** `monthly_price_usd` on `subscription_plans`, `organizations`, `organization_members`, `password_reset_tokens`, `price_alert_rules`, `data_retention_policies`.

> **Current Implementation Gap:** `SaasStore.java` uses thread-safe in-memory collections for zero-dependency local development. Wiring JDBC/PostgreSQL (and Flyway) is a required pre-production task.

Related: [`system-overview.md`](system-overview.md) · [`authentication-and-security.md`](authentication-and-security.md)
