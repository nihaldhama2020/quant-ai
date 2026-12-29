# Backtesting Methodology

1. **Completed Candles Only:** Raw forming candles are excluded during ingestion and resampling.
2. **Zero Look-Ahead Execution:** Signals evaluated on completed candle `i - 1` fill strictly at candle `i` **OPEN**. Breakout lookbacks apply `.shift(1)`.
3. **Transaction Costs:** Default **`0.1%` fee per side** + **`5 bps` adverse slippage per side** (`~0.30%` round-trip friction per trade).
4. **Conservative Intra-Bar Stops:** If stop-loss and take-profit both touch inside the same candle, `STOP_LOSS` triggers first. Gap-through opens fill at the open price with slippage.
5. **Chronological Splits (Never Shuffled):**
   - Warmup: first `min(60, max(n // 10, 10))` bars.
   - **In-Sample (IS):** First `50%` of post-warmup bars.
   - **Validation (Val):** Next `25%` of post-warmup bars.
   - **Untouched Final Out-of-Sample (OOS):** Final `25%` (never used for parameter ranking).
6. **Walk-Forward Evaluation:** `3` non-overlapping chronological windows spanning the latter `60%` of each series.
7. **Metrics Tracked:** Profit Factor, Gross Profit/Loss, Net Profit/Return %, Fees, Slippage Cost, Win Rate, Expectancy, Max Drawdown ($ and %), Sharpe Ratio (single-symbol bar series when sufficient), Avg Win/Loss, Holding Bars, Exposure %, Max Consecutive Losses, and Regime Breakdown.
