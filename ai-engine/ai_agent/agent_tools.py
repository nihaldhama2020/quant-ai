"""Predefined, strictly read-only, validated research tools for QUANT AI agent.

Security guarantee:
- NO arbitrary code execution, NO eval/exec, NO shell commands.
- NO raw SQL queries, NO filesystem read/write from chat inputs.
- Every tool validates symbol/timeframe against allowlists before querying.
"""

from __future__ import annotations

from typing import Any, Callable

from sqlalchemy.orm import Session

import config
from ai_agent import agent_memory
from ai_agent.market_analyzer import (
    SUPPORTED_RESEARCH_TIMEFRAMES,
    analyze_symbol_market,
    compute_correlation_matrix,
)
from ai_agent.risk_analyst import (
    ACCEPTANCE_CANDIDATE,
    ACCEPTANCE_INSUFFICIENT,
    ACCEPTANCE_REJECTED,
    ACCEPTANCE_VALIDATED,
)
import paper_service

HISTORICAL_BASELINE_REFERENCE = {
    "source": "docs/baseline-results.md (preserved historical CSVs)",
    "original_exit_full": {
        "trades": 1374,
        "win_rate_pct": 25.40,
        "net_pnl": -3266.74,
        "profit_factor": 0.356,
        "note": "Trading fees (~$2,748 at 0.1%/side) drove ~84% of net losses on 15m timeframe.",
    },
    "ema20_exit_full": {
        "trades": 974,
        "win_rate_pct": 18.69,
        "net_pnl": -2448.20,
        "profit_factor": 0.424,
        "note": "EMA 20 exit reduced trade count and loss vs original exit, still unprofitable after fees.",
    },
    "caveat": "Historical CSVs pre-date the signals.py RSI-65 filter edit and are kept read-only.",
}


def _validate_symbol(symbol: str) -> str:
    norm = symbol.strip().upper()
    if norm not in config.SYMBOLS:
        raise ValueError(f"Unsupported symbol '{symbol}'. Allowed: {', '.join(config.SYMBOLS)}")
    return norm


def _validate_timeframe(timeframe: str) -> str:
    norm = timeframe.strip().lower()
    if norm not in SUPPORTED_RESEARCH_TIMEFRAMES:
        raise ValueError(
            f"Unsupported timeframe '{timeframe}'. Allowed: {', '.join(SUPPORTED_RESEARCH_TIMEFRAMES)}"
        )
    return norm


def tool_analyze_market(db: Session, *, symbol: str = "BTC/USDT", timeframe: str = "1h") -> dict[str, Any]:
    return analyze_symbol_market(db, _validate_symbol(symbol), _validate_timeframe(timeframe))


def tool_detect_regime(db: Session, *, timeframe: str = "1h") -> dict[str, Any]:
    tf = _validate_timeframe(timeframe)
    regimes = {}
    for sym in config.SYMBOLS:
        analysis = analyze_symbol_market(db, sym, tf)
        regimes[sym] = analysis["regime"]
    return {"timeframe": tf, "regimes": regimes}


def tool_get_correlations(db: Session, *, timeframe: str = "1h") -> dict[str, Any]:
    tf = _validate_timeframe(timeframe)
    return compute_correlation_matrix(db, list(config.SYMBOLS), timeframe=tf)


def tool_get_best_strategies(db: Session, *, limit: int = 10) -> dict[str, Any]:
    results = agent_memory.list_strategy_results(db, limit=min(max(limit, 1), 50))
    return {
        "total_returned": len(results),
        "validated": [r for r in results if r["acceptance_status"] == ACCEPTANCE_VALIDATED],
        "candidates": [r for r in results if r["acceptance_status"] == ACCEPTANCE_CANDIDATE],
        "top_by_oos_pf": results[:5],
    }


def tool_get_rejected_strategies(db: Session, *, limit: int = 15) -> dict[str, Any]:
    rejected = agent_memory.list_strategy_results(db, acceptance_status=ACCEPTANCE_REJECTED, limit=limit)
    insufficient = agent_memory.list_strategy_results(db, acceptance_status=ACCEPTANCE_INSUFFICIENT, limit=limit)
    return {
        "rejected_count": len(rejected),
        "insufficient_data_count": len(insufficient),
        "rejected": rejected,
        "insufficient_data": insufficient,
    }


def tool_compare_strategies(db: Session, *, keywords: list[str] | None = None) -> dict[str, Any]:
    all_res = agent_memory.list_strategy_results(db, limit=100)
    if keywords:
        lowered = [k.lower() for k in keywords]
        filtered = [
            r for r in all_res
            if any(k in r["strategy_family"].lower() or k in r["strategy_name"].lower() for k in lowered)
        ]
    else:
        filtered = all_res[:20]
    return {"count": len(filtered), "strategies": filtered}


def tool_explain_baseline(db: Session) -> dict[str, Any]:
    latest_baselines = agent_memory.list_strategy_results(db, strategy_family="baseline_rsi65_momentum", limit=5)
    return {
        "historical_csv_baseline": HISTORICAL_BASELINE_REFERENCE,
        "replicated_rsi65_runs": latest_baselines,
    }


def tool_get_latest_research_run(db: Session) -> dict[str, Any]:
    runs = agent_memory.list_research_runs(db, limit=5)
    return {"runs": runs, "latest": runs[0] if runs else None}


def tool_get_paper_monitoring(db: Session) -> dict[str, Any]:
    portfolio = paper_service.get_portfolio_summary(db, price_source="latest_candle")
    trades = paper_service.list_trades(db, limit=200)
    risk = paper_service.get_risk_status(db, price_source="latest_candle")

    gross_win = sum(t["net_pnl"] for t in trades if t["net_pnl"] > 0)
    gross_loss = abs(sum(t["net_pnl"] for t in trades if t["net_pnl"] < 0))
    paper_pf = (
        round(gross_win / gross_loss, 4)
        if gross_loss > 0
        else (99.99 if gross_win > 0 else None)
    )

    all_results = agent_memory.list_strategy_results(db, limit=50)
    eligible_results = [r for r in all_results if int(r.get("oos_trade_count") or 0) >= 15]
    best_results = eligible_results or all_results
    expected_pf = best_results[0]["oos_profit_factor"] if eligible_results else None
    active_strategy = (
        best_results[0]["strategy_name"]
        if eligible_results and best_results[0]["acceptance_status"] == ACCEPTANCE_VALIDATED
        else None
    )

    alerts = []
    deterioration = False
    if risk["trading_halted"]:
        alerts.append(f"TRADING HALTED: {risk['halt_reason']}")
        deterioration = True
    elif risk["daily_loss_halted"]:
        alerts.append("Daily loss halt active on paper portfolio.")
        deterioration = True
    if portfolio["drawdown_percent"] >= 5.0:
        alerts.append(f"Elevated paper drawdown: {portfolio['drawdown_percent']:.2f}%.")
    if len(trades) >= 10 and paper_pf is not None and paper_pf < 0.85:
        alerts.append(f"Paper Profit Factor ({paper_pf:.2f}) indicates deterioration below 0.85.")
        deterioration = True
    if expected_pf is not None and expected_pf <= 1.0:
        alerts.append(
            f"Best researched OOS Profit Factor ({expected_pf:.2f}) is not above 1.00 after costs."
        )

    if len(trades) == 0:
        rec = (
            "No completed forward paper trades yet. Continue manual research validation; "
            "do not auto-execute signals."
        )
    elif deterioration:
        rec = "Deterioration or halt detected. Pause manual execution of current strategy and review risk."
    else:
        rec = "Paper portfolio operating within configured risk guardrails."

    return {
        "portfolio_name": portfolio["name"],
        "active_strategy": active_strategy,
        "paper_equity": portfolio["total_equity"],
        "paper_initial_capital": portfolio["initial_capital"],
        "paper_cash_balance": portfolio["cash_balance"],
        "paper_realized_pnl": portfolio["realized_pnl"],
        "paper_unrealized_pnl": portfolio["unrealized_pnl"],
        "paper_drawdown_pct": portfolio["drawdown_percent"],
        "paper_daily_loss_pct": portfolio["daily_loss_percent"],
        "paper_trade_count": len(trades),
        "paper_profit_factor": paper_pf,
        "trading_halted": risk["trading_halted"],
        "daily_loss_halted": risk["daily_loss_halted"],
        "expected_oos_pf": expected_pf,
        "deterioration_detected": deterioration,
        "alerts": alerts,
        "recommendation": rec,
        "note": "Forward paper-trading metrics are strictly separate from historical backtest metrics.",
    }


def tool_suggest_next_research(db: Session) -> dict[str, Any]:
    runs = agent_memory.list_research_runs(db, limit=10)
    results = agent_memory.list_strategy_results(db, limit=100)
    tested_families = {r["strategy_family"] for r in results}
    tested_tfs = {r["timeframe"] for r in results}

    from ai_agent.strategy_researcher import STRATEGY_CATALOG

    untested = [f for f in STRATEGY_CATALOG.keys() if f not in tested_families]
    suggestions = []
    if untested:
        suggestions.append(f"Evaluate untested strategy families: {', '.join(untested[:4])}.")
    if "4h" not in tested_tfs:
        suggestions.append("Test 4h resampled completed candles to lower fee-to-move ratio vs 15m.")
    if "1h" not in tested_tfs:
        suggestions.append("Test 1h resampled completed candles as a balanced trend/noise timeframe.")
    if results:
        best = results[0]
        if (best["oos_profit_factor"] or 0.0) <= 1.0:
            suggestions.append(
                "Current dataset shows no OOS PF > 1.00 yet; investigate longer historical horizon (>90 days) "
                "and regime-gated exits rather than curve-fitting existing 90-day candles."
            )
        else:
            suggestions.append(
                f"Run walk-forward optimization on '{best['strategy_name']}' ({best['timeframe']}) "
                "with strict IS/Validation-only selection and verify fee sensitivity."
            )
    if not runs:
        suggestions.append("Start an initial bounded multi-timeframe RESEARCH run across 15m, 1h, and 4h.")

    return {"suggestions": suggestions, "tested_families": sorted(tested_families), "tested_timeframes": sorted(tested_tfs)}


READ_ONLY_TOOL_REGISTRY: dict[str, Callable[..., dict[str, Any]]] = {
    "analyze_market": tool_analyze_market,
    "detect_regime": tool_detect_regime,
    "get_correlations": tool_get_correlations,
    "get_best_strategies": tool_get_best_strategies,
    "get_rejected_strategies": tool_get_rejected_strategies,
    "compare_strategies": tool_compare_strategies,
    "explain_baseline": tool_explain_baseline,
    "get_latest_research_run": tool_get_latest_research_run,
    "get_paper_monitoring": tool_get_paper_monitoring,
    "suggest_next_research": tool_suggest_next_research,
}
