# QUANT AI — SaaS Architecture (`docs/saas-architecture.md`)

## System Topology
```
React + Vite (127.0.0.1:5173)
  ──► HTTP / SSE ──► Java 21 Spring Boot Gateway (127.0.0.1:8080)
                        ├── SaaS Control Plane (Auth, RBAC, Watchlists, Billing, Alerts, Audit)
                        │     └── Local: Thread-safe in-memory store (zero extra deps)
                        │     └── Production: PostgreSQL (db/migration/V1 & V2) + Redis
                        └── HTTP / WS proxy ──► Python FastAPI Quant Engine (127.0.0.1:8000)
                                                  ├── SQLite quant_ai.db (Sole Writer!)
                                                  ├── Paper-Trading Engine (X-Quant-Portfolio tenant isolation)
                                                  ├── Phase 5 AI Research Agent
                                                  └── Shared Public Binance WS Collector + MarketHub
```

## Non-Negotiable Architecture Rules
1. **Python FastAPI** remains the sole writer to `quant_ai.db`.
2. **Java 21 Spring Boot** never connects directly to `quant_ai.db`.
3. **React frontend** communicates exclusively with Java port `8080` (never port `8000`).
4. **Paper trading only** — zero private exchange credentials or live order execution.
5. **Lightweight local dev** — zero Docker, PostgreSQL, or Redis processes required on 8 GB RAM Windows.
