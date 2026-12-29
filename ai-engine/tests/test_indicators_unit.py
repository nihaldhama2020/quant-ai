"""Offline unit tests for technical indicators."""

import numpy as np
import pandas as pd

from indicators import calculate_indicators


def _make_ohlcv(closes):
    timestamps = pd.date_range("2026-10-01", periods=len(closes), freq="15min")
    closes = np.asarray(closes, dtype=float)
    return pd.DataFrame({
        "timestamp": timestamps,
        "open": closes - 0.5,
        "high": closes + 1.0,
        "low": closes - 1.0,
        "close": closes,
        "volume": np.full(len(closes), 100.0),
    })


def test_calculate_indicators_adds_columns_without_mutating_input():
    df = _make_ohlcv(np.linspace(100.0, 140.0, 80))
    original_cols = list(df.columns)

    result = calculate_indicators(df)

    assert list(df.columns) == original_cols
    for col in ["EMA_20", "EMA_50", "RSI_14", "MACD", "MACD_SIGNAL", "ATR_14"]:
        assert col in result.columns
    assert not result.iloc[-1][["EMA_20", "EMA_50", "RSI_14", "MACD", "MACD_SIGNAL", "ATR_14"]].isna().any()


def test_rsi_zero_loss_uptrend_returns_100_not_nan():
    # Strictly increasing closes -> avg_loss == 0, avg_gain > 0
    df = _make_ohlcv(np.linspace(100.0, 180.0, 60))
    result = calculate_indicators(df)

    assert result.iloc[12]["RSI_14"] != result.iloc[12]["RSI_14"]  # NaN during warmup
    assert result.iloc[-1]["RSI_14"] == 100.0


def test_rsi_flat_prices_returns_50_not_nan():
    # Completely flat closes -> avg_loss == 0, avg_gain == 0
    df = _make_ohlcv(np.full(60, 100.0))
    result = calculate_indicators(df)

    assert result.iloc[-1]["RSI_14"] == 50.0
