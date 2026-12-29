"""Strategy risk analysis, overfitting detection, and acceptance gate.

Uses transparent, documented thresholds so weak or overfit strategies are
never marked validated even if historical return looks attractive.
"""

from __future__ import annotations

from typing import Any

# Transparent, documented acceptance thresholds (Phase 5)
MIN_TRADES_FOR_CANDIDATE = 15
MIN_TRADES_FOR_VALIDATION = 20
MIN_CANDIDATE_OOS_PF = 1.00
MIN_VALIDATED_OOS_PF = 1.05
MAX_CANDIDATE_OOS_DD_PCT = 20.0
MAX_VALIDATED_OOS_DD_PCT = 15.0
MIN_WF_STABILITY_PCT = 60.0
MAX_IS_OOS_OVERFIT_RATIO = 2.5

ACCEPTANCE_REJECTED = "REJECTED"
ACCEPTANCE_INSUFFICIENT = "INSUFFICIENT DATA"
ACCEPTANCE_CANDIDATE = "RESEARCH CANDIDATE"
ACCEPTANCE_VALIDATED = "VALIDATED FOR PAPER TRADING"


def evaluate_strategy_acceptance(
    *,
    strategy_name: str,
    is_metrics: dict[str, Any],
    val_metrics: dict[str, Any],
    oos_metrics: dict[str, Any],
    walk_forward: dict[str, Any],
    regime_breakdown: dict[str, Any],
    candle_count: int,
) -> dict[str, Any]:
    """Classify strategy into one of four transparent validation statuses."""
    is_pf = is_metrics.get("profit_factor")
    val_pf = val_metrics.get("profit_factor")
    oos_pf = oos_metrics.get("profit_factor")
    oos_trades = int(oos_metrics.get("trade_count", 0))
    oos_exp = float(oos_metrics.get("expectancy", 0.0) or 0.0)
    oos_dd = float(oos_metrics.get("max_drawdown_pct", 0.0) or 0.0)
    oos_net = float(oos_metrics.get("net_profit", 0.0) or 0.0)
    oos_consec_loss = int(oos_metrics.get("max_consecutive_losses", 0))
    fees = float(oos_metrics.get("fees", 0.0) or 0.0)
    gross_profit = float(oos_metrics.get("gross_profit", 0.0) or 0.0)

    wf_windows = walk_forward.get("windows", [])
    wf_valid_windows = [w for w in wf_windows if w.get("trade_count", 0) >= 5]
    wf_profitable = [w for w in wf_valid_windows if (w.get("profit_factor") or 0.0) > 1.0]
    wf_stability_pct = (
        (len(wf_profitable) / len(wf_valid_windows)) * 100.0 if wf_valid_windows else 0.0
    )

    overfit_ratio: float | None = None
    if is_pf is not None and oos_pf is not None and oos_pf > 0:
        overfit_ratio = round(is_pf / oos_pf, 3)

    rejection_reasons: list[str] = []
    warnings: list[str] = []

    if candle_count < 200:
        rejection_reasons.append(f"Insufficient candle count ({candle_count} < 200)")

    if oos_trades < MIN_TRADES_FOR_CANDIDATE:
        rejection_reasons.append(
            f"Insufficient OOS trade sample ({oos_trades} trades < {MIN_TRADES_FOR_CANDIDATE} minimum)"
        )

    if oos_pf is None or oos_pf <= MIN_CANDIDATE_OOS_PF:
        rejection_reasons.append(
            f"OOS Profit Factor ({oos_pf}) is not above {MIN_CANDIDATE_OOS_PF:.2f} after costs"
        )

    if oos_exp <= 0:
        rejection_reasons.append(f"OOS expectancy ({oos_exp:.4f}) is non-positive after costs")

    if oos_dd > MAX_CANDIDATE_OOS_DD_PCT:
        rejection_reasons.append(
            f"OOS max drawdown ({oos_dd:.2f}%) exceeds {MAX_CANDIDATE_OOS_DD_PCT:.1f}% limit"
        )

    if is_pf is not None and is_pf > 1.10 and (oos_pf is None or oos_pf < 0.95):
        rejection_reasons.append(
            f"Likely overfitting: profitable in-sample (PF {is_pf:.2f}) but unprofitable OOS (PF {oos_pf})"
        )

    if overfit_ratio is not None and overfit_ratio > MAX_IS_OOS_OVERFIT_RATIO:
        warnings.append(
            f"IS-to-OOS PF ratio is {overfit_ratio:.2f}x (> {MAX_IS_OOS_OVERFIT_RATIO:.1f}x degradation threshold)"
        )

    if oos_consec_loss >= 8:
        warnings.append(f"High losing streak observed ({oos_consec_loss} consecutive OOS losses)")

    if gross_profit > 0 and fees > gross_profit * 0.6:
        warnings.append(
            f"Heavy transaction fee drag: OOS fees ({fees:.2f}) consume >60% of gross profit ({gross_profit:.2f})"
        )

    # Identify best and worst regimes from actual trade outcomes
    best_regime = None
    worst_regime = None
    if regime_breakdown:
        sorted_regs = sorted(regime_breakdown.items(), key=lambda kv: kv[1].get("expectancy", 0.0))
        worst_regime = sorted_regs[0][0]
        best_regime = sorted_regs[-1][0]
        if sorted_regs[0][1].get("expectancy", 0.0) < 0 and sorted_regs[-1][1].get("expectancy", 0.0) > 0:
            warnings.append(
                f"Regime sensitive: positive expectancy in {best_regime} but negative in {worst_regime}"
            )

    # Determine status strictly following thresholds
    if candle_count < 200 or oos_trades < MIN_TRADES_FOR_CANDIDATE:
        status = ACCEPTANCE_INSUFFICIENT
        recommendation = (
            f"{strategy_name} has insufficient out-of-sample trades ({oos_trades}) for statistical confidence. "
            "Do not validate for paper trading; collect more data or evaluate a broader timeframe."
        )
    elif (
        oos_pf is not None
        and oos_pf >= MIN_VALIDATED_OOS_PF
        and oos_exp > 0
        and oos_net > 0
        and oos_dd <= MAX_VALIDATED_OOS_DD_PCT
        and oos_trades >= MIN_TRADES_FOR_VALIDATION
        and len(wf_valid_windows) >= 2
        and wf_stability_pct >= MIN_WF_STABILITY_PCT
        and (overfit_ratio is None or overfit_ratio <= MAX_IS_OOS_OVERFIT_RATIO)
    ):
        status = ACCEPTANCE_VALIDATED
        recommendation = (
            f"{strategy_name} passed all Phase 5 historical validation thresholds "
            f"(OOS PF={oos_pf:.2f}, OOS Return={oos_metrics.get('net_return_pct', 0):.2f}%, "
            f"OOS DD={oos_dd:.2f}%, {oos_trades} trades, WF stability={wf_stability_pct:.0f}%). "
            "Eligible for manual forward paper-trading monitoring only (no auto-execution)."
        )
    elif (
        oos_pf is not None
        and oos_pf > MIN_CANDIDATE_OOS_PF
        and oos_exp > 0
        and oos_dd <= MAX_CANDIDATE_OOS_DD_PCT
        and oos_trades >= MIN_TRADES_FOR_CANDIDATE
    ):
        status = ACCEPTANCE_CANDIDATE
        unmet = []
        if oos_pf < MIN_VALIDATED_OOS_PF:
            unmet.append(f"OOS PF {oos_pf:.2f} < {MIN_VALIDATED_OOS_PF:.2f}")
        if oos_trades < MIN_TRADES_FOR_VALIDATION:
            unmet.append(f"OOS trades {oos_trades} < {MIN_TRADES_FOR_VALIDATION}")
        if oos_dd > MAX_VALIDATED_OOS_DD_PCT:
            unmet.append(f"OOS DD {oos_dd:.2f}% > {MAX_VALIDATED_OOS_DD_PCT:.1f}%")
        if len(wf_valid_windows) < 2 or wf_stability_pct < MIN_WF_STABILITY_PCT:
            unmet.append(f"WF stability {wf_stability_pct:.0f}% < {MIN_WF_STABILITY_PCT:.0f}%")
        if overfit_ratio is not None and overfit_ratio > MAX_IS_OOS_OVERFIT_RATIO:
            unmet.append(f"IS/OOS ratio {overfit_ratio:.2f}x > {MAX_IS_OOS_OVERFIT_RATIO:.1f}x")

        recommendation = (
            f"{strategy_name} achieved OOS PF {oos_pf:.2f} (> 1.00) after costs with {oos_trades} trades, "
            f"but remains a RESEARCH CANDIDATE because: {'; '.join(unmet)}."
        )
    else:
        status = ACCEPTANCE_REJECTED
        reason_text = "; ".join(rejection_reasons[:3]) if rejection_reasons else "Failed validation criteria"
        if best_regime and worst_regime and best_regime != worst_regime:
            extra = f" Best regime was {best_regime}; weakest was {worst_regime}."
        else:
            extra = ""
        recommendation = f"Rejected: {reason_text}.{extra}"

    return {
        "acceptance_status": status,
        "recommendation": recommendation,
        "rejection_reasons": rejection_reasons,
        "warnings": warnings,
        "risk_metrics": {
            "is_profit_factor": is_pf,
            "val_profit_factor": val_pf,
            "oos_profit_factor": oos_pf,
            "overfit_ratio": overfit_ratio,
            "wf_valid_windows": len(wf_valid_windows),
            "wf_profitable_windows": len(wf_profitable),
            "wf_stability_pct": round(wf_stability_pct, 2),
            "oos_max_drawdown_pct": oos_dd,
            "oos_max_consecutive_losses": oos_consec_loss,
            "fee_to_gross_profit_ratio": round(fees / gross_profit, 3) if gross_profit > 0 else None,
            "best_regime": best_regime,
            "worst_regime": worst_regime,
        },
        "thresholds": {
            "min_trades_candidate": MIN_TRADES_FOR_CANDIDATE,
            "min_trades_validated": MIN_TRADES_FOR_VALIDATION,
            "min_oos_pf_candidate": MIN_CANDIDATE_OOS_PF,
            "min_oos_pf_validated": MIN_VALIDATED_OOS_PF,
            "max_oos_dd_candidate_pct": MAX_CANDIDATE_OOS_DD_PCT,
            "max_oos_dd_validated_pct": MAX_VALIDATED_OOS_DD_PCT,
            "min_wf_stability_pct": MIN_WF_STABILITY_PCT,
            "max_overfit_ratio": MAX_IS_OOS_OVERFIT_RATIO,
        },
    }
