# Research Results (`run_id: 1ba5c66bee484545a05d43cb43a3c995`)

> **Bottom Line:** **`0` of `30` experiments passed `VALIDATED FOR PAPER TRADING`.** No profitability claim is made.

## Preserved Historical Baseline (`docs/baseline-results.md`)
- Original Exit (`15m` full sample): `1,374` trades, `25.40%` WR, Net P&L `-3,266.74`, **PF `0.356`** (fees drove ~84% of loss).
- EMA 20 Exit (`15m` full sample): `974` trades, `18.69%` WR, Net P&L `-2,448.20`, **PF `0.424`**.

## Phase 5 Multi-Timeframe Summary (30 Experiments: 10 Families × 15m/1h/4h)
- `VALIDATED FOR PAPER TRADING`: **`0`**
- `RESEARCH CANDIDATE`: **`2`**
- `REJECTED`: **`18`**
- `INSUFFICIENT DATA`: **`10`**

### Notable Results (Sorted by OOS PF)
| Strategy Family | TF | IS PF | Val PF | OOS PF | OOS Ret % | OOS DD % | OOS Trades | Status |
|---|---|---:|---:|---:|---:|---:|---:|---|
| `macd_confirmation` | `4h` | 0.00 | 0.00 | 2.94 | +0.28% | 0.08% | 7 | `INSUFFICIENT DATA` |
| `macd_confirmation` | `1h` | 0.66 | 0.41 | **1.29** | +0.48% | 0.45% | 55 | `RESEARCH CANDIDATE` |
| `baseline_original_momentum` | `4h` | 0.00 | 0.00 | 1.21 | +0.08% | 0.33% | 11 | `INSUFFICIENT DATA` |
| `ema_crossover` | `15m` | 0.23 | 0.50 | **1.05** | +0.19% | 1.41% | 159 | `RESEARCH CANDIDATE` |
| `baseline_rsi65_momentum` | `15m` | 0.17 | 0.42 | 0.87 | -0.35% | 1.29% | 107 | `REJECTED` |
| `baseline_original_momentum` | `15m` | 0.13 | 0.36 | 0.58 | -2.40% | 2.64% | 268 | `REJECTED` |

### Why `macd_confirmation (1h)` Was Not Validated
- **Per-symbol OOS PF:** BTC `1.39` (12), ETH `1.61` (10), BNB `1.30` (9), SOL `1.34` (11), XRP `0.95` (13).
- **Walk-Forward Windows:** W1 `0.33` (24 trades, `-35.64`), W2 `0.90` (34 trades, `-6.07`), W3 `1.25` (42 trades, `+14.36`) → only **`1/3` (`33%`)** profitable vs `>= 60%` threshold, and IS/Val PFs remained below `1.00`.

Full dataset details: [`../phase5-strategy-research.md`](../phase5-strategy-research.md).
