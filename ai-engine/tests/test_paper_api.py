"""Offline API integration tests for Stage 2.3 FastAPI paper-trading routes."""

from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import config
import database
import main
import paper_models  # noqa: F401
from database import Base, MarketCandle
from paper_router import get_db, get_price_provider


@pytest.fixture
def paper_client(tmp_path: Path):
    """Return a TestClient bound to an isolated temp SQLite DB and mutable mock prices."""
    db_file = tmp_path / "paper_api_test.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False, "timeout": 15},
    )
    event.listen(engine, "connect", database._configure_sqlite_connection)
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    mock_prices = {sym: 100.0 for sym in config.SYMBOLS}

    base_ts = datetime(2026, 12, 28, 0, 0, 0)
    with session_factory() as db:
        for sym in config.SYMBOLS:
            for i in range(65):
                close = 100.0 + i * 0.2
                db.add(MarketCandle(
                    exchange=config.EXCHANGE_ID,
                    symbol=sym,
                    timeframe=config.DEFAULT_TIMEFRAME,
                    timestamp=base_ts + timedelta(minutes=15 * i),
                    open=close - 0.1,
                    high=close + 0.5,
                    low=close - 0.5,
                    close=close,
                    volume=100.0,
                ))
        db.commit()

    def _override_get_db():
        db = session_factory()
        try:
            yield db
        finally:
            db.close()

    def _override_price_provider():
        return lambda symbol: mock_prices[symbol.upper()]

    main.app.dependency_overrides[get_db] = _override_get_db
    main.app.dependency_overrides[get_price_provider] = _override_price_provider

    try:
        with (
            patch.object(main.exchange, "create_order", side_effect=AssertionError("Real order forbidden!")),
            patch.object(main.exchange, "create_market_order", side_effect=AssertionError("Real order forbidden!")),
            patch.object(main.exchange, "create_limit_order", side_effect=AssertionError("Real order forbidden!")),
        ):
            yield TestClient(main.app), session_factory, mock_prices
    finally:
        main.app.dependency_overrides.clear()
        engine.dispose()


def test_cors_allows_post_for_vite_origin(paper_client):
    client, _, _ = paper_client
    resp = client.options(
        "/paper/orders",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert resp.status_code == 200
    assert "POST" in resp.headers.get("access-control-allow-methods", "")
    assert resp.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_portfolio_lifecycle_buy_sell_and_history_endpoints(paper_client):
    client, _, mock_prices = paper_client

    # Auto-creates default 500 USDT paper portfolio.
    p0 = client.get("/paper/portfolio")
    assert p0.status_code == 200
    assert p0.json()["mode"] == "paper-trading"
    assert p0.json()["initial_capital"] == 500.0
    assert p0.json()["cash_balance"] == 500.0
    assert p0.json()["open_positions_count"] == 0

    # BUY 50 USDT BTC/USDT using mocked ticker price 100.0 (5 bps slippage, 0.1% fee).
    buy = client.post(
        "/paper/orders",
        json={"symbol": "BTC/USDT", "side": "BUY", "notional_usdt": 50.0, "price_source": "ticker"},
    )
    assert buy.status_code == 200
    buy_data = buy.json()
    assert buy_data["order"]["status"] == "FILLED"
    assert buy_data["order"]["price_source"] == "ticker"
    assert buy_data["order"]["execution_price"] == pytest.approx(100.05)
    assert buy_data["order"]["fee_amount"] == pytest.approx(0.05)
    assert buy_data["trade"] is None
    qty = buy_data["position"]["quantity"]
    assert qty > 0

    # Open positions reflect updated mark price.
    mock_prices["BTC/USDT"] = 110.0
    positions = client.get("/paper/positions?price_source=ticker")
    assert positions.status_code == 200
    assert len(positions.json()) == 1
    assert positions.json()[0]["mark_price"] == 110.0
    assert positions.json()[0]["gross_unrealized_pnl"] > 0

    # Partial SELL (50%) via ticker.
    sell_partial = client.post(
        "/paper/orders",
        json={"symbol": "BTC/USDT", "side": "SELL", "quantity": qty / 2.0, "price_source": "ticker"},
    )
    assert sell_partial.status_code == 200
    assert sell_partial.json()["trade"] is not None
    assert sell_partial.json()["trade"]["net_pnl"] > 0
    assert sell_partial.json()["position"] is not None

    # Full close of remaining BTC via latest_candle fallback.
    sell_rest = client.post(
        "/paper/orders",
        json={"symbol": "BTC/USDT", "side": "SELL", "quantity": qty / 2.0, "price_source": "latest_candle"},
    )
    assert sell_rest.status_code == 200
    assert sell_rest.json()["order"]["price_source"] == "latest_candle"
    assert sell_rest.json()["position"] is None

    # Order, trade, and equity-curve history endpoints.
    orders = client.get("/paper/orders?status=FILLED&symbol=BTC/USDT")
    assert orders.status_code == 200
    assert len(orders.json()) == 3

    trades = client.get("/paper/trades?symbol=BTC/USDT")
    assert trades.status_code == 200
    assert len(trades.json()) == 2

    curve = client.get("/paper/equity-curve?limit=10")
    assert curve.status_code == 200
    assert len(curve.json()) == 3


def test_invalid_payloads_and_risk_rejections_are_audited(paper_client):
    client, _, _ = paper_client

    # Malformed payloads -> 422
    assert client.post("/paper/orders", json={"symbol": "BTC/USDT", "side": "BUY"}).status_code == 422
    assert client.post(
        "/paper/orders",
        json={"symbol": "BTC/USDT", "side": "BUY", "notional_usdt": 20.0, "quantity": 0.2},
    ).status_code == 422
    assert client.post(
        "/paper/orders",
        json={"symbol": "BTC/USDT", "side": "SHORT", "notional_usdt": 20.0},
    ).status_code == 422

    # Invalid symbol -> 400 + REJECTED audit row
    r_sym = client.post("/paper/orders", json={"symbol": "DOGE/USDT", "side": "BUY", "notional_usdt": 20.0})
    assert r_sym.status_code == 400
    assert r_sym.json()["code"] == "INVALID_SYMBOL"
    assert r_sym.json()["status"] == "REJECTED"

    # Slippage out of range -> 400 + REJECTED audit row
    r_slip = client.post(
        "/paper/orders",
        json={"symbol": "BTC/USDT", "side": "BUY", "notional_usdt": 20.0, "slippage_bps": 150.0},
    )
    assert r_slip.status_code == 400
    assert r_slip.json()["code"] == "INVALID_SLIPPAGE"

    # Below min notional -> 400 + REJECTED audit row
    r_min = client.post("/paper/orders", json={"symbol": "BTC/USDT", "side": "BUY", "notional_usdt": 5.0})
    assert r_min.status_code == 400
    assert r_min.json()["code"] == "MIN_ORDER_NOTIONAL"

    # Per-symbol 20% cap breach -> 409 + REJECTED audit row
    assert client.post("/paper/orders", json={"symbol": "BTC/USDT", "side": "BUY", "notional_usdt": 100.0}).status_code == 200
    r_cap = client.post("/paper/orders", json={"symbol": "BTC/USDT", "side": "BUY", "notional_usdt": 10.0})
    assert r_cap.status_code == 409
    assert r_cap.json()["code"] == "MAX_POSITION_PCT"

    # Total exposure 60% cap breach -> 409 + REJECTED audit row
    assert client.post("/paper/orders", json={"symbol": "ETH/USDT", "side": "BUY", "notional_usdt": 99.0}).status_code == 200
    assert client.post("/paper/orders", json={"symbol": "BNB/USDT", "side": "BUY", "notional_usdt": 99.0}).status_code == 200
    r_exp = client.post("/paper/orders", json={"symbol": "SOL/USDT", "side": "BUY", "notional_usdt": 10.0})
    assert r_exp.status_code == 409
    assert r_exp.json()["code"] == "MAX_TOTAL_EXPOSURE_PCT"

    # All 5 rejected orders visible in GET /paper/orders?status=REJECTED
    rejected = client.get("/paper/orders?status=REJECTED")
    assert rejected.status_code == 200
    assert len(rejected.json()) == 5


def test_halted_portfolio_blocks_buy_allows_sell_and_requires_confirm_reset(paper_client):
    client, _, mock_prices = paper_client

    b1 = client.post("/paper/orders", json={"symbol": "BTC/USDT", "side": "BUY", "notional_usdt": 95.0, "slippage_bps": 0.0})
    b2 = client.post("/paper/orders", json={"symbol": "ETH/USDT", "side": "BUY", "notional_usdt": 95.0, "slippage_bps": 0.0})
    assert b1.status_code == 200 and b2.status_code == 200
    btc_qty = b1.json()["position"]["quantity"]

    # Crash held positions 30% -> >10% drawdown triggers persistent halt.
    mock_prices["BTC/USDT"] = 70.0
    mock_prices["ETH/USDT"] = 70.0

    risk = client.get("/paper/risk/status?price_source=ticker")
    assert risk.status_code == 200
    assert risk.json()["trading_halted"] is True
    assert risk.json()["drawdown_percent"] >= 10.0

    # New BUY must be rejected while halted.
    blocked = client.post("/paper/orders", json={"symbol": "BNB/USDT", "side": "BUY", "notional_usdt": 20.0})
    assert blocked.status_code == 409
    assert blocked.json()["code"] == "DRAWDOWN_HALT"

    # SELL closing existing position must STILL succeed while halted.
    closed = client.post("/paper/orders", json={"symbol": "BTC/USDT", "side": "SELL", "quantity": btc_qty})
    assert closed.status_code == 200
    assert closed.json()["order"]["status"] == "FILLED"
    assert closed.json()["portfolio"]["trading_halted"] is True

    # Reset halt requires confirm=true.
    assert client.post("/paper/risk/reset-halt", json={"confirm": False}).status_code == 400
    unhalted = client.post("/paper/risk/reset-halt?price_source=ticker", json={"confirm": True})
    assert unhalted.status_code == 200
    assert unhalted.json()["trading_halted"] is False
    assert unhalted.json()["daily_loss_halted"] is False
    assert unhalted.json()["daily_start_equity"] == pytest.approx(unhalted.json()["total_equity"])

    # BUY succeeds again after explicit halt reset.
    resumed = client.post("/paper/orders", json={"symbol": "BNB/USDT", "side": "BUY", "notional_usdt": 20.0})
    assert resumed.status_code == 200


def test_portfolio_reset_requires_confirm_and_preserves_market_candles(paper_client):
    client, session_factory, _ = paper_client

    assert client.post("/paper/orders", json={"symbol": "BTC/USDT", "side": "BUY", "notional_usdt": 25.0}).status_code == 200
    assert client.post("/paper/portfolio/reset", json={"confirm": False}).status_code == 400

    reset = client.post("/paper/portfolio/reset", json={"confirm": True, "initial_capital": 600.0})
    assert reset.status_code == 200
    assert reset.json()["initial_capital"] == 600.0
    assert reset.json()["cash_balance"] == 600.0
    assert client.get("/paper/orders").json() == []
    assert client.get("/paper/trades").json() == []

    with session_factory() as db:
        assert db.query(MarketCandle).count() == len(config.SYMBOLS) * 65


def test_existing_health_endpoint_remains_intact(paper_client):
    client, _, _ = paper_client
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["mode"] == "paper-trading"


def test_from_signal_executes_buy_on_long_signal(paper_client):
    client, _, _ = paper_client
    long_signal = {
        "signal": "LONG",
        "reason": "Bullish trend with strong RSI momentum",
        "price": 112.8,
        "rsi": 67.2,
        "ema_20": 111.0,
        "ema_50": 108.5,
        "macd": 0.9,
        "macd_signal": 0.5,
        "atr": 1.2,
        "candle_timestamp": "2026-12-28T16:00:00",
    }

    with patch("paper_router.generate_signal", return_value=long_signal) as mock_sig:
        resp = client.post(
            "/paper/orders/from-signal/BTC/USDT",
            json={"notional_usdt": 50.0, "price_source": "ticker"},
        )

    assert resp.status_code == 200
    mock_sig.assert_called_once()
    assert mock_sig.call_args.kwargs["latest_is_completed"] is True

    body = resp.json()
    assert body["action"] == "BUY_EXECUTED"
    assert body["executed"] is True
    assert body["signal"]["signal"] == "LONG"
    assert body["order"]["status"] == "FILLED"
    assert body["order"]["source"] == "SIGNAL"
    assert body["order"]["signal_snapshot"]["rsi"] == 67.2
    assert body["position"]["symbol"] == "BTC/USDT"


def test_from_signal_skips_neutral_and_short_signals_without_creating_orders(paper_client):
    client, _, _ = paper_client

    # Open an existing position to verify NEUTRAL/SHORT do not auto-close by default.
    assert client.post(
        "/paper/orders",
        json={"symbol": "BTC/USDT", "side": "BUY", "notional_usdt": 40.0},
    ).status_code == 200

    for label in ("NEUTRAL", "SHORT"):
        fake_sig = {
            "signal": label,
            "reason": f"Mocked {label}",
            "price": 112.8,
            "candle_timestamp": "2026-12-28T16:00:00",
        }
        with patch("paper_router.generate_signal", return_value=fake_sig):
            resp = client.post(
                "/paper/orders/from-signal/BTC/USDT",
                json={"notional_usdt": 30.0},
            )
        assert resp.status_code == 200
        body = resp.json()
        assert body["action"] == "SKIPPED"
        assert body["executed"] is False
        assert body["signal"]["signal"] == label
        assert body["order"] is None

    # Only the initial manual BUY exists; position remains open.
    assert len(client.get("/paper/orders").json()) == 1
    assert len(client.get("/paper/positions").json()) == 1


def test_from_signal_optional_close_on_non_long_closes_position(paper_client):
    client, _, _ = paper_client
    assert client.post(
        "/paper/orders",
        json={"symbol": "BTC/USDT", "side": "BUY", "notional_usdt": 40.0},
    ).status_code == 200

    short_sig = {
        "signal": "SHORT",
        "reason": "Bearish trend and momentum aligned",
        "price": 112.8,
        "candle_timestamp": "2026-12-28T16:00:00",
    }
    with patch("paper_router.generate_signal", return_value=short_sig):
        resp = client.post(
            "/paper/orders/from-signal/BTC/USDT",
            json={"close_on_non_long": True},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["action"] == "CLOSED_POSITION"
    assert body["executed"] is True
    assert body["order"]["source"] == "SIGNAL"
    assert body["trade"]["exit_reason"] == "SIGNAL"
    assert body["position"] is None


def test_from_signal_rejections_and_validation(paper_client):
    client, _, mock_prices = paper_client

    # Unknown symbol -> 400
    assert client.post("/paper/orders/from-signal/DOGE/USDT", json={"notional_usdt": 20.0}).status_code == 400

    # Both size fields -> 422
    assert client.post(
        "/paper/orders/from-signal/BTC/USDT",
        json={"notional_usdt": 20.0, "quantity": 0.1},
    ).status_code == 422

    # Insufficient candles for timeframe -> 400
    assert client.post(
        "/paper/orders/from-signal/BTC/USDT",
        json={"timeframe": "4h", "notional_usdt": 20.0},
    ).status_code == 400

    long_sig = {"signal": "LONG", "reason": "Mocked LONG", "price": 112.8}

    # Missing size on LONG -> 400
    with patch("paper_router.generate_signal", return_value=long_sig):
        assert client.post("/paper/orders/from-signal/BTC/USDT", json={}).status_code == 400

    # Trigger risk rejection (below min notional) -> 400 BUY_REJECTED + audited
    with patch("paper_router.generate_signal", return_value=long_sig):
        r_min = client.post("/paper/orders/from-signal/BTC/USDT", json={"notional_usdt": 5.0})
    assert r_min.status_code == 400
    assert r_min.json()["action"] == "BUY_REJECTED"
    assert r_min.json()["code"] == "MIN_ORDER_NOTIONAL"
    assert r_min.json()["executed"] is False

    # Trigger persistent drawdown halt and verify from-signal LONG is blocked.
    assert client.post(
        "/paper/orders",
        json={"symbol": "BTC/USDT", "side": "BUY", "notional_usdt": 95.0, "slippage_bps": 0.0},
    ).status_code == 200
    assert client.post(
        "/paper/orders",
        json={"symbol": "ETH/USDT", "side": "BUY", "notional_usdt": 95.0, "slippage_bps": 0.0},
    ).status_code == 200
    mock_prices["BTC/USDT"] = 70.0
    mock_prices["ETH/USDT"] = 70.0

    with patch("paper_router.generate_signal", return_value=long_sig):
        blocked = client.post("/paper/orders/from-signal/BNB/USDT", json={"notional_usdt": 20.0})
    assert blocked.status_code == 409
    assert blocked.json()["action"] == "BUY_REJECTED"
    assert blocked.json()["code"] == "DRAWDOWN_HALT"
    assert blocked.json()["executed"] is False

    # Rejected signal orders are audited in paper_orders.
    rejected_orders = client.get("/paper/orders?status=REJECTED").json()
    assert len(rejected_orders) == 2


def test_close_position_endpoint_works_while_halted_and_reports_missing_position(paper_client):
    client, _, mock_prices = paper_client

    # Closing when no position exists -> 409 NO_POSITION + audited
    missing = client.post("/paper/positions/BTC/USDT/close")
    assert missing.status_code == 409
    assert missing.json()["code"] == "NO_POSITION"
    assert missing.json()["status"] == "REJECTED"

    # Open two positions and trigger drawdown halt.
    assert client.post(
        "/paper/orders",
        json={"symbol": "BTC/USDT", "side": "BUY", "notional_usdt": 95.0, "slippage_bps": 0.0},
    ).status_code == 200
    assert client.post(
        "/paper/orders",
        json={"symbol": "ETH/USDT", "side": "BUY", "notional_usdt": 95.0, "slippage_bps": 0.0},
    ).status_code == 200
    mock_prices["BTC/USDT"] = 70.0
    mock_prices["ETH/USDT"] = 70.0
    assert client.get("/paper/risk/status?price_source=ticker").json()["trading_halted"] is True

    # Convenience close endpoint MUST still succeed while halted.
    closed = client.post("/paper/positions/BTC/USDT/close", json={"price_source": "ticker"})
    assert closed.status_code == 200
    assert closed.json()["order"]["status"] == "FILLED"
    assert closed.json()["trade"]["exit_reason"] == "MANUAL"
    assert closed.json()["position"] is None
    assert closed.json()["portfolio"]["trading_halted"] is True

    # Closing again returns NO_POSITION cleanly.
    again = client.post("/paper/positions/BTC/USDT/close")
    assert again.status_code == 409
    assert again.json()["code"] == "NO_POSITION"
