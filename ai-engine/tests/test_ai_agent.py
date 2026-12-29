"""Comprehensive offline tests for Phase 5 AI Quant Research Agent."""

from __future__ import annotations

from datetime import datetime, timedelta
import threading

from fastapi.testclient import TestClient
import numpy as np
import pandas as pd
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

import database
from ai_agent import (
    agent_core,
    agent_memory,
    agent_models,  # noqa: F401
    agent_router,
    agent_tools,
)
from ai_agent.agent_scheduler import JobAlreadyRunningError, ResearchScheduler
from ai_agent.market_analyzer import (
    assess_data_quality,
    enrich_research_indicators,
    resample_completed_candles,
)
from ai_agent.performance_evaluator import (
    compute_performance_metrics,
    run_long_only_backtest,
)
from ai_agent.regime_detector import classify_current_regime, compute_regime_series
from ai_agent.risk_analyst import (
    ACCEPTANCE_CANDIDATE,
    ACCEPTANCE_INSUFFICIENT,
    ACCEPTANCE_REJECTED,
    ACCEPTANCE_VALIDATED,
    evaluate_strategy_acceptance,
)
from ai_agent.strategy_optimizer import (
    build_experiment_plan,
    sample_parameter_candidates,
    score_is_val_only,
)
from ai_agent.strategy_researcher import (
    STRATEGY_CATALOG,
    evaluate_strategy_on_datasets,
)
import paper_models  # noqa: F401


def _make_synthetic_df(
    n: int = 360,
    *,
    trend: str = "up",
    start_price: float = 100.0,
    seed: int = 7,
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    start = datetime(2026, 10, 1, 0, 0, 0)
    timestamps = [start + timedelta(minutes=15 * i) for i in range(n)]

    if trend == "up":
        drift = 0.0012
        vol = 0.004
    elif trend == "down":
        drift = -0.0012
        vol = 0.004
    else:
        drift = 0.0
        vol = 0.006

    rets = rng.normal(drift, vol, n)
    closes = start_price * np.exp(np.cumsum(rets))
    opens = np.concatenate([[start_price], closes[:-1]])
    spread = np.abs(rng.normal(0.002, 0.001, n)) * closes
    highs = np.maximum(opens, closes) + spread
    lows = np.minimum(opens, closes) - spread
    volumes = rng.uniform(100, 1000, n)

    return pd.DataFrame(
        {
            "timestamp": timestamps,
            "open": opens,
            "high": highs,
            "low": lows,
            "close": closes,
            "volume": volumes,
        }
    )


@pytest.fixture()
def temp_db(tmp_path):
    db_file = tmp_path / "test_agent.db"
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    database.Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine, autoflush=False, autocommit=False)
    session = Session()

    # Seed 360 completed 15m candles for BTC/USDT and ETH/USDT
    for sym, seed, sp in [("BTC/USDT", 11, 50000.0), ("ETH/USDT", 22, 2500.0)]:
        df = _make_synthetic_df(360, trend="up", start_price=sp, seed=seed)
        rows = [
            database.MarketCandle(
                exchange="binance",
                symbol=sym,
                timeframe="15m",
                timestamp=r.timestamp.to_pydatetime(),
                open=float(r.open),
                high=float(r.high),
                low=float(r.low),
                close=float(r.close),
                volume=float(r.volume),
            )
            for r in df.itertuples(index=False)
        ]
        session.add_all(rows)
    session.commit()
    try:
        yield session, Session
    finally:
        session.close()
        engine.dispose()


def test_resample_drops_incomplete_trailing_bar():
    # 10 rows of 15m -> exactly 2 complete 1h bars (8 rows), drops 2 incomplete trailing rows
    df = _make_synthetic_df(10, trend="sideways")
    hourly = resample_completed_candles(df, "1h")
    assert len(hourly) == 2
    assert hourly.iloc[0]["open"] == pytest.approx(df.iloc[0]["open"])
    assert hourly.iloc[0]["close"] == pytest.approx(df.iloc[3]["close"])
    assert hourly.iloc[0]["high"] == pytest.approx(df.iloc[:4]["high"].max())


def test_data_quality_detects_duplicates_and_gaps():
    df = _make_synthetic_df(70)
    dup = pd.concat([df, df.iloc[[5]]], ignore_index=True)
    # Remove index 10 to introduce a gap
    dup = dup.drop(index=10).reset_index(drop=True)
    q = assess_data_quality(dup, timeframe="15m")
    assert q["duplicate_count"] == 1
    assert q["missing_intervals"] == 1
    assert any("duplicate" in msg.lower() for msg in q["issues"])


def test_regime_classifier_distinguishes_trends():
    up_df = enrich_research_indicators(_make_synthetic_df(200, trend="up", seed=1))
    down_df = enrich_research_indicators(_make_synthetic_df(200, trend="down", seed=2))
    side_df = enrich_research_indicators(_make_synthetic_df(200, trend="sideways", seed=3))

    up_reg = classify_current_regime(up_df)
    down_reg = classify_current_regime(down_df)
    side_reg = classify_current_regime(side_df)

    assert up_reg["primary_regime"] in ("BULLISH_TREND", "SIDEWAYS")
    assert down_reg["primary_regime"] in ("BEARISH_TREND", "SIDEWAYS")
    assert "explanation" in side_reg and len(side_reg["explanation"]) > 10

    # Strict determinism on small series
    assert classify_current_regime(up_df.iloc[:20])["primary_regime"] == "INSUFFICIENT_DATA"


def test_backtest_no_lookahead_and_costs_applied():
    df = _make_synthetic_df(40, trend="sideways", start_price=100.0, seed=99)
    # Force constant prices so fee + slippage cost is exact and transparent
    df["open"] = 100.0
    df["high"] = 100.5
    df["low"] = 99.5
    df["close"] = 100.0

    entry = pd.Series(False, index=df.index)
    exit_s = pd.Series(False, index=df.index)
    entry.iloc[5] = True  # Should fill at bar 6 open
    exit_s.iloc[10] = True  # Should exit at bar 11 open

    res = run_long_only_backtest(
        df,
        entry,
        exit_s,
        symbol="BTC/USDT",
        timeframe="15m",
        initial_capital=1000.0,
        position_fraction=0.50,
        fee_rate=0.001,
        slippage_bps=5.0,
    )
    assert res["metrics"]["trade_count"] == 1
    trade = res["trades"][0]
    assert trade["entry_price"] == pytest.approx(100.05, rel=1e-5)  # +5 bps adverse buy
    assert trade["exit_price"] == pytest.approx(99.95, rel=1e-5)  # -5 bps adverse sell
    assert trade["fees"] > 0.9  # ~0.1% on entry + ~0.1% on exit on ~500 notional
    assert trade["net_pnl"] < -1.4  # ~0.30% round-trip cost on 500 = ~-1.50
    assert res["metrics"]["profit_factor"] == 0.0

    # Look-ahead invariance test: mutating future bar 20+ must NOT alter trade exiting at bar 11
    df_mut = df.copy()
    df_mut.loc[20:, ["open", "high", "low", "close"]] = 9999.0
    res_mut = run_long_only_backtest(
        df_mut, entry, exit_s, symbol="BTC/USDT", timeframe="15m",
        initial_capital=1000.0, position_fraction=0.50, fee_rate=0.001, slippage_bps=5.0
    )
    assert res_mut["trades"][0]["net_pnl"] == trade["net_pnl"]


def test_conservative_stop_loss_before_take_profit_same_bar():
    df = _make_synthetic_df(15, trend="sideways", start_price=100.0)
    df["open"] = 100.0
    df["high"] = 100.2
    df["low"] = 99.8
    df["close"] = 100.0
    # Bar 5 touches BOTH stop (-2%) and TP (+2%) -> must exit via STOP_LOSS conservatively
    df.loc[5, "high"] = 110.0
    df.loc[5, "low"] = 90.0

    entry = pd.Series(False, index=df.index)
    exit_s = pd.Series(False, index=df.index)
    entry.iloc[2] = True  # fills at bar 3 open (100.0)

    res = run_long_only_backtest(
        df, entry, exit_s, symbol="BTC/USDT", timeframe="15m",
        initial_capital=1000.0, position_fraction=0.20,
        fee_rate=0.001, slippage_bps=0.0,
        fixed_stop_pct=2.0, fixed_tp_pct=2.0,
    )
    assert res["trades"][0]["exit_reason"] == "STOP_LOSS"
    assert res["trades"][0]["net_pnl"] < 0


def test_performance_metrics_drawdown_and_profit_factor():
    trades = [
        {"net_pnl": 10.0, "fees": 1.0, "slippage_cost": 0.5, "holding_bars": 4},
        {"net_pnl": -5.0, "fees": 1.0, "slippage_cost": 0.5, "holding_bars": 2},
        {"net_pnl": -5.0, "fees": 1.0, "slippage_cost": 0.5, "holding_bars": 3},
        {"net_pnl": 15.0, "fees": 1.0, "slippage_cost": 0.5, "holding_bars": 6},
    ]
    eq = [1010.0, 1005.0, 1000.0, 1015.0]
    m = compute_performance_metrics(
        trades=trades, equity_curve=eq, initial_capital=1000.0,
        bars_evaluated=40, bars_in_market=15, timeframe="1h",
    )
    assert m["profit_factor"] == pytest.approx(2.5, rel=1e-4)
    assert m["net_profit"] == pytest.approx(15.0, rel=1e-4)
    assert m["win_rate_pct"] == pytest.approx(50.0, rel=1e-4)
    assert m["max_consecutive_losses"] == 2
    assert m["max_drawdown_abs"] == pytest.approx(10.0, rel=1e-4)


def test_acceptance_gate_rejects_overfit_and_insufficient_samples():
    # High PF but only 5 trades -> MUST be INSUFFICIENT DATA
    res_ins = evaluate_strategy_acceptance(
        strategy_name="LuckyTinySample",
        is_metrics={"profit_factor": 2.0},
        val_metrics={"profit_factor": 1.8},
        oos_metrics={"profit_factor": 3.5, "trade_count": 5, "expectancy": 10.0, "net_profit": 50.0, "max_drawdown_pct": 2.0, "fees": 2.0, "gross_profit": 60.0},
        walk_forward={"windows": [{"trade_count": 5, "profit_factor": 2.0}]},
        regime_breakdown={},
        candle_count=500,
    )
    assert res_ins["acceptance_status"] == ACCEPTANCE_INSUFFICIENT

    # Profitable IS, unprofitable OOS -> MUST be REJECTED
    res_rej = evaluate_strategy_acceptance(
        strategy_name="OverfitStrategy",
        is_metrics={"profit_factor": 1.8},
        val_metrics={"profit_factor": 1.1},
        oos_metrics={"profit_factor": 0.72, "trade_count": 30, "expectancy": -1.5, "net_profit": -45.0, "max_drawdown_pct": 12.0, "fees": 10.0, "gross_profit": 40.0},
        walk_forward={"windows": [{"trade_count": 10, "profit_factor": 0.7}, {"trade_count": 10, "profit_factor": 0.8}]},
        regime_breakdown={},
        candle_count=1000,
    )
    assert res_rej["acceptance_status"] == ACCEPTANCE_REJECTED
    assert any("overfitting" in r.lower() for r in res_rej["rejection_reasons"])

    # Passes all thresholds -> VALIDATED FOR PAPER TRADING
    res_val = evaluate_strategy_acceptance(
        strategy_name="RobustTrend",
        is_metrics={"profit_factor": 1.4},
        val_metrics={"profit_factor": 1.3},
        oos_metrics={"profit_factor": 1.25, "trade_count": 25, "expectancy": 1.8, "net_profit": 45.0, "max_drawdown_pct": 8.0, "fees": 8.0, "gross_profit": 100.0},
        walk_forward={"windows": [{"trade_count": 10, "profit_factor": 1.2}, {"trade_count": 12, "profit_factor": 1.15}, {"trade_count": 8, "profit_factor": 0.9}]},
        regime_breakdown={"BULLISH_TREND": {"expectancy": 2.0}},
        candle_count=2000,
    )
    assert res_val["acceptance_status"] == ACCEPTANCE_VALIDATED

    # OOS PF 1.02 (>1.00 but <1.05) -> RESEARCH CANDIDATE
    res_cand = evaluate_strategy_acceptance(
        strategy_name="BorderlineStrat",
        is_metrics={"profit_factor": 1.1},
        val_metrics={"profit_factor": 1.05},
        oos_metrics={"profit_factor": 1.02, "trade_count": 22, "expectancy": 0.3, "net_profit": 6.6, "max_drawdown_pct": 9.0, "fees": 5.0, "gross_profit": 30.0},
        walk_forward={"windows": [{"trade_count": 10, "profit_factor": 1.1}, {"trade_count": 10, "profit_factor": 1.05}]},
        regime_breakdown={},
        candle_count=1500,
    )
    assert res_cand["acceptance_status"] == ACCEPTANCE_CANDIDATE


def test_optimizer_seed_reproducibility_and_constraints():
    spec = STRATEGY_CATALOG["ema_crossover"]
    c1 = sample_parameter_candidates(spec, max_candidates=5, seed=42)
    c2 = sample_parameter_candidates(spec, max_candidates=5, seed=42)
    assert c1 == c2
    for p in c1:
        assert p["fast_ema"] < p["slow_ema"]

    plan = build_experiment_plan(
        strategy_families=["ema_crossover", "rsi_momentum"],
        timeframes=["15m"],
        mode="OPTIMIZATION",
        max_experiments=6,
        seed=42,
    )
    assert len(plan) == 6
    assert score_is_val_only({"profit_factor": 1.5}, {"profit_factor": 1.3, "trade_count": 10, "max_drawdown_pct": 5.0}) > 0


def test_research_pipeline_and_duplicate_skipping(temp_db):
    session, _ = temp_db
    run1 = agent_memory.create_research_run(
        session, run_id="run-1", mode="RESEARCH",
        symbols=["BTC/USDT", "ETH/USDT"], timeframes=["15m"],
        strategy_families=["ema_crossover", "baseline_rsi65_momentum"],
        fee_rate=0.001, slippage_bps=5.0, research_capital=1000.0,
        random_seed=42, max_experiments=2,
    )
    out1 = agent_core.execute_research_pipeline_sync(
        session, run_id=run1.id, mode="RESEARCH",
        symbols=["BTC/USDT", "ETH/USDT"], timeframes=["15m"],
        strategy_families=["ema_crossover", "baseline_rsi65_momentum"],
        fee_rate=0.001, slippage_bps=5.0, research_capital=1000.0,
        max_experiments=2, random_seed=42, skip_duplicates=True,
    )
    assert out1["status"] == "COMPLETED"
    assert out1["total"] == 2
    assert out1["skipped"] == 0

    # Re-running identical config MUST skip duplicates from memory
    run2 = agent_memory.create_research_run(
        session, run_id="run-2", mode="RESEARCH",
        symbols=["BTC/USDT", "ETH/USDT"], timeframes=["15m"],
        strategy_families=["ema_crossover", "baseline_rsi65_momentum"],
        fee_rate=0.001, slippage_bps=5.0, research_capital=1000.0,
        random_seed=42, max_experiments=2,
    )
    out2 = agent_core.execute_research_pipeline_sync(
        session, run_id=run2.id, mode="RESEARCH",
        symbols=["BTC/USDT", "ETH/USDT"], timeframes=["15m"],
        strategy_families=["ema_crossover", "baseline_rsi65_momentum"],
        fee_rate=0.001, slippage_bps=5.0, research_capital=1000.0,
        max_experiments=2, random_seed=42, skip_duplicates=True,
    )
    assert out2["skipped"] == 2
    assert out2["total"] == 0


def test_scheduler_prevents_duplicates_and_supports_cancel():
    sched = ResearchScheduler()
    started = threading.Event()

    def slow_worker(pause_evt, stop_evt, progress_cb):
        started.set()
        for i in range(50):
            while not pause_evt.is_set() and not stop_evt.is_set():
                threading.Event().wait(0.02)
            if stop_evt.is_set():
                return
            progress_cb(i * 2.0, f"step {i}")
            threading.Event().wait(0.02)

    sched.start_job(run_id="job-a", mode="RESEARCH", worker=slow_worker)
    assert started.wait(timeout=2.0)

    with pytest.raises(JobAlreadyRunningError):
        sched.start_job(run_id="job-b", mode="RESEARCH", worker=slow_worker)

    p = sched.pause()
    assert p["status"] == "PAUSED"
    r = sched.resume()
    assert r["status"] == "RUNNING"
    c = sched.stop()
    assert c["status"] == "CANCELLING"
    sched._thread.join(timeout=2.0)
    assert sched.get_status()["job_status"] == "CANCELLED"


def test_chat_tool_restrictions_and_api_endpoints(temp_db):
    session, Session = temp_db

    # Ensure tool validation blocks unknown symbols and arbitrary SQL/shell strings
    with pytest.raises(ValueError):
        agent_tools.tool_analyze_market(session, symbol="DROP TABLE users;")

    assert "shell" not in agent_tools.READ_ONLY_TOOL_REGISTRY
    assert "exec" not in agent_tools.READ_ONLY_TOOL_REGISTRY

    # Mount isolated FastAPI app using temp_db
    from fastapi import FastAPI
    app = FastAPI()
    app.include_router(agent_router.router)

    def _override_db():
        db = Session()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[agent_router.get_db] = _override_db
    client = TestClient(app)

    r_status = client.get("/agent/status")
    assert r_status.status_code == 200
    assert r_status.json()["paper_trading_only"] is True
    assert r_status.json()["auto_execution_enabled"] is False
    assert r_status.json()["llm"]["chat_mode"] == "deterministic"

    r_bad_tf = client.get("/agent/analysis?timeframe=99m")
    assert r_bad_tf.status_code == 400

    r_bad_sym = client.get("/agent/analysis?symbol=FAKE/USDT")
    assert r_bad_sym.status_code == 400

    r_analysis = client.get("/agent/analysis?symbol=BTC/USDT&timeframe=15m")
    assert r_analysis.status_code == 200
    assert "BTC/USDT" in r_analysis.json()["symbols"]

    r_chat = client.post("/agent/chat", json={"question": "Why did the baseline strategy lose money?"})
    assert r_chat.status_code == 200
    chat_json = r_chat.json()
    assert chat_json["mode"] == "deterministic"
    assert chat_json["llm_used"] is False
    assert "explain_baseline" in chat_json["tools_used"]
    assert "0.356" in chat_json["reply"]

    # Paper portfolio must remain completely untouched (0 orders, 500.0 USDT default)
    r_mon = client.get("/agent/monitoring")
    assert r_mon.status_code == 200
    assert r_mon.json()["paper_trade_count"] == 0
    assert r_mon.json()["paper_equity"] == pytest.approx(500.0)

    r_404 = client.get("/agent/strategies/99999")
    assert r_404.status_code == 404

    r_report = client.get("/agent/report")
    assert r_report.status_code == 200
    assert "data_separation_notice" in r_report.json()

    # Export reproducible provenance record after seeding one real experiment
    run = agent_memory.create_research_run(
        session, run_id="exp-run-1", mode="RESEARCH",
        symbols=["BTC/USDT", "ETH/USDT"], timeframes=["15m"],
        strategy_families=["ema_crossover"], fee_rate=0.001, slippage_bps=5.0,
        research_capital=1000.0, random_seed=42, max_experiments=1,
    )
    agent_core.execute_research_pipeline_sync(
        session, run_id=run.id, mode="RESEARCH",
        symbols=["BTC/USDT", "ETH/USDT"], timeframes=["15m"],
        strategy_families=["ema_crossover"], fee_rate=0.001, slippage_bps=5.0,
        research_capital=1000.0, max_experiments=1, random_seed=42,
    )
    strats = client.get("/agent/strategies").json()["strategies"]
    assert len(strats) >= 1
    r_export = client.get(f"/agent/strategies/{strats[0]['id']}/export")
    assert r_export.status_code == 200
    exp = r_export.json()
    assert exp["schema_version"] == "1.0"
    assert "methodology" in exp and "assumptions" in exp and "provenance" in exp
    assert exp["provenance"]["experiment_hash"] == strats[0]["experiment_hash"]
