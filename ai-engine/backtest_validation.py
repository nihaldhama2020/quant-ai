import pandas as pd

from config import build_report_path
from database import SessionLocal, MarketCandle
from indicators import calculate_indicators
from signals import generate_signal


SYMBOLS = [
    "BTC/USDT",
    "ETH/USDT",
    "BNB/USDT",
    "SOL/USDT",
    "XRP/USDT"
]

TIMEFRAME = "15m"

INITIAL_CAPITAL = 10000
TRADE_ALLOCATION = 1000
FEE_RATE = 0.001

# Store/compare naive UTC to match SQLite DateTime column format.
VALIDATION_START = pd.Timestamp("2026-11-28 15:00:00").to_pydatetime()


def run_backtest(symbol):

    db = SessionLocal()

    try:

        candles = (
            db.query(MarketCandle)
            .filter(
                MarketCandle.symbol == symbol,
                MarketCandle.timeframe == TIMEFRAME,
                MarketCandle.exchange == "binance",
                MarketCandle.timestamp >= VALIDATION_START
            )
            .order_by(MarketCandle.timestamp.asc())
            .all()
        )

    finally:
        db.close()

    df = pd.DataFrame([
        {
            "timestamp": c.timestamp,
            "open": c.open,
            "high": c.high,
            "low": c.low,
            "close": c.close,
            "volume": c.volume
        }
        for c in candles
    ])

    if len(df) < 100:
        print(f"Insufficient data for {symbol}")
        return None

    df = calculate_indicators(df)

    cash = INITIAL_CAPITAL
    position = None
    trades = []

    for i in range(60, len(df) - 1):

        historical_data = df.iloc[i - 59:i + 2]

        signal = generate_signal(historical_data)

        current_candle = df.iloc[i]
        next_candle = df.iloc[i + 1]

        # Exit when signal candle closes below EMA 20.
        if position is not None:

            if current_candle["close"] < current_candle["EMA_20"]:

                exit_price = next_candle["open"]

                quantity = position["quantity"]

                exit_value = quantity * exit_price
                exit_fee = exit_value * FEE_RATE

                cash += exit_value - exit_fee

                net_pnl = (
                    (exit_price - position["entry_price"])
                    * quantity
                    - position["entry_fee"]
                    - exit_fee
                )

                trades.append({
                    "symbol": symbol,
                    "entry_price": position["entry_price"],
                    "exit_price": exit_price,
                    "net_pnl": net_pnl
                })

                position = None

        # Enter when LONG signal appears.
        if position is None and signal["signal"] == "LONG":

            entry_price = next_candle["open"]

            quantity = TRADE_ALLOCATION / entry_price

            entry_fee = TRADE_ALLOCATION * FEE_RATE

            if cash >= TRADE_ALLOCATION + entry_fee:

                cash -= TRADE_ALLOCATION + entry_fee

                position = {
                    "entry_price": entry_price,
                    "quantity": quantity,
                    "entry_fee": entry_fee
                }

    # Close any remaining position.
    if position is not None:

        exit_price = df.iloc[-1]["close"]

        quantity = position["quantity"]

        exit_value = quantity * exit_price
        exit_fee = exit_value * FEE_RATE

        cash += exit_value - exit_fee

        net_pnl = (
            (exit_price - position["entry_price"])
            * quantity
            - position["entry_fee"]
            - exit_fee
        )

        trades.append({
            "symbol": symbol,
            "entry_price": position["entry_price"],
            "exit_price": exit_price,
            "net_pnl": net_pnl
        })

    results = pd.DataFrame(trades)

    if results.empty:

        print(f"\n{symbol}: No trades")

        return {
            "symbol": symbol,
            "trades": 0,
            "wins": 0,
            "losses": 0,
            "win_rate": 0,
            "net_pnl": 0,
            "profit_factor": 0,
            "final_capital": INITIAL_CAPITAL
        }

    wins = results[results["net_pnl"] > 0]
    losses = results[results["net_pnl"] < 0]

    total_profit = wins["net_pnl"].sum()
    total_loss = abs(losses["net_pnl"].sum())

    profit_factor = (
        total_profit / total_loss
        if total_loss > 0 else 0
    )

    net_pnl = results["net_pnl"].sum()

    return {
        "symbol": symbol,
        "trades": len(results),
        "wins": len(wins),
        "losses": len(losses),
        "win_rate": len(wins) / len(results) * 100,
        "net_pnl": net_pnl,
        "profit_factor": profit_factor,
        "final_capital": INITIAL_CAPITAL + net_pnl
    }


if __name__ == "__main__":

    all_results = []

    print("\nQUANT AI - OUT-OF-SAMPLE VALIDATION")
    print("EMA 20 EXIT STRATEGY")
    print("-" * 55)

    for symbol in SYMBOLS:

        result = run_backtest(symbol)

        if result is not None:
            all_results.append(result)

    report = pd.DataFrame(all_results)

    print("\nCOIN-WISE RESULTS\n")

    print(report.round(2).to_string(index=False))

    output_path = build_report_path("validation_results")
    report.to_csv(
        output_path,
        index=False
    )

    print("\nTotal P&L:", round(report["net_pnl"].sum(), 2))

    print(f"\nSaved: {output_path}")