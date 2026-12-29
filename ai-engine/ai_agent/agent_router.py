"""FastAPI router for Phase 5 AI Quant Research Agent (/agent/*).

Paper-trading research only:
- Never executes real or paper orders.
- Never modifies existing paper portfolio, risk limits, or market_candles.
- Research runs are explicit POST requests; never auto-triggered on GET or boot.
"""

from __future__ import annotations

from typing import Generator

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

import config
import database
from ai_agent import agent_core, agent_memory
from ai_agent.agent_scheduler import JobAlreadyRunningError, scheduler
from ai_agent.agent_schemas import AgentChatRequest, AgentResearchRequest
from ai_agent.market_analyzer import SUPPORTED_RESEARCH_TIMEFRAMES

router = APIRouter(prefix="/agent", tags=["ai-research-agent"])


def get_db() -> Generator[Session, None, None]:
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/status")
def agent_status(db: Session = Depends(get_db)):
    return agent_core.get_agent_status(db)


@router.get("/analysis")
def agent_analysis(
    symbol: str | None = Query(default=None),
    timeframe: str = Query(default="1h"),
    db: Session = Depends(get_db),
):
    tf = timeframe.strip().lower()
    if tf not in SUPPORTED_RESEARCH_TIMEFRAMES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported timeframe '{timeframe}'. Allowed: {', '.join(SUPPORTED_RESEARCH_TIMEFRAMES)}",
        )
    symbols = None
    if symbol:
        norm = symbol.strip().upper()
        if norm not in config.SYMBOLS:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported symbol '{symbol}'. Allowed: {', '.join(config.SYMBOLS)}",
            )
        symbols = [norm]
    return agent_core.run_market_analysis(db, symbols=symbols, timeframe=tf)


@router.post("/research/start")
def start_research(
    request: AgentResearchRequest,
    db: Session = Depends(get_db),
):
    try:
        run = agent_core.start_research_job(
            db,
            mode=request.mode,
            symbols=request.symbols,
            timeframes=request.timeframes,
            strategy_families=request.strategy_families,
            fee_rate=request.fee_rate,
            slippage_bps=request.slippage_bps,
            research_capital=request.research_capital,
            max_experiments=request.max_experiments,
            random_seed=request.random_seed,
            skip_duplicates=request.skip_duplicates,
        )
        return run
    except JobAlreadyRunningError as exc:
        raise HTTPException(status_code=409, detail=str(exc))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.get("/research/jobs/{run_id}")
def get_research_job(run_id: str, db: Session = Depends(get_db)):
    run = agent_memory.get_research_run(db, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail=f"Research run '{run_id}' not found")
    return run


@router.post("/research/pause")
def pause_research():
    return scheduler.pause()


@router.post("/research/resume")
def resume_research():
    return scheduler.resume()


@router.post("/research/cancel")
def cancel_research():
    return scheduler.stop()


@router.get("/history")
def research_history(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
):
    return {"runs": agent_memory.list_research_runs(db, limit=limit)}


@router.get("/strategies")
def list_strategies(
    run_id: str | None = Query(default=None),
    acceptance_status: str | None = Query(default=None),
    timeframe: str | None = Query(default=None),
    strategy_family: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=200),
    db: Session = Depends(get_db),
):
    items = agent_memory.list_strategy_results(
        db,
        run_id=run_id,
        acceptance_status=acceptance_status,
        timeframe=timeframe,
        strategy_family=strategy_family,
        limit=limit,
    )
    return {"total": len(items), "strategies": items}


@router.get("/strategies/compare")
def compare_strategies(
    timeframe: str | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=150),
    db: Session = Depends(get_db),
):
    items = agent_memory.list_strategy_results(db, timeframe=timeframe, limit=limit)
    return {
        "total": len(items),
        "data_separation_note": "In-sample, Validation, and untouched Out-of-Sample metrics are reported separately.",
        "strategies": items,
    }


@router.get("/strategies/{strategy_id}")
def strategy_detail(strategy_id: int, db: Session = Depends(get_db)):
    item = agent_memory.get_strategy_result(db, strategy_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Strategy result {strategy_id} not found")
    return item


@router.get("/strategies/{strategy_id}/export")
def export_strategy_report(strategy_id: int, db: Session = Depends(get_db)):
    """Export a reproducible research record with explicit assumptions and provenance."""
    item = agent_memory.get_strategy_result(db, strategy_id)
    if item is None:
        raise HTTPException(status_code=404, detail=f"Strategy result {strategy_id} not found")
    return {
        "schema_version": "1.0",
        "disclaimer": (
            "Simulated historical backtest only. Past performance does not guarantee future results. "
            "No real-money order execution is enabled."
        ),
        "methodology": {
            "execution_timing": "Signal on completed candle i-1 executes at candle i OPEN (no look-ahead).",
            "splits": "Chronological 50% In-Sample / 25% Validation / 25% Untouched Final OOS.",
            "walk_forward": "3 non-overlapping chronological windows over final 60% of series.",
            "intra_bar_stops": "Conservative: if stop-loss and take-profit touch same bar, stop-loss triggers first.",
            "data_source": "SQLite market_candles (Binance public historical OHLCV, read-only).",
            "insufficient_sample_threshold": 15,
        },
        "assumptions": {
            "fee_rate_per_side": item["fee_rate"],
            "slippage_bps_per_side": item["slippage_bps"],
            "research_capital_total": item["research_capital"],
            "direction": "LONG-only spot",
        },
        "provenance": {
            "run_id": item["run_id"],
            "experiment_hash": item["experiment_hash"],
            "data_start": item["data_start"],
            "data_end": item["data_end"],
            "candle_count": item["candle_count"],
            "created_at": item["created_at"],
        },
        "result": item,
    }


@router.get("/monitoring")
def monitoring_summary(
    persist: bool = Query(default=False),
    db: Session = Depends(get_db),
):
    return agent_core.get_monitoring_summary(db, persist=persist)


@router.get("/report")
def research_report(db: Session = Depends(get_db)):
    return agent_core.generate_report(db)


@router.post("/chat")
def agent_chat(request: AgentChatRequest, db: Session = Depends(get_db)):
    return agent_core.answer_chat_question(
        db,
        question=request.question,
        session_id=request.session_id,
    )


@router.get("/chat/history")
def agent_chat_history(
    session_id: str = Query(default="default"),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    return {"messages": agent_memory.list_chat_history(db, session_id=session_id, limit=limit)}
