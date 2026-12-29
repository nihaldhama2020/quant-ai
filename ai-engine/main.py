from contextlib import asynccontextmanager
import logging
import threading
import time

import ccxt
import pandas as pd
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import desc
from sqlalchemy.orm import Session

import config
import database
import market_updater
from config import (
    CORS_ORIGINS,
    DEFAULT_TIMEFRAME,
    EXCHANGE_ID,
    INDICATOR_LOOKBACK_CANDLES,
    MIN_REQUIRED_CANDLES,
    SYMBOLS,
    TICKER_CACHE_TTL_SECONDS,
)
from database import MarketCandle, SessionLocal
from indicators import calculate_indicators
from paper_router import get_db, router as paper_router
from ai_agent.agent_router import router as agent_router
from realtime.realtime_router import router as realtime_router
from realtime import ws_collector
from signals import generate_signal

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI):
    # Ensure additive tables exist when server boots; updater stays opt-in.
    database.initialize_database()
    if config.ENABLE_UPDATER:
        market_updater.start_background_updater()
    if ws_collector.is_realtime_enabled():
        def _rest_tickers(_symbols):
            return get_multiple_markets()
        ws_collector.start_global_collector(
            symbols=SYMBOLS,
            timeframe=DEFAULT_TIMEFRAME,
            rest_fallback_fn=_rest_tickers,
        )
    try:
        yield
    finally:
        ws_collector.stop_global_collector()
        market_updater.stop_background_updater()


app = FastAPI(
    title="QUANT AI",
    description="Private Cryptocurrency Quantitative Intelligence Platform (Paper Trading Only)",
    version="0.4.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(paper_router)
app.include_router(agent_router)
app.include_router(realtime_router)

# Public market data client only — no API keys or private trading endpoints.
exchange = ccxt.binance({
    "enableRateLimit": True,
    "timeout": 10000,
})

_ticker_cache_lock = threading.Lock()
_ticker_cache: dict[str, tuple[float, dict]] = {}


def _get_cached_ticker(key: str):
    if TICKER_CACHE_TTL_SECONDS <= 0:
        return None
    now = time.monotonic()
    with _ticker_cache_lock:
        entry = _ticker_cache.get(key)
        if entry and (now - entry[0]) < TICKER_CACHE_TTL_SECONDS:
            return entry[1]
    return None


def _set_cached_ticker(key: str, value: dict):
    if TICKER_CACHE_TTL_SECONDS <= 0:
        return
    with _ticker_cache_lock:
        _ticker_cache[key] = (time.monotonic(), value)


def _load_recent_candles(db, symbol: str, timeframe: str, limit: int):
    candles = (
        db.query(MarketCandle)
        .filter(
            MarketCandle.symbol == symbol.upper(),
            MarketCandle.timeframe == timeframe,
            MarketCandle.exchange == EXCHANGE_ID,
        )
        .order_by(desc(MarketCandle.timestamp))
        .limit(limit)
        .all()
    )
    candles.reverse()
    return candles


def _candles_to_df(candles) -> pd.DataFrame:
    return pd.DataFrame([
        {
            "timestamp": candle.timestamp,
            "open": candle.open,
            "high": candle.high,
            "low": candle.low,
            "close": candle.close,
            "volume": candle.volume,
        }
        for candle in candles
    ])


@app.get("/")
def root():
    return {
        "project": "QUANT AI",
        "message": "AI Engine is running",
        "mode": "paper-trading",
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "service": "quant-ai-engine",
        "mode": "paper-trading",
    }


@app.get("/updater/status")
def updater_status(
    timeframe: str = Query(default=DEFAULT_TIMEFRAME),
    db: Session = Depends(get_db),
):
    if timeframe not in market_updater.TIMEFRAME_SECONDS:
        raise HTTPException(status_code=400, detail=f"Unsupported timeframe: {timeframe}")
    return market_updater.get_updater_status(db_session=db, timeframe=timeframe)


@app.get("/market/{symbol:path}")
def get_market(symbol: str):
    normalized = symbol.upper()
    cache_key = f"ticker:{normalized}"
    cached = _get_cached_ticker(cache_key)
    if cached is not None:
        return cached

    try:
        ticker = exchange.fetch_ticker(normalized)
        payload = {
            "symbol": normalized,
            "last_price": ticker["last"],
            "change_percent": ticker["percentage"],
            "high_24h": ticker["high"],
            "low_24h": ticker["low"],
            "volume_24h": ticker["quoteVolume"],
        }
        _set_cached_ticker(cache_key, payload)
        return payload

    except Exception as error:
        logger.warning("Failed to fetch ticker for %s: %s", normalized, error)
        raise HTTPException(
            status_code=502,
            detail="Market data unavailable from exchange",
        )


@app.get("/markets")
def get_multiple_markets():
    cache_key = "tickers:all"
    cached = _get_cached_ticker(cache_key)
    if cached is not None:
        return cached

    try:
        tickers = exchange.fetch_tickers(SYMBOLS)
        result = {}
        for symbol in SYMBOLS:
            ticker = tickers.get(symbol)
            if ticker is None:
                continue
            result[symbol] = {
                "last_price": ticker["last"],
                "change_percent": ticker["percentage"],
                "high_24h": ticker["high"],
                "low_24h": ticker["low"],
                "volume_24h": ticker["quoteVolume"],
            }
        _set_cached_ticker(cache_key, result)
        return result

    except Exception as error:
        logger.warning("Failed to fetch multiple tickers: %s", error)
        raise HTTPException(
            status_code=502,
            detail="Market data unavailable from exchange",
        )


@app.get("/historical/{symbol:path}")
def get_historical_data(
    symbol: str,
    timeframe: str = Query(default=DEFAULT_TIMEFRAME),
    limit: int = Query(default=100, ge=1, le=500),
):
    db = SessionLocal()
    try:
        candles = _load_recent_candles(db, symbol, timeframe, limit)
        return {
            "symbol": symbol.upper(),
            "timeframe": timeframe,
            "total": len(candles),
            "candles": [
                {
                    "timestamp": candle.timestamp.isoformat(),
                    "open": candle.open,
                    "high": candle.high,
                    "low": candle.low,
                    "close": candle.close,
                    "volume": candle.volume,
                }
                for candle in candles
            ],
        }
    finally:
        db.close()


@app.get("/indicators/{symbol:path}")
def get_indicators(
    symbol: str,
    timeframe: str = Query(default=DEFAULT_TIMEFRAME),
):
    db = SessionLocal()
    try:
        candles = _load_recent_candles(
            db, symbol, timeframe, INDICATOR_LOOKBACK_CANDLES
        )
        if len(candles) < MIN_REQUIRED_CANDLES:
            raise HTTPException(
                status_code=400,
                detail=f"At least {MIN_REQUIRED_CANDLES} candles are required",
            )

        df = _candles_to_df(candles)
        result = calculate_indicators(df)

        # Database stores completed candles only, so iloc[-1] is the latest completed candle.
        latest = result.iloc[-1]

        return {
            "symbol": symbol.upper(),
            "timeframe": timeframe,
            "candle_timestamp": latest["timestamp"].isoformat(),
            "price": round(float(latest["close"]), 4),
            "ema_20": round(float(latest["EMA_20"]), 4),
            "ema_50": round(float(latest["EMA_50"]), 4),
            "rsi_14": round(float(latest["RSI_14"]), 2),
            "macd": round(float(latest["MACD"]), 4),
            "macd_signal": round(float(latest["MACD_SIGNAL"]), 4),
            "atr_14": round(float(latest["ATR_14"]), 4),
        }
    finally:
        db.close()


@app.get("/signals/{symbol:path}")
def get_trading_signal(
    symbol: str,
    timeframe: str = Query(default=DEFAULT_TIMEFRAME),
):
    db = SessionLocal()
    try:
        candles = _load_recent_candles(
            db, symbol, timeframe, INDICATOR_LOOKBACK_CANDLES
        )
        if len(candles) < MIN_REQUIRED_CANDLES:
            raise HTTPException(
                status_code=400,
                detail=f"At least {MIN_REQUIRED_CANDLES} candles are required",
            )

        df = calculate_indicators(_candles_to_df(candles))
        signal_result = generate_signal(df, latest_is_completed=True)

        return {
            "symbol": symbol.upper(),
            "timeframe": timeframe,
            **signal_result,
        }
    finally:
        db.close()


@app.get("/scan-signals")
def scan_signals(
    timeframe: str = Query(default=DEFAULT_TIMEFRAME),
):
    db = SessionLocal()
    results = []
    try:
        for symbol in SYMBOLS:
            candles = _load_recent_candles(
                db, symbol, timeframe, INDICATOR_LOOKBACK_CANDLES
            )
            if len(candles) < MIN_REQUIRED_CANDLES:
                results.append({
                    "symbol": symbol,
                    "signal": "INSUFFICIENT_DATA",
                    "reason": "Not enough saved candles",
                })
                continue

            df = calculate_indicators(_candles_to_df(candles))
            signal_result = generate_signal(df, latest_is_completed=True)
            results.append({
                "symbol": symbol,
                **signal_result,
            })

        return {
            "timeframe": timeframe,
            "total_coins": len(SYMBOLS),
            "results": results,
        }
    finally:
        db.close()
