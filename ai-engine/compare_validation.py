import pandas as pd

from config import BASE_DIR, build_report_path

original = pd.read_csv(BASE_DIR / "original_validation_results.csv")
ema20 = pd.read_csv(BASE_DIR / "validation_results.csv")

comparison = original.merge(
    ema20,
    on="symbol",
    suffixes=("_original", "_ema20")
)

comparison["pnl_improvement"] = (
    comparison["net_pnl_ema20"]
    - comparison["net_pnl_original"]
)

print("\nQUANT AI - VALIDATION COMPARISON")
print("-" * 65)

print(
    comparison[
        [
            "symbol",
            "net_pnl_original",
            "net_pnl_ema20",
            "pnl_improvement"
        ]
    ].round(2).to_string(index=False)
)

original_total = original["net_pnl"].sum()
ema20_total = ema20["net_pnl"].sum()

print("\nORIGINAL TOTAL:", round(original_total, 2))
print("EMA20 TOTAL:", round(ema20_total, 2))

print(
    "LOSS REDUCTION:",
    round(abs(original_total) - abs(ema20_total), 2)
)

output_path = build_report_path("validation_strategy_comparison")
comparison.to_csv(
    output_path,
    index=False
)

print(f"\nSaved: {output_path}")