
from datetime import datetime, timedelta, timezone
import time

from historical_data import exchange
from database import SessionLocal, MarketCandle
from sqlalchemy.dialects.sqlite import insert


SYMBOLS = [
    "BTC/USDT",
    "ETH/USDT",
    "BNB/USDT",
    "SOL/USDT",
    "XRP/USDT"
]

TIMEFRAME = "15m"
DAYS = 90
BATCH_SIZE = 1000

INTERVAL_MS = 15 * 60 * 1000


def backfill_symbol(symbol):

    db = SessionLocal()

    try:
        now = datetime.now(timezone.utc)

        start_time = now - timedelta(days=DAYS)

        since = int(start_time.timestamp() * 1000)

        # Exclude the currently forming 15-minute candle.
        current_candle_start = (
            int(now.timestamp() * 1000) // INTERVAL_MS
        ) * INTERVAL_MS

        total_saved = 0

        print(f"\nDownloading {symbol}...")

        while since < current_candle_start:

            candles = exchange.fetch_ohlcv(
                symbol,
                timeframe=TIMEFRAME,
                since=since,
                limit=BATCH_SIZE
            )

            if not candles:
                break

            records = []

            for candle in candles:

                timestamp = candle[0]

                if timestamp >= current_candle_start:
                    continue

                records.append({
                    "exchange": "binance",
                    "symbol": symbol,
                    "timeframe": TIMEFRAME,
                    "timestamp": datetime.fromtimestamp(
                        timestamp / 1000,
                        tz=timezone.utc
                    ).replace(tzinfo=None),
                    "open": float(candle[1]),
                    "high": float(candle[2]),
                    "low": float(candle[3]),
                    "close": float(candle[4]),
                    "volume": float(candle[5])
                })

            if records:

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

                saved = result.rowcount
                total_saved += saved

                print(
                    f"{symbol}: {saved} new candles saved. "
                    f"Total: {total_saved}"
                )

            last_timestamp = candles[-1][0]

            next_since = last_timestamp + INTERVAL_MS

            if next_since <= since:
                break

            since = next_since

            time.sleep(0.1)

        print(f"{symbol}: Backfill completed. New candles: {total_saved}")

    except Exception as error:

        db.rollback()
        print(f"{symbol}: ERROR - {error}")

    finally:
        db.close()


if __name__ == "__main__":

    print("QUANT AI - 90 DAY HISTORICAL BACKFILL")
    print("Timeframe:", TIMEFRAME)
    print("Target history:", DAYS, "days")

    for symbol in SYMBOLS:
        backfill_symbol(symbol)

    print("\nHistorical backfill process finished.")
