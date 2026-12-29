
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

INITIAL_CAPITAL = 10000.0
TRADE_ALLOCATION = 1000.0
FEE_RATE = 0.001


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


def calculate_max_drawdown(equity_curve):

    if not equity_curve:
        return 0.0

    equity = pd.Series(equity_curve, dtype=float)

    running_peak = equity.cummax()

    drawdown = (
        (equity - running_peak) / running_peak
    ) * 100

    return abs(float(drawdown.min()))


def run_backtest(df):

    if len(df) < 60:
        return {"error": "Not enough historical candles"}

    df = calculate_indicators(df)

    cash = INITIAL_CAPITAL
    position = None

    trades = []
    equity_curve = [INITIAL_CAPITAL]

    # Signals use completed candles.
    # Execution occurs at the next candle's open.

    for i in range(60, len(df) - 1):

        # Passing a 61-row view ending at i+1 keeps iloc[-2] equal to completed candle i
        # while avoiding O(N^2) full DataFrame copies.
        historical_data = df.iloc[i - 59:i + 2]

        signal = generate_signal(historical_data)

        execution_price = float(df.iloc[i + 1]["open"])

        if position is None:

            if signal["signal"] == "LONG":

                allocation = TRADE_ALLOCATION
                entry_fee = allocation * FEE_RATE

                required_cash = allocation + entry_fee

                if cash >= required_cash:

                    quantity = allocation / execution_price

                    cash -= required_cash

                    position = {
                        "entry_price": execution_price,
                        "quantity": quantity,
                        "allocation": allocation,
                        "entry_fee": entry_fee,
                        "entry_time": df.iloc[i + 1]["timestamp"]
                    }

        elif signal["signal"] != "LONG":

            exit_price = execution_price

            exit_value = position["quantity"] * exit_price

            exit_fee = exit_value * FEE_RATE

            gross_pnl = (
                exit_value - position["allocation"]
            )

            net_pnl = (
                gross_pnl
                - position["entry_fee"]
                - exit_fee
            )

            cash += exit_value - exit_fee

            trades.append({
                "entry_time": position["entry_time"],
                "exit_time": df.iloc[i + 1]["timestamp"],
                "entry_price": position["entry_price"],
                "exit_price": exit_price,
                "gross_pnl": gross_pnl,
                "entry_fee": position["entry_fee"],
                "exit_fee": exit_fee,
                "net_pnl": net_pnl,
                "return_percent": (
                    net_pnl / position["allocation"]
                ) * 100
            })

            position = None

        # Mark portfolio to market at candle close.

        current_close = float(df.iloc[i + 1]["close"])

        if position is not None:

            current_equity = (
                cash + position["quantity"] * current_close
            )

        else:
            current_equity = cash

        equity_curve.append(current_equity)

    # Close any remaining position at final candle close.

    if position is not None:

        final_price = float(df.iloc[-1]["close"])

        exit_value = position["quantity"] * final_price

        exit_fee = exit_value * FEE_RATE

        gross_pnl = (
            exit_value - position["allocation"]
        )

        net_pnl = (
            gross_pnl
            - position["entry_fee"]
            - exit_fee
        )

        cash += exit_value - exit_fee

        trades.append({
            "entry_time": position["entry_time"],
            "exit_time": df.iloc[-1]["timestamp"],
            "entry_price": position["entry_price"],
            "exit_price": final_price,
            "gross_pnl": gross_pnl,
            "entry_fee": position["entry_fee"],
            "exit_fee": exit_fee,
            "net_pnl": net_pnl,
            "return_percent": (
                net_pnl / position["allocation"]
            ) * 100
        })

        position = None

        equity_curve.append(cash)

    winning_trades = [
        trade for trade in trades
        if trade["net_pnl"] > 0
    ]

    losing_trades = [
        trade for trade in trades
        if trade["net_pnl"] < 0
    ]

    total_trades = len(trades)

    total_profit = sum(
        trade["net_pnl"] for trade in winning_trades
    )

    total_loss = abs(sum(
        trade["net_pnl"] for trade in losing_trades
    ))

    win_rate = (
        len(winning_trades) / total_trades * 100
        if total_trades else 0
    )

    profit_factor = (
        total_profit / total_loss
        if total_loss > 0 else None
    )

    average_win = (
        total_profit / len(winning_trades)
        if winning_trades else 0
    )

    average_loss = (
        total_loss / len(losing_trades)
        if losing_trades else 0
    )

    average_trade_return = (
        sum(trade["return_percent"] for trade in trades)
        / total_trades
        if total_trades else 0
    )

    max_consecutive_losses = 0
    current_losses = 0

    for trade in trades:

        if trade["net_pnl"] < 0:

            current_losses += 1

            max_consecutive_losses = max(
                max_consecutive_losses,
                current_losses
            )

        else:
            current_losses = 0

    max_drawdown = calculate_max_drawdown(equity_curve)

    final_capital = cash

    return {
        "initial_capital": round(INITIAL_CAPITAL, 2),
        "final_capital": round(final_capital, 2),
        "net_profit_loss": round(
            final_capital - INITIAL_CAPITAL, 2
        ),
        "total_trades": total_trades,
        "winning_trades": len(winning_trades),
        "losing_trades": len(losing_trades),
        "win_rate_percent": round(win_rate, 2),
        "profit_factor": (
            round(profit_factor, 2)
            if profit_factor is not None else None
        ),
        "average_winning_trade": round(average_win, 2),
        "average_losing_trade": round(average_loss, 2),
        "average_trade_return_percent": round(
            average_trade_return, 3
        ),
        "maximum_drawdown_percent": round(
            max_drawdown, 2
        ),
        "maximum_consecutive_losses": max_consecutive_losses,
        "total_winning_profit": round(total_profit, 2),
        "total_losing_loss": round(total_loss, 2),
        "trades": trades
    }


def main():

    db = SessionLocal()

    all_trades = []

    try:

        print("\nQUANT AI ADVANCED BACKTEST REPORT")
        print("=" * 50)

        for symbol in SYMBOLS:

            print(f"\nTesting: {symbol}")

            df = load_candles(db, symbol)

            print("Historical candles:", len(df))

            if df.empty:
                print("No historical data available.")
                continue

            result = run_backtest(df)

            if "error" in result:
                print(result["error"])
                continue

            print("\nPERFORMANCE METRICS")

            for key, value in result.items():

                if key != "trades":
                    print(f"{key}: {value}")

            print("\nTRADE HISTORY")

            if not result["trades"]:
                print("No trades executed.")

            for number, trade in enumerate(
                result["trades"], start=1
            ):

                print(
                    f"Trade {number}: "
                    f"Entry={trade['entry_price']:.4f}, "
                    f"Exit={trade['exit_price']:.4f}, "
                    f"Net P&L={trade['net_pnl']:.2f} USDT, "
                    f"Return={trade['return_percent']:.2f}%"
                )

                all_trades.append({
                    "symbol": symbol,
                    **trade
                })

            print("-" * 50)

        # Export all simulated trades to CSV.

        columns = [
            "symbol",
            "entry_time",
            "exit_time",
            "entry_price",
            "exit_price",
            "gross_pnl",
            "entry_fee",
            "exit_fee",
            "net_pnl",
            "return_percent"
        ]

        results_df = pd.DataFrame(
            all_trades,
            columns=columns
        )

        output_path = build_report_path("backtest_results")
        results_df.to_csv(
            output_path,
            index=False
        )

        print("\nCSV EXPORT SUCCESSFUL")
        print(f"File: {output_path}")
        print("Total exported trades:", len(all_trades))

    finally:
        db.close()


if __name__ == "__main__":
    main()
