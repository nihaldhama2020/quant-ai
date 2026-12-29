"""Additive SQLAlchemy ORM models for QUANT AI simulated paper trading.

All timestamps are stored as naive UTC to stay consistent with market_candles.
Strictly spot LONG-only simulation — no exchange credentials or live order data.
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)

from database import Base


def utc_now_naive() -> datetime:
    """Return current UTC time as a naive datetime matching SQLite storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


def utc_today_str() -> str:
    """Return current UTC date string (YYYY-MM-DD) for daily loss tracking."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%d")


class PaperPortfolio(Base):
    __tablename__ = "paper_portfolios"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, unique=True, default="default")
    base_currency = Column(String, nullable=False, default="USDT")

    initial_capital = Column(Float, nullable=False)
    cash_balance = Column(Float, nullable=False)
    peak_equity = Column(Float, nullable=False)
    realized_pnl = Column(Float, nullable=False, default=0.0)
    total_fees_paid = Column(Float, nullable=False, default=0.0)

    daily_loss_date = Column(String, nullable=False, default=utc_today_str)
    daily_start_equity = Column(Float, nullable=False)

    trading_halted = Column(Boolean, nullable=False, default=False)
    halt_reason = Column(String, nullable=True)

    created_at = Column(DateTime, nullable=False, default=utc_now_naive)
    updated_at = Column(DateTime, nullable=False, default=utc_now_naive, onupdate=utc_now_naive)


class PaperPosition(Base):
    __tablename__ = "paper_positions"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("paper_portfolios.id"), nullable=False)
    symbol = Column(String, nullable=False)
    side = Column(String, nullable=False, default="LONG")

    quantity = Column(Float, nullable=False)
    avg_entry_price = Column(Float, nullable=False)
    cost_basis = Column(Float, nullable=False)
    entry_fee_paid = Column(Float, nullable=False, default=0.0)

    stop_loss_price = Column(Float, nullable=True)
    take_profit_price = Column(Float, nullable=True)

    opened_at = Column(DateTime, nullable=False, default=utc_now_naive)
    updated_at = Column(DateTime, nullable=False, default=utc_now_naive, onupdate=utc_now_naive)

    __table_args__ = (
        UniqueConstraint("portfolio_id", "symbol", "side", name="uq_paper_position"),
        CheckConstraint("side = 'LONG'", name="ck_paper_position_long_only"),
        CheckConstraint("quantity > 0", name="ck_paper_position_qty_pos"),
    )


class PaperOrder(Base):
    __tablename__ = "paper_orders"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("paper_portfolios.id"), nullable=False)
    symbol = Column(String, nullable=False)
    side = Column(String, nullable=False)
    order_type = Column(String, nullable=False, default="MARKET")

    requested_notional_usdt = Column(Float, nullable=True)
    requested_quantity = Column(Float, nullable=True)

    reference_price = Column(Float, nullable=True)
    execution_price = Column(Float, nullable=True)
    filled_quantity = Column(Float, nullable=False, default=0.0)
    notional_value = Column(Float, nullable=False, default=0.0)

    fee_rate = Column(Float, nullable=False)
    fee_amount = Column(Float, nullable=False, default=0.0)
    slippage_bps = Column(Float, nullable=False)

    status = Column(String, nullable=False)
    rejection_reason = Column(String, nullable=True)
    source = Column(String, nullable=False, default="MANUAL")
    price_source = Column(String, nullable=True)
    signal_snapshot_json = Column(String, nullable=True)

    created_at = Column(DateTime, nullable=False, default=utc_now_naive)

    __table_args__ = (
        Index("ix_paper_orders_portfolio_created", "portfolio_id", "created_at"),
        CheckConstraint("side IN ('BUY', 'SELL')", name="ck_paper_order_side"),
        CheckConstraint("status IN ('FILLED', 'REJECTED')", name="ck_paper_order_status"),
    )


class PaperTrade(Base):
    __tablename__ = "paper_trades"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("paper_portfolios.id"), nullable=False)
    symbol = Column(String, nullable=False)
    side = Column(String, nullable=False, default="LONG")

    buy_order_id = Column(Integer, ForeignKey("paper_orders.id"), nullable=True)
    sell_order_id = Column(Integer, ForeignKey("paper_orders.id"), nullable=False)

    quantity = Column(Float, nullable=False)
    entry_price = Column(Float, nullable=False)
    exit_price = Column(Float, nullable=False)
    entry_fee = Column(Float, nullable=False)
    exit_fee = Column(Float, nullable=False)
    gross_pnl = Column(Float, nullable=False)
    net_pnl = Column(Float, nullable=False)
    return_percent = Column(Float, nullable=False)

    entry_time = Column(DateTime, nullable=False)
    exit_time = Column(DateTime, nullable=False, default=utc_now_naive)
    exit_reason = Column(String, nullable=False, default="MANUAL")

    __table_args__ = (
        Index("ix_paper_trades_portfolio_exit", "portfolio_id", "exit_time"),
        CheckConstraint("side = 'LONG'", name="ck_paper_trade_long_only"),
    )


class PaperEquitySnapshot(Base):
    __tablename__ = "paper_equity_snapshots"

    id = Column(Integer, primary_key=True, index=True)
    portfolio_id = Column(Integer, ForeignKey("paper_portfolios.id"), nullable=False)
    timestamp = Column(DateTime, nullable=False, default=utc_now_naive)

    cash_balance = Column(Float, nullable=False)
    positions_value = Column(Float, nullable=False)
    total_equity = Column(Float, nullable=False)
    unrealized_pnl = Column(Float, nullable=False)
    realized_pnl = Column(Float, nullable=False)
    drawdown_percent = Column(Float, nullable=False)

    __table_args__ = (
        Index("ix_paper_equity_portfolio_ts", "portfolio_id", "timestamp"),
    )
