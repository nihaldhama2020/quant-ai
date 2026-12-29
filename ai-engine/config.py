"""Centralized configuration for the QUANT AI quantitative engine.

Paper-trading only: no exchange API keys, secrets, or live order execution
settings belong in this module.
"""

from datetime import datetime, timezone
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("QUANT_AI_DB_PATH", str(BASE_DIR / "quant_ai.db")))
REPORTS_DIR = BASE_DIR / "reports"

EXCHANGE_ID = "binance"
DEFAULT_TIMEFRAME = "15m"
PAPER_TRADING_ONLY = True

SYMBOLS = [
    "BTC/USDT",
    "ETH/USDT",
    "BNB/USDT",
    "SOL/USDT",
    "XRP/USDT",
]

# Sufficient warmup window for EMA_50, RSI_14, MACD(12,26,9), and ATR_14
# without loading years of candles into memory on 8 GB RAM machines.
MIN_REQUIRED_CANDLES = 60
INDICATOR_LOOKBACK_CANDLES = 250

# Lightweight local origins for React + Vite dev server and Spring Boot gateway.
_raw_origins = os.getenv(
    "QUANT_AI_CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8080,http://127.0.0.1:8080",
)
CORS_ORIGINS = [origin.strip() for origin in _raw_origins.split(",") if origin.strip()]

TICKER_CACHE_TTL_SECONDS = float(os.getenv("QUANT_AI_TICKER_CACHE_TTL", "5.0"))

# Paper-trading defaults (strictly simulated spot LONG-only; no real orders).
PAPER_DEFAULT_PORTFOLIO_NAME = os.getenv("QUANT_AI_PAPER_PORTFOLIO_NAME", "default")
PAPER_BASE_CURRENCY = "USDT"
PAPER_INITIAL_CAPITAL = float(os.getenv("QUANT_AI_PAPER_INITIAL_CAPITAL", "500.0"))
PAPER_DEFAULT_FEE_RATE = float(os.getenv("QUANT_AI_PAPER_FEE_RATE", "0.001"))
PAPER_DEFAULT_SLIPPAGE_BPS = float(os.getenv("QUANT_AI_PAPER_SLIPPAGE_BPS", "5.0"))
PAPER_MAX_SLIPPAGE_BPS = 100.0

# Conservative risk guardrails (env-overridable).
PAPER_MIN_ORDER_USDT = float(os.getenv("QUANT_AI_PAPER_MIN_ORDER_USDT", "10.0"))
PAPER_MAX_POSITION_USDT = float(os.getenv("QUANT_AI_PAPER_MAX_POSITION_USDT", "1000.0"))
PAPER_MAX_POSITION_PCT = float(os.getenv("QUANT_AI_PAPER_MAX_POSITION_PCT", "20.0"))
PAPER_MAX_OPEN_POSITIONS = int(os.getenv("QUANT_AI_PAPER_MAX_OPEN_POSITIONS", "5"))
PAPER_MAX_TOTAL_EXPOSURE_PCT = float(os.getenv("QUANT_AI_PAPER_MAX_TOTAL_EXPOSURE_PCT", "60.0"))
PAPER_MAX_DAILY_LOSS_PCT = float(os.getenv("QUANT_AI_PAPER_MAX_DAILY_LOSS_PCT", "3.0"))
PAPER_MAX_DRAWDOWN_PCT = float(os.getenv("QUANT_AI_PAPER_MAX_DRAWDOWN_PCT", "10.0"))

# Background market-data updater stays disabled unless explicitly enabled.
ENABLE_UPDATER = os.getenv("QUANT_AI_ENABLE_UPDATER", "false").strip().lower() in {
    "1", "true", "yes", "on"
}
UPDATER_INTERVAL_SECONDS = int(os.getenv("QUANT_AI_UPDATER_INTERVAL_SECONDS", "60"))
MAX_BACKFILL_DAYS = int(os.getenv("QUANT_AI_MAX_BACKFILL_DAYS", "7"))


def build_report_path(prefix: str, extension: str = "csv") -> Path:
    """Return a timestamped path inside ai-engine/reports/ without overwriting baselines."""
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S_%f")
    safe_prefix = prefix.strip().replace("/", "_").replace("\\", "_")
    return REPORTS_DIR / f"{safe_prefix}_{stamp}.{extension}"
