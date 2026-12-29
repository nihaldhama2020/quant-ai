"""High-level orchestrator for the QUANT AI Research Agent (Phase 5).

Supports five explicit modes:
- ANALYSIS: market technicals, regimes, data quality, correlations.
- RESEARCH: bounded multi-strategy chronological backtest & validation.
- OPTIMIZATION: bounded seeded parameter search (IS+Val ranked, OOS untouched).
- MONITORING: compares live paper-trading state against historical expectations.
- REPORT: compiles honest structured summary distinguishing IS / OOS / Paper.

Core functionality is 100% deterministic and requires zero external LLM keys.
An optional external LLM integration is env-gated and clearly labeled when off.
"""

from __future__ import annotations

import logging
import os
import threading
import uuid
from typing import Any, Callable

from sqlalchemy.orm import Session

import config
import database
from ai_agent import agent_memory, agent_tools
from ai_agent.agent_models import utc_now_naive
from ai_agent.agent_scheduler import JobAlreadyRunningError, scheduler
from ai_agent.market_analyzer import (
    SUPPORTED_RESEARCH_TIMEFRAMES,
    analyze_symbol_market,
    assess_data_quality,
    compute_correlation_matrix,
    load_candles_df,
)
from ai_agent.risk_analyst import (
    ACCEPTANCE_CANDIDATE,
    ACCEPTANCE_INSUFFICIENT,
    ACCEPTANCE_REJECTED,
    ACCEPTANCE_VALIDATED,
)
from ai_agent.strategy_optimizer import build_experiment_plan, score_is_val_only
from ai_agent.strategy_researcher import (
    STRATEGY_CATALOG,
    compute_experiment_hash,
    evaluate_strategy_on_datasets,
)

logger = logging.getLogger(__name__)

# Separate default research capital (never modifies 500 USDT paper portfolio)
DEFAULT_RESEARCH_CAPITAL = 1000.0


def get_llm_status() -> dict[str, Any]:
    api_url = os.getenv("QUANT_AI_LLM_API_URL", "").strip()
    api_key = os.getenv("QUANT_AI_LLM_API_KEY", "").strip()
    enabled = bool(api_url and api_key)
    return {
        "llm_configured": enabled,
        "chat_mode": "llm" if enabled else "deterministic",
        "note": (
            "External LLM endpoint configured."
            if enabled
            else "No external LLM API key configured — using deterministic, tool-grounded quantitative analysis."
        ),
    }


def get_agent_status(db: Session) -> dict[str, Any]:
    sched = scheduler.get_status()
    runs = agent_memory.list_research_runs(db, limit=1)
    latest_run = runs[0] if runs else None
    all_strats = agent_memory.list_strategy_results(db, limit=200)

    validated = sum(1 for s in all_strats if s["acceptance_status"] == ACCEPTANCE_VALIDATED)
    candidates = sum(1 for s in all_strats if s["acceptance_status"] == ACCEPTANCE_CANDIDATE)
    rejected = sum(1 for s in all_strats if s["acceptance_status"] == ACCEPTANCE_REJECTED)
    insufficient = sum(1 for s in all_strats if s["acceptance_status"] == ACCEPTANCE_INSUFFICIENT)

    best_oos_pf = None
    best_strategy = None
    for s in all_strats:
        if s["oos_trade_count"] >= 15 and s["oos_profit_factor"] is not None:
            best_oos_pf = s["oos_profit_factor"]
            best_strategy = {
                "id": s["id"],
                "strategy_name": s["strategy_name"],
                "strategy_family": s["strategy_family"],
                "timeframe": s["timeframe"],
                "oos_profit_factor": s["oos_profit_factor"],
                "oos_net_return_pct": s["oos_net_return_pct"],
                "oos_max_drawdown_pct": s["oos_max_drawdown_pct"],
                "oos_trade_count": s["oos_trade_count"],
                "acceptance_status": s["acceptance_status"],
            }
            break

    return {
        "agent_name": "QUANT AI Research Agent",
        "mode": sched["current_mode"] if sched["running"] else "ANALYSIS",
        "job_status": sched["job_status"],
        "running": sched["running"],
        "paused": sched["paused"],
        "active_run_id": sched["active_run_id"],
        "progress_pct": sched["progress_pct"],
        "current_step": sched["current_step"],
        "last_error": sched["last_error"],
        "paper_trading_only": True,
        "auto_execution_enabled": False,
        "llm": get_llm_status(),
        "memory_summary": {
            "total_experiments_stored": len(all_strats),
            "validated_count": validated,
            "candidate_count": candidates,
            "rejected_count": rejected,
            "insufficient_count": insufficient,
            "best_oos_pf_eligible": best_oos_pf,
            "best_strategy": best_strategy,
        },
        "available_strategies": [
            {
                "family": spec.family,
                "display_name": spec.display_name,
                "supported_regimes": list(spec.supported_regimes),
                "hypothesis": spec.hypothesis,
            }
            for spec in STRATEGY_CATALOG.values()
        ],
        "available_timeframes": list(SUPPORTED_RESEARCH_TIMEFRAMES),
        "available_tools": sorted(agent_tools.READ_ONLY_TOOL_REGISTRY.keys()),
        "latest_run": latest_run,
    }


def run_market_analysis(
    db: Session,
    *,
    symbols: list[str] | None = None,
    timeframe: str = "1h",
) -> dict[str, Any]:
    target_symbols = [s.strip().upper() for s in (symbols or list(config.SYMBOLS))]
    analyses = {}
    for sym in target_symbols:
        if sym not in config.SYMBOLS:
            continue
        analyses[sym] = analyze_symbol_market(db, sym, timeframe=timeframe)
    corr = compute_correlation_matrix(db, list(analyses.keys()), timeframe=timeframe)
    return {
        "mode": "ANALYSIS",
        "timeframe": timeframe,
        "generated_at": utc_now_naive().isoformat(),
        "symbols": analyses,
        "correlations": corr,
    }


def execute_research_pipeline_sync(
    db: Session,
    *,
    run_id: str,
    mode: str,
    symbols: list[str],
    timeframes: list[str],
    strategy_families: list[str] | None,
    fee_rate: float,
    slippage_bps: float,
    research_capital: float,
    max_experiments: int,
    random_seed: int,
    skip_duplicates: bool = True,
    pause_event: threading.Event | None = None,
    stop_event: threading.Event | None = None,
    progress_cb: Callable[[float, str], None] | None = None,
) -> dict[str, Any]:
    """Run the 14-step deterministic research workflow synchronously or inside a worker thread."""
    def _report(pct: float, step: str) -> None:
        if progress_cb:
            progress_cb(pct, step)
        agent_memory.update_research_run(db, run_id, progress_pct=pct, current_step=step)

    def _check_controls() -> bool:
        """Wait while paused; return True if cancelled."""
        while pause_event is not None and not pause_event.is_set():
            if stop_event is not None and stop_event.is_set():
                return True
            threading.Event().wait(0.2)
        return stop_event is not None and stop_event.is_set()

    agent_memory.update_research_run(
        db, run_id, status="RUNNING", started_at=utc_now_naive(), current_step="Loading completed candles"
    )
    _report(5.0, "Loading completed market candles")

    # Step 1-2: Load datasets per timeframe + check data quality
    datasets_by_tf: dict[str, dict[str, Any]] = {}
    quality_notes: dict[str, Any] = {}
    for tf in timeframes:
        tf_data = {}
        for sym in symbols:
            df = load_candles_df(db, sym, timeframe=tf)
            q = assess_data_quality(df, timeframe=tf)
            quality_notes[f"{sym}:{tf}"] = q
            if q["usable"] and len(df) >= 120:
                tf_data[sym] = df
        datasets_by_tf[tf] = tf_data

    # Step 5: Build bounded experiment plan
    plan = build_experiment_plan(
        strategy_families=strategy_families,
        timeframes=timeframes,
        mode=mode,
        max_experiments=max_experiments,
        seed=random_seed,
    )
    total_planned = len(plan)
    if total_planned == 0:
        agent_memory.update_research_run(
            db,
            run_id,
            status="FAILED",
            error_message="No valid experiments in plan",
            finished_at=utc_now_naive(),
        )
        return {"run_id": run_id, "status": "FAILED", "error": "No valid experiments in plan"}

    counts = {
        "total": 0,
        "skipped": 0,
        "validated": 0,
        "candidate": 0,
        "rejected": 0,
        "insufficient": 0,
    }
    saved_summaries: list[dict[str, Any]] = []

    for idx, (spec, tf, params) in enumerate(plan):
        if _check_controls():
            agent_memory.update_research_run(
                db,
                run_id,
                status="CANCELLED",
                current_step="Cancelled by user",
                total_experiments=counts["total"],
                skipped_duplicates=counts["skipped"],
                validated_count=counts["validated"],
                candidate_count=counts["candidate"],
                rejected_count=counts["rejected"],
                insufficient_count=counts["insufficient"],
                finished_at=utc_now_naive(),
            )
            return {"run_id": run_id, "status": "CANCELLED", **counts}

        tf_datasets = datasets_by_tf.get(tf, {})
        if not tf_datasets:
            continue

        exp_hash = compute_experiment_hash(
            spec.family, tf, list(tf_datasets.keys()), params, fee_rate, slippage_bps
        )
        pct = 10.0 + ((idx + 1) / max(total_planned, 1)) * 85.0
        _report(pct, f"Evaluating {spec.family} ({tf}) [{idx + 1}/{total_planned}]")

        if skip_duplicates and agent_memory.has_experiment_hash(db, exp_hash):
            counts["skipped"] += 1
            continue

        result = evaluate_strategy_on_datasets(
            spec=spec,
            datasets=tf_datasets,
            timeframe=tf,
            params=params,
            fee_rate=fee_rate,
            slippage_bps=slippage_bps,
            research_capital=research_capital,
        )
        row = agent_memory.save_strategy_result(db, run_id, result)
        counts["total"] += 1

        st = result["acceptance_status"]
        if st == ACCEPTANCE_VALIDATED:
            counts["validated"] += 1
        elif st == ACCEPTANCE_CANDIDATE:
            counts["candidate"] += 1
        elif st == ACCEPTANCE_INSUFFICIENT:
            counts["insufficient"] += 1
        else:
            counts["rejected"] += 1

        is_val_score = score_is_val_only(result["is_metrics"], result["val_metrics"])
        saved_summaries.append(
            {
                "id": row.id,
                "strategy_family": result["strategy_family"],
                "strategy_name": result["strategy_name"],
                "timeframe": tf,
                "is_val_score": is_val_score,
                "is_pf": result["is_metrics"].get("profit_factor"),
                "val_pf": result["val_metrics"].get("profit_factor"),
                "oos_pf": result["oos_metrics"].get("profit_factor"),
                "oos_return_pct": result["oos_metrics"].get("net_return_pct"),
                "oos_dd_pct": result["oos_metrics"].get("max_drawdown_pct"),
                "oos_trades": result["oos_metrics"].get("trade_count"),
                "acceptance_status": st,
            }
        )

    # Rank strictly by IS+Validation score for honest selection commentary
    saved_summaries.sort(key=lambda s: s["is_val_score"], reverse=True)
    selected_by_is_val = saved_summaries[0] if saved_summaries else None
    target_achieved = any(
        (s["oos_pf"] or 0.0) > 1.0 and (s["oos_trades"] or 0) >= 15 for s in saved_summaries
    )

    summary = {
        "target_oos_pf_gt_1_achieved": target_achieved,
        "selected_by_is_val": selected_by_is_val,
        "top_is_val_ranked": saved_summaries[:5],
        "data_quality_checked": len(quality_notes),
        "honest_note": (
            "At least one strategy achieved OOS Profit Factor > 1.00 after costs with >= 15 trades."
            if target_achieved
            else "No evaluated strategy achieved OOS Profit Factor > 1.00 after costs with >= 15 trades on this dataset."
        ),
    }

    agent_memory.update_research_run(
        db,
        run_id,
        status="COMPLETED",
        progress_pct=100.0,
        current_step="Completed",
        total_experiments=counts["total"],
        skipped_duplicates=counts["skipped"],
        validated_count=counts["validated"],
        candidate_count=counts["candidate"],
        rejected_count=counts["rejected"],
        insufficient_count=counts["insufficient"],
        summary=summary,
        finished_at=utc_now_naive(),
    )
    return {"run_id": run_id, "status": "COMPLETED", **counts, "summary": summary}


def start_research_job(
    db: Session,
    *,
    mode: str = "RESEARCH",
    symbols: list[str] | None = None,
    timeframes: list[str] | None = None,
    strategy_families: list[str] | None = None,
    fee_rate: float = config.PAPER_DEFAULT_FEE_RATE,
    slippage_bps: float = config.PAPER_DEFAULT_SLIPPAGE_BPS,
    research_capital: float = DEFAULT_RESEARCH_CAPITAL,
    max_experiments: int = 30,
    random_seed: int = 42,
    skip_duplicates: bool = True,
) -> dict[str, Any]:
    """Create a research run row and launch it on the safe single-job background thread."""
    norm_mode = mode.strip().upper()
    if norm_mode not in ("RESEARCH", "OPTIMIZATION"):
        raise ValueError("Research job mode must be RESEARCH or OPTIMIZATION")

    target_symbols = [s.strip().upper() for s in (symbols or list(config.SYMBOLS))]
    for sym in target_symbols:
        if sym not in config.SYMBOLS:
            raise ValueError(f"Unsupported symbol: {sym}")

    target_tfs = [tf.strip().lower() for tf in (timeframes or ["15m", "1h", "4h"])]
    for tf in target_tfs:
        if tf not in SUPPORTED_RESEARCH_TIMEFRAMES:
            raise ValueError(f"Unsupported timeframe: {tf}")

    families = [f for f in (strategy_families or list(STRATEGY_CATALOG.keys())) if f in STRATEGY_CATALOG]
    if not families:
        raise ValueError("No valid strategy families specified")

    bounded_max = max(1, min(int(max_experiments), 60))

    if scheduler.get_status()["running"]:
        raise JobAlreadyRunningError("Another research job is already running")

    run_id = uuid.uuid4().hex
    run = agent_memory.create_research_run(
        db,
        run_id=run_id,
        mode=norm_mode,
        symbols=target_symbols,
        timeframes=target_tfs,
        strategy_families=families,
        fee_rate=float(fee_rate),
        slippage_bps=float(slippage_bps),
        research_capital=float(research_capital),
        random_seed=int(random_seed),
        max_experiments=bounded_max,
    )

    def _worker(pause_evt, stop_evt, progress_cb):
        worker_db = database.SessionLocal()
        try:
            execute_research_pipeline_sync(
                worker_db,
                run_id=run_id,
                mode=norm_mode,
                symbols=target_symbols,
                timeframes=target_tfs,
                strategy_families=families,
                fee_rate=float(fee_rate),
                slippage_bps=float(slippage_bps),
                research_capital=float(research_capital),
                max_experiments=bounded_max,
                random_seed=int(random_seed),
                skip_duplicates=skip_duplicates,
                pause_event=pause_evt,
                stop_event=stop_evt,
                progress_cb=progress_cb,
            )
        except Exception as exc:
            agent_memory.update_research_run(
                worker_db,
                run_id,
                status="FAILED",
                error_message=str(exc),
                finished_at=utc_now_naive(),
            )
            raise
        finally:
            worker_db.close()

    scheduler.start_job(run_id=run_id, mode=norm_mode, worker=_worker)
    return agent_memory.serialize_run(run)


def get_monitoring_summary(db: Session, *, persist: bool = False) -> dict[str, Any]:
    snap = agent_tools.tool_get_paper_monitoring(db)
    if persist:
        return agent_memory.save_monitoring_snapshot(db, snap)
    return snap


def generate_report(db: Session) -> dict[str, Any]:
    status = get_agent_status(db)
    best = agent_tools.tool_get_best_strategies(db, limit=10)
    rejected = agent_tools.tool_get_rejected_strategies(db, limit=10)
    baseline = agent_tools.tool_explain_baseline(db)
    monitoring = agent_tools.tool_get_paper_monitoring(db)
    regimes = agent_tools.tool_detect_regime(db, timeframe="1h")
    suggestions = agent_tools.tool_suggest_next_research(db)

    return {
        "mode": "REPORT",
        "generated_at": utc_now_naive().isoformat(),
        "data_separation_notice": (
            "Historical backtest, untouched out-of-sample, and forward paper-trading metrics "
            "are strictly separated and must not be combined."
        ),
        "historical_baseline": baseline["historical_csv_baseline"],
        "research_summary": status["memory_summary"],
        "latest_run": status["latest_run"],
        "validated_strategies": best["validated"],
        "research_candidates": best["candidates"],
        "top_strategies_by_oos_pf": best["top_by_oos_pf"],
        "rejected_sample": rejected["rejected"][:5],
        "current_regimes_1h": regimes["regimes"],
        "forward_paper_monitoring": monitoring,
        "next_research_suggestions": suggestions["suggestions"],
    }


def answer_chat_question(
    db: Session,
    *,
    question: str,
    session_id: str = "default",
) -> dict[str, Any]:
    """Deterministic, read-only tool-grounded chat assistant (zero fabricated numbers)."""
    q = question.strip()
    q_low = q.lower()
    agent_memory.save_chat_message(db, session_id=session_id, role="user", mode="user", content=q)

    tools_used: list[str] = []
    context: dict[str, Any] = {}
    lines: list[str] = []

    detected_symbol = "BTC/USDT"
    for sym in config.SYMBOLS:
        base = sym.split("/")[0].lower()
        if base in q_low:
            detected_symbol = sym
            break

    detected_tf = "1h"
    for tf in ("15m", "4h", "1h"):
        if tf in q_low:
            detected_tf = tf
            break

    if any(k in q_low for k in ("analyse", "analyze", "market", "btc", "eth", "bnb", "sol", "xrp")) and not any(
        k in q_low for k in ("compare", "best", "reject", "baseline", "next")
    ):
        tools_used.append("analyze_market")
        analysis = agent_tools.tool_analyze_market(db, symbol=detected_symbol, timeframe=detected_tf)
        context["analysis"] = analysis
        ind = analysis.get("indicators", {})
        reg = analysis.get("regime", {})
        sr = analysis.get("support_resistance", {})
        lines.append(f"**{detected_symbol} ({detected_tf}) Market Analysis** *(deterministic, completed candles)*")
        lines.append(analysis.get("summary", "No summary available."))
        if ind:
            lines.append(
                f"- EMA 20: {ind.get('ema_20')} | EMA 50: {ind.get('ema_50')} | RSI(14): {ind.get('rsi_14')} | "
                f"MACD Hist: {ind.get('macd_histogram')} | ATR%: {ind.get('atr_pct')}%"
            )
        if sr.get("support") or sr.get("resistance"):
            lines.append(f"- Objective Support: {sr.get('support')} | Resistance: {sr.get('resistance')}")
        lines.append(f"- Regime reasoning: {reg.get('explanation', 'Unavailable')}")

    elif "regime" in q_low:
        tools_used.append("detect_regime")
        reg_data = agent_tools.tool_detect_regime(db, timeframe=detected_tf)
        context["regimes"] = reg_data
        lines.append(f"**Current Market Regimes ({detected_tf})**")
        for sym, r in reg_data["regimes"].items():
            lines.append(f"- **{sym}**: {r['primary_regime']} / {r['volatility_regime']} — {r['explanation']}")

    elif any(k in q_low for k in ("why", "lose", "lost", "baseline", "0.36")):
        tools_used.append("explain_baseline")
        base_data = agent_tools.tool_explain_baseline(db)
        context["baseline"] = base_data
        orig = base_data["historical_csv_baseline"]["original_exit_full"]
        ema = base_data["historical_csv_baseline"]["ema20_exit_full"]
        lines.append("**Why the Baseline Strategy Lost Money** *(from preserved historical CSVs)*")
        lines.append(
            f"- Original Exit (15m): {orig['trades']} trades, Win Rate {orig['win_rate_pct']}%, "
            f"Net P&L {orig['net_pnl']}, Profit Factor **{orig['profit_factor']}**."
        )
        lines.append(
            f"- EMA 20 Exit (15m): {ema['trades']} trades, Win Rate {ema['win_rate_pct']}%, "
            f"Net P&L {ema['net_pnl']}, Profit Factor **{ema['profit_factor']}**."
        )
        lines.append(f"- Key driver: {orig['note']}")
        lines.append(f"- Caveat: {base_data['historical_csv_baseline']['caveat']}")

    elif any(k in q_low for k in ("reject", "failed", "reason")):
        tools_used.append("get_rejected_strategies")
        rej = agent_tools.tool_get_rejected_strategies(db, limit=10)
        context["rejected"] = rej
        lines.append(
            f"**Rejected & Insufficient-Data Strategies** ({rej['rejected_count']} rejected, "
            f"{rej['insufficient_data_count']} insufficient data)"
        )
        for r in rej["rejected"][:6]:
            reasons = "; ".join(r["rejection_reasons"][:2]) or "Failed acceptance thresholds"
            lines.append(
                f"- **{r['strategy_name']} ({r['timeframe']})** — OOS PF: {r['oos_profit_factor']}, "
                f"Trades: {r['oos_trade_count']} — {reasons}"
            )
        if not rej["rejected"]:
            lines.append("No rejected strategy records stored yet. Run a research job first.")

    elif "compare" in q_low:
        tools_used.append("compare_strategies")
        kws = [k for k in ("ema", "rsi", "macd", "bollinger", "trend", "atr", "momentum", "regime", "baseline") if k in q_low]
        comp = agent_tools.tool_compare_strategies(db, keywords=kws or None)
        context["comparison"] = comp
        lines.append(f"**Strategy Comparison** (matched {comp['count']} stored experiment(s))")
        for r in comp["strategies"][:8]:
            lines.append(
                f"- **{r['strategy_name']} ({r['timeframe']})** — IS PF: {r['is_profit_factor']} | "
                f"Val PF: {r['val_profit_factor']} | OOS PF: {r['oos_profit_factor']} | "
                f"OOS Ret: {r['oos_net_return_pct']}% | Trades: {r['oos_trade_count']} | Status: `{r['acceptance_status']}`"
            )
        if not comp["strategies"]:
            lines.append("No matching experiments found in research memory.")

    elif any(k in q_low for k in ("drawdown", "paper", "monitor", "portfolio")):
        tools_used.append("get_paper_monitoring")
        mon = agent_tools.tool_get_paper_monitoring(db)
        context["monitoring"] = mon
        lines.append("**Forward Paper-Trading Monitoring** *(separate from backtests)*")
        lines.append(
            f"- Equity: {mon['paper_equity']} USDT | Cash: {mon['paper_cash_balance']} USDT | "
            f"Realized P&L: {mon['paper_realized_pnl']} USDT | Unrealized: {mon['paper_unrealized_pnl']} USDT"
        )
        lines.append(
            f"- Drawdown: {mon['paper_drawdown_pct']}% | Daily Loss: {mon['paper_daily_loss_pct']}% | "
            f"Completed Trades: {mon['paper_trade_count']} | Paper PF: {mon['paper_profit_factor']}"
        )
        lines.append(f"- Recommendation: {mon['recommendation']}")

    elif any(k in q_low for k in ("next", "suggest", "research next")):
        tools_used.append("suggest_next_research")
        sug = agent_tools.tool_suggest_next_research(db)
        context["suggestions"] = sug
        lines.append("**Recommended Next Research Steps**")
        for item in sug["suggestions"]:
            lines.append(f"- {item}")

    elif any(k in q_low for k in ("latest", "summarize", "summary", "run")):
        tools_used.append("get_latest_research_run")
        run_info = agent_tools.tool_get_latest_research_run(db)
        context["latest_run"] = run_info
        latest = run_info["latest"]
        if latest:
            lines.append(f"**Latest Research Run (`{latest['id'][:8]}`)**")
            lines.append(
                f"- Mode: {latest['mode']} | Status: {latest['status']} | "
                f"Experiments: {latest['total_experiments']} (skipped {latest['skipped_duplicates']} duplicates)"
            )
            lines.append(
                f"- Validated: {latest['validated_count']} | Candidates: {latest['candidate_count']} | "
                f"Rejected: {latest['rejected_count']} | Insufficient Data: {latest['insufficient_count']}"
            )
            if latest.get("summary"):
                lines.append(f"- Honest Verdict: {latest['summary'].get('honest_note')}")
        else:
            lines.append("No research runs have been executed yet.")

    else:
        tools_used.append("get_best_strategies")
        best = agent_tools.tool_get_best_strategies(db, limit=10)
        context["best"] = best
        lines.append("**Best Researched Strategies (Out-of-Sample after costs)**")
        if best["top_by_oos_pf"]:
            for r in best["top_by_oos_pf"]:
                lines.append(
                    f"- **{r['strategy_name']} ({r['timeframe']})** — OOS PF: **{r['oos_profit_factor']}**, "
                    f"Net Return: {r['oos_net_return_pct']}%, Max DD: {r['oos_max_drawdown_pct']}%, "
                    f"Trades: {r['oos_trade_count']}, Status: `{r['acceptance_status']}`"
                )
        else:
            lines.append("No strategy research experiments are stored yet. Start a research run to generate results.")

    reply_text = "\n".join(lines)
    msg = agent_memory.save_chat_message(
        db,
        session_id=session_id,
        role="assistant",
        mode="deterministic",
        content=reply_text,
        tools_used=tools_used,
        context=None,
    )
    return {
        "reply": reply_text,
        "mode": "deterministic",
        "llm_used": False,
        "tools_used": tools_used,
        "message": msg,
        "note": "Generated deterministically from verified local SQLite data and predefined read-only tools.",
    }
