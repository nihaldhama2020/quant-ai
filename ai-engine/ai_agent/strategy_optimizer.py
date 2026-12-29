"""Bounded, reproducible parameter candidate generator for Phase 5 optimization.

CPU-efficient design:
- Uses a fixed random seed for reproducible sampling.
- Enforces a strict experiment budget (never brute-forces thousands of runs).
- Validation ranking uses IS + Validation ONLY — untouched OOS is never used to
  pick parameters.
"""

from __future__ import annotations

import itertools
import random
from typing import Any

from ai_agent.strategy_researcher import STRATEGY_CATALOG, StrategySpec


def sample_parameter_candidates(
    spec: StrategySpec,
    *,
    max_candidates: int = 4,
    seed: int = 42,
    include_default: bool = True,
) -> list[dict[str, Any]]:
    """Return a bounded, reproducible list of unique parameter dicts for one strategy."""
    candidates: list[dict[str, Any]] = []
    seen: set[str] = set()

    def _add(params: dict[str, Any]) -> None:
        # Guard against invalid EMA pairs (fast >= slow)
        if "fast_ema" in params and "slow_ema" in params:
            if int(params["fast_ema"]) >= int(params["slow_ema"]):
                return
        if "entry_rsi_low" in params and "entry_rsi_high" in params:
            if float(params["entry_rsi_low"]) >= float(params["entry_rsi_high"]):
                return
        key = repr(sorted(params.items()))
        if key not in seen:
            seen.add(key)
            candidates.append(dict(params))

    if include_default:
        _add(spec.default_params)

    if len(candidates) >= max_candidates or not spec.param_space:
        return candidates[:max_candidates]

    keys = list(spec.param_space.keys())
    value_lists = [spec.param_space[k] for k in keys]
    all_combos = list(itertools.product(*value_lists))

    rng = random.Random(seed)
    rng.shuffle(all_combos)

    for combo in all_combos:
        if len(candidates) >= max_candidates:
            break
        merged = dict(spec.default_params)
        for k, v in zip(keys, combo):
            merged[k] = v
        _add(merged)

    return candidates[:max_candidates]


def build_experiment_plan(
    *,
    strategy_families: list[str] | None,
    timeframes: list[str],
    mode: str = "RESEARCH",
    max_experiments: int = 30,
    seed: int = 42,
) -> list[tuple[StrategySpec, str, dict[str, Any]]]:
    """Generate a bounded (StrategySpec, timeframe, params) plan."""
    families = strategy_families or list(STRATEGY_CATALOG.keys())
    specs = [STRATEGY_CATALOG[f] for f in families if f in STRATEGY_CATALOG]
    if not specs or not timeframes:
        return []

    plan: list[tuple[StrategySpec, str, dict[str, Any]]] = []
    if mode.upper() == "OPTIMIZATION":
        # Allocate candidates evenly across requested strategy/timeframe pairs
        slots = max(len(specs) * len(timeframes), 1)
        per_pair = max(1, min(6, max_experiments // slots))
        for tf in timeframes:
            for spec in specs:
                params_list = sample_parameter_candidates(
                    spec,
                    max_candidates=per_pair,
                    seed=seed + len(tf) * 17 + len(spec.family),
                    include_default=True,
                )
                for params in params_list:
                    if len(plan) >= max_experiments:
                        return plan
                    plan.append((spec, tf, params))
    else:
        for tf in timeframes:
            for spec in specs:
                if len(plan) >= max_experiments:
                    return plan
                plan.append((spec, tf, dict(spec.default_params)))

    return plan[:max_experiments]


def score_is_val_only(is_metrics: dict[str, Any], val_metrics: dict[str, Any]) -> float:
    """Rank candidates strictly by IS + Validation (never touches Final OOS)."""
    val_pf = float(val_metrics.get("profit_factor") or 0.0)
    is_pf = float(is_metrics.get("profit_factor") or 0.0)
    val_trades = int(val_metrics.get("trade_count") or 0)
    val_dd = float(val_metrics.get("max_drawdown_pct") or 0.0)

    if val_trades < 5:
        return -10.0 + val_pf * 0.1
    # Reward balanced validation PF, mild penalty for drawdown & huge IS-Val gap
    gap_penalty = max(0.0, is_pf - val_pf - 0.5) * 0.25
    return round(val_pf * 0.70 + min(is_pf, 3.0) * 0.30 - (val_dd / 100.0) - gap_penalty, 4)
