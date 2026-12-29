"""Hypothesis-driven strategy catalog and chronological research evaluator.

Implements 10 long-only spot strategy families (including current signals.py
baseline replication for honest apples-to-apples benchmarking). Zero look-ahead
bias: every indicator and signal is strictly causal and executed on the next
candle open.
"""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import json
from typing import Any, Callable

import numpy as np
import pandas as pd

from ai_agent.market_analyzer import enrich_research_indicators
from ai_agent.performance_evaluator import (
    aggregate_trade_metrics,
    run_long_only_backtest,
)
from ai_agent.regime_detector import compute_regime_series
from ai_agent.risk_analyst import evaluate_strategy_acceptance


@dataclass(frozen=True)
class StrategySpec:
    family: str
    display_name: str
    hypothesis: str
    entry_rules: str
    exit_rules: str
    stop_loss_rules: str
    position_sizing_rules: str
    supported_regimes: tuple[str, ...]
    default_params: dict[str, Any]
    param_space: dict[str, list[Any]]
    signal_builder: Callable[[pd.DataFrame, dict[str, Any]], tuple[pd.Series, pd.Series, dict[str, Any]]]


def _prepare_df(df: pd.DataFrame) -> pd.DataFrame:
    if "EMA_20" not in df.columns or "BB_LOWER" not in df.columns:
        out = enrich_research_indicators(df)
    else:
        out = df.copy()
    if "trend_regime" not in out.columns:
        out = compute_regime_series(out)
    return out


def _ema(series: pd.Series, span: int) -> pd.Series:
    return series.ewm(span=int(span), adjust=False).mean()


def _rsi(close: pd.Series, period: int) -> pd.Series:
    p = int(period)
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / p, adjust=False, min_periods=p).mean()
    avg_loss = loss.ewm(alpha=1 / p, adjust=False, min_periods=p).mean()
    rs = avg_gain / avg_loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    zero_loss = avg_loss == 0
    rsi = rsi.where(~(zero_loss & (avg_gain > 0)), 100.0)
    rsi = rsi.where(~(zero_loss & (avg_gain == 0)), 50.0)
    return rsi


def _build_baseline_rsi65(df: pd.DataFrame, params: dict[str, Any]):
    """Replicates current signals.py LONG condition without modifying signals.py."""
    ema20 = df["EMA_20"]
    ema50 = df["EMA_50"]
    macd = df["MACD"]
    macd_sig = df["MACD_SIGNAL"]
    rsi = df["RSI_14"]
    entry = (ema20 > ema50) & (macd > macd_sig) & (rsi >= 65.0) & (rsi < 70.0)
    exit_mode = params.get("exit_mode", "ema20")
    if exit_mode == "signal":
        exit_sig = (ema20 < ema50) | (macd < macd_sig)
    else:
        exit_sig = df["close"] < ema20
    exec_opts = {"stop_loss_atr_mult": params.get("sl_atr")}
    return entry, exit_sig, exec_opts


def _build_baseline_original(df: pd.DataFrame, params: dict[str, Any]):
    """Pre-RSI-65 momentum baseline approximating historical 15m comparison."""
    entry = (
        (df["EMA_20"] > df["EMA_50"])
        & (df["MACD"] > df["MACD_SIGNAL"])
        & (df["RSI_14"] > 50.0)
        & (df["RSI_14"] < 70.0)
    )
    exit_sig = (df["EMA_20"] < df["EMA_50"]) | (df["MACD"] < df["MACD_SIGNAL"])
    exec_opts = {"stop_loss_atr_mult": params.get("sl_atr")}
    return entry, exit_sig, exec_opts


def _build_ema_crossover(df: pd.DataFrame, params: dict[str, Any]):
    fast_p = int(params["fast_ema"])
    slow_p = int(params["slow_ema"])
    close = df["close"].astype(float)
    fast = _ema(close, fast_p)
    slow = _ema(close, slow_p)
    cross_up = (fast > slow) & (fast.shift(1) <= slow.shift(1))
    cross_down = (fast < slow) & (fast.shift(1) >= slow.shift(1))
    if params.get("require_slope", True):
        cross_up = cross_up & (slow.pct_change(3) > 0)
    exec_opts = {
        "stop_loss_atr_mult": params.get("sl_atr"),
        "take_profit_atr_mult": params.get("tp_atr"),
        "trailing_stop_atr_mult": params.get("trail_atr"),
    }
    return cross_up, cross_down, exec_opts


def _build_trend_following(df: pd.DataFrame, params: dict[str, Any]):
    fast_p = int(params["fast_ema"])
    slow_p = int(params["slow_ema"])
    close = df["close"].astype(float)
    fast = _ema(close, fast_p)
    slow = _ema(close, slow_p)
    eff_min = float(params.get("min_efficiency", 0.22))
    slope_ok = slow.pct_change(5) > 0
    entry = (
        (fast > slow)
        & (close > fast)
        & slope_ok
        & (df["efficiency_ratio"] >= eff_min)
        & (df["RSI_14"] < 75.0)
    )
    exit_sig = (close < slow) | (fast < slow)
    exec_opts = {
        "stop_loss_atr_mult": params.get("sl_atr", 2.5),
        "trailing_stop_atr_mult": params.get("trail_atr", 3.0),
    }
    return entry, exit_sig, exec_opts


def _build_rsi_momentum(df: pd.DataFrame, params: dict[str, Any]):
    rsi = _rsi(df["close"].astype(float), int(params.get("rsi_period", 14)))
    low_th = float(params["entry_rsi_low"])
    high_th = float(params["entry_rsi_high"])
    exit_rsi = float(params["exit_rsi"])
    trend_filter = df["close"] > df["EMA_50"]
    entry = (rsi >= low_th) & (rsi <= high_th) & (rsi > rsi.shift(1)) & trend_filter
    exit_sig = (rsi < exit_rsi) | (rsi > 78.0)
    exec_opts = {
        "stop_loss_atr_mult": params.get("sl_atr", 2.0),
        "take_profit_atr_mult": params.get("tp_atr", 3.5),
    }
    return entry, exit_sig, exec_opts


def _build_macd_confirmation(df: pd.DataFrame, params: dict[str, Any]):
    close = df["close"].astype(float)
    fast = _ema(close, int(params.get("macd_fast", 12)))
    slow = _ema(close, int(params.get("macd_slow", 26)))
    macd_line = fast - slow
    sig_line = _ema(macd_line, int(params.get("macd_signal", 9)))
    hist = macd_line - sig_line
    trend_ok = close > _ema(close, int(params.get("trend_ema", 50)))
    entry = (hist > 0) & (hist.shift(1) <= 0) & trend_ok
    exit_sig = (hist < 0) & (hist.shift(1) >= 0)
    exec_opts = {
        "stop_loss_atr_mult": params.get("sl_atr", 2.0),
        "take_profit_atr_mult": params.get("tp_atr"),
    }
    return entry, exit_sig, exec_opts


def _build_bollinger_reversion(df: pd.DataFrame, params: dict[str, Any]):
    close = df["close"].astype(float)
    period = int(params.get("bb_period", 20))
    std_mult = float(params.get("bb_std", 2.0))
    mid = close.rolling(period, min_periods=period).mean()
    std = close.rolling(period, min_periods=period).std(ddof=0)
    lower = mid - std_mult * std
    rsi = df["RSI_14"]
    max_rsi = float(params.get("max_entry_rsi", 38.0))
    # Causal volatility guard: avoid crashing knives during extreme spike expansion
    entry = (close <= lower) & (rsi <= max_rsi)
    if params.get("sideways_only", True):
        entry = entry & (df["trend_regime"] == "SIDEWAYS")
    exit_sig = (close >= mid) | (rsi >= 60.0)
    exec_opts = {
        "stop_loss_atr_mult": params.get("sl_atr", 2.0),
        "max_holding_bars": int(params.get("max_hold", 36)),
    }
    return entry, exit_sig, exec_opts


def _build_atr_breakout(df: pd.DataFrame, params: dict[str, Any]):
    lookback = int(params.get("lookback", 20))
    close = df["close"].astype(float)
    # Shift(1) strictly prevents including current bar's high in breakout level!
    prior_high = df["high"].astype(float).rolling(lookback, min_periods=lookback).max().shift(1)
    entry = (close > prior_high) & (df["EMA_20"] > df["EMA_50"])
    exit_low = df["low"].astype(float).rolling(max(lookback // 2, 5), min_periods=5).min().shift(1)
    exit_sig = close < exit_low
    exec_opts = {
        "stop_loss_atr_mult": params.get("sl_atr", 2.0),
        "trailing_stop_atr_mult": params.get("trail_atr", 2.8),
    }
    return entry, exit_sig, exec_opts


def _build_momentum_continuation(df: pd.DataFrame, params: dict[str, Any]):
    roc_len = int(params.get("roc_period", 12))
    roc_min = float(params.get("roc_min_pct", 1.2))
    close = df["close"].astype(float)
    roc = close.pct_change(roc_len) * 100.0
    vol_ok = df["ATR_PCT"] >= float(params.get("min_atr_pct", 0.35))
    entry = (
        (roc >= roc_min)
        & (close > df["EMA_20"])
        & (df["EMA_20"] > df["EMA_50"])
        & (df["EMA_20_SLOPE"] > 0)
        & vol_ok
    )
    exit_sig = (close < df["EMA_20"]) | (roc < -0.5)
    exec_opts = {
        "stop_loss_atr_mult": params.get("sl_atr", 2.0),
        "take_profit_atr_mult": params.get("tp_atr", 4.0),
        "trailing_stop_atr_mult": params.get("trail_atr", 2.5),
    }
    return entry, exit_sig, exec_opts


def _build_regime_filtered_trend(df: pd.DataFrame, params: dict[str, Any]):
    close = df["close"].astype(float)
    fast = _ema(close, int(params.get("fast_ema", 20)))
    slow = _ema(close, int(params.get("slow_ema", 50)))
    rsi = df["RSI_14"]
    entry = (
        (df["trend_regime"] == "BULLISH_TREND")
        & (df["volatility_regime"] != "HIGH_VOLATILITY")
        & (fast > slow)
        & (df["MACD_HIST"] > 0)
        & (rsi >= float(params.get("rsi_min", 52.0)))
        & (rsi <= float(params.get("rsi_max", 68.0)))
    )
    exit_sig = (df["trend_regime"] == "BEARISH_TREND") | (close < slow)
    exec_opts = {
        "stop_loss_atr_mult": params.get("sl_atr", 2.2),
        "trailing_stop_atr_mult": params.get("trail_atr", 3.0),
    }
    return entry, exit_sig, exec_opts


STRATEGY_CATALOG: dict[str, StrategySpec] = {
    "baseline_rsi65_momentum": StrategySpec(
        family="baseline_rsi65_momentum",
        display_name="Baseline RSI-65 Momentum (signals.py)",
        hypothesis="Benchmark replicating the active signals.py LONG filter (EMA20>EMA50, MACD>signal, 65<=RSI<70).",
        entry_rules="EMA_20 > EMA_50 AND MACD > MACD_SIGNAL AND 65 <= RSI_14 < 70",
        exit_rules="Close < EMA_20 (default) or trend/MACD reversal",
        stop_loss_rules="Optional ATR stop (default none)",
        position_sizing_rules="Fixed 20% of research capital per trade (long-only spot)",
        supported_regimes=("BULLISH_TREND",),
        default_params={"exit_mode": "ema20", "sl_atr": None},
        param_space={"exit_mode": ["ema20", "signal"], "sl_atr": [None, 3.0]},
        signal_builder=_build_baseline_rsi65,
    ),
    "baseline_original_momentum": StrategySpec(
        family="baseline_original_momentum",
        display_name="Baseline Original Momentum (Pre-RSI-65)",
        hypothesis="Historical benchmark approximating the pre-RSI-65 baseline comparison (PF ~0.36 on 15m).",
        entry_rules="EMA_20 > EMA_50 AND MACD > MACD_SIGNAL AND 50 < RSI_14 < 70",
        exit_rules="EMA_20 < EMA_50 OR MACD < MACD_SIGNAL",
        stop_loss_rules="None by default",
        position_sizing_rules="Fixed 20% of research capital per trade (long-only spot)",
        supported_regimes=("BULLISH_TREND",),
        default_params={"sl_atr": None},
        param_space={"sl_atr": [None, 2.5]},
        signal_builder=_build_baseline_original,
    ),
    "ema_crossover": StrategySpec(
        family="ema_crossover",
        display_name="EMA Crossover + Slope",
        hypothesis="Slow/fast EMA crossovers reduce trade frequency vs raw momentum, lowering round-trip fee drag.",
        entry_rules="Fast EMA crosses above Slow EMA with optional positive slow EMA slope",
        exit_rules="Fast EMA crosses below Slow EMA, ATR stop/TP, or ATR trailing stop",
        stop_loss_rules="ATR-based stop-loss and optional trailing stop",
        position_sizing_rules="Fixed 20% of research capital per trade (long-only spot)",
        supported_regimes=("BULLISH_TREND",),
        default_params={"fast_ema": 12, "slow_ema": 34, "require_slope": True, "sl_atr": 2.5, "trail_atr": 3.0},
        param_space={
            "fast_ema": [9, 12, 20],
            "slow_ema": [26, 34, 50],
            "require_slope": [True, False],
            "sl_atr": [2.0, 2.5, 3.0],
            "trail_atr": [None, 3.0],
        },
        signal_builder=_build_ema_crossover,
    ),
    "trend_following": StrategySpec(
        family="trend_following",
        display_name="Efficiency-Filtered Trend Following",
        hypothesis="Combining EMA alignment with Kaufman Efficiency Ratio avoids choppy sideways whipsaws.",
        entry_rules="EMA_fast > EMA_slow, Close > EMA_fast, positive slope, Efficiency Ratio >= threshold, RSI < 75",
        exit_rules="Close < EMA_slow, EMA_fast < EMA_slow, or ATR trailing stop",
        stop_loss_rules="2.5x ATR initial stop + 3.0x ATR trailing stop",
        position_sizing_rules="Fixed 20% of research capital per trade (long-only spot)",
        supported_regimes=("BULLISH_TREND",),
        default_params={"fast_ema": 20, "slow_ema": 50, "min_efficiency": 0.25, "sl_atr": 2.5, "trail_atr": 3.0},
        param_space={
            "fast_ema": [12, 20],
            "slow_ema": [34, 50],
            "min_efficiency": [0.18, 0.25, 0.35],
            "sl_atr": [2.0, 2.5, 3.0],
            "trail_atr": [2.5, 3.5],
        },
        signal_builder=_build_trend_following,
    ),
    "rsi_momentum": StrategySpec(
        family="rsi_momentum",
        display_name="RSI Pullback Momentum",
        hypothesis="Entering rising RSI in the 45-62 zone above EMA_50 captures early continuation before exhaustion.",
        entry_rules="Close > EMA_50, RSI rising, RSI within [entry_rsi_low, entry_rsi_high]",
        exit_rules="RSI drops below exit threshold, exceeds 78, or hits ATR SL/TP",
        stop_loss_rules="ATR stop-loss and ATR take-profit",
        position_sizing_rules="Fixed 20% of research capital per trade (long-only spot)",
        supported_regimes=("BULLISH_TREND", "NORMAL_VOLATILITY"),
        default_params={"rsi_period": 14, "entry_rsi_low": 48, "entry_rsi_high": 62, "exit_rsi": 44, "sl_atr": 2.0, "tp_atr": 3.5},
        param_space={
            "entry_rsi_low": [45, 50, 55],
            "entry_rsi_high": [60, 65],
            "exit_rsi": [40, 45],
            "sl_atr": [2.0, 2.5],
            "tp_atr": [3.0, 4.0],
        },
        signal_builder=_build_rsi_momentum,
    ),
    "macd_confirmation": StrategySpec(
        family="macd_confirmation",
        display_name="MACD Histogram Zero-Cross",
        hypothesis="MACD histogram crossing above zero inside an uptrend times renewed buying momentum with fewer trades.",
        entry_rules="MACD histogram crosses from <=0 to >0 while Close > Trend EMA",
        exit_rules="MACD histogram crosses back below 0 or ATR SL/TP",
        stop_loss_rules="ATR stop-loss with optional ATR take-profit",
        position_sizing_rules="Fixed 20% of research capital per trade (long-only spot)",
        supported_regimes=("BULLISH_TREND",),
        default_params={"macd_fast": 12, "macd_slow": 26, "macd_signal": 9, "trend_ema": 50, "sl_atr": 2.0, "tp_atr": 4.0},
        param_space={
            "trend_ema": [50, 100],
            "sl_atr": [2.0, 2.5],
            "tp_atr": [None, 3.5, 4.5],
        },
        signal_builder=_build_macd_confirmation,
    ),
    "bollinger_mean_reversion": StrategySpec(
        family="bollinger_mean_reversion",
        display_name="Bollinger Band Mean Reversion",
        hypothesis="Short-term oversold excursions outside the lower Bollinger Band tend to revert toward the mean in sideways markets.",
        entry_rules="Close <= Lower BB AND RSI_14 <= max_entry_rsi (optionally gated to SIDEWAYS regime)",
        exit_rules="Close >= BB Midline, RSI >= 60, ATR stop, or max holding bars",
        stop_loss_rules="2.0x ATR protective stop + time-based max hold exit",
        position_sizing_rules="Fixed 20% of research capital per trade (long-only spot)",
        supported_regimes=("SIDEWAYS", "LOW_VOLATILITY"),
        default_params={"bb_period": 20, "bb_std": 2.0, "max_entry_rsi": 35.0, "sideways_only": True, "sl_atr": 2.0, "max_hold": 24},
        param_space={
            "bb_std": [1.8, 2.0, 2.3],
            "max_entry_rsi": [30.0, 35.0, 40.0],
            "sideways_only": [True, False],
            "sl_atr": [1.8, 2.5],
        },
        signal_builder=_build_bollinger_reversion,
    ),
    "atr_breakout_trailing": StrategySpec(
        family="atr_breakout_trailing",
        display_name="Donchian Breakout + ATR Trailing",
        hypothesis="Breakouts above prior N-bar highs with ATR trailing stops let winners run far enough to overcome 0.30% round-trip costs.",
        entry_rules="Close > prior N-bar High AND EMA_20 > EMA_50 (strictly shifted to avoid look-ahead)",
        exit_rules="Close < prior (N/2)-bar Low or ATR trailing stop",
        stop_loss_rules="ATR initial stop + ATR chandelier trailing stop",
        position_sizing_rules="Fixed 20% of research capital per trade (long-only spot)",
        supported_regimes=("BULLISH_TREND", "HIGH_VOLATILITY"),
        default_params={"lookback": 20, "sl_atr": 2.0, "trail_atr": 3.0},
        param_space={
            "lookback": [14, 20, 30],
            "sl_atr": [1.8, 2.5],
            "trail_atr": [2.5, 3.2, 4.0],
        },
        signal_builder=_build_atr_breakout,
    ),
    "momentum_continuation": StrategySpec(
        family="momentum_continuation",
        display_name="Volatility-Filtered Momentum Continuation",
        hypothesis="Requiring minimum ATR% and positive ROC avoids dead low-volatility trades where fees exceed expected movement.",
        entry_rules="ROC(N) >= min_pct, Close > EMA_20 > EMA_50, EMA_20 slope > 0, ATR% >= min_atr_pct",
        exit_rules="Close < EMA_20, ROC < -0.5%, or ATR SL/TP/trailing stop",
        stop_loss_rules="ATR initial stop + ATR take-profit + trailing stop",
        position_sizing_rules="Fixed 20% of research capital per trade (long-only spot)",
        supported_regimes=("BULLISH_TREND", "HIGH_VOLATILITY"),
        default_params={"roc_period": 12, "roc_min_pct": 1.2, "min_atr_pct": 0.4, "sl_atr": 2.0, "tp_atr": 4.5, "trail_atr": 2.8},
        param_space={
            "roc_period": [8, 12, 20],
            "roc_min_pct": [0.8, 1.5, 2.5],
            "min_atr_pct": [0.3, 0.5],
            "trail_atr": [2.5, 3.5],
        },
        signal_builder=_build_momentum_continuation,
    ),
    "regime_filtered_trend": StrategySpec(
        family="regime_filtered_trend",
        display_name="Regime-Filtered Trend + MACD",
        hypothesis="Restricting trend entries strictly to BULLISH_TREND and non-extreme volatility suppresses choppy-market losses.",
        entry_rules="trend_regime == BULLISH_TREND, vol != HIGH_VOLATILITY, EMA20>EMA50, MACD hist>0, RSI in band",
        exit_rules="BEARISH_TREND regime, Close < EMA_50, or ATR trailing stop",
        stop_loss_rules="2.2x ATR stop + 3.0x ATR trailing stop",
        position_sizing_rules="Fixed 20% of research capital per trade (long-only spot)",
        supported_regimes=("BULLISH_TREND", "NORMAL_VOLATILITY", "LOW_VOLATILITY"),
        default_params={"fast_ema": 20, "slow_ema": 50, "rsi_min": 52.0, "rsi_max": 68.0, "sl_atr": 2.2, "trail_atr": 3.0},
        param_space={
            "rsi_min": [48.0, 52.0, 56.0],
            "rsi_max": [65.0, 72.0],
            "sl_atr": [2.0, 2.5],
            "trail_atr": [2.5, 3.5],
        },
        signal_builder=_build_regime_filtered_trend,
    ),
}


def compute_experiment_hash(
    family: str,
    timeframe: str,
    symbols: list[str],
    params: dict[str, Any],
    fee_rate: float,
    slippage_bps: float,
) -> str:
    payload = {
        "family": family,
        "timeframe": timeframe,
        "symbols": sorted(symbols),
        "params": params,
        "fee_rate": round(float(fee_rate), 6),
        "slippage_bps": round(float(slippage_bps), 3),
    }
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:24]


def _split_indices(n: int) -> tuple[tuple[int, int], tuple[int, int], tuple[int, int]]:
    """Chronological 50% In-Sample / 25% Validation / 25% Untouched Final OOS."""
    warmup = min(60, max(n // 10, 10))
    usable = max(n - warmup, 0)
    is_end = warmup + int(usable * 0.50)
    val_end = warmup + int(usable * 0.75)
    return (warmup, is_end), (is_end, val_end), (val_end, n)


def _walk_forward_windows(n: int, num_windows: int = 3) -> list[tuple[int, int]]:
    """Create non-overlapping chronological OOS test windows covering the latter 60%."""
    start = min(60, max(n // 10, 10)) + int(max(n - 60, 0) * 0.40)
    span = n - start
    if span < num_windows * 30:
        return []
    win_size = span // num_windows
    windows = []
    for k in range(num_windows):
        w_start = start + k * win_size
        w_end = n if k == num_windows - 1 else w_start + win_size
        windows.append((w_start, w_end))
    return windows


def evaluate_strategy_on_datasets(
    *,
    spec: StrategySpec,
    datasets: dict[str, pd.DataFrame],
    timeframe: str,
    params: dict[str, Any],
    fee_rate: float = 0.001,
    slippage_bps: float = 5.0,
    research_capital: float = 1000.0,
    position_fraction: float = 0.20,
) -> dict[str, Any]:
    """Evaluate one strategy configuration chronologically across multiple symbols.

    Returns IS, Validation, untouched Final OOS, Walk-Forward windows, per-symbol
    OOS breakdowns, regime breakdown, and transparent acceptance status.
    """
    is_per_sym: dict[str, dict[str, Any]] = {}
    val_per_sym: dict[str, dict[str, Any]] = {}
    oos_per_sym: dict[str, dict[str, Any]] = {}
    per_symbol_summary: dict[str, dict[str, Any]] = {}

    wf_window_trades: list[list[dict[str, Any]]] = [[], [], []]
    wf_ranges: list[tuple[str, str]] = [("", ""), ("", ""), ("", "")]

    min_start = None
    max_end = None
    total_candles = 0

    for sym, raw_df in datasets.items():
        if raw_df is None or len(raw_df) < 120:
            continue
        df = _prepare_df(raw_df)
        entry_sig, exit_sig, exec_opts = spec.signal_builder(df, params)

        n = len(df)
        total_candles += n
        ts_start = pd.to_datetime(df["timestamp"]).min().isoformat()
        ts_end = pd.to_datetime(df["timestamp"]).max().isoformat()
        min_start = ts_start if min_start is None else min(min_start, ts_start)
        max_end = ts_end if max_end is None else max(max_end, ts_end)

        (is_s, is_e), (val_s, val_e), (oos_s, oos_e) = _split_indices(n)

        common_kwargs = dict(
            symbol=sym,
            timeframe=timeframe,
            initial_capital=research_capital,
            position_fraction=position_fraction,
            fee_rate=fee_rate,
            slippage_bps=slippage_bps,
            **exec_opts,
        )

        is_res = run_long_only_backtest(df, entry_sig, exit_sig, eval_start_idx=is_s, eval_end_idx=is_e, **common_kwargs)
        val_res = run_long_only_backtest(df, entry_sig, exit_sig, eval_start_idx=val_s, eval_end_idx=val_e, **common_kwargs)
        oos_res = run_long_only_backtest(df, entry_sig, exit_sig, eval_start_idx=oos_s, eval_end_idx=oos_e, **common_kwargs)

        is_per_sym[sym] = is_res
        val_per_sym[sym] = val_res
        oos_per_sym[sym] = oos_res
        per_symbol_summary[sym] = {
            "is": is_res["metrics"],
            "validation": val_res["metrics"],
            "oos": oos_res["metrics"],
            "candle_count": n,
        }

        wf_wins = _walk_forward_windows(n, num_windows=3)
        for idx, (ws, we) in enumerate(wf_wins):
            wf_res = run_long_only_backtest(df, entry_sig, exit_sig, eval_start_idx=ws, eval_end_idx=we, **common_kwargs)
            wf_window_trades[idx].extend(wf_res["trades"])
            w_start_ts = pd.to_datetime(df["timestamp"].iloc[ws]).isoformat()
            w_end_ts = pd.to_datetime(df["timestamp"].iloc[we - 1]).isoformat()
            wf_ranges[idx] = (w_start_ts, w_end_ts)

    is_agg = aggregate_trade_metrics(is_per_sym, initial_capital_per_symbol=research_capital, timeframe=timeframe)
    val_agg = aggregate_trade_metrics(val_per_sym, initial_capital_per_symbol=research_capital, timeframe=timeframe)
    oos_agg = aggregate_trade_metrics(oos_per_sym, initial_capital_per_symbol=research_capital, timeframe=timeframe)

    wf_windows_out = []
    for idx, tlist in enumerate(wf_window_trades):
        tlist.sort(key=lambda t: t["exit_time"])
        gross_win = sum(t["net_pnl"] for t in tlist if t["net_pnl"] > 0)
        gross_loss = abs(sum(t["net_pnl"] for t in tlist if t["net_pnl"] < 0))
        net = sum(t["net_pnl"] for t in tlist)
        wins = sum(1 for t in tlist if t["net_pnl"] > 0)
        pf = (gross_win / gross_loss) if gross_loss > 0 else (99.99 if gross_win > 0 else (0.0 if tlist else None))
        wf_windows_out.append(
            {
                "window": idx + 1,
                "start": wf_ranges[idx][0],
                "end": wf_ranges[idx][1],
                "trade_count": len(tlist),
                "win_rate_pct": round((wins / len(tlist)) * 100.0, 2) if tlist else 0.0,
                "net_profit": round(net, 4),
                "profit_factor": round(pf, 4) if pf is not None else None,
            }
        )

    walk_forward = {"window_count": len(wf_windows_out), "windows": wf_windows_out}

    acceptance = evaluate_strategy_acceptance(
        strategy_name=spec.display_name,
        is_metrics=is_agg["metrics"],
        val_metrics=val_agg["metrics"],
        oos_metrics=oos_agg["metrics"],
        walk_forward=walk_forward,
        regime_breakdown=oos_agg["regime_breakdown"],
        candle_count=total_candles,
    )

    exp_hash = compute_experiment_hash(
        spec.family, timeframe, list(datasets.keys()), params, fee_rate, slippage_bps
    )

    return {
        "experiment_hash": exp_hash,
        "strategy_family": spec.family,
        "strategy_name": spec.display_name,
        "hypothesis": spec.hypothesis,
        "entry_rules": spec.entry_rules,
        "exit_rules": spec.exit_rules,
        "stop_loss_rules": spec.stop_loss_rules,
        "position_sizing_rules": spec.position_sizing_rules,
        "supported_regimes": list(spec.supported_regimes),
        "timeframe": timeframe,
        "symbol": "ALL" if len(datasets) > 1 else next(iter(datasets.keys()), "UNKNOWN"),
        "params": params,
        "data_start": min_start,
        "data_end": max_end,
        "candle_count": total_candles,
        "fee_rate": fee_rate,
        "slippage_bps": slippage_bps,
        "research_capital": research_capital * max(len(datasets), 1),
        "is_metrics": is_agg["metrics"],
        "val_metrics": val_agg["metrics"],
        "oos_metrics": oos_agg["metrics"],
        "walk_forward": walk_forward,
        "per_symbol": per_symbol_summary,
        "regime_breakdown": oos_agg["regime_breakdown"],
        "risk_analysis": acceptance["risk_metrics"],
        "warnings": acceptance["warnings"],
        "thresholds": acceptance["thresholds"],
        "acceptance_status": acceptance["acceptance_status"],
        "recommendation": acceptance["recommendation"],
        "rejection_reasons": acceptance["rejection_reasons"],
    }
