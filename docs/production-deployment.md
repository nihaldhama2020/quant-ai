# QUANT AI — Production Deployment Guide

## Recommended Cost-Conscious Topology
| Component | Suggested Role | Notes |
|---|---|---|
| Frontend (`frontend/dist`) | Static CDN hosting (e.g., Cloudflare Pages / Vercel / Nginx) | Set `VITE_API_BASE_URL` to public HTTPS gateway URL. |
| Java 21 Gateway (`backend-java`) | Stateless WebFlux container/VM (`-Xms256m -Xmx512m`) | Configure `QUANT_JWT_SECRET`, `QUANT_GATEWAY_CORS_ORIGINS`, Postgres/Redis vars. |
| Python Quant Engine (`ai-engine`) | FastAPI worker + single SQLite writer volume | Enable `QUANT_AI_ENABLE_REALTIME=true` and `QUANT_AI_ENABLE_UPDATER=true` explicitly. |
| PostgreSQL | Managed Postgres 16+ | Apply `backend-java/src/main/resources/db/migration/V1__*.sql` and `V2__*.sql`. |
| Redis | Managed Redis 7+ | Shared cache, distributed rate limiting, and future multi-instance WS fan-out. |

## Health & Readiness
- Java: `GET /health` and `GET /actuator/health`.
- Python: `GET /health`, `GET /realtime/status`, `GET /updater/status`.
- Graceful shutdown: FastAPI lifespan cancels WS collector & updater threads cleanly.

> **Important:** Do NOT deploy publicly or provision paid cloud resources without explicit approval and production secret configuration.
