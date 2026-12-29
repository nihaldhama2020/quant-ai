# System Overview

QUANT AI follows a strict three-tier local architecture designed to separate user experience, API orchestration/security, and quantitative computation while staying lightweight on an 8 GB RAM Windows workstation.

```mermaid
flowchart TB
    Client["React 19 + Vite Frontend\nhttp://127.0.0.1:5173"]
    GW["Java 21 + Spring Boot 3.4.5 WebFlux\nAPI Gateway & SaaS Control Plane\nhttp://127.0.0.1:8080"]
    StoreLocal["In-Memory SaasStore\n(Current Local Runtime)"]
    PG[("PostgreSQL (Target)\nV1-V3 Migrations Ready")]
    Redis[("Redis (Target)\nCache / Rate Limit / Fan-Out")]
    Py["Python 3.13 + FastAPI\nQuant Engine, Research Agent & Paper Engine\nhttp://127.0.0.1:8000"]
    SQLite[("SQLite quant_ai.db\nWAL Mode · Sole Writer: FastAPI")]
    Bin["Binance Public APIs\n(REST + Opt-In WebSocket)"]

    Client -->|"HTTP / SSE (Port 8080 only)"| GW
    GW --> StoreLocal
    GW -.->|"Planned"| PG
    GW -.->|"Planned"| Redis
    GW -->|"HTTP + X-Quant-Portfolio"| Py
    Py --> SQLite
    Bin -->|"Public Market Data"| Py
```

## Core Architectural Invariants
1. **Frontend → Java only:** React never calls FastAPI (`8000`) or Binance directly.
2. **Sole SQLite writer:** Python FastAPI is the exclusive writer to `quant_ai.db`.
3. **Stateless quant routing:** Java forwards requests using Spring WebFlux `WebClient` with zero automatic POST retries.
4. **Paper trading only:** Zero private exchange keys or live order execution exist anywhere in the stack.

Related: [`detailed-architecture.md`](detailed-architecture.md) · [`database-design.md`](database-design.md) · [`deployment-architecture.md`](deployment-architecture.md)
