# Quantitative Research Methodology

QUANT AI enforces reproducible, hypothesis-driven quantitative research (`ai-engine/ai_agent/`):
- **Dataset:** Read-only `market_candles` table (`43,210` completed `15m` candles across `BTC`, `ETH`, `BNB`, `SOL`, `XRP` / `USDT`, `2026-09-29` → `2026-12-28`, ~90 days).
- **Higher Timeframes:** In-memory resampling to completed `1h` (~2,160 bars/symbol) and `4h` (~540 bars/symbol), dropping any incomplete trailing/interior bars.
- **Hypothesis Catalog:** 10 documented long-only spot strategy families (`baseline_rsi65_momentum`, `baseline_original_momentum`, `ema_crossover`, `trend_following`, `rsi_momentum`, `macd_confirmation`, `bollinger_mean_reversion`, `atr_breakout_trailing`, `momentum_continuation`, `regime_filtered_trend`).
- **Deduplication & Provenance:** Every experiment computes a SHA-256 hash (`family + timeframe + symbols + params + fee_rate + slippage_bps`) stored in `agent_strategy_results` and exportable via `GET /agent/strategies/{id}/export`.
- **Research Capital Isolation:** Virtual `1,000 USDT` per symbol (`5,000 USDT` combined), separate from the `500 USDT` paper-trading portfolio.
