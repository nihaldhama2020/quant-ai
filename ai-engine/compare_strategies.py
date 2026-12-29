
import pandas as pd

from config import BASE_DIR, build_report_path

BASELINE_FILE = BASE_DIR / "backtest_results.csv"
EXPERIMENT_FILE = BASE_DIR / "backtest_exit_experiment.csv"


def analyze_strategy(file_path, strategy_name):

    df = pd.read_csv(file_path)

    if df.empty:
        raise ValueError(f"{file_path} contains no trades.")

    winning = df[df["net_pnl"] > 0]
    losing = df[df["net_pnl"] < 0]

    total_profit = winning["net_pnl"].sum()
    total_loss = abs(losing["net_pnl"].sum())

    total_trades = len(df)

    profit_factor = (
        total_profit / total_loss
        if total_loss > 0 else None
    )

    summary = {
        "Strategy": strategy_name,
        "Total Trades": total_trades,
        "Winning Trades": len(winning),
        "Losing Trades": len(losing),
        "Win Rate (%)": round(
            len(winning) / total_trades * 100, 2
        ),
        "Net P&L": round(df["net_pnl"].sum(), 2),
        "Profit Factor": (
            round(profit_factor, 3)
            if profit_factor is not None else None
        ),
        "Average Win": round(
            winning["net_pnl"].mean(), 2
        ) if len(winning) else 0,
        "Average Loss": round(
            abs(losing["net_pnl"].mean()), 2
        ) if len(losing) else 0
    }

    coin_summary = (
        df.groupby("symbol")
        .agg(
            total_trades=("net_pnl", "count"),
            net_pnl=("net_pnl", "sum"),
            winning_trades=(
                "net_pnl",
                lambda x: (x > 0).sum()
            ),
            losing_trades=(
                "net_pnl",
                lambda x: (x < 0).sum()
            )
        )
        .reset_index()
    )

    coin_summary["win_rate_percent"] = (
        coin_summary["winning_trades"]
        / coin_summary["total_trades"]
        * 100
    )

    coin_summary["net_pnl"] = coin_summary[
        "net_pnl"
    ].round(2)

    coin_summary["win_rate_percent"] = coin_summary[
        "win_rate_percent"
    ].round(2)

    return summary, coin_summary


def main():

    print("\nQUANT AI STRATEGY COMPARISON")
    print("=" * 65)

    baseline, baseline_coins = analyze_strategy(
        BASELINE_FILE,
        "Original Exit"
    )

    experiment, experiment_coins = analyze_strategy(
        EXPERIMENT_FILE,
        "EMA 20 Exit"
    )

    comparison = pd.DataFrame([
        baseline,
        experiment
    ])

    print("\nOVERALL STRATEGY COMPARISON")
    print("=" * 65)

    print(
        comparison.to_string(index=False)
    )

    print("\nCOIN-WISE COMPARISON")
    print("=" * 65)

    merged = baseline_coins.merge(
        experiment_coins,
        on="symbol",
        how="outer",
        suffixes=("_baseline", "_ema20")
    )

    merged["pnl_improvement"] = (
        merged["net_pnl_ema20"]
        - merged["net_pnl_baseline"]
    ).round(2)

    print(merged.to_string(index=False))

    baseline_pnl = baseline["Net P&L"]
    experiment_pnl = experiment["Net P&L"]

    improvement = experiment_pnl - baseline_pnl

    print("\nEXPERIMENT VERDICT")
    print("=" * 65)

    print("Original strategy P&L:", baseline_pnl)
    print("EMA 20 exit P&L:", experiment_pnl)
    print("Difference:", round(improvement, 2))

    if improvement > 0:
        print(
            "EMA 20 exit reduced losses or improved profits "
            "in this historical sample."
        )

    elif improvement < 0:
        print(
            "EMA 20 exit performed worse in this sample."
        )

    else:
        print(
            "Both strategies produced the same net P&L."
        )

    print("\nThis is historical paper-trading research.")
    print("It does not establish future profitability.")

    overall_path = build_report_path("strategy_comparison_overall")
    by_coin_path = build_report_path("strategy_comparison_by_coin")

    comparison.to_csv(
        overall_path,
        index=False
    )

    merged.to_csv(
        by_coin_path,
        index=False
    )

    print("\nCOMPARISON FILES EXPORTED")
    print(f"1. {overall_path}")
    print(f"2. {by_coin_path}")


if __name__ == "__main__":
    main()
