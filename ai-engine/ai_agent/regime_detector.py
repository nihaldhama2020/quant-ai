"""Explainable, lightweight market regime classifier (CPU-only).

Classifies completed candle series into:
- Trend regime: BULLISH_TREND, BEARISH_TREND, SIDEWAYS
- Volatility regime: HIGH_VOLATILITY, LOW_VOLATILITY, NORMAL_VOLATILITY
- Primary combined label using transparent threshold rules.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd


def compute_regime_series(df: pd.DataFrame) -> pd.DataFrame:
    """Attach explainable causal regime columns to an OHLCV DataFrame.

    Uses only current and past bars (zero look-ahead bias).
    """
    out = df.copy()
    close = out["close"].astype(float)
    high = out["high"].astype(float)
    low = out["low"].astype(float)

    if "EMA_20" not in out.columns:
        out["EMA_20"] = close.ewm(span=20, adjust=False).mean()
    if "EMA_50" not in out.columns:
        out["EMA_50"] = close.ewm(span=50, adjust=False).mean()
    if "ATR_14" not in out.columns:
        prev_close = close.shift(1)
        tr = pd.concat(
            [high - low, (high - prev_close).abs(), (low - prev_close).abs()],
            axis=1,
        ).max(axis=1)
        out["ATR_14"] = tr.ewm(alpha=1 / 14, adjust=False, min_periods=14).mean()

    ema_spread_pct = ((out["EMA_20"] - out["EMA_50"]) / out["EMA_50"].replace(0, np.nan)) * 100.0
    ema20_slope_pct = out["EMA_20"].pct_change(5) * 100.0
    atr_pct = (out["ATR_14"] / close.replace(0, np.nan)) * 100.0

    # Causal rolling percentile rank of ATR% over 120 bars (min 30)
    atr_med = atr_pct.rolling(120, min_periods=30).median()
    atr_q75 = atr_pct.rolling(120, min_periods=30).quantile(0.75)
    atr_q25 = atr_pct.rolling(120, min_periods=30).quantile(0.25)

    # Kaufman Efficiency Ratio (20-bar) — measures trendiness vs chop (0..1)
    net_change = (close - close.shift(20)).abs()
    path_length = close.diff().abs().rolling(20, min_periods=20).sum()
    efficiency_ratio = net_change / path_length.replace(0, np.nan)

    trend_regime = pd.Series("SIDEWAYS", index=out.index)
    bull_mask = (ema_spread_pct > 0.15) & (ema20_slope_pct > 0.0) & (efficiency_ratio >= 0.22)
    bear_mask = (ema_spread_pct < -0.15) & (ema20_slope_pct < 0.0) & (efficiency_ratio >= 0.22)
    trend_regime = trend_regime.where(~bull_mask, "BULLISH_TREND")
    trend_regime = trend_regime.where(~bear_mask, "BEARISH_TREND")

    vol_regime = pd.Series("NORMAL_VOLATILITY", index=out.index)
    high_vol_mask = (atr_pct >= atr_q75) & (atr_pct > atr_med * 1.15)
    low_vol_mask = (atr_pct <= atr_q25) & (atr_pct < atr_med * 0.85)
    vol_regime = vol_regime.where(~high_vol_mask, "HIGH_VOLATILITY")
    vol_regime = vol_regime.where(~low_vol_mask, "LOW_VOLATILITY")

    out["ema_spread_pct"] = ema_spread_pct
    out["ema20_slope_pct"] = ema20_slope_pct
    out["atr_pct"] = atr_pct
    out["efficiency_ratio"] = efficiency_ratio
    out["trend_regime"] = trend_regime
    out["volatility_regime"] = vol_regime
    return out


def _safe_float(value: Any, digits: int = 4) -> float | None:
    try:
        num = float(value)
        if not math.isfinite(num):
            return None
        return round(num, digits)
    except (TypeError, ValueError):
        return None


def classify_current_regime(df: pd.DataFrame) -> dict[str, Any]:
    """Classify the latest completed bar's market regime with explainable metrics."""
    if df is None or len(df) < 60:
        return {
            "primary_regime": "INSUFFICIENT_DATA",
            "trend_regime": "INSUFFICIENT_DATA",
            "volatility_regime": "INSUFFICIENT_DATA",
            "labels": [],
            "metrics": {},
            "explanation": "At least 60 completed candles are required to classify market regime.",
        }

    reg_df = compute_regime_series(df)
    last = reg_df.iloc[-1]

    trend = str(last["trend_regime"])
    vol = str(last["volatility_regime"])
    ema_spread = _safe_float(last["ema_spread_pct"], 3)
    slope = _safe_float(last["ema20_slope_pct"], 3)
    atr_pct = _safe_float(last["atr_pct"], 3)
    eff = _safe_float(last["efficiency_ratio"], 3)

    labels = [trend]
    if vol in ("HIGH_VOLATILITY", "LOW_VOLATILITY"):
        labels.append(vol)

    # Historical regime distribution over available window
    trend_counts = reg_df["trend_regime"].iloc[50:].value_counts(normalize=True).to_dict()
    vol_counts = reg_df["volatility_regime"].iloc[50:].value_counts(normalize=True).to_dict()

    explanation_parts = []
    if trend == "BULLISH_TREND":
        explanation_parts.append(
            f"Bullish trend detected: EMA 20 is {ema_spread}% above EMA 50 with positive 5-bar slope ({slope}%) and efficiency ratio {eff}."
        )
    elif trend == "BEARISH_TREND":
        explanation_parts.append(
            f"Bearish trend detected: EMA 20 is {abs(ema_spread or 0):.3f}% below EMA 50 with negative 5-bar slope ({slope}%) and efficiency ratio {eff}."
        )
    else:
        explanation_parts.append(
            f"Sideways/choppy regime: EMA spread ({ema_spread}%), slope ({slope}%), and efficiency ratio ({eff}) do not confirm a directional trend."
        )

    if vol == "HIGH_VOLATILITY":
        explanation_parts.append(f"ATR is elevated at {atr_pct}% of price (upper quartile vs recent 120 bars).")
    elif vol == "LOW_VOLATILITY":
        explanation_parts.append(f"ATR is compressed at {atr_pct}% of price (lower quartile vs recent 120 bars).")
    else:
        explanation_parts.append(f"Volatility is within normal recent range (ATR {atr_pct}% of price).")

    return {
        "primary_regime": trend,
        "trend_regime": trend,
        "volatility_regime": vol,
        "labels": labels,
        "metrics": {
            "ema_spread_pct": ema_spread,
            "ema20_slope_pct": slope,
            "atr_pct": atr_pct,
            "efficiency_ratio": eff,
        },
        "distribution": {
            "trend": {k: round(float(v) * 100.0, 2) for k, v in trend_counts.items()},
            "volatility": {k: round(float(v) * 100.0, 2) for k, v in vol_counts.items()},
        },
        "explanation": " ".join(explanation_parts),
    }
