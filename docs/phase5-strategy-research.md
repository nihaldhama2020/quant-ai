# QUANT AI — Phase 5 Strategy Research & Empirical Results

## Dataset & Cost Assumptions
- **Source:** Completed `15m` candles in `ai-engine/quant_ai.db` (`market_candles` read-only; `43,210` rows = `8,642` candles × 5 pairs).
- **Date range:** `2026-09-29 15:00:00` → `2026-12-28 15:15:00` (~90 days).
- **Resampling:** Strict completed-bar in-memory resampling to `1h` (~2,160 bars/symbol) and `4h` (~540 bars/symbol); partial trailing/interior bars dropped.
- **Symbols:** `BTC/USDT`, `ETH/USDT`, `BNB/USDT`, `SOL/USDT`, `XRP/USDT`.
- **Costs:** `0.1%` fee per side + `5 bps` adverse slippage per side (`~0.30%` round-trip friction per trade).
- **Research Capital:** `1,000 USDT` per symbol (`5,000 USDT` total simulated pool), **strictly separate** from the `500 USDT` paper-trading portfolio.

## Strategy Families Evaluated (10)
1. `baseline_rsi65_momentum` — Replicates active `signals.py` (`EMA20>EMA50`, `MACD>signal`, `65<=RSI<70`).
2. `baseline_original_momentum` — Pre-RSI-65 momentum baseline (`50<RSI<70`).
3. `ema_crossover` — Fast/slow EMA crossover with optional positive slow-EMA slope.
4. `trend_following` — EMA alignment + Kaufman Efficiency Ratio + ATR trailing stop.
5. `rsi_momentum` — Rising RSI continuation inside `[entry_rsi_low, entry_rsi_high]` above `EMA_50`.
6. `macd_confirmation` — MACD histogram zero-cross above trend EMA.
7. `bollinger_mean_reversion` — Lower Bollinger Band oversold reversion (sideways-gated option).
8. `atr_breakout_trailing` — Strictly shifted Donchian N-bar breakout + ATR trailing stop.
9. `momentum_continuation` — ROC + minimum ATR% volatility filter + EMA slope.
10. `regime_filtered_trend` — Trend + MACD gated to `BULLISH_TREND` and non-high volatility.

## Empirical Run Summary (`run_id: 1ba5c66bee484545a05d43cb43a3c995`)
- **Total experiments executed:** `30` (10 families × 3 timeframes: `15m`, `1h`, `4h`).
- **Validated for Paper Trading:** **`0`**
- **Research Candidates (OOS PF > 1.00, >= 15 trades, missed stricter validation):** **`2`**
- **Rejected:** **`18`**
- **Insufficient Data (< 15 OOS trades):** **`10`**

### Historical Baseline Reference (`docs/baseline-results.md`, Preserved CSVs)
- Full sample Original Exit (`15m`): `1,374` trades, `25.40%` WR, Net P&L `-3,266.74`, PF **`0.356`**.
- Full sample EMA 20 Exit (`15m`): `974` trades, `18.69%` WR, Net P&L `-2,448.20`, PF **`0.424`**.

### Top & Notable Phase 5 Results (Sorted by OOS PF)
| ID | Strategy Family | TF | IS PF | Val PF | OOS PF | OOS Ret % | OOS DD % | OOS WR % | Trades | Status |
|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|
| 26 | `macd_confirmation` | `4h` | 0.00 | 0.00 | 2.94 | +0.28% | 0.08% | 71.4% | 7 | `INSUFFICIENT DATA` |
| 16 | `macd_confirmation` | `1h` | 0.66 | 0.41 | **1.29** | +0.48% | 0.45% | 30.9% | 55 | `RESEARCH CANDIDATE` |
| 22 | `baseline_original_momentum` | `4h` | 0.00 | 0.00 | 1.21 | +0.08% | 0.33% | 45.5% | 11 | `INSUFFICIENT DATA` |
| 3 | `ema_crossover` | `15m` | 0.23 | 0.50 | **1.05** | +0.19% | 1.41% | 29.6% | 159 | `RESEARCH CANDIDATE` |
| 8 | `atr_breakout_trailing` | `15m` | 0.15 | 0.24 | 0.95 | -0.16% | 0.63% | 35.5% | 121 | `REJECTED` |
| 15 | `rsi_momentum` | `1h` | 0.44 | 0.48 | 0.94 | -0.23% | 1.47% | 32.6% | 95 | `REJECTED` |
| 1 | `baseline_rsi65_momentum` | `15m` | 0.17 | 0.42 | 0.87 | -0.35% | 1.29% | 30.8% | 107 | `REJECTED` |
| 2 | `baseline_original_momentum` | `15m` | 0.13 | 0.36 | 0.58 | -2.40% | 2.64% | 21.6% | 268 | `REJECTED` |

### Honest Assessment
- **Two strategies exceeded OOS PF > 1.00 after costs with ≥ 15 trades** (`macd_confirmation` on `1h`: PF `1.2942`, `55` trades; `ema_crossover` on `15m`: PF `1.0522`, `159` trades).
- **Zero strategies passed full `VALIDATED FOR PAPER TRADING`** because both candidates had weak in-sample/validation PFs (`< 1.00`) and `macd_confirmation (1h)` was profitable in only **1 of 3 walk-forward windows** (`W1: 0.33`, `W2: 0.90`, `W3: 1.25`).
- `macd_confirmation (4h)` showed OOS PF `2.94`, but with only `7` trades it was properly marked **`INSUFFICIENT DATA`**.
- **Per-symbol OOS breakdown for `macd_confirmation (1h)`:** BTC `1.39` (`+0.62%`, 12 trades), ETH `1.61` (`+0.99%`, 10 trades), BNB `1.30` (`+0.25%`, 9 trades), SOL `1.34` (`+0.65%`, 11 trades), XRP `0.95` (`-0.11%`, 13 trades).
- **Conclusion:** On a ~90-day crypto window with ~0.30% round-trip cost, achieving statistically robust, multi-window profitable systems remains unproven. Longer historical horizons (>12 months) are recommended before promoting any strategy for paper-trading execution.
