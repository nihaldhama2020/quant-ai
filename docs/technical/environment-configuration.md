# Environment Configuration

Placeholder-only templates exist at:
- `ai-engine/.env.example`
- `backend-java/.env.example`
- `frontend/.env.example`

Never commit populated `.env` files.

## Key Variables
| Service | Variable | Default | Purpose |
|---|---|---|---|
| Python | `QUANT_AI_DB_PATH` | `quant_ai.db` | SQLite DB path |
| Python | `QUANT_AI_ENABLE_UPDATER` | `false` | Opt-in background candle updater |
| Python | `QUANT_AI_ENABLE_REALTIME` | `false` | Opt-in public Binance WS collector |
| Python | `QUANT_AI_PAPER_INITIAL_CAPITAL` | `500.0` | Default virtual capital (USDT) |
| Python | `QUANT_AI_LLM_API_URL` / `_KEY` | *(empty)* | Optional LLM; core works deterministically without keys |
| Java | `QUANT_GATEWAY_HOST` / `PORT` | `127.0.0.1` / `8080` | Bind address & port |
| Java | `QUANT_AI_ENGINE_URL` | `http://127.0.0.1:8000` | Upstream FastAPI URL |
| Java | `QUANT_JWT_SECRET` | *(ephemeral local)* | **Required (≥32 bytes) in production** |
| Java | `QUANT_ADMIN_EMAIL` | *(empty)* | Assigns `ADMIN` role on matching signup |
| Java | `DATABASE_URL` / `REDIS_URL` | *(unused locally)* | Target PostgreSQL / Redis placeholders |
| Java | `RAZORPAY_*` / `STRIPE_*` | *(empty)* | Sandbox payment placeholders |
| Java | `SMTP_*` | *(empty)* | Optional email provider placeholders |
| Frontend | `VITE_API_BASE_URL` | `http://127.0.0.1:8080` | Java gateway base URL (never `8000`) |
