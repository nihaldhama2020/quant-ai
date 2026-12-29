# Known Research Limitations

1. **Short Historical Horizon (~90 Days):** `2026-09-29` → `2026-12-28` cannot capture full bull/bear/sideways crypto cycles. `4h` strategies often fell below `15` OOS trades.
2. **High Round-Trip Friction on `15m`:** `0.1%` fee/side + `5 bps` slippage/side (`~0.30%` total) overwhelms small short-term moves.
3. **Long-Only Spot Scope:** No shorting, funding rates, borrow costs, or order-book depth modeling.
4. **Baseline Provenance Caveat:** The 12 preserved original CSVs pre-date the `signals.py` RSI-65 edit and remain strictly read-only.
5. **No Live-Market Slippage Guarantees:** Real fills during volatility spikes can be materially worse than fixed `5 bps` assumptions.
6. **Zero Validated Strategies:** No evaluated strategy is currently approved for paper-trading execution monitoring.
