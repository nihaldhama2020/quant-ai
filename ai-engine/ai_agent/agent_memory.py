"""Persistent SQLite storage helpers for Phase 5 AI research memory.

Uses FastAPI's sole SQLite writer engine and a module lock so background
research jobs never contend with live read APIs or paper-trading writes.
"""

from __future__ import annotations

import json
import threading
from typing import Any

from sqlalchemy import desc
from sqlalchemy.orm import Session

from ai_agent.agent_models import (
    AgentChatMessage,
    AgentMonitoringSnapshot,
    AgentResearchRun,
    AgentStrategyResult,
    utc_now_naive,
)

_agent_write_lock = threading.Lock()


def _loads(raw: str | None, fallback: Any) -> Any:
    if not raw:
        return fallback
    try:
        return json.loads(raw)
    except Exception:
        return fallback


def serialize_run(run: AgentResearchRun) -> dict[str, Any]:
    return {
        "id": run.id,
        "mode": run.mode,
        "status": run.status,
        "progress_pct": round(float(run.progress_pct), 1),
        "current_step": run.current_step,
        "symbols": _loads(run.symbols_json, []),
        "timeframes": _loads(run.timeframes_json, []),
        "strategy_families": _loads(run.strategy_families_json, []),
        "fee_rate": run.fee_rate,
        "slippage_bps": run.slippage_bps,
        "research_capital": run.research_capital,
        "random_seed": run.random_seed,
        "max_experiments": run.max_experiments,
        "total_experiments": run.total_experiments,
        "skipped_duplicates": run.skipped_duplicates,
        "validated_count": run.validated_count,
        "candidate_count": run.candidate_count,
        "rejected_count": run.rejected_count,
        "insufficient_count": run.insufficient_count,
        "summary": _loads(run.summary_json, None),
        "error_message": run.error_message,
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "started_at": run.started_at.isoformat() if run.started_at else None,
        "finished_at": run.finished_at.isoformat() if run.finished_at else None,
        "updated_at": run.updated_at.isoformat() if run.updated_at else None,
    }


def serialize_strategy_result(row: AgentStrategyResult) -> dict[str, Any]:
    return {
        "id": row.id,
        "run_id": row.run_id,
        "experiment_hash": row.experiment_hash,
        "strategy_family": row.strategy_family,
        "strategy_name": row.strategy_name,
        "hypothesis": row.hypothesis,
        "entry_rules": row.entry_rules,
        "exit_rules": row.exit_rules,
        "stop_loss_rules": row.stop_loss_rules,
        "position_sizing_rules": row.position_sizing_rules,
        "supported_regimes": _loads(row.supported_regimes_json, []),
        "timeframe": row.timeframe,
        "symbol": row.symbol,
        "params": _loads(row.params_json, {}),
        "data_start": row.data_start,
        "data_end": row.data_end,
        "candle_count": row.candle_count,
        "fee_rate": row.fee_rate,
        "slippage_bps": row.slippage_bps,
        "research_capital": row.research_capital,
        "is_profit_factor": row.is_profit_factor,
        "val_profit_factor": row.val_profit_factor,
        "oos_profit_factor": row.oos_profit_factor,
        "oos_net_return_pct": row.oos_net_return_pct,
        "oos_max_drawdown_pct": row.oos_max_drawdown_pct,
        "oos_win_rate_pct": row.oos_win_rate_pct,
        "oos_trade_count": row.oos_trade_count,
        "oos_expectancy": row.oos_expectancy,
        "is_metrics": _loads(row.is_metrics_json, {}),
        "val_metrics": _loads(row.val_metrics_json, {}),
        "oos_metrics": _loads(row.oos_metrics_json, {}),
        "walk_forward": _loads(row.walk_forward_json, {}),
        "per_symbol": _loads(row.per_symbol_json, {}),
        "regime_breakdown": _loads(row.regime_breakdown_json, {}),
        "risk_analysis": _loads(row.risk_analysis_json, {}),
        "acceptance_status": row.acceptance_status,
        "recommendation": row.recommendation,
        "rejection_reasons": _loads(row.rejection_reasons_json, []),
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


def create_research_run(
    db: Session,
    *,
    run_id: str,
    mode: str,
    symbols: list[str],
    timeframes: list[str],
    strategy_families: list[str],
    fee_rate: float,
    slippage_bps: float,
    research_capital: float,
    random_seed: int,
    max_experiments: int,
) -> AgentResearchRun:
    with _agent_write_lock:
        run = AgentResearchRun(
            id=run_id,
            mode=mode,
            status="PENDING",
            progress_pct=0.0,
            current_step="Queued",
            symbols_json=json.dumps(symbols),
            timeframes_json=json.dumps(timeframes),
            strategy_families_json=json.dumps(strategy_families),
            fee_rate=fee_rate,
            slippage_bps=slippage_bps,
            research_capital=research_capital,
            random_seed=random_seed,
            max_experiments=max_experiments,
            created_at=utc_now_naive(),
            updated_at=utc_now_naive(),
        )
        db.add(run)
        db.commit()
        db.refresh(run)
        return run


def update_research_run(db: Session, run_id: str, **fields: Any) -> None:
    with _agent_write_lock:
        run = db.query(AgentResearchRun).filter(AgentResearchRun.id == run_id).first()
        if run is None:
            return
        for key, value in fields.items():
            if key == "summary" and value is not None:
                setattr(run, "summary_json", json.dumps(value))
            elif hasattr(run, key):
                setattr(run, key, value)
        run.updated_at = utc_now_naive()
        db.commit()


def has_experiment_hash(db: Session, experiment_hash: str) -> bool:
    return (
        db.query(AgentStrategyResult.id)
        .filter(AgentStrategyResult.experiment_hash == experiment_hash)
        .first()
        is not None
    )


def save_strategy_result(db: Session, run_id: str, result: dict[str, Any]) -> AgentStrategyResult:
    with _agent_write_lock:
        is_m = result.get("is_metrics", {})
        val_m = result.get("val_metrics", {})
        oos_m = result.get("oos_metrics", {})
        row = AgentStrategyResult(
            run_id=run_id,
            experiment_hash=result["experiment_hash"],
            strategy_family=result["strategy_family"],
            strategy_name=result["strategy_name"],
            hypothesis=result["hypothesis"],
            entry_rules=result["entry_rules"],
            exit_rules=result["exit_rules"],
            stop_loss_rules=result["stop_loss_rules"],
            position_sizing_rules=result["position_sizing_rules"],
            supported_regimes_json=json.dumps(result.get("supported_regimes", [])),
            timeframe=result["timeframe"],
            symbol=result["symbol"],
            params_json=json.dumps(result.get("params", {})),
            data_start=result.get("data_start"),
            data_end=result.get("data_end"),
            candle_count=int(result.get("candle_count", 0)),
            fee_rate=float(result["fee_rate"]),
            slippage_bps=float(result["slippage_bps"]),
            research_capital=float(result["research_capital"]),
            is_profit_factor=is_m.get("profit_factor"),
            val_profit_factor=val_m.get("profit_factor"),
            oos_profit_factor=oos_m.get("profit_factor"),
            oos_net_return_pct=oos_m.get("net_return_pct"),
            oos_max_drawdown_pct=oos_m.get("max_drawdown_pct"),
            oos_win_rate_pct=oos_m.get("win_rate_pct"),
            oos_trade_count=int(oos_m.get("trade_count", 0)),
            oos_expectancy=oos_m.get("expectancy"),
            is_metrics_json=json.dumps(is_m),
            val_metrics_json=json.dumps(val_m),
            oos_metrics_json=json.dumps(oos_m),
            walk_forward_json=json.dumps(result.get("walk_forward", {})),
            per_symbol_json=json.dumps(result.get("per_symbol", {})),
            regime_breakdown_json=json.dumps(result.get("regime_breakdown", {})),
            risk_analysis_json=json.dumps(result.get("risk_analysis", {})),
            acceptance_status=result["acceptance_status"],
            recommendation=result["recommendation"],
            rejection_reasons_json=json.dumps(result.get("rejection_reasons", [])),
            created_at=utc_now_naive(),
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row


def list_research_runs(db: Session, limit: int = 20) -> list[dict[str, Any]]:
    rows = (
        db.query(AgentResearchRun)
        .order_by(desc(AgentResearchRun.created_at))
        .limit(limit)
        .all()
    )
    return [serialize_run(r) for r in rows]


def get_research_run(db: Session, run_id: str) -> dict[str, Any] | None:
    row = db.query(AgentResearchRun).filter(AgentResearchRun.id == run_id).first()
    return serialize_run(row) if row else None


def list_strategy_results(
    db: Session,
    *,
    run_id: str | None = None,
    acceptance_status: str | None = None,
    timeframe: str | None = None,
    strategy_family: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    q = db.query(AgentStrategyResult)
    if run_id:
        q = q.filter(AgentStrategyResult.run_id == run_id)
    if acceptance_status:
        q = q.filter(AgentStrategyResult.acceptance_status == acceptance_status)
    if timeframe:
        q = q.filter(AgentStrategyResult.timeframe == timeframe)
    if strategy_family:
        q = q.filter(AgentStrategyResult.strategy_family == strategy_family)
    rows = q.order_by(desc(AgentStrategyResult.oos_profit_factor), desc(AgentStrategyResult.id)).limit(limit).all()
    return [serialize_strategy_result(r) for r in rows]


def get_strategy_result(db: Session, strategy_id: int) -> dict[str, Any] | None:
    row = db.query(AgentStrategyResult).filter(AgentStrategyResult.id == strategy_id).first()
    return serialize_strategy_result(row) if row else None


def save_chat_message(
    db: Session,
    *,
    session_id: str,
    role: str,
    mode: str,
    content: str,
    tools_used: list[str] | None = None,
    context: dict[str, Any] | None = None,
) -> dict[str, Any]:
    with _agent_write_lock:
        msg = AgentChatMessage(
            session_id=session_id,
            role=role,
            mode=mode,
            content=content,
            tools_used_json=json.dumps(tools_used or []),
            context_json=json.dumps(context) if context is not None else None,
            created_at=utc_now_naive(),
        )
        db.add(msg)
        db.commit()
        db.refresh(msg)
        return {
            "id": msg.id,
            "session_id": msg.session_id,
            "role": msg.role,
            "mode": msg.mode,
            "content": msg.content,
            "tools_used": tools_used or [],
            "created_at": msg.created_at.isoformat(),
        }


def list_chat_history(db: Session, session_id: str = "default", limit: int = 50) -> list[dict[str, Any]]:
    rows = (
        db.query(AgentChatMessage)
        .filter(AgentChatMessage.session_id == session_id)
        .order_by(desc(AgentChatMessage.id))
        .limit(limit)
        .all()
    )
    rows.reverse()
    return [
        {
            "id": r.id,
            "session_id": r.session_id,
            "role": r.role,
            "mode": r.mode,
            "content": r.content,
            "tools_used": _loads(r.tools_used_json, []),
            "created_at": r.created_at.isoformat() if r.created_at else None,
        }
        for r in rows
    ]


def save_monitoring_snapshot(db: Session, snapshot: dict[str, Any]) -> dict[str, Any]:
    with _agent_write_lock:
        row = AgentMonitoringSnapshot(
            portfolio_name=snapshot.get("portfolio_name", "default"),
            active_strategy=snapshot.get("active_strategy"),
            paper_equity=float(snapshot["paper_equity"]),
            paper_realized_pnl=float(snapshot["paper_realized_pnl"]),
            paper_unrealized_pnl=float(snapshot["paper_unrealized_pnl"]),
            paper_drawdown_pct=float(snapshot["paper_drawdown_pct"]),
            paper_trade_count=int(snapshot["paper_trade_count"]),
            paper_profit_factor=snapshot.get("paper_profit_factor"),
            expected_oos_pf=snapshot.get("expected_oos_pf"),
            deterioration_detected=bool(snapshot.get("deterioration_detected", False)),
            alerts_json=json.dumps(snapshot.get("alerts", [])),
            recommendation=snapshot["recommendation"],
            created_at=utc_now_naive(),
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return {
            **snapshot,
            "id": row.id,
            "created_at": row.created_at.isoformat(),
        }
