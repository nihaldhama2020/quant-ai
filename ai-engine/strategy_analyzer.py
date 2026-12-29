
import pandas as pd

from config import BASE_DIR

FILE_NAME = BASE_DIR / "backtest_results.csv"


def analyze_strategy():

    try:
        df = pd.read_csv(FILE_NAME)

    except FileNotFoundError:
        print("Backtest CSV file not found.")
        return

    if df.empty:
        print("No trade records available.")
        return

    print("\nQUANT AI STRATEGY PERFORMANCE ANALYZER")
    print("=" * 55)

    total_trades = len(df)

    winning = df[df["net_pnl"] > 0]
    losing = df[df["net_pnl"] < 0]
    breakeven = df[df["net_pnl"] == 0]

    total_profit = winning["net_pnl"].sum()
    total_loss = abs(losing["net_pnl"].sum())

    net_pnl = df["net_pnl"].sum()

    win_rate = (
        len(winning) / total_trades * 100
    )

    profit_factor = (
        total_profit / total_loss
        if total_loss > 0 else None
    )

    average_win = (
        winning["net_pnl"].mean()
        if not winning.empty else 0
    )

    average_loss = (
        abs(losing["net_pnl"].mean())
        if not losing.empty else 0
    )

    print("\nOVERALL PERFORMANCE")

    print("Total trades:", total_trades)
    print("Winning trades:", len(winning))
    print("Losing trades:", len(losing))
    print("Breakeven trades:", len(breakeven))

    print(f"Win rate: {win_rate:.2f}%")
    print(f"Total winning profit: {total_profit:.2f} USDT")
    print(f"Total losing amount: {total_loss:.2f} USDT")
    print(f"Net P&L: {net_pnl:.2f} USDT")

    if profit_factor is not None:
        print(f"Profit factor: {profit_factor:.2f}")
    else:
        print("Profit factor: Not available")

    print(f"Average winning trade: {average_win:.2f} USDT")
    print(f"Average losing trade: {average_loss:.2f} USDT")

    print("\nPERFORMANCE BY CRYPTOCURRENCY")

    summary = df.groupby("symbol").agg(
        total_trades=("net_pnl", "count"),
        net_pnl=("net_pnl", "sum"),
        average_pnl=("net_pnl", "mean"),
        winning_trades=(
            "net_pnl",
            lambda x: (x > 0).sum()
        ),
        losing_trades=(
            "net_pnl",
            lambda x: (x < 0).sum()
        )
    )

    summary["win_rate_percent"] = (
        summary["winning_trades"]
        / summary["total_trades"] * 100
    )

    print(
        summary.round(2).to_string()
    )

    best_coin = summary["net_pnl"].idxmax()
    worst_coin = summary["net_pnl"].idxmin()

    print("\nBEST PERFORMING CRYPTO:", best_coin)
    print(
        f"Net P&L: {summary.loc[best_coin, 'net_pnl']:.2f} USDT"
    )

    print("\nWORST PERFORMING CRYPTO:", worst_coin)
    print(
        f"Net P&L: {summary.loc[worst_coin, 'net_pnl']:.2f} USDT"
    )

    print("\nSTRATEGY VERDICT")

    if net_pnl > 0 and profit_factor is not None and profit_factor > 1:
        print("Positive historical result in this sample.")

    elif net_pnl < 0:
        print("Current strategy is losing in this sample.")

    else:
        print("Strategy performance is approximately breakeven.")

    print("\nAnalysis completed.")


if __name__ == "__main__":
    analyze_strategy()
