
import pandas as pd

from config import BASE_DIR, build_report_path

FILES = {
    "Original Exit": BASE_DIR / "backtest_results.csv",
    "EMA 20 Exit": BASE_DIR / "backtest_exit_experiment.csv"
}


def load_strategy_data(strategy_name, file_path):

    df = pd.read_csv(file_path)

    if df.empty:
        raise ValueError(f"No trades found in {file_path}")

    df["entry_time"] = pd.to_datetime(
        df["entry_time"],
        utc=True
    )

    df["exit_time"] = pd.to_datetime(
        df["exit_time"],
        utc=True
    )

    # Group trades by the month they were closed.
    df["month"] = (
        df["exit_time"]
        .dt.strftime("%Y-%m")
    )

    df["strategy"] = strategy_name

    return df


def calculate_monthly_metrics(df):

    winning = df[df["net_pnl"] > 0]
    losing = df[df["net_pnl"] < 0]

    total_profit = winning["net_pnl"].sum()
    total_loss = abs(losing["net_pnl"].sum())

    total_trades = len(df)

    profit_factor = (
        total_profit / total_loss
        if total_loss > 0 else None
    )

    return {
        "total_trades": total_trades,
        "winning_trades": len(winning),
        "losing_trades": len(losing),
        "win_rate_percent": round(
            len(winning) / total_trades * 100, 2
        ),
        "net_pnl": round(df["net_pnl"].sum(), 2),
        "profit_factor": (
            round(profit_factor, 3)
            if profit_factor is not None else None
        )
    }


def main():

    print("\nQUANT AI MONTHLY STRATEGY ANALYSIS")
    print("=" * 70)

    all_data = []

    for strategy_name, file_path in FILES.items():

        df = load_strategy_data(
            strategy_name,
            file_path
        )

        all_data.append(df)

    combined = pd.concat(
        all_data,
        ignore_index=True
    )

    monthly_results = []

    for strategy_name in FILES:

        strategy_data = combined[
            combined["strategy"] == strategy_name
        ]

        for month, month_data in strategy_data.groupby("month"):

            metrics = calculate_monthly_metrics(
                month_data
            )

            monthly_results.append({
                "strategy": strategy_name,
                "month": month,
                **metrics
            })

    results = pd.DataFrame(monthly_results)

    results = results.sort_values(
        ["month", "strategy"]
    )

    print("\nMONTHLY PERFORMANCE")
    print("=" * 70)

    print(
        results.to_string(index=False)
    )

    print("\nMONTHLY P&L COMPARISON")
    print("=" * 70)

    pnl_comparison = results.pivot(
        index="month",
        columns="strategy",
        values="net_pnl"
    )

    pnl_comparison["EMA20 improvement"] = (
        pnl_comparison["EMA 20 Exit"]
        - pnl_comparison["Original Exit"]
    )

    print(pnl_comparison.round(2).to_string())

    print("\nMONTHLY ANALYSIS SUMMARY")
    print("=" * 70)

    if "EMA20 improvement" in pnl_comparison.columns:

        better_months = (
            pnl_comparison["EMA20 improvement"] > 0
        ).sum()

        worse_months = (
            pnl_comparison["EMA20 improvement"] < 0
        ).sum()

        print("Months EMA 20 performed better:", better_months)
        print("Months EMA 20 performed worse:", worse_months)

    monthly_path = build_report_path("monthly_strategy_results")
    comparison_path = build_report_path("monthly_pnl_comparison")

    results.to_csv(
        monthly_path,
        index=False
    )

    pnl_comparison.to_csv(
        comparison_path
    )

    print("\nFILES EXPORTED")
    print(f"1. {monthly_path}")
    print(f"2. {comparison_path}")


if __name__ == "__main__":
    main()
