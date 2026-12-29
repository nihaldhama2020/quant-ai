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


def load_candles(db, symbol):

    candles = (
        db.query(MarketCandle)
        .filter(
            MarketCandle.symbol == symbol,
            MarketCandle.timeframe == TIMEFRAME,
            MarketCandle.exchange == "binance"
        )
        .order_by(MarketCandle.timestamp.asc())
        .all()
    )

    return pd.DataFrame([
        {
            "timestamp": candle.timestamp,
            "open": candle.open,
            "high": candle.high,
            "low": candle.low,
            "close": candle.close,
            "volume": candle.volume
        }
        for candle in candles
    ])


def diagnose_trades(df, symbol):

    if len(df) < 60:
        print(f"{symbol}: Insufficient historical data.")
        return []

    df = calculate_indicators(df)

    position = None
    trades = []

    for i in range(60, len(df) - 1):

        historical_data = df.iloc[i - 59:i + 2]

        signal = generate_signal(historical_data)

        signal_candle = df.iloc[i]
        execution_candle = df.iloc[i + 1]

        execution_price = float(execution_candle["open"])

        if position is None:

            if signal["signal"] == "LONG":

                position = {
                    "symbol": symbol,
                    "entry_time": execution_candle["timestamp"],
                    "entry_price": execution_price,
                    "entry_ema_20": float(signal_candle["EMA_20"]),
                    "entry_ema_50": float(signal_candle["EMA_50"]),
                    "entry_rsi": float(signal_candle["RSI_14"]),
                    "entry_macd": float(signal_candle["MACD"]),
                    "entry_macd_signal": float(signal_candle["MACD_SIGNAL"]),
                    "entry_atr": float(signal_candle["ATR_14"])
                }

        elif signal["signal"] != "LONG":

            exit_price = execution_price

            gross_return = (
                (exit_price - position["entry_price"])
                / position["entry_price"]
            ) * 100

            net_return = gross_return - 0.2

            exit_reason = signal["signal"]

            duration = (
                execution_candle["timestamp"]
                - position["entry_time"]
            ).total_seconds() / 60

            trades.append({
                **position,
                "exit_time": execution_candle["timestamp"],
                "exit_price": exit_price,
                "exit_ema_20": float(signal_candle["EMA_20"]),
                "exit_ema_50": float(signal_candle["EMA_50"]),
                "exit_rsi": float(signal_candle["RSI_14"]),
                "exit_macd": float(signal_candle["MACD"]),
                "exit_macd_signal": float(signal_candle["MACD_SIGNAL"]),
                "exit_atr": float(signal_candle["ATR_14"]),
                "gross_return_percent": gross_return,
                "net_return_percent": net_return,
                "duration_minutes": duration,
                "exit_reason": exit_reason
            })

            position = None

    if position is not None:

        final_candle = df.iloc[-1]

        exit_price = float(final_candle["close"])

        gross_return = (
            (exit_price - position["entry_price"])
            / position["entry_price"]
        ) * 100

        net_return = gross_return - 0.2

        duration = (
            final_candle["timestamp"]
            - position["entry_time"]
        ).total_seconds() / 60

        trades.append({
            **position,
            "exit_time": final_candle["timestamp"],
            "exit_price": exit_price,
            "exit_ema_20": float(final_candle["EMA_20"]),
            "exit_ema_50": float(final_candle["EMA_50"]),
            "exit_rsi": float(final_candle["RSI_14"]),
            "exit_macd": float(final_candle["MACD"]),
            "exit_macd_signal": float(final_candle["MACD_SIGNAL"]),
            "exit_atr": float(final_candle["ATR_14"]),
            "gross_return_percent": gross_return,
            "net_return_percent": net_return,
            "duration_minutes": duration,
            "exit_reason": "END_OF_DATA"
        })

    return trades


def main():

    db = SessionLocal()

    all_trades = []

    try:

        print("\nQUANT AI ADVANCED TRADE DIAGNOSTICS")
        print("=" * 60)

        for symbol in SYMBOLS:

            df = load_candles(db, symbol)

            print(f"\nAnalyzing {symbol}")
            print("Historical candles:", len(df))

            trades = diagnose_trades(df, symbol)

            all_trades.extend(trades)

            print("Trades analyzed:", len(trades))

        if not all_trades:

            print("\nNo trades found.")
            return

        results = pd.DataFrame(all_trades)

        print("\nEXIT REASON ANALYSIS")

        print(
            results.groupby("exit_reason")[
                "net_return_percent"
            ].agg(["count", "mean", "sum"]).round(3)
        )

        results["outcome"] = results[
            "net_return_percent"
        ].apply(
            lambda value: "WIN" if value > 0 else "LOSS"
        )

        print("\nWINNING VS LOSING TRADE ANALYSIS")

        print(
            results.groupby("outcome")[
                [
                    "entry_rsi",
                    "exit_rsi",
                    "entry_ema_20",
                    "exit_ema_20",
                    "entry_ema_50",
                    "exit_ema_50",
                    "entry_atr",
                    "exit_atr"
                ]
            ].mean().round(4)
        )

        print("\nEXIT INDICATOR ANALYSIS")

        print(
            results.groupby("exit_reason")[
                ["exit_rsi", "exit_ema_20", "exit_ema_50", "exit_atr"]
            ].mean().round(4)
        )

        output_path = build_report_path("trade_diagnostics")
        results.to_csv(
            output_path,
            index=False
        )

        print("\nDIAGNOSTICS EXPORTED")
        print(f"File: {output_path}")
        print("Total trades:", len(results))

    finally:
        db.close()


if __name__ == "__main__":
    main()