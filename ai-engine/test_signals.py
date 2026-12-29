
from historical_data import fetch_historical_data
from indicators import calculate_indicators
from signals import generate_signal

symbols = ["BTC/USDT", "ETH/USDT"]

for symbol in symbols:

    print(f"\n========== {symbol} ==========")

    df = fetch_historical_data(
        symbol,
        timeframe="15m",
        limit=200
    )

    df = calculate_indicators(df)

    result = generate_signal(df)

    print("Trading Signal:", result["signal"])
    print("Reason:", result["reason"])

    if "price" in result:
        for key, value in result.items():
            if key not in ["signal", "reason"]:
                print(f"{key}: {value}")
