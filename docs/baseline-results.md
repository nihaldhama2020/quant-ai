# QUANT AI — Historical Baseline Results & Provenance

> **Status:** Read-only archive reference. Do **not** overwrite CSV files in `ai-engine/`. All new runs export to `ai-engine/reports/`.

## Provenance Notice
All 12 baseline CSV files in `ai-engine/` were generated between `2026-12-28 20:27` and `21:03`, **before** `signals.py` was modified at `21:11` to enforce the `65 <= RSI_14 < 70` LONG filter.
- `trade_diagnostics.csv` records historical entries with RSI values below `65` (e.g., `53.15`, `58.61`, `59.13`, `61.38`, `64.71`).
- Therefore, **no preserved CSV represents the current `signals.py` RSI-65 strategy**.
- Historical snapshot preserved prior to Phase 1 modifications (initial baseline snapshot).

## Summary of Preserved Historical Backtests (LONG-Only, $10,000 Capital, $1,000/Trade, 0.1% Fee/Side)

| Dataset / Strategy | Source CSV | Trades | Win Rate | Net P&L | Profit Factor |
|---|---|---:|---:|---:|---:|
| Full sample — Original Exit | `ai-engine/strategy_comparison_overall.csv` | 1,374 | 25.40% | -3,266.74 | 0.356 |
| Full sample — EMA 20 Exit | `ai-engine/strategy_comparison_overall.csv` | 974 | 18.69% | -2,448.20 | 0.424 |
| OOS (`>= 2026-11-28`) — Original Exit | `ai-engine/original_validation_results.csv` | 479 | ~28.4% | -1,033.70 | 0.41–0.53 |
| OOS (`>= 2026-11-28`) — EMA 20 Exit | `ai-engine/validation_results.csv` | 323 | ~23.2% | -445.55 | 0.40–1.26 |
| OOS (`>= 2026-11-28`) — EMA 20 + 3×ATR Stop | `ai-engine/atr_validation_results.csv` | 323 | ~23.2% | -436.84 | 0.40–1.28 |

## Known Historical Caveat
- `trade_diagnostics.py` subtracts a flat `0.2` percentage-point fee approximation rather than compounding entry/exit fees symmetrically as `backtest.py` does (small rounding delta: e.g., `1.0415%` vs `1.0403%` on trade #1). This calculation was left untouched in Phase 1 to keep baseline diagnostic logic unchanged.
- In `atr_validation_trades.csv`, only 10 of 323 trades (3.1%) triggered `ATR_STOP` and 0 triggered `ATR_STOP_GAP`, because `EMA20_EXIT` fired earlier in ~97% of trades.
- Trading fees (~$2.00 round-trip per $1,000 trade) represent ~80–84% of net losses on the 15m timeframe. No profitability improvements are claimed or implied.
