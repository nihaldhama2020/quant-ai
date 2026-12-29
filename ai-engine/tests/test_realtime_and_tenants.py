"""Offline tests for real-time market hub, WS collector parsing, and tenant isolation."""

from __future__ import annotations

import time
from datetime import datetime

from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import database
import paper_models  # noqa: F401
import paper_router
from realtime.market_hub import MarketHub
from realtime.realtime_router import router as realtime_router
from realtime.ws_collector import (
    compute_backoff_delay,
    parse_binance_stream_message,
)


def test_market_hub_validation_dedup_and_candle_separation():
    hub = MarketHub(symbols=["BTC/USDT", "ETH/USDT"])
    hub.set_collector_state(enabled=True, connected=True)
    now_ms = int(time.time() * 1000)

    # Rejects negative, zero, NaN, future-skewed prices
    assert not hub.publish_ticker(
        symbol="BTC/USDT", last_price=-1.0, change_percent=0.0,
        high_24h=1.0, low_24h=1.0, volume_24h=10.0, event_time_ms=now_ms,
    )
    assert not hub.publish_ticker(
        symbol="BTC/USDT", last_price=float("nan"), change_percent=0.0,
        high_24h=1.0, low_24h=1.0, volume_24h=10.0, event_time_ms=now_ms,
    )
    assert not hub.publish_ticker(
        symbol="BTC/USDT", last_price=50000.0, change_percent=0.0,
        high_24h=50100.0, low_24h=49900.0, volume_24h=100.0, event_time_ms=now_ms + 300_000,
    )

    # Accepts valid ticker and rejects exact duplicate
    assert hub.publish_ticker(
        symbol="BTC/USDT", last_price=50000.0, change_percent=1.5,
        high_24h=50500.0, low_24h=49500.0, volume_24h=1_000_000.0, event_time_ms=now_ms,
    )
    assert not hub.publish_ticker(
        symbol="BTC/USDT", last_price=50000.0, change_percent=1.5,
        high_24h=50500.0, low_24h=49500.0, volume_24h=1_000_000.0, event_time_ms=now_ms,
    )

    # Forming vs completed candles stay strictly separated
    assert hub.publish_candle(
        symbol="BTC/USDT", timeframe="15m", open_price=50000.0, high=50100.0,
        low=49950.0, close=50050.0, volume=10.0,
        open_time_ms=now_ms - 60_000, event_time_ms=now_ms + 1, is_closed=False,
    )
    assert hub.publish_candle(
        symbol="BTC/USDT", timeframe="15m", open_price=49900.0, high=50020.0,
        low=49880.0, close=50000.0, volume=25.0,
        open_time_ms=now_ms - 960_000, event_time_ms=now_ms + 2, is_closed=True,
    )
    snap = hub.get_snapshot()
    assert snap["forming_candles"]["BTC/USDT"]["is_closed"] is False
    assert snap["completed_candles"]["BTC/USDT"]["is_closed"] is True

    status = hub.get_status()
    assert status["status"] == "LIVE"
    assert status["rejected_events"] == 3
    assert status["duplicate_events"] == 1
    assert status["accepted_events"] == 3


def test_parse_binance_stream_messages_and_backoff():
    hub = MarketHub(symbols=["BTC/USDT"])
    now_ms = int(time.time() * 1000)

    ticker_msg = {
        "stream": "btcusdt@ticker",
        "data": {"e": "24hrTicker", "s": "BTCUSDT", "E": now_ms, "c": "50123.45", "P": "2.10", "h": "51000", "l": "49000", "q": "123456"},
    }
    assert parse_binance_stream_message(ticker_msg, hub=hub, known_symbols=["BTC/USDT"]) is True

    kline_msg = {
        "stream": "btcusdt@kline_15m",
        "data": {
            "e": "kline", "s": "BTCUSDT", "E": now_ms + 5,
            "k": {"i": "15m", "t": now_ms - 10_000, "o": "50000", "h": "50200", "l": "49950", "c": "50123", "v": "15.5", "x": True},
        },
    }
    assert parse_binance_stream_message(kline_msg, hub=hub, known_symbols=["BTC/USDT"]) is True
    assert hub.get_snapshot()["tickers"]["BTC/USDT"]["last_price"] == pytest.approx(50123.45)
    assert hub.get_snapshot()["completed_candles"]["BTC/USDT"]["is_closed"] is True

    # Backoff stays bounded <= 60s
    assert 1.5 <= compute_backoff_delay(0) <= 60.0
    assert compute_backoff_delay(20) <= 60.0


def test_realtime_http_and_websocket_endpoints():
    app = FastAPI()
    app.include_router(realtime_router)
    client = TestClient(app)

    r_status = client.get("/realtime/status")
    assert r_status.status_code == 200
    assert "status" in r_status.json()

    r_snap = client.get("/realtime/snapshot")
    assert r_snap.status_code == 200
    assert r_snap.json()["type"] == "snapshot"

    with client.websocket_connect("/ws/market") as ws:
        initial = ws.receive_json()
        assert initial["type"] == "snapshot"


def test_multi_tenant_paper_portfolio_isolation(tmp_path):
    db_file = tmp_path / "tenant_test.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    database.Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    # Seed latest completed BTC/USDT candle
    s = Session()
    s.add(
        database.MarketCandle(
            exchange="binance", symbol="BTC/USDT", timeframe="15m",
            timestamp=datetime(2026, 12, 28, 12, 0, 0),
            open=50000.0, high=50100.0, low=49900.0, close=50000.0, volume=100.0,
        )
    )
    s.commit()
    s.close()

    app = FastAPI()
    app.include_router(paper_router.router)

    def _override_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[paper_router.get_db] = _override_db
    app.dependency_overrides[paper_router.get_price_provider] = lambda: (lambda _sym: 50000.0)
    client = TestClient(app)

    # Invalid header rejected strictly
    assert client.get("/paper/portfolio", headers={"X-Quant-Portfolio": "../admin"}).status_code == 400
    assert client.get("/paper/portfolio", headers={"X-Quant-Portfolio": "user:a;DROP"}).status_code == 400

    # Alice buys 50 USDT BTC in her isolated portfolio
    r_alice_buy = client.post(
        "/paper/orders",
        headers={"X-Quant-Portfolio": "user:alice_01"},
        json={"symbol": "BTC/USDT", "side": "BUY", "notional_usdt": 50.0, "price_source": "latest_candle"},
    )
    assert r_alice_buy.status_code == 200

    # Bob MUST still have 500.0 cash, 0 positions, 0 orders
    r_bob_port = client.get("/paper/portfolio", headers={"X-Quant-Portfolio": "user:bob_02"})
    assert r_bob_port.status_code == 200
    assert r_bob_port.json()["name"] == "user:bob_02"
    assert r_bob_port.json()["cash_balance"] == pytest.approx(500.0)
    assert r_bob_port.json()["open_positions_count"] == 0
    assert client.get("/paper/orders", headers={"X-Quant-Portfolio": "user:bob_02"}).json() == []

    # Default portfolio MUST remain untouched too
    r_def = client.get("/paper/portfolio")
    assert r_def.json()["name"] == "default"
    assert r_def.json()["open_positions_count"] == 0

    # Alice sees her 1 open position
    alice_pos = client.get("/paper/positions", headers={"X-Quant-Portfolio": "user:alice_01"}).json()
    assert len(alice_pos) == 1
    engine.dispose()
