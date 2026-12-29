from config import DEFAULT_TIMEFRAME, EXCHANGE_ID, SYMBOLS
from database import MarketCandle, SessionLocal
from historical_data import fetch_historical_data
from sqlalchemy.dialects.sqlite import insert

symbols = SYMBOLS
timeframe = DEFAULT_TIMEFRAME


def save_candles():

    db = SessionLocal()

    try:
        for symbol in symbols:

            print(f"\nDownloading {symbol}...")

            df = fetch_historical_data(
                symbol,
                timeframe=timeframe,
                limit=1000
            )

            # Exclude the currently forming candle so partial OHLCV never pollutes SQLite.
            df = df.iloc[:-1].copy()

            if df.empty:
                print(f"{symbol}: No completed candles available.")
                continue

            records = []

            for _, row in df.iterrows():

                records.append({
                    "exchange": EXCHANGE_ID,
                    "symbol": symbol,
                    "timeframe": timeframe,
                    "timestamp": row["timestamp"].to_pydatetime().replace(tzinfo=None),
                    "open": float(row["open"]),
                    "high": float(row["high"]),
                    "low": float(row["low"]),
                    "close": float(row["close"]),
                    "volume": float(row["volume"])
                })

            statement = insert(MarketCandle).values(records)

            statement = statement.on_conflict_do_nothing(
                index_elements=[
                    "exchange",
                    "symbol",
                    "timeframe",
                    "timestamp"
                ]
            )

            result = db.execute(statement)
            db.commit()

            print(
                f"{symbol}: {result.rowcount} new candles saved."
            )

    except Exception as error:
        db.rollback()
        print("Error saving market data:", error)

    finally:
        db.close()


if __name__ == "__main__":
    save_candles()