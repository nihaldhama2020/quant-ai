from config import DEFAULT_TIMEFRAME, EXCHANGE_ID, SYMBOLS
from database import MarketCandle, SessionLocal

db = SessionLocal()

try:
    print("\nQUANT AI DATABASE REPORT\n")

    total = db.query(MarketCandle).count()

    print("Total candles:", total)

    for symbol in SYMBOLS:

        count = (
            db.query(MarketCandle)
            .filter(
                MarketCandle.exchange == EXCHANGE_ID,
                MarketCandle.symbol == symbol,
                MarketCandle.timeframe == DEFAULT_TIMEFRAME
            )
            .count()
        )

        print(f"{symbol}: {count} candles")

finally:
    db.close()