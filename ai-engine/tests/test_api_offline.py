"""Offline FastAPI, SQLite, and safeguard tests (no network, temp DB only)."""

from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

import pandas as pd
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import sessionmaker

import config
import main
import save_market_data
from database import Base, MarketCandle


def _make_temp_session(tmp_path: Path):
    db_file = tmp_path / "test_quant_ai.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False, "timeout": 15},
    )

    @event.listens_for(engine, "connect")
    def _set_pragmas(conn, _rec):
        cur = conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL;")
        cur.execute("PRAGMA busy_timeout=5000;")
        cur.close()

    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    return engine, session_factory


def _seed_candles(session_factory, symbol="BTC/USDT", count=80):
    base_ts = datetime(2026, 12, 1, 0, 0, 0)
    db = session_factory()
    try:
        for i in range(count):
            price = 100.0 + i * 0.5
            db.add(MarketCandle(
                exchange=config.EXCHANGE_ID,
                symbol=symbol,
                timeframe=config.DEFAULT_TIMEFRAME,
                timestamp=base_ts + timedelta(minutes=15 * i),
                open=price - 0.1,
                high=price + 0.5,
                low=price - 0.5,
                close=price,
                volume=100.0 + i,
            ))
        db.commit()
    finally:
        db.close()
    return base_ts + timedelta(minutes=15 * (count - 1))


def test_sqlite_wal_and_busy_timeout(tmp_path):
    engine, _ = _make_temp_session(tmp_path)
    try:
        with engine.connect() as conn:
            mode = conn.execute(text("PRAGMA journal_mode;")).scalar()
            timeout = conn.execute(text("PRAGMA busy_timeout;")).scalar()
        assert str(mode).lower() == "wal"
        assert int(timeout) >= 5000
    finally:
        engine.dispose()


def test_health_and_root_report_paper_trading_mode():
    client = TestClient(main.app)
    assert client.get("/health").json()["mode"] == "paper-trading"
    assert client.get("/").json()["mode"] == "paper-trading"


def test_market_route_supports_slash_symbol_and_caches_ticker():
    main._ticker_cache.clear()
    fake_ticker = {
        "last": 50000.0,
        "percentage": 1.25,
        "high": 51000.0,
        "low": 49000.0,
        "quoteVolume": 123456.0,
    }
    with patch.object(main.exchange, "fetch_ticker", return_value=fake_ticker) as mock_fetch:
        client = TestClient(main.app)
        resp1 = client.get("/market/BTC/USDT")
        resp2 = client.get("/market/BTC/USDT")

    assert resp1.status_code == 200
    assert resp1.json()["symbol"] == "BTC/USDT"
    assert resp1.json()["last_price"] == 50000.0
    assert resp2.status_code == 200
    assert mock_fetch.call_count == 1  # served from TTL cache on 2nd call


def test_markets_returns_all_configured_symbols():
    main._ticker_cache.clear()
    fake_tickers = {
        sym: {
            "last": 100.0,
            "percentage": 0.5,
            "high": 105.0,
            "low": 95.0,
            "quoteVolume": 5000.0,
        }
        for sym in config.SYMBOLS
    }
    with patch.object(main.exchange, "fetch_tickers", return_value=fake_tickers):
        client = TestClient(main.app)
        resp = client.get("/markets")

    assert resp.status_code == 200
    assert list(resp.json().keys()) == config.SYMBOLS


def test_db_endpoints_use_latest_completed_candle_without_double_exclusion(tmp_path):
    engine, session_factory = _make_temp_session(tmp_path)
    try:
        latest_ts = None
        for sym in config.SYMBOLS:
            latest_ts = _seed_candles(session_factory, symbol=sym, count=80)

        with patch.object(main, "SessionLocal", session_factory):
            client = TestClient(main.app)
            hist = client.get("/historical/BTC/USDT?limit=5").json()
            ind = client.get("/indicators/BTC/USDT").json()
            sig = client.get("/signals/BTC/USDT").json()
            scan = client.get("/scan-signals").json()

        expected_ts = latest_ts.isoformat()
        assert hist["candles"][-1]["timestamp"] == expected_ts
        assert ind["candle_timestamp"] == expected_ts
        assert sig["candle_timestamp"] == expected_ts
        assert scan["total_coins"] == len(config.SYMBOLS)
        assert all(item["candle_timestamp"] == expected_ts for item in scan["results"])
    finally:
        engine.dispose()


def test_save_market_data_excludes_forming_candle(tmp_path):
    engine, session_factory = _make_temp_session(tmp_path)
    try:
        fake_df = pd.DataFrame({
            "timestamp": pd.date_range("2026-12-01", periods=5, freq="15min", tz="UTC"),
            "open": [10.0, 11.0, 12.0, 13.0, 14.0],
            "high": [10.5, 11.5, 12.5, 13.5, 14.5],
            "low": [9.5, 10.5, 11.5, 12.5, 13.5],
            "close": [10.2, 11.2, 12.2, 13.2, 14.2],
            "volume": [100.0, 100.0, 100.0, 100.0, 1.0],  # last row = forming candle
        })

        with (
            patch.object(save_market_data, "SessionLocal", session_factory),
            patch.object(save_market_data, "symbols", ["BTC/USDT"]),
            patch.object(save_market_data, "fetch_historical_data", return_value=fake_df),
        ):
            save_market_data.save_candles()

        db = session_factory()
        try:
            rows = db.query(MarketCandle).order_by(MarketCandle.timestamp.asc()).all()
        finally:
            db.close()

        assert len(rows) == 4
        assert rows[-1].timestamp == datetime(2026, 12, 1, 0, 45, 0)
    finally:
        engine.dispose()


def test_build_report_path_stays_inside_reports_dir():
    p1 = config.build_report_path("backtest_results")
    p2 = config.build_report_path("backtest_results")
    assert p1.parent == config.REPORTS_DIR
    assert p2.parent == config.REPORTS_DIR
    assert p1.name.startswith("backtest_results_")
    assert p1 != config.BASE_DIR / "backtest_results.csv"
