
import pandas as pd


def calculate_indicators(df):

    df = df.copy()

    # Exponential Moving Averages
    df["EMA_20"] = df["close"].ewm(
        span=20, adjust=False
    ).mean()

    df["EMA_50"] = df["close"].ewm(
        span=50, adjust=False
    ).mean()

    # Relative Strength Index
    delta = df["close"].diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1/14,
        adjust=False,
        min_periods=14
    ).mean()

    avg_loss = loss.ewm(
        alpha=1/14,
        adjust=False,
        min_periods=14
    ).mean()

    rs = avg_gain / avg_loss.replace(0, float("nan"))

    rsi = 100 - (100 / (1 + rs))
    zero_loss = avg_loss == 0
    rsi = rsi.where(~(zero_loss & (avg_gain > 0)), 100.0)
    rsi = rsi.where(~(zero_loss & (avg_gain == 0)), 50.0)
    df["RSI_14"] = rsi

    # MACD
    ema_12 = df["close"].ewm(
        span=12, adjust=False
    ).mean()

    ema_26 = df["close"].ewm(
        span=26, adjust=False
    ).mean()

    df["MACD"] = ema_12 - ema_26

    df["MACD_SIGNAL"] = df["MACD"].ewm(
        span=9, adjust=False
    ).mean()

    # Average True Range
    previous_close = df["close"].shift(1)

    true_range = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - previous_close).abs(),
            (df["low"] - previous_close).abs()
        ],
        axis=1
    ).max(axis=1)

    df["ATR_14"] = true_range.ewm(
        alpha=1/14,
        adjust=False,
        min_periods=14
    ).mean()

    return df
