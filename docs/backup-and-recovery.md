# QUANT AI — Backup & Recovery Strategy

## Databases to Protect
1. **Python Quantitative SQLite (`ai-engine/quant_ai.db`):**
   - Stores `market_candles`, `paper_*` portfolios/orders/trades/snapshots, and `agent_*` research records.
   - Use SQLite's online backup API (`sqlite3 quant_ai.db ".backup backup_YYYYMMDD.db"`) — never copy raw WAL files while active writes occur.
2. **Production SaaS PostgreSQL (`quant_ai_saas`):**
   - Enable daily automated `pg_dump` snapshots with point-in-time recovery (PITR) and encrypted off-site retention.
3. **Preserved Historical CSV Baselines (`ai-engine/*.csv`):**
   - Keep read-only; verify integrity via SHA-256 checksums documented in `docs/baseline-results.md`.

## Recovery Verification
- Periodically restore backups into an isolated scratch environment and verify row counts (`market_candles`, `users`, `user_subscriptions`), paper portfolio invariants, and API `/health` responses before promoting.
