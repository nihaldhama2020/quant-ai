"""Offline tests for Stage 2.4 gap detection, bounded backfill, lifespan, and /updater/status."""

from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

import config
import database
import main
import market_updater
import paper_models  # noqa: F401
from database import Base, MarketCandle
from paper_router import get_db


def _make_temp_session_factory(tmp_path: Path):
    db_file = tmp_path / "gap_backfill_test.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False, "timeout": 15},
    )
    event.listen(engine, "connect", database._configure_sqlite_connection)
    Base.metadata.create_all(bind=engine)
    return engine, sessionmaker(bind=engine, autoflush=False, autocommit=False)


def _to_ms(dt_naive_utc: datetime) -> int:
    return int(dt_naive_utc.replace(tzinfo=timezone.utc).timestamp() * 1000)


def _seed_candle(db, symbol: str, ts: datetime, close: float = 100.0):
    db.add(MarketCandle(
        exchange=config.EXCHANGE_ID,
        symbol=symbol,
        timeframe="15m",
        timestamp=ts,
        open=close,
        high=close + 1.0,
        low=close - 1.0,
        close=close,
        volume=10.0,
    ))
    db.commit()


def _reset_updater_runtime_state():
    market_updater.stop_background_updater(timeout=2.0)
    with market_updater._status_lock:
        market_updater._runtime_state["running"] = False
        market_updater._runtime_state["started_at"] = None
        market_updater._runtime_state["last_cycle_at"] = None
        market_updater._runtime_state["symbols"] = {}


def test_compute_candle_boundaries_floors_to_15m():
    now = datetime(2026, 12, 28, 12, 37, 12)
    forming, last_completed = market_updater.compute_candle_boundaries(now, "15m")
    assert forming == datetime(2026, 12, 28, 12, 30, 0)
    assert last_completed == datetime(2026, 12, 28, 12, 15, 0)


def test_empty_db_skips_auto_backfill(tmp_path):
    _reset_updater_runtime_state()
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        fake_exchange = MagicMock()
        saved = market_updater.backfill_symbol_gap(
            "BTC/USDT",
            session_factory=sf,
            exchange_client=fake_exchange,
            now=datetime(2026, 12, 28, 12, 37, 0),
            sleep_seconds=0.0,
        )
        assert saved == 0
        fake_exchange.fetch_ohlcv.assert_not_called()

        with sf() as db:
            status = market_updater.get_updater_status(
                db_session=db,
                now=datetime(2026, 12, 28, 12, 37, 0),
            )
        btc = next(s for s in status["symbols"] if s["symbol"] == "BTC/USDT")
        assert btc["empty_db"] is True
        assert btc["lag_candles"] is None
    finally:
        engine.dispose()


def test_no_gap_makes_zero_exchange_calls(tmp_path):
    _reset_updater_runtime_state()
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        now = datetime(2026, 12, 28, 12, 37, 0)
        with sf() as db:
            _seed_candle(db, "BTC/USDT", datetime(2026, 12, 28, 12, 15, 0))

        fake_exchange = MagicMock()
        saved = market_updater.backfill_symbol_gap(
            "BTC/USDT",
            session_factory=sf,
            exchange_client=fake_exchange,
            now=now,
            sleep_seconds=0.0,
        )
        assert saved == 0
        fake_exchange.fetch_ohlcv.assert_not_called()

        with sf() as db:
            status = market_updater.get_updater_status(db_session=db, now=now)
        btc = next(s for s in status["symbols"] if s["symbol"] == "BTC/USDT")
        assert btc["empty_db"] is False
        assert btc["lag_candles"] == 0
    finally:
        engine.dispose()


def test_backfill_paginates_and_excludes_forming_candle(tmp_path):
    _reset_updater_runtime_state()
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        now = datetime(2026, 12, 28, 12, 37, 0)
        # Seed latest at 11:15 -> missing completed candles: 11:30, 11:45, 12:00, 12:15 (4 rows)
        # Forming candle at 12:30 must be excluded!
        with sf() as db:
            _seed_candle(db, "BTC/USDT", datetime(2026, 12, 28, 11, 15, 0))

        page1 = [
            [_to_ms(datetime(2026, 12, 28, 11, 30, 0)), 101, 102, 100, 101.5, 5],
            [_to_ms(datetime(2026, 12, 28, 11, 45, 0)), 101.5, 103, 101, 102.0, 6],
        ]
        page2 = [
            [_to_ms(datetime(2026, 12, 28, 12, 0, 0)), 102, 104, 101, 103.0, 7],
            [_to_ms(datetime(2026, 12, 28, 12, 15, 0)), 103, 105, 102, 104.0, 8],
            [_to_ms(datetime(2026, 12, 28, 12, 30, 0)), 104, 106, 103, 105.0, 1],  # forming
        ]
        fake_exchange = MagicMock()
        fake_exchange.fetch_ohlcv.side_effect = [page1, page2]

        saved = market_updater.backfill_symbol_gap(
            "BTC/USDT",
            session_factory=sf,
            exchange_client=fake_exchange,
            now=now,
            sleep_seconds=0.0,
        )
        assert saved == 4
        assert fake_exchange.fetch_ohlcv.call_count == 2

        with sf() as db:
            rows = (
                db.query(MarketCandle)
                .filter(MarketCandle.symbol == "BTC/USDT")
                .order_by(MarketCandle.timestamp.asc())
                .all()
            )
            assert len(rows) == 5
            assert rows[-1].timestamp == datetime(2026, 12, 28, 12, 15, 0)
            status = market_updater.get_updater_status(db_session=db, now=now)
        btc = next(s for s in status["symbols"] if s["symbol"] == "BTC/USDT")
        assert btc["backfilled_candles"] == 4
        assert btc["lag_candles"] == 0
    finally:
        engine.dispose()


def test_backfill_caps_window_to_max_backfill_days(tmp_path):
    _reset_updater_runtime_state()
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        now = datetime(2026, 12, 28, 12, 37, 0)
        # Seed candle 30 days old; cap should start 7 days ago, NOT 30 days ago.
        stale_ts = datetime(2026, 11, 28, 12, 0, 0)
        with sf() as db:
            _seed_candle(db, "BTC/USDT", stale_ts)

        fake_exchange = MagicMock()
        fake_exchange.fetch_ohlcv.return_value = []

        market_updater.backfill_symbol_gap(
            "BTC/USDT",
            session_factory=sf,
            exchange_client=fake_exchange,
            max_backfill_days=7,
            now=now,
            sleep_seconds=0.0,
        )

        expected_since_ms = _to_ms(datetime(2026, 12, 21, 12, 30, 0))
        called_since_ms = fake_exchange.fetch_ohlcv.call_args.kwargs["since"]
        assert called_since_ms == expected_since_ms
    finally:
        engine.dispose()


def test_backfill_isolates_errors_per_symbol(tmp_path):
    _reset_updater_runtime_state()
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        now = datetime(2026, 12, 28, 12, 37, 0)
        with sf() as db:
            _seed_candle(db, "BTC/USDT", datetime(2026, 12, 28, 12, 0, 0))
            _seed_candle(db, "ETH/USDT", datetime(2026, 12, 28, 12, 0, 0))

        def _fetch_side_effect(symbol, **_kwargs):
            if symbol == "BTC/USDT":
                raise RuntimeError("Simulated exchange timeout")
            return [[_to_ms(datetime(2026, 12, 28, 12, 15, 0)), 2000, 2010, 1990, 2005, 50]]

        fake_exchange = MagicMock()
        fake_exchange.fetch_ohlcv.side_effect = _fetch_side_effect

        results = market_updater.backfill_gaps(
            session_factory=sf,
            exchange_client=fake_exchange,
            symbols=["BTC/USDT", "ETH/USDT"],
            now=now,
            sleep_seconds=0.0,
        )
        assert results == {"BTC/USDT": 0, "ETH/USDT": 1}

        with sf() as db:
            status = market_updater.get_updater_status(db_session=db, now=now)
        by_sym = {s["symbol"]: s for s in status["symbols"]}
        assert "Simulated exchange timeout" in by_sym["BTC/USDT"]["last_error"]
        assert by_sym["ETH/USDT"]["last_error"] is None
        assert by_sym["ETH/USDT"]["backfilled_candles"] == 1
    finally:
        engine.dispose()


def test_update_market_data_excludes_forming_candle_and_is_idempotent(tmp_path):
    _reset_updater_runtime_state()
    engine, sf = _make_temp_session_factory(tmp_path)
    try:
        fake_df = pd.DataFrame({
            "timestamp": pd.date_range("2026-12-28 11:45", periods=4, freq="15min", tz="UTC"),
            "open": [10.0, 11.0, 12.0, 13.0],
            "high": [10.5, 11.5, 12.5, 13.5],
            "low": [9.5, 10.5, 11.5, 12.5],
            "close": [10.2, 11.2, 12.2, 13.2],
            "volume": [100.0, 100.0, 100.0, 1.0],
        })

        first = market_updater.update_market_data(
            session_factory=sf,
            fetcher=lambda _sym, **_kw: fake_df,
            symbols=["BTC/USDT"],
        )
        second = market_updater.update_market_data(
            session_factory=sf,
            fetcher=lambda _sym, **_kw: fake_df,
            symbols=["BTC/USDT"],
        )
        assert first == {"BTC/USDT": 3}
        assert second == {"BTC/USDT": 0}
    finally:
        engine.dispose()


def test_background_updater_idempotent_start_and_clean_stop():
    _reset_updater_runtime_state()
    try:
        with (
            patch.object(market_updater, "backfill_gaps", return_value={}),
            patch.object(market_updater, "update_market_data", return_value={}),
        ):
            started1 = market_updater.start_background_updater(interval_seconds=60)
            started2 = market_updater.start_background_updater(interval_seconds=60)
            assert started1 is True
            assert started2 is False
            assert market_updater._runtime_state["running"] is True

            market_updater.stop_background_updater(timeout=2.0)
            assert market_updater._runtime_state["running"] is False
            assert market_updater._updater_thread is None
    finally:
        _reset_updater_runtime_state()


def test_lifespan_respects_enable_updater_flag_and_status_endpoint(tmp_path, monkeypatch):
    _reset_updater_runtime_state()
    engine, sf = _make_temp_session_factory(tmp_path)

    def _override_get_db():
        db = sf()
        try:
            yield db
        finally:
            db.close()

    main.app.dependency_overrides[get_db] = _override_get_db
    try:
        # Default: updater disabled -> must NOT start background thread.
        monkeypatch.setattr(config, "ENABLE_UPDATER", False)
        with (
            patch.object(database, "initialize_database") as mock_init,
            patch.object(market_updater, "start_background_updater") as mock_start,
            patch.object(market_updater, "stop_background_updater") as mock_stop,
        ):
            with TestClient(main.app) as client:
                mock_init.assert_called_once()
                mock_start.assert_not_called()

                resp = client.get("/updater/status")
                assert resp.status_code == 200
                body = resp.json()
                assert body["enabled"] is False
                assert body["running"] is False
                assert body["max_backfill_days"] == config.MAX_BACKFILL_DAYS
                assert len(body["symbols"]) == len(config.SYMBOLS)

                bad = client.get("/updater/status?timeframe=99m")
                assert bad.status_code == 400
            mock_stop.assert_called_once()

        # Opt-in: ENABLE_UPDATER=True -> starts on boot and stops on shutdown.
        monkeypatch.setattr(config, "ENABLE_UPDATER", True)
        with (
            patch.object(database, "initialize_database"),
            patch.object(market_updater, "start_background_updater") as mock_start,
            patch.object(market_updater, "stop_background_updater") as mock_stop,
        ):
            with TestClient(main.app):
                mock_start.assert_called_once()
            mock_stop.assert_called_once()
    finally:
        main.app.dependency_overrides.clear()
        engine.dispose()
        _reset_updater_runtime_state()
