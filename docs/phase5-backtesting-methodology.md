# QUANT AI — Phase 5 Backtesting & Validation Methodology

## Core Anti-Leakage Principles
1. **Completed candles only:** Base `15m` SQLite candles exclude forming bars; higher timeframes (`1h`, `4h`) drop any bar missing the full count of constituent `15m` candles.
2. **Causal signal execution:** Signals computed from completed candle `i - 1` execute strictly at candle `i` **OPEN**. Indicators use only past/current bars. Breakout lookbacks apply `.shift(1)` before comparison.
3. **Zero future shuffling:** All splits preserve chronological ordering.
4. **Conservative intra-bar exit priority:** If both stop-loss and take-profit touch within the same candle, `STOP_LOSS` is assumed to trigger first. Gap opens execute at the open price with slippage.
5. **Transaction costs on every fill:** Default `0.1%` fee per side + `5 bps` adverse slippage per side (`+5 bps` on buy, `-5 bps` on sell).

## Chronological Data Splits
- **Warmup:** First `min(60, max(n // 10, 10))` bars (no trades recorded).
- **In-Sample (IS):** First `50%` of post-warmup bars.
- **Validation (Val):** Next `25%` of post-warmup bars.
- **Untouched Final Out-of-Sample (OOS):** Final `25%` of post-warmup bars. Never used by `score_is_val_only()` to pick parameters.
- **Walk-Forward (WF):** `3` non-overlapping chronological windows spanning the latter `60%` of each series.

## Acceptance Gate Thresholds (`risk_analyst.py`)
| Status | Requirements |
|---|---|
| `INSUFFICIENT DATA` | Total candles `< 200` OR OOS trades `< 15`. |
| `VALIDATED FOR PAPER TRADING` | OOS PF `>= 1.05`, OOS expectancy `> 0`, OOS net profit `> 0`, OOS max DD `<= 15%`, OOS trades `>= 20`, `>= 2` valid WF windows (`>= 5` trades each), WF profitable windows `>= 60%`, IS/OOS PF ratio `<= 2.5`. |
| `RESEARCH CANDIDATE` | OOS PF `> 1.00`, OOS expectancy `> 0`, OOS trades `>= 15`, OOS max DD `<= 20%`, but fails at least one stricter validation requirement. |
| `REJECTED` | Fails candidate criteria (negative expectancy, PF `<= 1.00`, excessive DD, or severe IS→OOS overfitting). |

## Metric Separation Guarantee
The backend, reports, and UI always distinguish:
1. Historical In-Sample / Validation / Baseline backtest performance.
2. Untouched Final Out-of-Sample performance.
3. Forward paper-trading performance.

They are never blended into a single headline metric.
