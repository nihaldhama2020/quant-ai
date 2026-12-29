"""Offline tests for Stage 2.1 config defaults and additive paper-trading schema."""

from datetime import datetime
from pathlib import Path

import pytest
from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

import config
import database
import paper_models
from database import Base, MarketCandle
from paper_models import (
    PaperEquitySnapshot,
    PaperOrder,
    PaperPortfolio,
    PaperPosition,
    PaperTrade,
)


def _make_temp_engine(tmp_path: Path):
    db_file = tmp_path / "paper_schema_test.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False, "timeout": 15},
    )
    event.listen(engine, "connect", database._configure_sqlite_connection)
    return engine


def test_phase2_config_defaults_match_approved_values():
    assert config.PAPER_TRADING_ONLY is True
    assert config.PAPER_BASE_CURRENCY == "USDT"
    assert config.PAPER_INITIAL_CAPITAL == 500.0
    assert config.PAPER_DEFAULT_FEE_RATE == 0.001
    assert config.PAPER_DEFAULT_SLIPPAGE_BPS == 5.0
    assert config.PAPER_MIN_ORDER_USDT == 10.0
    assert config.PAPER_MAX_POSITION_USDT == 1000.0
    assert config.PAPER_MAX_POSITION_PCT == 20.0
    assert config.PAPER_MAX_OPEN_POSITIONS == 5
    assert config.PAPER_MAX_TOTAL_EXPOSURE_PCT == 60.0
    assert config.PAPER_MAX_DAILY_LOSS_PCT == 3.0
    assert config.PAPER_MAX_DRAWDOWN_PCT == 10.0
    assert config.ENABLE_UPDATER is False


def test_additive_schema_creation_preserves_existing_market_candles(tmp_path):
    engine = _make_temp_engine(tmp_path)
    session_factory = sessionmaker(bind=engine)
    try:
        # Simulate pre-Phase-2 database containing market_candles only.
        MarketCandle.__table__.create(bind=engine)
        db = session_factory()
        try:
            db.add(MarketCandle(
                exchange="binance",
                symbol="BTC/USDT",
                timeframe="15m",
                timestamp=datetime(2026, 12, 1, 0, 0, 0),
                open=50000.0,
                high=50100.0,
                low=49900.0,
                close=50050.0,
                volume=123.4,
            ))
            db.commit()
        finally:
            db.close()

        # Run additive initialization against existing DB.
        Base.metadata.create_all(bind=engine)

        inspector = inspect(engine)
        table_names = set(inspector.get_table_names())
        assert {
            "market_candles",
            "paper_portfolios",
            "paper_positions",
            "paper_orders",
            "paper_trades",
            "paper_equity_snapshots",
        }.issubset(table_names)

        # Verify market_candles row is intact.
        db = session_factory()
        try:
            candles = db.query(MarketCandle).all()
            assert len(candles) == 1
            assert candles[0].close == 50050.0
        finally:
            db.close()

        # Verify expected indexes exist.
        assert any(
            idx["name"] == "ix_paper_orders_portfolio_created"
            for idx in inspector.get_indexes("paper_orders")
        )
        assert any(
            idx["name"] == "ix_paper_trades_portfolio_exit"
            for idx in inspector.get_indexes("paper_trades")
        )
        assert any(
            idx["name"] == "ix_paper_equity_portfolio_ts"
            for idx in inspector.get_indexes("paper_equity_snapshots")
        )

        # Verify SQLite connection pragmas including foreign_keys=ON.
        with engine.connect() as conn:
            assert str(conn.execute(text("PRAGMA journal_mode;")).scalar()).lower() == "wal"
            assert int(conn.execute(text("PRAGMA busy_timeout;")).scalar()) >= 5000
            assert int(conn.execute(text("PRAGMA foreign_keys;")).scalar()) == 1
    finally:
        engine.dispose()


def test_initialize_database_registers_paper_models(tmp_path, monkeypatch):
    engine = _make_temp_engine(tmp_path)
    try:
        monkeypatch.setattr(database, "engine", engine)
        database.initialize_database()
        table_names = set(inspect(engine).get_table_names())
        assert "paper_portfolios" in table_names
        assert "paper_positions" in table_names
        assert "paper_orders" in table_names
        assert "paper_trades" in table_names
        assert "paper_equity_snapshots" in table_names
    finally:
        engine.dispose()


def test_paper_constraints_and_audit_fields(tmp_path):
    engine = _make_temp_engine(tmp_path)
    session_factory = sessionmaker(bind=engine)
    Base.metadata.create_all(bind=engine)

    try:
        db = session_factory()
        try:
            portfolio = PaperPortfolio(
                name="default",
                initial_capital=500.0,
                cash_balance=500.0,
                peak_equity=500.0,
                daily_start_equity=500.0,
            )
            db.add(portfolio)
            db.commit()
            db.refresh(portfolio)

            # Duplicate portfolio name must fail.
            db.add(PaperPortfolio(
                name="default",
                initial_capital=500.0,
                cash_balance=500.0,
                peak_equity=500.0,
                daily_start_equity=500.0,
            ))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

            # Valid LONG position + duplicate constraint check.
            pos = PaperPosition(
                portfolio_id=portfolio.id,
                symbol="BTC/USDT",
                side="LONG",
                quantity=0.002,
                avg_entry_price=50000.0,
                cost_basis=100.0,
                entry_fee_paid=0.1,
            )
            db.add(pos)
            db.commit()

            db.add(PaperPosition(
                portfolio_id=portfolio.id,
                symbol="BTC/USDT",
                side="LONG",
                quantity=0.001,
                avg_entry_price=50000.0,
                cost_basis=50.0,
                entry_fee_paid=0.05,
            ))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

            # Non-LONG side must fail.
            db.add(PaperPosition(
                portfolio_id=portfolio.id,
                symbol="ETH/USDT",
                side="SHORT",
                quantity=0.05,
                avg_entry_price=2000.0,
                cost_basis=100.0,
            ))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

            # Non-positive quantity must fail.
            db.add(PaperPosition(
                portfolio_id=portfolio.id,
                symbol="ETH/USDT",
                side="LONG",
                quantity=0.0,
                avg_entry_price=2000.0,
                cost_basis=0.0,
            ))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

            # Invalid order status must fail.
            db.add(PaperOrder(
                portfolio_id=portfolio.id,
                symbol="BTC/USDT",
                side="BUY",
                fee_rate=0.001,
                slippage_bps=5.0,
                status="PENDING",
            ))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

            # Foreign key violation must fail.
            db.add(PaperOrder(
                portfolio_id=9999,
                symbol="BTC/USDT",
                side="BUY",
                fee_rate=0.001,
                slippage_bps=5.0,
                status="REJECTED",
                rejection_reason="Missing portfolio",
            ))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()

            # Early-rejected order with nullable prices is allowed for auditability.
            rejected = PaperOrder(
                portfolio_id=portfolio.id,
                symbol="BTC/USDT",
                side="BUY",
                requested_notional_usdt=5.0,
                fee_rate=0.001,
                slippage_bps=5.0,
                status="REJECTED",
                rejection_reason="Order below minimum notional",
                source="MANUAL",
            )
            buy_order = PaperOrder(
                portfolio_id=portfolio.id,
                symbol="BTC/USDT",
                side="BUY",
                requested_notional_usdt=100.0,
                reference_price=50000.0,
                execution_price=50025.0,
                filled_quantity=100.0 / 50025.0,
                notional_value=100.0,
                fee_rate=0.001,
                fee_amount=0.1,
                slippage_bps=5.0,
                status="FILLED",
                price_source="latest_candle",
            )
            sell_order = PaperOrder(
                portfolio_id=portfolio.id,
                symbol="BTC/USDT",
                side="SELL",
                requested_quantity=100.0 / 50025.0,
                reference_price=51000.0,
                execution_price=50974.5,
                filled_quantity=100.0 / 50025.0,
                notional_value=101.898,
                fee_rate=0.001,
                fee_amount=0.1019,
                slippage_bps=5.0,
                status="FILLED",
                price_source="latest_candle",
            )
            db.add_all([rejected, buy_order, sell_order])
            db.commit()
            db.refresh(buy_order)
            db.refresh(sell_order)

            trade = PaperTrade(
                portfolio_id=portfolio.id,
                symbol="BTC/USDT",
                side="LONG",
                buy_order_id=buy_order.id,
                sell_order_id=sell_order.id,
                quantity=buy_order.filled_quantity,
                entry_price=buy_order.execution_price,
                exit_price=sell_order.execution_price,
                entry_fee=0.1,
                exit_fee=0.1019,
                gross_pnl=1.898,
                net_pnl=1.6961,
                return_percent=1.6961,
                entry_time=paper_models.utc_now_naive(),
                exit_time=paper_models.utc_now_naive(),
                exit_reason="MANUAL",
            )
            snapshot = PaperEquitySnapshot(
                portfolio_id=portfolio.id,
                cash_balance=501.6961,
                positions_value=0.0,
                total_equity=501.6961,
                unrealized_pnl=0.0,
                realized_pnl=1.6961,
                drawdown_percent=0.0,
            )
            db.add_all([trade, snapshot])
            db.commit()

            assert db.query(PaperOrder).count() == 3
            assert db.query(PaperTrade).count() == 1
            assert db.query(PaperEquitySnapshot).count() == 1

            # Non-LONG trade side must fail.
            db.add(PaperTrade(
                portfolio_id=portfolio.id,
                symbol="BTC/USDT",
                side="SHORT",
                sell_order_id=sell_order.id,
                quantity=0.001,
                entry_price=50000.0,
                exit_price=49000.0,
                entry_fee=0.05,
                exit_fee=0.049,
                gross_pnl=1.0,
                net_pnl=0.901,
                return_percent=1.8,
                entry_time=paper_models.utc_now_naive(),
                exit_time=paper_models.utc_now_naive(),
            ))
            with pytest.raises(IntegrityError):
                db.commit()
            db.rollback()
        finally:
            db.close()
    finally:
        engine.dispose()
