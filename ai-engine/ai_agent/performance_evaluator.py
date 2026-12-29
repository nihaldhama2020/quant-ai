"""Chronological, zero-look-ahead backtest execution and performance evaluator.

Strict execution rules:
- Signals computed on completed candle i are filled at candle i+1 OPEN.
- Round-trip transaction costs applied: fee_rate per side + adverse slippage_bps per side.
- Conservative intra-bar stop-loss / take-profit ordering: if both hit in the same
  bar, STOP_LOSS is assumed to trigger first. Gap-through opens fill at open price.
- Long-only spot simulation using research capital strictly separate from paper trading.
"""

from __future__ import annotations

import math
from typing import Any

import numpy as np
import pandas as pd

_ANNUALIZATION_BARS = {
    "15m": 365 * 24 * 4,
    "1h": 365 * 24,
    "4h": 365 * 6,
    "1d": 365,
}


def _round_opt(value: float | None, digits: int = 4) -> float | None:
    if value is None or not math.isfinite(value):
        return None
    return round(float(value), digits)


def run_long_only_backtest(
    df: pd.DataFrame,
    entry_signal: pd.Series,
    exit_signal: pd.Series,
    *,
    symbol: str,
    timeframe: str,
    initial_capital: float = 1000.0,
    position_fraction: float = 0.20,
    fee_rate: float = 0.001,
    slippage_bps: float = 5.0,
    stop_loss_atr_mult: float | None = None,
    trailing_stop_atr_mult: float | None = None,
    take_profit_atr_mult: float | None = None,
    fixed_stop_pct: float | None = None,
    fixed_tp_pct: float | None = None,
    max_holding_bars: int | None = None,
    eval_start_idx: int = 0,
    eval_end_idx: int | None = None,
) -> dict[str, Any]:
    """Simulate chronological long-only spot trades on a slice [eval_start_idx, eval_end_idx).

    Indicators and signals may use history prior to eval_start_idx for warmup,
    never bars after index i when making decisions at bar i (zero look-ahead).
    """
    n = len(df)
    if eval_end_idx is None or eval_end_idx > n:
        eval_end_idx = n
    if eval_start_idx < 0:
        eval_start_idx = 0

    if eval_end_idx - eval_start_idx < 5 or n < 10:
        return {
            "metrics": compute_performance_metrics(
                trades=[],
                equity_curve=[],
                initial_capital=initial_capital,
                bars_evaluated=0,
                bars_in_market=0,
                timeframe=timeframe,
            ),
            "trades": [],
            "regime_breakdown": {},
        }

    opens = df["open"].astype(float).values
    highs = df["high"].astype(float).values
    lows = df["low"].astype(float).values
    closes = df["close"].astype(float).values
    timestamps = pd.to_datetime(df["timestamp"]).values
    atrs = df["ATR_14"].astype(float).values if "ATR_14" in df.columns else np.full(n, np.nan)
    regimes = df["trend_regime"].astype(str).values if "trend_regime" in df.columns else np.full(n, "UNKNOWN")

    entries = entry_signal.fillna(False).astype(bool).values
    exits = exit_signal.fillna(False).astype(bool).values

    slip = slippage_bps / 10000.0
    cash = float(initial_capital)
    in_pos = False
    qty = 0.0
    entry_price = 0.0
    entry_raw_price = 0.0
    entry_fee = 0.0
    entry_slippage_cost = 0.0
    entry_idx = 0
    entry_time = None
    entry_regime = "UNKNOWN"
    stop_price: float | None = None
    tp_price: float | None = None
    highest_since_entry = 0.0

    trades: list[dict[str, Any]] = []
    equity_curve: list[float] = []
    bars_in_market = 0
    bars_evaluated = 0

    def _close_trade(exit_raw_price: float, bar_idx: int, reason: str) -> None:
        nonlocal cash, in_pos, qty, stop_price, tp_price, highest_since_entry
        exit_exec = exit_raw_price * (1.0 - slip)
        exit_slip_cost = (exit_raw_price - exit_exec) * qty
        gross_proceeds = qty * exit_exec
        exit_fee = gross_proceeds * fee_rate
        net_proceeds = gross_proceeds - exit_fee
        cash += net_proceeds

        gross_pnl = (exit_raw_price - entry_raw_price) * qty
        total_fees = entry_fee + exit_fee
        total_slippage = entry_slippage_cost + exit_slip_cost
        cost_basis = qty * entry_price + entry_fee
        net_pnl = net_proceeds - cost_basis
        ret_pct = (net_pnl / cost_basis * 100.0) if cost_basis > 0 else 0.0

        trades.append(
            {
                "symbol": symbol,
                "timeframe": timeframe,
                "entry_time": str(pd.Timestamp(entry_time).isoformat()),
                "exit_time": str(pd.Timestamp(timestamps[bar_idx]).isoformat()),
                "entry_price": round(entry_price, 6),
                "exit_price": round(exit_exec, 6),
                "quantity": round(qty, 8),
                "gross_pnl": round(gross_pnl, 4),
                "net_pnl": round(net_pnl, 4),
                "fees": round(total_fees, 4),
                "slippage_cost": round(total_slippage, 4),
                "return_pct": round(ret_pct, 4),
                "holding_bars": int(bar_idx - entry_idx),
                "exit_reason": reason,
                "entry_regime": entry_regime,
            }
        )
        in_pos = False
        qty = 0.0
        stop_price = None
        tp_price = None
        highest_since_entry = 0.0

    for i in range(eval_start_idx, eval_end_idx):
        bars_evaluated += 1
        # Pending signal from completed candle i-1 executes at candle i open (never i-1 close)
        prev_i = i - 1
        if prev_i >= eval_start_idx:
            if in_pos and exits[prev_i]:
                _close_trade(opens[i], i, "SIGNAL_EXIT")
            elif (not in_pos) and entries[prev_i]:
                alloc = cash * position_fraction
                raw_open = opens[i]
                if alloc >= 10.0 and raw_open > 0:
                    exec_price = raw_open * (1.0 + slip)
                    # Total debit = notional + fee_rate * notional = alloc
                    notional = alloc / (1.0 + fee_rate)
                    qty = notional / exec_price
                    entry_raw_price = raw_open
                    entry_price = exec_price
                    entry_fee = notional * fee_rate
                    entry_slippage_cost = (exec_price - raw_open) * qty
                    cash -= (notional + entry_fee)
                    in_pos = True
                    entry_idx = i
                    entry_time = timestamps[i]
                    entry_regime = str(regimes[prev_i])
                    highest_since_entry = raw_open

                    atr_val = atrs[prev_i]
                    stop_price = None
                    tp_price = None
                    if stop_loss_atr_mult is not None and math.isfinite(atr_val) and atr_val > 0:
                        stop_price = exec_price - stop_loss_atr_mult * atr_val
                    elif fixed_stop_pct is not None and fixed_stop_pct > 0:
                        stop_price = exec_price * (1.0 - fixed_stop_pct / 100.0)

                    if take_profit_atr_mult is not None and math.isfinite(atr_val) and atr_val > 0:
                        tp_price = exec_price + take_profit_atr_mult * atr_val
                    elif fixed_tp_pct is not None and fixed_tp_pct > 0:
                        tp_price = exec_price * (1.0 + fixed_tp_pct / 100.0)

        # Conservative intra-bar checks on candle i
        if in_pos:
            bars_in_market += 1
            hit_stop = False
            hit_tp = False
            if stop_price is not None:
                if opens[i] <= stop_price:
                    _close_trade(opens[i], i, "STOP_GAP")
                elif lows[i] <= stop_price:
                    hit_stop = True

            if in_pos and tp_price is not None:
                if opens[i] >= tp_price:
                    _close_trade(opens[i], i, "TP_GAP")
                elif highs[i] >= tp_price:
                    hit_tp = True

            if in_pos and hit_stop:
                # Conservative rule: SL triggers before TP if both touched in same candle
                _close_trade(stop_price, i, "STOP_LOSS")
            elif in_pos and hit_tp:
                _close_trade(tp_price, i, "TAKE_PROFIT")
            elif in_pos and max_holding_bars is not None and (i - entry_idx) >= max_holding_bars:
                _close_trade(closes[i], i, "MAX_HOLD")
            elif in_pos and trailing_stop_atr_mult is not None:
                if highs[i] > highest_since_entry:
                    highest_since_entry = highs[i]
                atr_now = atrs[i]
                if math.isfinite(atr_now) and atr_now > 0:
                    candidate_trail = highest_since_entry - trailing_stop_atr_mult * atr_now
                    if stop_price is None or candidate_trail > stop_price:
                        stop_price = candidate_trail

        # Mark-to-market equity at bar close
        eq = cash + (qty * closes[i] if in_pos else 0.0)
        equity_curve.append(eq)

    # Close any remaining position at end of evaluation window so realized metrics match equity
    if in_pos:
        _close_trade(closes[eval_end_idx - 1], eval_end_idx - 1, "WINDOW_END")
        if equity_curve:
            equity_curve[-1] = cash

    metrics = compute_performance_metrics(
        trades=trades,
        equity_curve=equity_curve,
        initial_capital=initial_capital,
        bars_evaluated=bars_evaluated,
        bars_in_market=bars_in_market,
        timeframe=timeframe,
    )
    regime_breakdown = compute_regime_breakdown(trades)
    return {
        "metrics": metrics,
        "trades": trades,
        "regime_breakdown": regime_breakdown,
    }


def compute_regime_breakdown(trades: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    buckets: dict[str, list[dict[str, Any]]] = {}
    for t in trades:
        reg = t.get("entry_regime", "UNKNOWN")
        buckets.setdefault(reg, []).append(t)

    result: dict[str, dict[str, Any]] = {}
    for reg, items in buckets.items():
        gross_win = sum(t["net_pnl"] for t in items if t["net_pnl"] > 0)
        gross_loss = abs(sum(t["net_pnl"] for t in items if t["net_pnl"] < 0))
        net = sum(t["net_pnl"] for t in items)
        wins = sum(1 for t in items if t["net_pnl"] > 0)
        pf = (gross_win / gross_loss) if gross_loss > 0 else (None if gross_win == 0 else 99.99)
        result[reg] = {
            "trade_count": len(items),
            "win_rate_pct": round((wins / len(items)) * 100.0, 2) if items else 0.0,
            "net_pnl": round(net, 4),
            "expectancy": round(net / len(items), 4) if items else 0.0,
            "profit_factor": _round_opt(pf, 4),
        }
    return result


def compute_performance_metrics(
    *,
    trades: list[dict[str, Any]],
    equity_curve: list[float],
    initial_capital: float,
    bars_evaluated: int,
    bars_in_market: int,
    timeframe: str = "15m",
) -> dict[str, Any]:
    """Compute exact trading performance statistics from completed trades and equity curve."""
    trade_count = len(trades)
    total_fees = sum(t["fees"] for t in trades)
    total_slippage = sum(t["slippage_cost"] for t in trades)

    winning_pnls = [t["net_pnl"] for t in trades if t["net_pnl"] > 0]
    losing_pnls = [t["net_pnl"] for t in trades if t["net_pnl"] < 0]
    gross_profit = sum(winning_pnls)
    gross_loss = abs(sum(losing_pnls))
    net_profit = sum(t["net_pnl"] for t in trades)
    net_return_pct = (net_profit / initial_capital * 100.0) if initial_capital > 0 else 0.0

    if gross_loss > 0:
        profit_factor: float | None = gross_profit / gross_loss
    elif gross_profit > 0:
        # Cap undefined inf cleanly for JSON serialization
        profit_factor = 99.99
    else:
        profit_factor = 0.0 if trade_count > 0 else None

    win_rate_pct = (len(winning_pnls) / trade_count * 100.0) if trade_count > 0 else 0.0
    expectancy = (net_profit / trade_count) if trade_count > 0 else 0.0
    avg_win = (gross_profit / len(winning_pnls)) if winning_pnls else 0.0
    avg_loss = (-gross_loss / len(losing_pnls)) if losing_pnls else 0.0
    avg_holding_bars = (
        sum(t["holding_bars"] for t in trades) / trade_count if trade_count > 0 else 0.0
    )

    # Max consecutive losses
    max_consec_losses = 0
    curr_streak = 0
    for t in trades:
        if t["net_pnl"] < 0:
            curr_streak += 1
            if curr_streak > max_consec_losses:
                max_consec_losses = curr_streak
        else:
            curr_streak = 0

    # Max drawdown from equity curve
    max_dd_pct = 0.0
    max_dd_abs = 0.0
    peak = initial_capital
    for eq in equity_curve:
        if eq > peak:
            peak = eq
        dd_abs = peak - eq
        dd_pct = (dd_abs / peak * 100.0) if peak > 0 else 0.0
        if dd_pct > max_dd_pct:
            max_dd_pct = dd_pct
        if dd_abs > max_dd_abs:
            max_dd_abs = dd_abs

    # Annualized Sharpe (only reported when enough bars and positive std)
    sharpe: float | None = None
    if len(equity_curve) >= 30 and trade_count >= 5:
        eq_arr = np.array([initial_capital] + equity_curve, dtype=float)
        rets = np.diff(eq_arr) / np.where(eq_arr[:-1] > 0, eq_arr[:-1], np.nan)
        rets = rets[np.isfinite(rets)]
        if len(rets) >= 20:
            std = float(np.std(rets, ddof=1))
            if std > 1e-12:
                ann_factor = _ANNUALIZATION_BARS.get(timeframe, 365 * 24)
                sharpe = float((np.mean(rets) / std) * math.sqrt(ann_factor))

    exposure_pct = (bars_in_market / bars_evaluated * 100.0) if bars_evaluated > 0 else 0.0

    return {
        "initial_capital": round(float(initial_capital), 4),
        "final_equity": round(float(initial_capital + net_profit), 4),
        "trade_count": trade_count,
        "profit_factor": _round_opt(profit_factor, 4),
        "gross_profit": round(gross_profit, 4),
        "gross_loss": round(gross_loss, 4),
        "net_profit": round(net_profit, 4),
        "net_return_pct": round(net_return_pct, 4),
        "fees": round(total_fees, 4),
        "slippage_cost": round(total_slippage, 4),
        "win_rate_pct": round(win_rate_pct, 2),
        "expectancy": round(expectancy, 4),
        "max_drawdown_pct": round(max_dd_pct, 4),
        "max_drawdown_abs": round(max_dd_abs, 4),
        "sharpe_ratio": _round_opt(sharpe, 4),
        "avg_win": round(avg_win, 4),
        "avg_loss": round(avg_loss, 4),
        "avg_holding_bars": round(avg_holding_bars, 2),
        "exposure_pct": round(exposure_pct, 2),
        "max_consecutive_losses": max_consec_losses,
    }


def aggregate_trade_metrics(
    per_symbol_results: dict[str, dict[str, Any]],
    *,
    initial_capital_per_symbol: float,
    timeframe: str,
) -> dict[str, Any]:
    """Aggregate metrics across multiple symbols honestly using combined chronological equity."""
    all_trades: list[dict[str, Any]] = []
    for sym_data in per_symbol_results.values():
        all_trades.extend(sym_data.get("trades", []))

    all_trades.sort(key=lambda t: t["exit_time"])
    total_capital = initial_capital_per_symbol * max(len(per_symbol_results), 1)
    equity_curve: list[float] = []
    running = total_capital
    for t in all_trades:
        running += t["net_pnl"]
        equity_curve.append(running)

    avg_exposure = 0.0
    if per_symbol_results:
        avg_exposure = sum(
            v["metrics"]["exposure_pct"] for v in per_symbol_results.values()
        ) / len(per_symbol_results)

    metrics = compute_performance_metrics(
        trades=all_trades,
        equity_curve=equity_curve,
        initial_capital=total_capital,
        bars_evaluated=1,
        bars_in_market=0,
        timeframe=timeframe,
    )
    metrics["exposure_pct"] = round(avg_exposure, 2)
    # Sharpe on uneven trade exit series is not comparable to bar-series Sharpe; omit to avoid distortion.
    metrics["sharpe_ratio"] = None
    return {
        "metrics": metrics,
        "regime_breakdown": compute_regime_breakdown(all_trades),
    }
