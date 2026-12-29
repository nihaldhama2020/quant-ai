"""Additive SQLAlchemy ORM models for Phase 5 AI research memory.

Strictly separate from market_candles and paper-trading tables.
All timestamps are naive UTC to stay consistent with database.py/paper_models.py.
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)

from database import Base


def utc_now_naive() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AgentResearchRun(Base):
    __tablename__ = "agent_research_runs"

    id = Column(String, primary_key=True, index=True)
    mode = Column(String, nullable=False, default="RESEARCH")
    status = Column(String, nullable=False, default="PENDING")
    progress_pct = Column(Float, nullable=False, default=0.0)
    current_step = Column(String, nullable=True)

    symbols_json = Column(Text, nullable=False)
    timeframes_json = Column(Text, nullable=False)
    strategy_families_json = Column(Text, nullable=False)

    fee_rate = Column(Float, nullable=False)
    slippage_bps = Column(Float, nullable=False)
    research_capital = Column(Float, nullable=False)
    random_seed = Column(Integer, nullable=False, default=42)
    max_experiments = Column(Integer, nullable=False, default=30)

    total_experiments = Column(Integer, nullable=False, default=0)
    skipped_duplicates = Column(Integer, nullable=False, default=0)
    validated_count = Column(Integer, nullable=False, default=0)
    candidate_count = Column(Integer, nullable=False, default=0)
    rejected_count = Column(Integer, nullable=False, default=0)
    insufficient_count = Column(Integer, nullable=False, default=0)

    summary_json = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, nullable=False, default=utc_now_naive)
    started_at = Column(DateTime, nullable=True)
    finished_at = Column(DateTime, nullable=True)
    updated_at = Column(DateTime, nullable=False, default=utc_now_naive, onupdate=utc_now_naive)

    __table_args__ = (
        Index("ix_agent_runs_created", "created_at"),
        Index("ix_agent_runs_status", "status"),
    )


class AgentStrategyResult(Base):
    __tablename__ = "agent_strategy_results"

    id = Column(Integer, primary_key=True, index=True)
    run_id = Column(String, ForeignKey("agent_research_runs.id"), nullable=False, index=True)
    experiment_hash = Column(String, nullable=False, index=True)

    strategy_family = Column(String, nullable=False, index=True)
    strategy_name = Column(String, nullable=False)
    hypothesis = Column(Text, nullable=False)
    entry_rules = Column(Text, nullable=False)
    exit_rules = Column(Text, nullable=False)
    stop_loss_rules = Column(Text, nullable=False)
    position_sizing_rules = Column(Text, nullable=False)
    supported_regimes_json = Column(Text, nullable=False)

    timeframe = Column(String, nullable=False)
    symbol = Column(String, nullable=False)
    params_json = Column(Text, nullable=False)

    data_start = Column(String, nullable=True)
    data_end = Column(String, nullable=True)
    candle_count = Column(Integer, nullable=False, default=0)

    fee_rate = Column(Float, nullable=False)
    slippage_bps = Column(Float, nullable=False)
    research_capital = Column(Float, nullable=False)

    is_profit_factor = Column(Float, nullable=True)
    val_profit_factor = Column(Float, nullable=True)
    oos_profit_factor = Column(Float, nullable=True)
    oos_net_return_pct = Column(Float, nullable=True)
    oos_max_drawdown_pct = Column(Float, nullable=True)
    oos_win_rate_pct = Column(Float, nullable=True)
    oos_trade_count = Column(Integer, nullable=False, default=0)
    oos_expectancy = Column(Float, nullable=True)

    is_metrics_json = Column(Text, nullable=False)
    val_metrics_json = Column(Text, nullable=False)
    oos_metrics_json = Column(Text, nullable=False)
    walk_forward_json = Column(Text, nullable=False)
    per_symbol_json = Column(Text, nullable=False)
    regime_breakdown_json = Column(Text, nullable=False)
    risk_analysis_json = Column(Text, nullable=False)

    acceptance_status = Column(String, nullable=False, index=True)
    recommendation = Column(Text, nullable=False)
    rejection_reasons_json = Column(Text, nullable=False)

    created_at = Column(DateTime, nullable=False, default=utc_now_naive)

    __table_args__ = (
        Index("ix_agent_strat_status_oos_pf", "acceptance_status", "oos_profit_factor"),
        Index("ix_agent_strat_run_family", "run_id", "strategy_family"),
    )


class AgentChatMessage(Base):
    __tablename__ = "agent_chat_history"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String, nullable=False, default="default", index=True)
    role = Column(String, nullable=False)
    mode = Column(String, nullable=False, default="deterministic")
    content = Column(Text, nullable=False)
    tools_used_json = Column(Text, nullable=True)
    context_json = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, default=utc_now_naive)

    __table_args__ = (
        Index("ix_agent_chat_session_created", "session_id", "created_at"),
    )


class AgentMonitoringSnapshot(Base):
    __tablename__ = "agent_monitoring_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_name = Column(String, nullable=False, default="default")
    active_strategy = Column(String, nullable=True)

    paper_equity = Column(Float, nullable=False)
    paper_realized_pnl = Column(Float, nullable=False)
    paper_unrealized_pnl = Column(Float, nullable=False)
    paper_drawdown_pct = Column(Float, nullable=False)
    paper_trade_count = Column(Integer, nullable=False, default=0)
    paper_profit_factor = Column(Float, nullable=True)

    expected_oos_pf = Column(Float, nullable=True)
    deterioration_detected = Column(Boolean, nullable=False, default=False)
    alerts_json = Column(Text, nullable=False)
    recommendation = Column(Text, nullable=False)
    created_at = Column(DateTime, nullable=False, default=utc_now_naive)
