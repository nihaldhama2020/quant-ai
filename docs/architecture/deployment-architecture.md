# Deployment Architecture

## Current Local Development Topology *(Verified)*
All services bind strictly to `127.0.0.1` on Windows (8 GB RAM target):
- `frontend`: Vite dev server on `127.0.0.1:5173` (`~46 MB` working set).
- `backend-java`: Executable Spring Boot JAR on `127.0.0.1:8080` (`-Xms128m -Xmx384m`, `~243 MB` working set).
- `ai-engine`: Uvicorn FastAPI on `127.0.0.1:8000` (`~186 MB` working set).
- Combined working-set footprint: **~475 MB** (zero Docker, Postgres, or Redis required locally).

## Future Target Production Topology *(Planned — Not Deployed)*
```mermaid
flowchart TB
    CDN["Static Frontend CDN\n(frontend/dist over HTTPS)"]
    Edge["TLS Reverse Proxy / WAF"]
    GW1["Java 21 Gateway Instance(s)"]
    PG[("Managed PostgreSQL 16+\nV1-V3 Migrations")]
    RD[("Managed Redis 7+\nRate Limit / Cache / PubSub")]
    PY["Python FastAPI Quant Worker\n+ Dedicated Research Worker"]
    TS[("Quantitative DB Volume\n(SQLite backup or PG/Timescale)")]

    CDN --> Edge --> GW1
    GW1 --> PG
    GW1 --> RD
    GW1 --> PY --> TS
```

> Do **not** deploy publicly or provision paid cloud resources without explicit approval, secrets management, TLS termination, monitoring, and compliance review.
