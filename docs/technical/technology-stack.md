# Technology Stack (Verified From Project Manifests)

## Frontend (`frontend/package.json`)
- **React** `^19.0.0`, **React DOM** `^19.0.0`
- **Vite** `^6.2.3` (`@vitejs/plugin-react` `^4.3.4`)
- **React Router DOM** `^7.4.0`
- **Axios** `^1.8.4`
- **TradingView Lightweight Charts** `^5.0.0` (candlestick charts)
- **Recharts** `^2.15.1` (portfolio equity & allocation charts)
- **Lucide React** `^0.487.0` (icons)
- **Testing & Lint:** Vitest `^3.1.1`, `@testing-library/react` `^16.3.0`, `jsdom` `^26.0.0`, ESLint `^9.22.0`

## Backend Gateway (`backend-java/pom.xml`)
- **Java** `21` (Temurin OpenJDK `21.0.13.1` locally)
- **Spring Boot** `3.4.5`: `spring-boot-starter-webflux`, `spring-boot-starter-validation`, `spring-boot-starter-actuator`
- **Build:** Maven Wrapper (`mvnw`, `mvnw.cmd`)
- **Testing:** `spring-boot-starter-test`, `reactor-test`, `okhttp3:mockwebserver` `4.12.0`
- *No Lombok, JPA, JDBC SQLite, Redis, or Kafka dependencies.*

## Quantitative Engine (`ai-engine/requirements.txt` & `.venv`)
- **Python** `3.13.3`
- **Core Runtime:** `fastapi==0.169.1`, `uvicorn==0.58.0`, `pydantic==2.14.4`, `SQLAlchemy==2.1.10`, `ccxt==4.5.99`, `pandas==3.1.2`, `numpy==2.5.5`, `requests==2.34.2`, `python-dotenv==1.2.5`
- **Also used by opt-in realtime WS collector (already in `.venv`):** `aiohttp==3.14.5`
- **Dev/Testing:** `pytest==8.4.2`, `httpx==0.29.0`
- **Installed in local `.venv` but unused by core runtime:** `scikit-learn==1.10.0`, `scipy==1.18.1`, `joblib==1.6.0`, `aiosqlite==0.22.1`

## Storage & Migrations
- **Local quant DB:** SQLite (`WAL` mode) at `ai-engine/quant_ai.db`
- **SaaS control-plane runtime (local):** In-memory `SaasStore.java`
- **SaaS target DB schema:** PostgreSQL SQL migrations `V1`–`V3` in `backend-java/src/main/resources/db/migration/` (not yet wired at runtime)
