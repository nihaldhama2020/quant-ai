# QUANT AI — Architecture Decision Records (ADRs)

**Date:** 2026-12-28  
**Target Environment:** Windows, 8 GB RAM, Intel i5 / Ryzen 5  
**Trading Mode:** Paper trading only (no private exchange credentials or live order execution)

---

## ADR-001: FastAPI as Sole SQLite Writer
- **Decision:** Only the Python `ai-engine` (FastAPI) writes to `quant_ai.db`.
- **SQLite Settings:** `WAL` journal mode, `busy_timeout=5000`, `synchronous=NORMAL`, `timeout=15`.
- **Rationale:** Prevents cross-process write-lock contention (`database is locked`) and avoids running a heavyweight database server (PostgreSQL/Docker) on 8 GB RAM.

## ADR-002: Java 21 Spring Boot as API Gateway & Orchestration Layer
- **Decision:** `backend-java/` will act as a stateless REST gateway/orchestrator in front of FastAPI (`http://localhost:8000`).
- **Build Tool:** Use Maven Wrapper (`./mvnw`) since global `mvn`/`gradle` is not installed.
- **Memory Target:** Launch JVM with `-Xms128m -Xmx384m` to fit comfortably within 8 GB RAM alongside Python and the frontend.

## ADR-003: React + Vite Frontend (Instead of Next.js)
- **Decision:** Use React + Vite (TypeScript) for `frontend/`.
- **Rationale:** Significantly lower dev-server memory footprint and faster startup than Next.js on Windows / 8 GB RAM.

## ADR-004: Live vs. Historical Candle Timing Contract
- **Decision:** Keep `generate_signal(df, latest_is_completed=False)` defaulting to `df.iloc[-2]` so raw exchange fetches and existing backtest loops (`df.iloc[i - 59:i + 2]`) keep exact historical behavior.
- **DB-Backed Endpoints:** `/indicators/{symbol:path}`, `/signals/{symbol:path}`, and `/scan-signals` read completed-only candles from SQLite and pass `latest_is_completed=True` (reading `df.iloc[-1]`) so live data is never double-excluded.
- **Ingestion Guard:** Both `market_updater.py` and `save_market_data.py` drop the currently forming candle (`iloc[:-1]`) before inserting into SQLite.

## ADR-005: Preserving Historical Baselines
- **Decision:** All 12 original CSV files in `ai-engine/` remain untouched at their original paths. Every backtest and comparison script writes new timestamped exports to `ai-engine/reports/` via `config.build_report_path()`.
