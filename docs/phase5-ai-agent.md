# QUANT AI — Phase 5 AI Quant Research Agent

## Overview
Phase 5 adds a deterministic, CPU-first **AI Quant Research Agent** integrated across the existing three-tier local stack:

```
React + Vite (127.0.0.1:5173)  ──►  Java 21 Spring Boot Gateway (127.0.0.1:8080)
                               ──►  Python FastAPI Quant Engine (127.0.0.1:8000)
                               ──►  SQLite (quant_ai.db — FastAPI sole writer)
```

No external LLM API key is required for core functionality. An optional env-gated LLM check exists (`QUANT_AI_LLM_API_URL` + `QUANT_AI_LLM_API_KEY`); when unset, chat and reports clearly label their output `mode: "deterministic"`.

## Module Structure (`ai-engine/ai_agent/`)
| Module | Responsibility |
|---|---|
| `agent_models.py` | Additive SQLAlchemy tables (`agent_research_runs`, `agent_strategy_results`, `agent_chat_history`, `agent_monitoring_snapshots`). Strictly separate from `market_candles` and paper-trading tables. |
| `market_analyzer.py` | Read-only loader for `15m` completed candles, strict in-memory resampling to completed `1h`/`4h` bars, data-quality checks (duplicates/gaps/nulls), extended indicators, objective swing support/resistance, and cross-symbol log-return correlation matrix. |
| `regime_detector.py` | Explainable causal classifier (`BULLISH_TREND`, `BEARISH_TREND`, `SIDEWAYS`, `HIGH_VOLATILITY`, `LOW_VOLATILITY`, `NORMAL_VOLATILITY`) using EMA spread/slope, Kaufman Efficiency Ratio, and rolling ATR% quartiles. |
| `performance_evaluator.py` | Chronological long-only spot simulator with next-bar-open execution, fee/slippage modeling, conservative intra-bar stop-loss-first ordering, drawdown, Profit Factor, expectancy, Sharpe (when meaningful), consecutive losses, and regime breakdown. |
| `strategy_researcher.py` | Catalog of 10 documented strategy families (including baseline replications), SHA-256 experiment deduplication hash, 50/25/25 chronological IS/Val/OOS split, and 3-window Walk-Forward evaluation. |
| `strategy_optimizer.py` | Bounded, seeded (`random.Random`) parameter search (`max_experiments <= 60`). Ranks candidates strictly using IS + Validation (`score_is_val_only`), never touching final OOS for selection. |
| `risk_analyst.py` | Overfitting ratio, losing streaks, fee-drag checks, regime sensitivity warnings, and transparent 4-tier acceptance gate. |
| `agent_memory.py` | Thread-locked SQLite persistence via FastAPI's sole SQLAlchemy engine. |
| `agent_scheduler.py` | Safe single-job daemon thread runner with duplicate-job rejection (`409`), pause, resume, cancel, progress %, and error reporting. Never auto-starts on boot or page refresh. |
| `agent_tools.py` | Allowlisted, read-only validated tool registry (`analyze_market`, `detect_regime`, `get_correlations`, `get_best_strategies`, `get_rejected_strategies`, `compare_strategies`, `explain_baseline`, `get_latest_research_run`, `get_paper_monitoring`, `suggest_next_research`). |
| `agent_core.py` | Orchestrates all 5 agent modes (`ANALYSIS`, `RESEARCH`, `OPTIMIZATION`, `MONITORING`, `REPORT`), full research workflow, and deterministic tool-grounded chat. |
| `agent_schemas.py` & `agent_router.py` | Pydantic validation and FastAPI `/agent/*` endpoints mounted in `main.py`. |

## Agent Modes & Safety Controls
- **ANALYSIS:** Technicals, regime detection, data quality, and cross-symbol correlations.
- **RESEARCH:** Evaluates default configurations of selected strategy families across chosen timeframes.
- **OPTIMIZATION:** Runs bounded seeded parameter variations; selection uses IS + Validation only.
- **MONITORING:** Compares live paper-trading metrics against historical OOS expectations and alerts on halts, drawdowns, or PF deterioration.
- **REPORT:** Structured summary strictly separating historical baseline, untouched OOS, and forward paper-trading metrics.

## Security & Resource Constraints
- **Paper-trading research only:** Zero real-money order execution, zero exchange private keys, zero automatic paper-order placement, zero modification to paper-trading risk limits.
- **Chat tool isolation:** No arbitrary code execution, `eval`/`exec`, shell access, raw SQL, or filesystem access. Symbols and timeframes are allowlist-validated.
- **Hardware budget (Windows, 8 GB RAM):** Pure CPU numpy/pandas, no deep-learning frameworks, no Docker/Redis/Kafka, hard cap of 60 experiments per run, services bound to `127.0.0.1`.
