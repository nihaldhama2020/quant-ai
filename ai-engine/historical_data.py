
import ccxt
import pandas as pd

exchange = ccxt.binance({
    "enableRateLimit": True
})


def fetch_historical_data(symbol, timeframe="15m", limit=100):

    candles = exchange.fetch_ohlcv(
        symbol,
        timeframe=timeframe,
        limit=limit
    )

    df = pd.DataFrame(
        candles,
        columns=[
            "timestamp",
            "open",
            "high",
            "low",
            "close",
            "volume"
        ]
    )

    df["timestamp"] = pd.to_datetime(
        df["timestamp"],
        unit="ms",
        utc=True
    )

    return df


if __name__ == "__main__":

    for symbol in ["BTC/USDT", "ETH/USDT"]:

        try:
            data = fetch_historical_data(symbol)

            print(f"\nHistorical data for {symbol}")
            print(data.tail(5))

            print("\nTotal candles:", len(data))

        except Exception as error:
            print(f"Error fetching {symbol}: {error}")
