"""Market data updater with startup gap detection and bounded historical backfill.

Public market data only (ccxt.binance without API keys).
Runs standalone or as an optional single daemon thread inside FastAPI lifespan
when QUANT_AI_ENABLE_UPDATER=true (disabled by default).
"""

from datetime import datetime, timedelta, timezone
import logging
import threading
import time
from typing import Callable

from sqlalchemy import func
from sqlalchemy.dialects.sqlite import insert
from sqlalchemy.orm import Session

import config
import database
from database import MarketCandle
from historical_data import exchange as default_exchange, fetch_historical_data

logger = logging.getLogger(__name__)

TIMEFRAME = config.DEFAULT_TIMEFRAME
CHECK_INTERVAL = config.UPDATER_INTERVAL_SECONDS
FETCH_LIMIT = 10
BACKFILL_BATCH_SIZE = 1000
BACKFILL_PAGE_SLEEP_SECONDS = 0.15

TIMEFRAME_SECONDS: dict[str, int] = {
    "1m": 60,
    "5m": 300,
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "4h": 14400,
    "1d": 86400,
}

_status_lock = threading.Lock()
_stop_event = threading.Event()
_updater_thread: threading.Thread | None = None

_runtime_state: dict = {
    "running": False,
    "started_at": None,
    "last_cycle_at": None,
    "symbols": {},
}


def _utc_now_naive(now: datetime | None = None) -> datetime:
    if now is None:
        return datetime.now(timezone.utc).replace(tzinfo=None)
    if now.tzinfo is not None:
        return now.astimezone(timezone.utc).replace(tzinfo=None)
    return now


def get_interval_ms(timeframe: str) -> int:
    seconds = TIMEFRAME_SECONDS.get(timeframe)
    if seconds is None:
        raise ValueError(f"Unsupported timeframe: {timeframe}")
    return seconds * 1000


def compute_candle_boundaries(now: datetime | None, timeframe: str) -> tuple[datetime, datetime]:
    """Return (current_forming_start, last_completed_start) as naive UTC datetimes."""
    now_naive = _utc_now_naive(now)
    interval_seconds = get_interval_ms(timeframe) // 1000
    epoch_seconds = int(now_naive.replace(tzinfo=timezone.utc).timestamp())
    forming_epoch = (epoch_seconds // interval_seconds) * interval_seconds
    forming_start = datetime.fromtimestamp(forming_epoch, tz=timezone.utc).replace(tzinfo=None)
    last_completed_start = forming_start - timedelta(seconds=interval_seconds)
    return forming_start, last_completed_start


def _update_symbol_state(symbol: str, **updates) -> None:
    with _status_lock:
        entry = _runtime_state["symbols"].setdefault(symbol, {
            "backfilled_candles": 0,
            "last_new_candles": 0,
            "last_sync_at": None,
            "last_error": None,
        })
        entry.update(updates)


def _upsert_candles(db: Session, records: list[dict]) -> int:
    if not records:
        return 0
    statement = insert(MarketCandle).values(records)
    statement = statement.on_conflict_do_nothing(
        index_elements=["exchange", "symbol", "timeframe", "timestamp"]
    )
    result = db.execute(statement)
    db.commit()
    return int(result.rowcount or 0)


def _get_latest_candle_timestamp(db: Session, symbol: str, timeframe: str) -> datetime | None:
    return (
        db.query(func.max(MarketCandle.timestamp))
        .filter(
            MarketCandle.exchange == config.EXCHANGE_ID,
            MarketCandle.symbol == symbol,
            MarketCandle.timeframe == timeframe,
        )
        .scalar()
    )


def backfill_symbol_gap(
    symbol: str,
    *,
    session_factory: Callable[[], Session] | None = None,
    exchange_client=None,
    timeframe: str = TIMEFRAME,
    max_backfill_days: int | None = None,
    now: datetime | None = None,
    sleep_seconds: float = BACKFILL_PAGE_SLEEP_SECONDS,
    stop_event: threading.Event | None = None,
) -> int:
    """Detect and backfill missing completed candles for one symbol, bounded by max_backfill_days."""
    sf = session_factory or database.SessionLocal
    client = exchange_client or default_exchange
    eff_max_days = config.MAX_BACKFILL_DAYS if max_backfill_days is None else int(max_backfill_days)
    interval_ms = get_interval_ms(timeframe)
    now_naive = _utc_now_naive(now)
    forming_start, last_completed_start = compute_candle_boundaries(now_naive, timeframe)
    forming_ms = int(forming_start.replace(tzinfo=timezone.utc).timestamp() * 1000)

    db = sf()
    try:
        latest_ts = _get_latest_candle_timestamp(db, symbol, timeframe)
        if latest_ts is None:
            logger.warning(
                "%s: no existing candles in SQLite; run backfill_historical_data.py for full history",
                symbol,
            )
            _update_symbol_state(symbol, last_error=None)
            return 0

        gap_start = latest_ts + timedelta(milliseconds=interval_ms)
        if gap_start > last_completed_start:
            _update_symbol_state(
                symbol,
                last_sync_at=now_naive.isoformat(),
                last_error=None,
            )
            return 0

        cap_raw = now_naive - timedelta(days=eff_max_days)
        cap_forming, _ = compute_candle_boundaries(cap_raw, timeframe)
        since_dt = max(gap_start, cap_forming)
        since_ms = int(since_dt.replace(tzinfo=timezone.utc).timestamp() * 1000)

        total_saved = 0
        while since_ms < forming_ms:
            if stop_event is not None and stop_event.is_set():
                break

            candles = client.fetch_ohlcv(
                symbol,
                timeframe=timeframe,
                since=since_ms,
                limit=BACKFILL_BATCH_SIZE,
            )
            if not candles:
                break

            records = []
            for candle in candles:
                ts_ms = int(candle[0])
                if ts_ms >= forming_ms:
                    continue
                records.append({
                    "exchange": config.EXCHANGE_ID,
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "timestamp": datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc).replace(tzinfo=None),
                    "open": float(candle[1]),
                    "high": float(candle[2]),
                    "low": float(candle[3]),
                    "close": float(candle[4]),
                    "volume": float(candle[5]),
                })

            total_saved += _upsert_candles(db, records)

            last_ts_ms = int(candles[-1][0])
            next_since = last_ts_ms + interval_ms
            if next_since <= since_ms:
                break
            since_ms = next_since

            if since_ms < forming_ms and sleep_seconds > 0:
                if stop_event is not None:
                    if stop_event.wait(sleep_seconds):
                        break
                else:
                    time.sleep(sleep_seconds)

        _update_symbol_state(
            symbol,
            backfilled_candles=total_saved,
            last_sync_at=_utc_now_naive().isoformat(),
            last_error=None,
        )
        return total_saved

    except Exception as error:
        db.rollback()
        logger.warning("%s: gap backfill failed - %s", symbol, error)
        _update_symbol_state(symbol, last_error=str(error))
        return 0
    finally:
        db.close()


def backfill_gaps(
    *,
    session_factory: Callable[[], Session] | None = None,
    exchange_client=None,
    symbols: list[str] | None = None,
    timeframe: str = TIMEFRAME,
    max_backfill_days: int | None = None,
    now: datetime | None = None,
    sleep_seconds: float = BACKFILL_PAGE_SLEEP_SECONDS,
    stop_event: threading.Event | None = None,
) -> dict[str, int]:
    """Run startup gap backfill across all configured symbols."""
    active_symbols = symbols if symbols is not None else config.SYMBOLS
    results: dict[str, int] = {}
    for symbol in active_symbols:
        if stop_event is not None and stop_event.is_set():
            break
        results[symbol] = backfill_symbol_gap(
            symbol,
            session_factory=session_factory,
            exchange_client=exchange_client,
            timeframe=timeframe,
            max_backfill_days=max_backfill_days,
            now=now,
            sleep_seconds=sleep_seconds,
            stop_event=stop_event,
        )
    return results


def update_market_data(
    *,
    session_factory: Callable[[], Session] | None = None,
    fetcher=None,
    symbols: list[str] | None = None,
    timeframe: str = TIMEFRAME,
) -> dict[str, int]:
    """Fetch recent candles per symbol, exclude forming candle, and upsert completed rows."""
    sf = session_factory or database.SessionLocal
    fetch_fn = fetcher or fetch_historical_data
    active_symbols = symbols if symbols is not None else config.SYMBOLS
    saved_counts: dict[str, int] = {}

    db = sf()
    try:
        for symbol in active_symbols:
            try:
                df = fetch_fn(symbol, timeframe=timeframe, limit=FETCH_LIMIT)

                # Exclude the currently forming candle.
                df = df.iloc[:-1].copy()

                if df.empty:
                    saved_counts[symbol] = 0
                    continue

                records = [
                    {
                        "exchange": config.EXCHANGE_ID,
                        "symbol": symbol,
                        "timeframe": timeframe,
                        "timestamp": row["timestamp"].to_pydatetime().replace(tzinfo=None),
                        "open": float(row["open"]),
                        "high": float(row["high"]),
                        "low": float(row["low"]),
                        "close": float(row["close"]),
                        "volume": float(row["volume"]),
                    }
                    for _, row in df.iterrows()
                ]

                saved = _upsert_candles(db, records)
                saved_counts[symbol] = saved
                _update_symbol_state(
                    symbol,
                    last_new_candles=saved,
                    last_sync_at=_utc_now_naive().isoformat(),
                    last_error=None,
                )
            except Exception as error:
                db.rollback()
                logger.warning("%s: update failed - %s", symbol, error)
                saved_counts[symbol] = 0
                _update_symbol_state(symbol, last_error=str(error))
    finally:
        db.close()

    with _status_lock:
        _runtime_state["last_cycle_at"] = _utc_now_naive().isoformat()

    return saved_counts


def get_updater_status(
    *,
    db_session: Session | None = None,
    timeframe: str = TIMEFRAME,
    now: datetime | None = None,
) -> dict:
    """Return updater runtime state plus SQLite freshness/lag metrics per symbol."""
    interval_seconds = get_interval_ms(timeframe) // 1000
    _, last_completed_start = compute_candle_boundaries(now, timeframe)

    owns_session = db_session is None
    db = database.SessionLocal() if owns_session else db_session
    try:
        latest_map: dict[str, datetime] = dict(
            db.query(MarketCandle.symbol, func.max(MarketCandle.timestamp))
            .filter(
                MarketCandle.exchange == config.EXCHANGE_ID,
                MarketCandle.timeframe == timeframe,
            )
            .group_by(MarketCandle.symbol)
            .all()
        )
    finally:
        if owns_session:
            db.close()

    with _status_lock:
        running = bool(_runtime_state["running"])
        started_at = _runtime_state["started_at"]
        last_cycle_at = _runtime_state["last_cycle_at"]
        symbol_states = {k: dict(v) for k, v in _runtime_state["symbols"].items()}

    symbols_status: list[dict] = []
    for symbol in config.SYMBOLS:
        latest_ts = latest_map.get(symbol)
        if latest_ts is None:
            lag_candles = None
            empty_db = True
        else:
            delta_seconds = max(0.0, (last_completed_start - latest_ts).total_seconds())
            lag_candles = int(delta_seconds // interval_seconds)
            empty_db = False

        mem = symbol_states.get(symbol, {})
        symbols_status.append({
            "symbol": symbol,
            "latest_candle_ts": latest_ts.isoformat() if latest_ts else None,
            "lag_candles": lag_candles,
            "empty_db": empty_db,
            "backfilled_candles": mem.get("backfilled_candles", 0),
            "last_new_candles": mem.get("last_new_candles", 0),
            "last_sync_at": mem.get("last_sync_at"),
            "last_error": mem.get("last_error"),
        })

    return {
        "enabled": bool(config.ENABLE_UPDATER),
        "running": running,
        "timeframe": timeframe,
        "interval_seconds": config.UPDATER_INTERVAL_SECONDS,
        "max_backfill_days": config.MAX_BACKFILL_DAYS,
        "started_at": started_at,
        "last_cycle_at": last_cycle_at,
        "symbols": symbols_status,
    }


def _updater_loop(interval_seconds: int) -> None:
    try:
        backfill_gaps(stop_event=_stop_event)
        while not _stop_event.is_set():
            update_market_data()
            if _stop_event.wait(interval_seconds):
                break
    finally:
        with _status_lock:
            _runtime_state["running"] = False


def start_background_updater(interval_seconds: int | None = None) -> bool:
    """Start the single in-process daemon updater thread (idempotent)."""
    global _updater_thread
    with _status_lock:
        if _updater_thread is not None and _updater_thread.is_alive():
            return False
        _stop_event.clear()
        _runtime_state["running"] = True
        _runtime_state["started_at"] = _utc_now_naive().isoformat()
        eff_interval = config.UPDATER_INTERVAL_SECONDS if interval_seconds is None else int(interval_seconds)
        _updater_thread = threading.Thread(
            target=_updater_loop,
            args=(eff_interval,),
            name="quant-ai-market-updater",
            daemon=True,
        )
        _updater_thread.start()
        return True


def stop_background_updater(timeout: float = 5.0) -> None:
    """Signal the updater thread to stop cleanly and join within timeout."""
    global _updater_thread
    _stop_event.set()
    thread = _updater_thread
    if thread is not None and thread.is_alive():
        thread.join(timeout=timeout)
    with _status_lock:
        _runtime_state["running"] = False
        if _updater_thread is not None and not _updater_thread.is_alive():
            _updater_thread = None


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    print("QUANT AI Market Updater Started")
    print(f"Monitoring {len(config.SYMBOLS)} cryptocurrencies...")
    print(f"Check interval: {config.UPDATER_INTERVAL_SECONDS} seconds")

    backfill_gaps()
    while True:
        print("\nChecking market data...")
        counts = update_market_data()
        for sym, count in counts.items():
            print(f"{sym}: {count} new completed candles saved.")
        print(f"Next check in {config.UPDATER_INTERVAL_SECONDS} seconds.")
        time.sleep(config.UPDATER_INTERVAL_SECONDS)
