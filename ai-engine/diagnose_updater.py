from config import DEFAULT_TIMEFRAME, EXCHANGE_ID, SYMBOLS
from database import MarketCandle, SessionLocal
from historical_data import fetch_historical_data

db = SessionLocal()

try:
    for symbol in SYMBOLS:

        df = fetch_historical_data(
            symbol,
            timeframe=DEFAULT_TIMEFRAME,
            limit=3
        )

        if len(df) < 2:
            print(f"\n{symbol}: Not enough candles returned by exchange.")
            continue

        exchange_latest = df.iloc[-2]["timestamp"]

        database_latest = (
            db.query(MarketCandle)
            .filter(
                MarketCandle.symbol == symbol,
                MarketCandle.timeframe == DEFAULT_TIMEFRAME,
                MarketCandle.exchange == EXCHANGE_ID
            )
            .order_by(MarketCandle.timestamp.desc())
            .first()
        )

        print(f"\n{symbol}")
        print("Binance latest completed candle:", exchange_latest)
        print(
            "Database latest candle:",
            database_latest.timestamp if database_latest else "NONE"
        )

finally:
    db.close()