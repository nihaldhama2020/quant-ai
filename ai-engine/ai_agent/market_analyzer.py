"""Market data loading, resampling, quality checks, and technical analysis.

Reads completed 15m candles from SQLite strictly read-only and resamples to
completed 1h / 4h bars in memory without modifying market_candles.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy import asc
from sqlalchemy.orm import Session

import config
from database import MarketCandle
from indicators import calculate_indicators
from ai_agent.regime_detector import classify_current_regime

SUPPORTED_RESEARCH_TIMEFRAMES = ("15m", "1h", "4h")

_RESAMPLE_RULE = {
    "1h": "1h",
    "4h": "4h",
}

_TF_MINUTES = {
    "15m": 15,
    "1h": 60,
    "4h": 240,
}


def _safe_float(value: Any, digits: int = 4) -> float | None:
    try:
        num = float(value)
        if not math.isfinite(num):
            return None
        return round(num, digits)
    except (TypeError, ValueError):
        return None


def load_candles_df(
    db: Session,
    symbol: str,
    timeframe: str = "15m",
    limit: int | None = None,
) -> pd.DataFrame:
    """Load completed base candles from SQLite and optionally resample to 1h / 4h."""
    norm_symbol = symbol.strip().upper()
    norm_tf = timeframe.strip().lower()
    if norm_tf not in SUPPORTED_RESEARCH_TIMEFRAMES:
        raise ValueError(
            f"Unsupported research timeframe '{timeframe}'. Supported: {SUPPORTED_RESEARCH_TIMEFRAMES}"
        )

    base_tf = config.DEFAULT_TIMEFRAME
    rows = (
        db.query(MarketCandle)
        .filter(
            MarketCandle.exchange == config.EXCHANGE_ID,
            MarketCandle.symbol == norm_symbol,
            MarketCandle.timeframe == base_tf,
        )
        .order_by(asc(MarketCandle.timestamp))
        .all()
    )
    if not rows:
        return pd.DataFrame(columns=["timestamp", "open", "high", "low", "close", "volume"])

    df = pd.DataFrame(
        [
            {
                "timestamp": r.timestamp,
                "open": float(r.open),
                "high": float(r.high),
                "low": float(r.low),
                "close": float(r.close),
                "volume": float(r.volume),
            }
            for r in rows
        ]
    )

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    # Deduplicate strictly chronologically keeping first complete record
    df = df.drop_duplicates(subset=["timestamp"], keep="first").sort_values("timestamp").reset_index(drop=True)

    if norm_tf in _RESAMPLE_RULE:
        df = resample_completed_candles(df, norm_tf)

    if limit is not None and limit > 0 and len(df) > limit:
        df = df.iloc[-limit:].reset_index(drop=True)

    return df


def resample_completed_candles(df_15m: pd.DataFrame, target_tf: str) -> pd.DataFrame:
    """Resample 15m completed OHLCV candles into strictly complete higher-TF bars.

    Drops any partial trailing or interior bar that lacks the expected number of
    constituent 15m candles so zero incomplete-bar bias enters backtests.
    """
    if df_15m.empty or target_tf == "15m":
        return df_15m.copy()

    rule = _RESAMPLE_RULE.get(target_tf)
    if rule is None:
        raise ValueError(f"Unsupported resample target: {target_tf}")

    expected_count = _TF_MINUTES[target_tf] // _TF_MINUTES["15m"]
    work = df_15m.copy()
    work["timestamp"] = pd.to_datetime(work["timestamp"])
    work = work.set_index("timestamp").sort_index()

    agg = work.resample(rule, label="left", closed="left").agg(
        open=("open", "first"),
        high=("high", "max"),
        low=("low", "min"),
        close=("close", "last"),
        volume=("volume", "sum"),
        bar_count=("close", "count"),
    )
    agg = agg[agg["bar_count"] == expected_count].drop(columns=["bar_count"]).dropna()
    return agg.reset_index()


def assess_data_quality(df: pd.DataFrame, timeframe: str = "15m") -> dict[str, Any]:
    """Check candle count, duplicates, missing intervals, nulls, and date bounds."""
    if df is None or df.empty:
        return {
            "usable": False,
            "candle_count": 0,
            "duplicate_count": 0,
            "missing_intervals": 0,
            "null_values": 0,
            "data_start": None,
            "data_end": None,
            "issues": ["No candles available in SQLite"],
        }

    ts = pd.to_datetime(df["timestamp"])
    duplicate_count = int(ts.duplicated().sum())
    null_values = int(df[["open", "high", "low", "close", "volume"]].isna().sum().sum())

    expected_delta = pd.Timedelta(minutes=_TF_MINUTES.get(timeframe, 15))
    diffs = ts.sort_values().diff().dropna()
    missing_intervals = int((diffs > expected_delta).sum())

    issues = []
    if len(df) < config.MIN_REQUIRED_CANDLES:
        issues.append(f"Only {len(df)} candles available (< {config.MIN_REQUIRED_CANDLES} required)")
    if duplicate_count > 0:
        issues.append(f"{duplicate_count} duplicate timestamps detected")
    if null_values > 0:
        issues.append(f"{null_values} null OHLCV values detected")
    if missing_intervals > 0:
        issues.append(f"{missing_intervals} timestamp gap(s) detected")

    return {
        "usable": len(df) >= config.MIN_REQUIRED_CANDLES and null_values == 0,
        "candle_count": int(len(df)),
        "duplicate_count": duplicate_count,
        "missing_intervals": missing_intervals,
        "null_values": null_values,
        "data_start": ts.min().isoformat(),
        "data_end": ts.max().isoformat(),
        "issues": issues,
    }


def enrich_research_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """Extend core calculate_indicators() without altering indicators.py."""
    out = calculate_indicators(df)
    close = out["close"].astype(float)
    volume = out["volume"].astype(float)

    out["EMA_9"] = close.ewm(span=9, adjust=False).mean()
    out["EMA_100"] = close.ewm(span=100, adjust=False).mean()
    out["EMA_200"] = close.ewm(span=200, adjust=False).mean()

    out["EMA_20_SLOPE"] = out["EMA_20"].pct_change(5) * 100.0
    out["EMA_50_SLOPE"] = out["EMA_50"].pct_change(5) * 100.0
    out["MACD_HIST"] = out["MACD"] - out["MACD_SIGNAL"]

    # Bollinger Bands (20, 2)
    bb_mid = close.rolling(20, min_periods=20).mean()
    bb_std = close.rolling(20, min_periods=20).std(ddof=0)
    out["BB_MID"] = bb_mid
    out["BB_UPPER"] = bb_mid + 2.0 * bb_std
    out["BB_LOWER"] = bb_mid - 2.0 * bb_std
    out["BB_WIDTH_PCT"] = ((out["BB_UPPER"] - out["BB_LOWER"]) / bb_mid.replace(0, np.nan)) * 100.0

    # Momentum / ROC & Volatility
    out["ROC_12"] = close.pct_change(12) * 100.0
    out["ROC_24"] = close.pct_change(24) * 100.0
    returns = close.pct_change()
    out["REALIZED_VOL_20"] = returns.rolling(20, min_periods=20).std() * 100.0
    out["ATR_PCT"] = (out["ATR_14"] / close.replace(0, np.nan)) * 100.0

    # Volume z-score (20-bar)
    vol_mean = volume.rolling(20, min_periods=20).mean()
    vol_std = volume.rolling(20, min_periods=20).std(ddof=0).replace(0, np.nan)
    out["VOLUME_ZSCORE"] = (volume - vol_mean) / vol_std

    return out


def compute_objective_sr_levels(df: pd.DataFrame, lookback: int = 120) -> dict[str, list[float]]:
    """Identify objective rolling swing support/resistance levels from recent completed bars."""
    window = df.iloc[-lookback:] if len(df) > lookback else df
    if len(window) < 15:
        return {"support": [], "resistance": []}

    lows = window["low"].astype(float).values
    highs = window["high"].astype(float).values
    order = 3

    supports: list[float] = []
    resistances: list[float] = []
    for i in range(order, len(window) - order):
        if lows[i] == np.min(lows[i - order : i + order + 1]):
            supports.append(float(lows[i]))
        if highs[i] == np.max(highs[i - order : i + order + 1]):
            resistances.append(float(highs[i]))

    def _cluster(levels: list[float], tol: float = 0.004) -> list[float]:
        if not levels:
            return []
        levels = sorted(levels)
        clusters: list[list[float]] = [[levels[0]]]
        for lvl in levels[1:]:
            if abs(lvl - clusters[-1][-1]) / max(clusters[-1][-1], 1e-9) <= tol:
                clusters[-1].append(lvl)
            else:
                clusters.append([lvl])
        # Return up to 3 strongest/most recent clusters averaged
        clusters.sort(key=len, reverse=True)
        return sorted([round(float(np.mean(c)), 4) for c in clusters[:3]])

    last_close = float(window["close"].iloc[-1])
    sup = [lvl for lvl in _cluster(supports) if lvl <= last_close * 1.002]
    res = [lvl for lvl in _cluster(resistances) if lvl >= last_close * 0.998]
    return {"support": sup[-3:], "resistance": res[:3]}


def analyze_symbol_market(
    db: Session,
    symbol: str,
    timeframe: str = "15m",
) -> dict[str, Any]:
    """Produce a comprehensive, deterministic market analysis for one symbol."""
    norm_symbol = symbol.strip().upper()
    df = load_candles_df(db, norm_symbol, timeframe=timeframe)
    quality = assess_data_quality(df, timeframe=timeframe)

    if not quality["usable"]:
        return {
            "symbol": norm_symbol,
            "timeframe": timeframe,
            "data_quality": quality,
            "regime": classify_current_regime(df),
            "indicators": {},
            "support_resistance": {"support": [], "resistance": []},
            "summary": f"Insufficient usable data for {norm_symbol} ({timeframe}).",
        }

    enriched = enrich_research_indicators(df)
    last = enriched.iloc[-1]
    regime = classify_current_regime(enriched)
    sr = compute_objective_sr_levels(enriched)

    close = _safe_float(last["close"], 4)
    ema20 = _safe_float(last["EMA_20"], 4)
    ema50 = _safe_float(last["EMA_50"], 4)
    ema100 = _safe_float(last["EMA_100"], 4)
    rsi = _safe_float(last["RSI_14"], 2)
    macd = _safe_float(last["MACD"], 4)
    macd_sig = _safe_float(last["MACD_SIGNAL"], 4)
    macd_hist = _safe_float(last["MACD_HIST"], 4)
    atr = _safe_float(last["ATR_14"], 4)
    atr_pct = _safe_float(last["ATR_PCT"], 3)
    roc_12 = _safe_float(last["ROC_12"], 3)
    roc_24 = _safe_float(last["ROC_24"], 3)
    rvol = _safe_float(last["REALIZED_VOL_20"], 3)
    bb_width = _safe_float(last["BB_WIDTH_PCT"], 3)
    vol_z = _safe_float(last["VOLUME_ZSCORE"], 2)
    ema20_slope = _safe_float(last["EMA_20_SLOPE"], 3)

    ema_relation = "neutral"
    if ema20 is not None and ema50 is not None:
        if ema20 > ema50:
            ema_relation = "EMA_20 above EMA_50 (bullish alignment)"
        elif ema20 < ema50:
            ema_relation = "EMA_20 below EMA_50 (bearish alignment)"
        else:
            ema_relation = "EMA_20 equal to EMA_50 (flat)"

    summary = (
        f"{norm_symbol} ({timeframe}) last completed close is {close}. "
        f"{ema_relation} with 5-bar EMA 20 slope {ema20_slope}%. "
        f"RSI(14)={rsi}, MACD hist={macd_hist}, ATR%={atr_pct}%, 12-bar ROC={roc_12}%. "
        f"Regime: {regime['primary_regime']} / {regime['volatility_regime']}."
    )

    return {
        "symbol": norm_symbol,
        "timeframe": timeframe,
        "candle_timestamp": pd.to_datetime(last["timestamp"]).isoformat(),
        "data_quality": quality,
        "regime": regime,
        "indicators": {
            "close": close,
            "ema_9": _safe_float(last["EMA_9"], 4),
            "ema_20": ema20,
            "ema_50": ema50,
            "ema_100": ema100,
            "ema_20_slope_pct": ema20_slope,
            "ema_50_slope_pct": _safe_float(last["EMA_50_SLOPE"], 3),
            "ema_relation": ema_relation,
            "rsi_14": rsi,
            "macd": macd,
            "macd_signal": macd_sig,
            "macd_histogram": macd_hist,
            "atr_14": atr,
            "atr_pct": atr_pct,
            "realized_vol_20_pct": rvol,
            "bb_width_pct": bb_width,
            "roc_12_pct": roc_12,
            "roc_24_pct": roc_24,
            "volume_zscore": vol_z,
        },
        "support_resistance": sr,
        "summary": summary,
    }


def compute_correlation_matrix(
    db: Session,
    symbols: list[str] | None = None,
    timeframe: str = "1h",
    lookback: int = 500,
) -> dict[str, Any]:
    """Compute cross-symbol log-return correlation matrix on completed candles."""
    target_symbols = symbols or list(config.SYMBOLS)
    series_map: dict[str, pd.Series] = {}

    for sym in target_symbols:
        df = load_candles_df(db, sym, timeframe=timeframe, limit=lookback)
        if len(df) < 30:
            continue
        s = df.set_index(pd.to_datetime(df["timestamp"]))["close"].astype(float)
        rets = np.log(s / s.shift(1)).dropna()
        series_map[sym] = rets

    if len(series_map) < 2:
        return {"timeframe": timeframe, "observations": 0, "matrix": {}}

    aligned = pd.DataFrame(series_map).dropna()
    if len(aligned) < 10:
        return {"timeframe": timeframe, "observations": len(aligned), "matrix": {}}

    corr = aligned.corr()
    matrix = {
        row: {col: round(float(corr.loc[row, col]), 4) for col in corr.columns}
        for row in corr.index
    }
    return {
        "timeframe": timeframe,
        "observations": int(len(aligned)),
        "matrix": matrix,
    }
