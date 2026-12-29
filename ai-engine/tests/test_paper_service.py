"""Offline unit tests for Stage 2.2 paper_risk.py and paper_service.py."""

from datetime import datetime, timedelta
from pathlib import Path
import threading

import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import config
import database
import paper_models  # noqa: F401
import paper_service
from database import Base, MarketCandle
from paper_models import PaperOrder, PaperPosition, PaperTrade
from paper_risk import RiskLimits
from paper_service import PaperOrderRejectedError, PaperTradingError


def _make_temp_session_factory(tmp_path: Path):
    db_file = tmp_path / "paper_service_test.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False, "timeout": 15},
    )
    event.listen(engine, "connect", database._configure_sqlite_connection)
    Base.metadata.create_all(bind=engine)
    return engine, sessionmaker(bind=engine, autoflush=False, autocommit=False)


def _seed_candle(db, symbol: str, close: float, ts: datetime | None = None):
    db.add(MarketCandle(
        exchange=config.EXCHANGE_ID,
        symbol=symbol,
        timeframe=config.DEFAULT_TIMEFRAME,
        timestamp=ts or datetime(2026, 12, 28, 12, 0, 0),
        open=close,
        high=close * 1.01,
        low=close * 0.99,
        close=close,
        volume=100.0,
    ))
    db.commit()


def _assert_accounting_invariant(summary: dict):
    expected_equity = (
        summary["initial_capital"]
        + summary["realized_pnl"]
        + summary["gross_unrealized_pnl"]
        - summary["open_entry_fees"]
    )
    assert summary["total_equity"] == pytest.approx(expected_equity, abs=1e-8)
    assert summary["total_equity"] == pytest.approx(
        summary["cash_balance"] + summary["positions_value"],
        abs=1e-8,
    )


def test_default_portfolio_starts_with_500_usdt(tmp_path):
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        with sf() as db:
            summary = paper_service.get_portfolio_summary(db)
            assert summary["mode"] == "paper-trading"
            assert summary["initial_capital"] == 500.0
            assert summary["cash_balance"] == 500.0
            assert summary["total_equity"] == 500.0
            assert summary["trading_halted"] is False
            assert summary["daily_loss_halted"] is False
            _assert_accounting_invariant(summary)
    finally:
        engine.dispose()


def test_buy_scale_in_partial_sell_and_full_close_exact_accounting(tmp_path):
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        with sf() as db:
            t0 = datetime(2026, 12, 28, 10, 0, 0)
            _seed_candle(db, "BTC/USDT", 100.0, t0)

            # 1) Buy 40 USDT at ref=100.0, slippage=5 bps -> exec=100.05, fee=0.04
            r1 = paper_service.execute_order(
                db,
                symbol="BTC/USDT",
                side="BUY",
                notional_usdt=40.0,
                slippage_bps=5.0,
                fee_rate=0.001,
                now=t0,
            )
            assert r1["order"]["status"] == "FILLED"
            assert r1["order"]["execution_price"] == pytest.approx(100.05)
            assert r1["order"]["fee_amount"] == pytest.approx(0.04)
            assert r1["portfolio"]["cash_balance"] == pytest.approx(500.0 - 40.04)
            qty1 = 40.0 / 100.05
            assert r1["position"]["quantity"] == pytest.approx(qty1)
            _assert_accounting_invariant(r1["portfolio"])

            # 2) Scale in 40 USDT at ref=120.0, slippage=5 bps -> exec=120.06, fee=0.04
            t1 = t0 + timedelta(minutes=15)
            r2 = paper_service.execute_order(
                db,
                symbol="BTC/USDT",
                side="BUY",
                notional_usdt=40.0,
                slippage_bps=5.0,
                fee_rate=0.001,
                mark_prices={"BTC/USDT": 120.0},
                now=t1,
            )
            qty2 = 40.0 / 120.06
            expected_avg = 80.0 / (qty1 + qty2)
            assert r2["position"]["quantity"] == pytest.approx(qty1 + qty2)
            assert r2["position"]["avg_entry_price"] == pytest.approx(expected_avg)
            assert r2["position"]["entry_fee_paid"] == pytest.approx(0.08)
            _assert_accounting_invariant(r2["portfolio"])

            # 3) Partial sell (50%) at ref=130.0, slippage=5 bps -> exec=129.935
            t2 = t1 + timedelta(minutes=15)
            half_qty = (qty1 + qty2) / 2.0
            r3 = paper_service.execute_order(
                db,
                symbol="BTC/USDT",
                side="SELL",
                quantity=half_qty,
                slippage_bps=5.0,
                fee_rate=0.001,
                mark_prices={"BTC/USDT": 130.0},
                now=t2,
            )
            exec_sell = 130.0 * (1.0 - 5.0 / 10000.0)
            exit_val = half_qty * exec_sell
            exit_fee = exit_val * 0.001
            gross_pnl = exit_val - 40.0
            net_pnl = gross_pnl - 0.04 - exit_fee

            assert r3["trade"] is not None
            assert r3["trade"]["buy_order_id"] == r2["order"]["id"]
            assert r3["trade"]["entry_fee"] == pytest.approx(0.04)
            assert r3["trade"]["exit_fee"] == pytest.approx(exit_fee)
            assert r3["trade"]["gross_pnl"] == pytest.approx(gross_pnl)
            assert r3["trade"]["net_pnl"] == pytest.approx(net_pnl)
            assert r3["position"]["cost_basis"] == pytest.approx(40.0)
            assert r3["position"]["entry_fee_paid"] == pytest.approx(0.04)
            _assert_accounting_invariant(r3["portfolio"])

            # 4) Close remaining 100% via close_position
            t3 = t2 + timedelta(minutes=15)
            r4 = paper_service.close_position(
                db,
                symbol="BTC/USDT",
                slippage_bps=5.0,
                fee_rate=0.001,
                mark_prices={"BTC/USDT": 130.0},
                exit_reason="MANUAL",
                now=t3,
            )
            assert r4["position"] is None
            assert r4["portfolio"]["open_positions_count"] == 0
            assert r4["portfolio"]["cash_balance"] == pytest.approx(
                500.0 + r4["portfolio"]["realized_pnl"], abs=1e-8
            )
            assert r4["portfolio"]["total_fees_paid"] == pytest.approx(
                0.08 + 2 * exit_fee, abs=1e-8
            )
            _assert_accounting_invariant(r4["portfolio"])
            assert len(paper_service.list_orders(db)) == 4
            assert len(paper_service.list_trades(db)) == 2
            assert len(paper_service.list_equity_snapshots(db)) == 4
            assert db.query(PaperPosition).count() == 0
    finally:
        engine.dispose()


def test_risk_guardrails_reject_and_persist_audit_rows(tmp_path):
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        with sf() as db:
            t0 = datetime(2026, 12, 28, 12, 0, 0)
            for sym in config.SYMBOLS:
                _seed_candle(db, sym, 100.0, t0)

            # Invalid symbol
            with pytest.raises(PaperOrderRejectedError) as exc:
                paper_service.execute_order(db, symbol="DOGE/USDT", side="BUY", notional_usdt=20.0, now=t0)
            assert exc.value.code == "INVALID_SYMBOL"
            assert exc.value.http_status == 400

            # Invalid slippage
            with pytest.raises(PaperOrderRejectedError) as exc:
                paper_service.execute_order(
                    db, symbol="BTC/USDT", side="BUY", notional_usdt=20.0, slippage_bps=150.0, now=t0
                )
            assert exc.value.code == "INVALID_SLIPPAGE"

            # Below min notional (10 USDT)
            with pytest.raises(PaperOrderRejectedError) as exc:
                paper_service.execute_order(db, symbol="BTC/USDT", side="BUY", notional_usdt=5.0, now=t0)
            assert exc.value.code == "MIN_ORDER_NOTIONAL"

            # 20% of 500 = 100 USDT allowed; adding 10 more violates MAX_POSITION_PCT
            paper_service.execute_order(db, symbol="BTC/USDT", side="BUY", notional_usdt=100.0, now=t0)
            with pytest.raises(PaperOrderRejectedError) as exc:
                paper_service.execute_order(db, symbol="BTC/USDT", side="BUY", notional_usdt=10.0, now=t0)
            assert exc.value.code == "MAX_POSITION_PCT"
            assert exc.value.http_status == 409

            # After BTC fee + slippage equity is slightly below 500 USDT (~499.85),
            # so use 99 USDT each for ETH/BNB to stay strictly under 20% per coin.
            # Combined exposure is ~298 USDT (~59.6%), so +10 USDT SOL breaches 60%.
            paper_service.execute_order(db, symbol="ETH/USDT", side="BUY", notional_usdt=99.0, now=t0)
            paper_service.execute_order(db, symbol="BNB/USDT", side="BUY", notional_usdt=99.0, now=t0)
            with pytest.raises(PaperOrderRejectedError) as exc:
                paper_service.execute_order(db, symbol="SOL/USDT", side="BUY", notional_usdt=10.0, now=t0)
            assert exc.value.code == "MAX_TOTAL_EXPOSURE_PCT"

            # Max open positions limit (custom limits)
            strict_pos_limits = RiskLimits(max_open_positions=3, max_total_exposure_pct=100.0)
            with pytest.raises(PaperOrderRejectedError) as exc:
                paper_service.execute_order(
                    db, symbol="SOL/USDT", side="BUY", notional_usdt=10.0, limits=strict_pos_limits, now=t0
                )
            assert exc.value.code == "MAX_OPEN_POSITIONS"

            # Selling non-existent symbol rejected
            with pytest.raises(PaperOrderRejectedError) as exc:
                paper_service.execute_order(db, symbol="XRP/USDT", side="SELL", quantity=1.0, now=t0)
            assert exc.value.code == "NO_POSITION"

            # Over-sell rejected
            with pytest.raises(PaperOrderRejectedError) as exc:
                paper_service.execute_order(db, symbol="BTC/USDT", side="SELL", quantity=999.0, now=t0)
            assert exc.value.code == "INSUFFICIENT_POSITION"

            # All 8 rejected orders persisted with reasons.
            rejected = db.query(PaperOrder).filter(PaperOrder.status == "REJECTED").all()
            assert len(rejected) == 8
            assert all(r.rejection_reason for r in rejected)
    finally:
        engine.dispose()


def test_max_position_usdt_and_insufficient_cash_limits(tmp_path):
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        with sf() as db:
            t0 = datetime(2026, 12, 28, 12, 0, 0)
            _seed_candle(db, "BTC/USDT", 100.0, t0)
            paper_service.get_or_create_portfolio(db, initial_capital=10000.0, now=t0)

            # 1000 USDT cap applies before 20% (2000 USDT) on 10,000 capital.
            with pytest.raises(PaperOrderRejectedError) as exc:
                paper_service.execute_order(db, symbol="BTC/USDT", side="BUY", notional_usdt=1050.0, now=t0)
            assert exc.value.code == "MAX_POSITION_USDT"

            # Insufficient cash check when exposure caps are relaxed.
            relaxed = RiskLimits(
                max_position_usdt=20000.0,
                max_position_pct=100.0,
                max_total_exposure_pct=100.0,
            )
            with pytest.raises(PaperOrderRejectedError) as exc:
                paper_service.execute_order(
                    db, symbol="BTC/USDT", side="BUY", notional_usdt=10000.0, limits=relaxed, now=t0
                )
            assert exc.value.code == "INSUFFICIENT_CASH"  # 10000 + fee > 10000
    finally:
        engine.dispose()


def test_daily_loss_halt_auto_resets_next_utc_day_and_allows_sell(tmp_path):
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        with sf() as db:
            day1 = datetime(2026, 12, 28, 10, 0, 0)
            _seed_candle(db, "BTC/USDT", 100.0, day1)
            _seed_candle(db, "ETH/USDT", 100.0, day1)

            paper_service.execute_order(
                db, symbol="BTC/USDT", side="BUY", notional_usdt=100.0, slippage_bps=0.0, now=day1
            )

            # Drop BTC by 20% -> unrealized loss = -20 USDT (~4% of 500 -> >=3% daily loss, <10% drawdown)
            mark_drop = {"BTC/USDT": 80.0, "ETH/USDT": 100.0}
            with pytest.raises(PaperOrderRejectedError) as exc:
                paper_service.execute_order(
                    db,
                    symbol="ETH/USDT",
                    side="BUY",
                    notional_usdt=20.0,
                    mark_prices=mark_drop,
                    now=day1 + timedelta(hours=1),
                )
            assert exc.value.code == "DAILY_LOSS_HALT"

            # Next UTC day -> daily loss auto-resets, BUY allowed again!
            day2 = datetime(2026, 12, 29, 0, 5, 0)
            r = paper_service.execute_order(
                db,
                symbol="ETH/USDT",
                side="BUY",
                notional_usdt=20.0,
                mark_prices=mark_drop,
                now=day2,
            )
            assert r["order"]["status"] == "FILLED"
            assert r["portfolio"]["trading_halted"] is False
            assert r["portfolio"]["daily_loss_date"] == "2026-12-29"

            # Trigger daily loss again on day2 and confirm SELL still works while halted.
            mark_drop2 = {"BTC/USDT": 60.0, "ETH/USDT": 100.0}
            status = paper_service.get_risk_status(db, mark_prices=mark_drop2, now=day2 + timedelta(minutes=10))
            assert status["daily_loss_halted"] is True
            close_res = paper_service.close_position(
                db, symbol="ETH/USDT", mark_prices=mark_drop2, now=day2 + timedelta(minutes=15)
            )
            assert close_res["order"]["status"] == "FILLED"
    finally:
        engine.dispose()


def test_persistent_drawdown_halt_blocks_buys_allows_sell_and_requires_explicit_reset(tmp_path):
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        with sf() as db:
            day1 = datetime(2026, 12, 28, 10, 0, 0)
            for sym in ["BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT"]:
                _seed_candle(db, sym, 100.0, day1)

            paper_service.execute_order(db, symbol="BTC/USDT", side="BUY", notional_usdt=95.0, slippage_bps=0.0, now=day1)
            paper_service.execute_order(db, symbol="ETH/USDT", side="BUY", notional_usdt=95.0, slippage_bps=0.0, now=day1)

            # Drop both positions by 30% -> loss ~ -57 USDT (~11.4% drawdown >= 10%)
            crashed = {"BTC/USDT": 70.0, "ETH/USDT": 70.0, "BNB/USDT": 100.0, "SOL/USDT": 100.0}
            with pytest.raises(PaperOrderRejectedError) as exc:
                paper_service.execute_order(
                    db, symbol="BNB/USDT", side="BUY", notional_usdt=20.0, mark_prices=crashed, now=day1
                )
            assert exc.value.code == "DRAWDOWN_HALT"

            # Still halted on next UTC day!
            day2 = datetime(2026, 12, 29, 9, 0, 0)
            with pytest.raises(PaperOrderRejectedError) as exc:
                paper_service.execute_order(
                    db, symbol="BNB/USDT", side="BUY", notional_usdt=20.0, mark_prices=crashed, now=day2
                )
            assert exc.value.code == "DRAWDOWN_HALT"

            # Closing open position STILL succeeds while halted!
            closed = paper_service.close_position(
                db, symbol="BTC/USDT", mark_prices=crashed, exit_reason="MANUAL", now=day2
            )
            assert closed["order"]["status"] == "FILLED"
            assert closed["portfolio"]["trading_halted"] is True

            # Reset halt requires confirm=True.
            with pytest.raises(PaperTradingError):
                paper_service.reset_halt(db, confirm=False, mark_prices=crashed, now=day2)

            after_reset = paper_service.reset_halt(db, confirm=True, mark_prices=crashed, now=day2)
            assert after_reset["trading_halted"] is False
            assert after_reset["drawdown_percent"] == pytest.approx(0.0)
            assert after_reset["peak_equity"] == pytest.approx(after_reset["total_equity"])

            # Buying works again after explicit reset.
            resumed = paper_service.execute_order(
                db, symbol="BNB/USDT", side="BUY", notional_usdt=20.0, mark_prices=crashed, now=day2
            )
            assert resumed["order"]["status"] == "FILLED"
    finally:
        engine.dispose()


def test_price_provider_and_reset_portfolio_preserves_market_candles(tmp_path):
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        with sf() as db:
            _seed_candle(db, "BTC/USDT", 40000.0)

            res = paper_service.execute_order(
                db,
                symbol="BTC/USDT",
                side="BUY",
                notional_usdt=50.0,
                price_source="ticker",
                price_provider=lambda sym: 42000.0,
            )
            assert res["order"]["price_source"] == "ticker"
            assert res["order"]["reference_price"] == 42000.0

            with pytest.raises(PaperTradingError):
                paper_service.resolve_reference_price(db, "ETH/USDT", price_source="latest_candle")

            with pytest.raises(PaperTradingError):
                paper_service.reset_portfolio(db, confirm=False)

            reset = paper_service.reset_portfolio(db, confirm=True, initial_capital=750.0)
            assert reset["initial_capital"] == 750.0
            assert reset["cash_balance"] == 750.0
            assert db.query(PaperOrder).count() == 0
            assert db.query(PaperTrade).count() == 0
            assert db.query(PaperPosition).count() == 0
            # market_candles must NEVER be deleted by paper reset.
            assert db.query(MarketCandle).count() == 1
    finally:
        engine.dispose()


def test_concurrent_buys_cannot_exceed_position_limit(tmp_path):
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        with sf() as db:
            _seed_candle(db, "BTC/USDT", 100.0)
            paper_service.get_or_create_portfolio(db)

        results = []
        errors = []

        def _worker():
            with sf() as thread_db:
                try:
                    results.append(
                        paper_service.execute_order(
                            thread_db, symbol="BTC/USDT", side="BUY", notional_usdt=60.0
                        )
                    )
                except PaperOrderRejectedError as err:
                    errors.append(err.code)

        t1 = threading.Thread(target=_worker)
        t2 = threading.Thread(target=_worker)
        t1.start()
        t2.start()
        t1.join()
        t2.join()

        # 20% of 500 = 100 USDT: only one 60 USDT BUY can succeed; second must be rejected!
        assert len(results) == 1
        assert errors == ["MAX_POSITION_PCT"]
    finally:
        engine.dispose()
