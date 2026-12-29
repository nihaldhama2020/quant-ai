"""QUANT AI — Shared public real-time market-data infrastructure.

Strictly public Binance market streams only (no API keys, no private streams,
no real order execution). Forming candles are kept strictly separate from
completed candles and never pollute SQLite backtest history.
"""

__all__ = ["market_hub", "ws_collector", "realtime_router"]
