
def generate_signal(df, latest_is_completed=False):

    if len(df) < 60:
        return {
            "signal": "INSUFFICIENT_DATA",
            "reason": "Not enough historical candles"
        }

    # For raw exchange fetches (default), ignore the latest row because it may still be forming.
    # For completed candles read from SQLite, pass latest_is_completed=True to avoid double exclusion.
    row = df.iloc[-1] if latest_is_completed else df.iloc[-2]

    required = [
        "close", "EMA_20", "EMA_50",
        "RSI_14", "MACD", "MACD_SIGNAL", "ATR_14"
    ]

    if row[required].isna().any():
        return {
            "signal": "INSUFFICIENT_DATA",
            "reason": "Indicator values are incomplete"
        }

    bullish_trend = row["EMA_20"] > row["EMA_50"]
    bearish_trend = row["EMA_20"] < row["EMA_50"]

    # RSI 65 filter for LONG entries
    bullish_momentum = (
        row["MACD"] > row["MACD_SIGNAL"]
        and 65 <= row["RSI_14"] < 70
    )

    bearish_momentum = (
        row["MACD"] < row["MACD_SIGNAL"]
        and 30 < row["RSI_14"] < 50
    )

    if bullish_trend and bullish_momentum:
        signal = "LONG"
        reason = "Bullish trend with strong RSI momentum"

    elif bearish_trend and bearish_momentum:
        signal = "SHORT"
        reason = "Bearish trend and momentum aligned"

    else:
        signal = "NEUTRAL"
        reason = "Trend and momentum are not sufficiently aligned"

    result = {
        "signal": signal,
        "reason": reason,
        "price": round(float(row["close"]), 4),
        "rsi": round(float(row["RSI_14"]), 2),
        "ema_20": round(float(row["EMA_20"]), 4),
        "ema_50": round(float(row["EMA_50"]), 4),
        "macd": round(float(row["MACD"]), 4),
        "macd_signal": round(float(row["MACD_SIGNAL"]), 4),
        "atr": round(float(row["ATR_14"]), 4)
    }

    if "timestamp" in row.index and row["timestamp"] is not None:
        ts = row["timestamp"]
        result["candle_timestamp"] = ts.isoformat() if hasattr(ts, "isoformat") else str(ts)

    return result
