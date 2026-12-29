
from historical_data import fetch_historical_data
from indicators import calculate_indicators

symbols = ["BTC/USDT", "ETH/USDT"]

for symbol in symbols:

    df = fetch_historical_data(
        symbol,
        timeframe="15m",
        limit=200
    )

    result = calculate_indicators(df)

    print(f"\n===== {symbol} =====")

    print(
        result[
            [
                "timestamp",
                "close",
                "EMA_20",
                "EMA_50",
                "RSI_14",
                "MACD",
                "MACD_SIGNAL",
                "ATR_14"
            ]
        ].tail(5).to_string(index=False)
    )
