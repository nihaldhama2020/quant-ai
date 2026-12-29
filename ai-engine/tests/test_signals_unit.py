"""Offline unit tests for live vs historical candle timing in signals.py."""

import numpy as np
import pandas as pd

import backtest
from indicators import calculate_indicators
from signals import generate_signal


def _make_indicator_df(rows=100):
    timestamps = pd.date_range("2026-10-01", periods=rows, freq="15min")
    closes = np.linspace(100.0, 130.0, rows) + np.sin(np.arange(rows) / 3.0) * 2.0
    df = pd.DataFrame({
        "timestamp": timestamps,
        "open": closes - 0.2,
        "high": closes + 1.0,
        "low": closes - 1.0,
        "close": closes,
        "volume": np.full(rows, 50.0),
    })
    return calculate_indicators(df)


def test_insufficient_data_returns_guard_response():
    df = _make_indicator_df(40)
    assert generate_signal(df)["signal"] == "INSUFFICIENT_DATA"
    assert generate_signal(df, latest_is_completed=True)["signal"] == "INSUFFICIENT_DATA"


def test_default_excludes_forming_candle_while_completed_mode_uses_last_row():
    df = _make_indicator_df(80)

    raw_sig = generate_signal(df)
    db_sig = generate_signal(df, latest_is_completed=True)

    assert raw_sig["candle_timestamp"] == df.iloc[-2]["timestamp"].isoformat()
    assert db_sig["candle_timestamp"] == df.iloc[-1]["timestamp"].isoformat()
    assert raw_sig["candle_timestamp"] != db_sig["candle_timestamp"]


def test_signal_conditions_match_existing_rsi65_strategy():
    df = _make_indicator_df(80)

    # Force LONG condition on iloc[-1]
    df.loc[df.index[-1], ["EMA_20", "EMA_50", "MACD", "MACD_SIGNAL", "RSI_14"]] = [
        120.0, 110.0, 2.0, 1.0, 67.0
    ]
    assert generate_signal(df, latest_is_completed=True)["signal"] == "LONG"

    # RSI below 65 must remain NEUTRAL (strategy unchanged)
    df.loc[df.index[-1], "RSI_14"] = 64.9
    assert generate_signal(df, latest_is_completed=True)["signal"] == "NEUTRAL"

    # Force SHORT condition on iloc[-1]
    df.loc[df.index[-1], ["EMA_20", "EMA_50", "MACD", "MACD_SIGNAL", "RSI_14"]] = [
        110.0, 120.0, -2.0, -1.0, 40.0
    ]
    assert generate_signal(df, latest_is_completed=True)["signal"] == "SHORT"


def test_backtest_window_slice_matches_full_prefix_copy():
    df = _make_indicator_df(120)

    for i in range(60, len(df) - 1):
        old_sig = generate_signal(df.iloc[:i + 2].copy())
        new_sig = generate_signal(df.iloc[i - 59:i + 2])
        assert new_sig == old_sig
        assert new_sig["candle_timestamp"] == df.iloc[i]["timestamp"].isoformat()


def test_backtest_runs_on_synthetic_candles_without_db():
    df = _make_indicator_df(120)[["timestamp", "open", "high", "low", "close", "volume"]].copy()
    result = backtest.run_backtest(df)

    assert "error" not in result
    assert result["initial_capital"] == backtest.INITIAL_CAPITAL
    assert "final_capital" in result
    assert isinstance(result["trades"], list)
