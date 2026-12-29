
import ccxt

exchange = ccxt.binance({
    "enableRateLimit": True
})


def get_market_data(symbol):
    ticker = exchange.fetch_ticker(symbol)

    return {
        "symbol": symbol,
        "last_price": ticker["last"],
        "24h_change_percent": ticker["percentage"],
        "24h_high": ticker["high"],
        "24h_low": ticker["low"],
        "24h_volume": ticker["quoteVolume"]
    }


if __name__ == "__main__":
    for symbol in ["BTC/USDT", "ETH/USDT"]:
        try:
            print(get_market_data(symbol))
        except Exception as error:
            print(f"Error fetching {symbol}: {error}")
