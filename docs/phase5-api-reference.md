# QUANT AI — Phase 5 AI Research Agent API Reference

All frontend calls must target the **Java 21 Spring Boot Gateway** (`http://127.0.0.1:8080/api/v1/agent/*`), which proxies to **FastAPI** (`http://127.0.0.1:8000/agent/*`).

**No POST endpoint performs automatic retries.**

| Method | Java Gateway Path | FastAPI Upstream | Purpose |
|---|---|---|---|
| `GET` | `/api/v1/agent/status` | `/agent/status` | Agent mode, scheduler state, memory summary, LLM status, available tools/strategies. |
| `GET` | `/api/v1/agent/analysis?symbol=&timeframe=` | `/agent/analysis` | Market technicals, data quality, explainable regime detection, objective S/R, and correlations. |
| `POST` | `/api/v1/agent/research/start` | `/agent/research/start` | Starts a single bounded background research/optimization job (`409` if another job is active). |
| `GET` | `/api/v1/agent/research/jobs/{runId}` | `/agent/research/jobs/{runId}` | Poll status/progress of a specific research run (`404` if missing). |
| `POST` | `/api/v1/agent/research/pause` | `/agent/research/pause` | Pauses active background research job cleanly. |
| `POST` | `/api/v1/agent/research/resume` | `/agent/research/resume` | Resumes paused background research job. |
| `POST` | `/api/v1/agent/research/cancel` | `/agent/research/cancel` | Requests cancellation of active job. |
| `GET` | `/api/v1/agent/history?limit=20` | `/agent/history` | Lists persisted research runs (newest first). |
| `GET` | `/api/v1/agent/strategies` | `/agent/strategies` | Lists stored strategy results (filterable by `run_id`, `acceptance_status`, `timeframe`, `strategy_family`). |
| `GET` | `/api/v1/agent/strategies/compare` | `/agent/strategies/compare` | Comparison view with explicit IS/Val/OOS separation note. |
| `GET` | `/api/v1/agent/strategies/{strategyId}` | `/agent/strategies/{strategyId}` | Detailed audit payload for one experiment (`404` if missing). |
| `GET` | `/api/v1/agent/monitoring?persist=false` | `/agent/monitoring` | Compares forward paper-trading metrics against research OOS expectations and alerts on deterioration. |
| `GET` | `/api/v1/agent/report` | `/agent/report` | Structured Phase 5 research summary report. |
| `POST` | `/api/v1/agent/chat` | `/agent/chat` | Read-only tool-grounded chat (`deterministic` mode unless optional LLM configured). |
| `GET` | `/api/v1/agent/chat/history` | `/agent/chat/history` | Retrieves persisted chat messages by `session_id`. |

## Request Schemas
### `POST /api/v1/agent/research/start`
```json
{
  "mode": "RESEARCH",
  "symbols": ["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT"],
  "timeframes": ["15m", "1h", "4h"],
  "strategy_families": null,
  "fee_rate": 0.001,
  "slippage_bps": 5.0,
  "research_capital": 1000.0,
  "max_experiments": 30,
  "random_seed": 42,
  "skip_duplicates": true
}
```
Validation limits: `fee_rate` `[0, 0.02]`, `slippage_bps` `[0, 100]`, `research_capital` `[100, 100000]`, `max_experiments` `[1, 60]`.

### `POST /api/v1/agent/chat`
```json
{
  "question": "Why did the baseline strategy lose money?",
  "session_id": "default"
}
```
Validation limits: `question` length `2–600`, `session_id` length `1–64`.

## Error Mapping
- FastAPI `400`, `404`, `409` → preserved faithfully with upstream JSON detail.
- FastAPI `5xx` → `502 Bad Gateway` (`AI_ENGINE_ERROR`).
- Unreachable → `503 Service Unavailable` (`AI_ENGINE_UNAVAILABLE`).
- Timeout → `504 Gateway Timeout` (`AI_ENGINE_TIMEOUT`).
