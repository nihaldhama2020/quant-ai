"""Simulated spot LONG-only paper-trading engine for QUANT AI.

Strict guarantees:
- Paper trading only (no exchange private APIs, no real orders).
- FastAPI remains the sole SQLite writer; an in-process Lock serializes writes.
- Every rejected order is persisted in paper_orders with its rejection reason.
- SELL/close orders remain allowed even when BUY trading is halted.
"""

from datetime import datetime, timezone
import json
import math
import threading
from typing import Callable

from sqlalchemy import desc
from sqlalchemy.orm import Session

import config
from database import MarketCandle
from paper_models import (
    PaperEquitySnapshot,
    PaperOrder,
    PaperPortfolio,
    PaperPosition,
    PaperTrade,
    utc_now_naive,
)
from paper_risk import (
    RiskLimits,
    evaluate_halt_state,
    validate_buy_order,
    validate_sell_order,
)

# Serializes paper-trading writes inside the single FastAPI SQLite writer process.
_write_lock = threading.Lock()

DUST_QTY_EPSILON = 1e-10
VALID_PRICE_SOURCES = ("latest_candle", "ticker")
PriceProvider = Callable[[str], float]


class PaperTradingError(Exception):
    """Domain error for non-order failures (missing price, invalid config, etc.)."""

    def __init__(self, message: str, http_status: int = 400):
        super().__init__(message)
        self.message = message
        self.http_status = http_status


class PaperOrderRejectedError(Exception):
    """Raised after persisting a REJECTED paper_orders audit record."""

    def __init__(
        self,
        *,
        order_id: int,
        code: str,
        reason: str,
        http_status: int = 409,
    ):
        super().__init__(reason)
        self.order_id = order_id
        self.code = code
        self.reason = reason
        self.http_status = http_status


def _normalize_now(now: datetime | None) -> datetime:
    if now is None:
        return utc_now_naive()
    if now.tzinfo is not None:
        return now.astimezone(timezone.utc).replace(tzinfo=None)
    return now


def _date_str(dt: datetime) -> str:
    return dt.strftime("%Y-%m-%d")


def _validate_positive_price(price: float, label: str) -> float:
    if not isinstance(price, (int, float)) or not math.isfinite(price) or price <= 0.0:
        raise PaperTradingError(f"{label} must be a finite positive number", http_status=400)
    return float(price)


def resolve_reference_price(
    db: Session,
    symbol: str,
    *,
    price_source: str = "latest_candle",
    price_provider: PriceProvider | None = None,
) -> tuple[float, str]:
    """Resolve reference price from injected ticker provider or latest completed SQLite candle."""
    if price_source not in VALID_PRICE_SOURCES:
        raise PaperTradingError(
            f"Unsupported price_source '{price_source}'. Expected one of {VALID_PRICE_SOURCES}",
            http_status=400,
        )

    if price_source == "ticker":
        if price_provider is None:
            raise PaperTradingError(
                "Live ticker price_provider is not configured",
                http_status=502,
            )
        raw_price = price_provider(symbol)
        return _validate_positive_price(raw_price, f"Ticker price for {symbol}"), "ticker"

    candle = (
        db.query(MarketCandle)
        .filter(
            MarketCandle.exchange == config.EXCHANGE_ID,
            MarketCandle.symbol == symbol,
            MarketCandle.timeframe == config.DEFAULT_TIMEFRAME,
        )
        .order_by(desc(MarketCandle.timestamp))
        .first()
    )
    if candle is None:
        raise PaperTradingError(
            f"No completed SQLite candle available for {symbol}",
            http_status=404,
        )
    return _validate_positive_price(candle.close, f"Candle close for {symbol}"), "latest_candle"


def _resolve_mark_price(
    db: Session,
    position: PaperPosition,
    *,
    mark_prices: dict[str, float] | None = None,
    price_source: str = "latest_candle",
    price_provider: PriceProvider | None = None,
) -> float:
    if mark_prices and position.symbol in mark_prices:
        return _validate_positive_price(mark_prices[position.symbol], f"Mark price for {position.symbol}")
    try:
        price, _ = resolve_reference_price(
            db,
            position.symbol,
            price_source=price_source,
            price_provider=price_provider,
        )
        return price
    except PaperTradingError:
        # Safe fallback to average entry price for portfolio valuation if market data is absent.
        return float(position.avg_entry_price)


def get_or_create_portfolio(
    db: Session,
    *,
    portfolio_name: str | None = None,
    initial_capital: float | None = None,
    now: datetime | None = None,
) -> PaperPortfolio:
    name = portfolio_name or config.PAPER_DEFAULT_PORTFOLIO_NAME
    portfolio = db.query(PaperPortfolio).filter(PaperPortfolio.name == name).first()
    if portfolio is not None:
        return portfolio

    capital = config.PAPER_INITIAL_CAPITAL if initial_capital is None else float(initial_capital)
    _validate_positive_price(capital, "initial_capital")
    ts = _normalize_now(now)

    portfolio = PaperPortfolio(
        name=name,
        base_currency=config.PAPER_BASE_CURRENCY,
        initial_capital=capital,
        cash_balance=capital,
        peak_equity=capital,
        realized_pnl=0.0,
        total_fees_paid=0.0,
        daily_loss_date=_date_str(ts),
        daily_start_equity=capital,
        trading_halted=False,
        halt_reason=None,
        created_at=ts,
        updated_at=ts,
    )
    db.add(portfolio)
    db.commit()
    db.refresh(portfolio)
    return portfolio


def _compute_positions_valuation(
    db: Session,
    portfolio_id: int,
    *,
    mark_prices: dict[str, float] | None = None,
    price_source: str = "latest_candle",
    price_provider: PriceProvider | None = None,
) -> tuple[list[PaperPosition], list[dict], float, float, float]:
    positions = (
        db.query(PaperPosition)
        .filter(PaperPosition.portfolio_id == portfolio_id)
        .order_by(PaperPosition.symbol.asc())
        .all()
    )
    enriched: list[dict] = []
    positions_value = 0.0
    gross_unrealized_pnl = 0.0
    open_entry_fees = 0.0

    for pos in positions:
        mark = _resolve_mark_price(
            db,
            pos,
            mark_prices=mark_prices,
            price_source=price_source,
            price_provider=price_provider,
        )
        market_value = pos.quantity * mark
        gross_upnl = market_value - pos.cost_basis
        net_upnl = gross_upnl - pos.entry_fee_paid
        upnl_pct = (net_upnl / pos.cost_basis) * 100.0 if pos.cost_basis > 0 else 0.0

        positions_value += market_value
        gross_unrealized_pnl += gross_upnl
        open_entry_fees += pos.entry_fee_paid

        enriched.append({
            "id": pos.id,
            "symbol": pos.symbol,
            "side": pos.side,
            "quantity": pos.quantity,
            "avg_entry_price": pos.avg_entry_price,
            "cost_basis": pos.cost_basis,
            "entry_fee_paid": pos.entry_fee_paid,
            "mark_price": mark,
            "market_value": market_value,
            "gross_unrealized_pnl": gross_upnl,
            "unrealized_pnl": net_upnl,
            "unrealized_pnl_percent": upnl_pct,
            "stop_loss_price": pos.stop_loss_price,
            "take_profit_price": pos.take_profit_price,
            "opened_at": pos.opened_at.isoformat(),
            "updated_at": pos.updated_at.isoformat(),
        })

    return positions, enriched, positions_value, gross_unrealized_pnl, open_entry_fees


def _sync_portfolio_risk_state(
    portfolio: PaperPortfolio,
    *,
    total_equity: float,
    limits: RiskLimits,
    now_dt: datetime,
) -> tuple[float, float, bool]:
    """Update UTC daily rollover, peak equity, and persistent drawdown halt flag."""
    today = _date_str(now_dt)
    if portfolio.daily_loss_date != today:
        portfolio.daily_loss_date = today
        portfolio.daily_start_equity = total_equity

    if total_equity > portfolio.peak_equity:
        portfolio.peak_equity = total_equity

    daily_loss_pct, drawdown_pct, should_halt, halt_reason = evaluate_halt_state(
        trading_halted=bool(portfolio.trading_halted),
        existing_halt_reason=portfolio.halt_reason,
        peak_equity=portfolio.peak_equity,
        daily_start_equity=portfolio.daily_start_equity,
        total_equity=total_equity,
        limits=limits,
    )
    if should_halt:
        portfolio.trading_halted = True
        portfolio.halt_reason = halt_reason

    portfolio.updated_at = now_dt
    return daily_loss_pct, drawdown_pct, should_halt


def _record_rejected_order(
    db: Session,
    *,
    portfolio_id: int,
    symbol: str,
    side: str,
    requested_notional_usdt: float | None,
    requested_quantity: float | None,
    reference_price: float | None,
    fee_rate: float,
    slippage_bps: float,
    source: str,
    price_source: str | None,
    signal_snapshot: dict | None,
    rejection_reason: str,
    now_dt: datetime,
) -> PaperOrder:
    order = PaperOrder(
        portfolio_id=portfolio_id,
        symbol=symbol,
        side=side if side in ("BUY", "SELL") else "BUY",
        order_type="MARKET",
        requested_notional_usdt=requested_notional_usdt,
        requested_quantity=requested_quantity,
        reference_price=reference_price,
        execution_price=None,
        filled_quantity=0.0,
        notional_value=0.0,
        fee_rate=fee_rate,
        fee_amount=0.0,
        slippage_bps=slippage_bps,
        status="REJECTED",
        rejection_reason=rejection_reason,
        source=source,
        price_source=price_source,
        signal_snapshot_json=json.dumps(signal_snapshot) if signal_snapshot is not None else None,
        created_at=now_dt,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def _serialize_order(order: PaperOrder) -> dict:
    return {
        "id": order.id,
        "portfolio_id": order.portfolio_id,
        "symbol": order.symbol,
        "side": order.side,
        "order_type": order.order_type,
        "requested_notional_usdt": order.requested_notional_usdt,
        "requested_quantity": order.requested_quantity,
        "reference_price": order.reference_price,
        "execution_price": order.execution_price,
        "filled_quantity": order.filled_quantity,
        "notional_value": order.notional_value,
        "fee_rate": order.fee_rate,
        "fee_amount": order.fee_amount,
        "slippage_bps": order.slippage_bps,
        "status": order.status,
        "rejection_reason": order.rejection_reason,
        "source": order.source,
        "price_source": order.price_source,
        "signal_snapshot": json.loads(order.signal_snapshot_json) if order.signal_snapshot_json else None,
        "created_at": order.created_at.isoformat(),
    }


def _serialize_trade(trade: PaperTrade) -> dict:
    return {
        "id": trade.id,
        "portfolio_id": trade.portfolio_id,
        "symbol": trade.symbol,
        "side": trade.side,
        "buy_order_id": trade.buy_order_id,
        "sell_order_id": trade.sell_order_id,
        "quantity": trade.quantity,
        "entry_price": trade.entry_price,
        "exit_price": trade.exit_price,
        "entry_fee": trade.entry_fee,
        "exit_fee": trade.exit_fee,
        "gross_pnl": trade.gross_pnl,
        "net_pnl": trade.net_pnl,
        "return_percent": trade.return_percent,
        "entry_time": trade.entry_time.isoformat(),
        "exit_time": trade.exit_time.isoformat(),
        "exit_reason": trade.exit_reason,
    }


def _serialize_snapshot(snap: PaperEquitySnapshot) -> dict:
    return {
        "id": snap.id,
        "portfolio_id": snap.portfolio_id,
        "timestamp": snap.timestamp.isoformat(),
        "cash_balance": snap.cash_balance,
        "positions_value": snap.positions_value,
        "total_equity": snap.total_equity,
        "unrealized_pnl": snap.unrealized_pnl,
        "realized_pnl": snap.realized_pnl,
        "drawdown_percent": snap.drawdown_percent,
    }


def _build_portfolio_summary(
    portfolio: PaperPortfolio,
    *,
    positions_count: int,
    positions_value: float,
    gross_unrealized_pnl: float,
    open_entry_fees: float,
    daily_loss_pct: float,
    drawdown_pct: float,
    limits: RiskLimits,
) -> dict:
    total_equity = portfolio.cash_balance + positions_value
    net_unrealized_pnl = gross_unrealized_pnl - open_entry_fees
    exposure_pct = (positions_value / total_equity) * 100.0 if total_equity > 0 else 0.0
    daily_loss_halted = daily_loss_pct >= limits.max_daily_loss_pct - 1e-9

    return {
        "id": portfolio.id,
        "name": portfolio.name,
        "mode": "paper-trading",
        "base_currency": portfolio.base_currency,
        "initial_capital": portfolio.initial_capital,
        "cash_balance": portfolio.cash_balance,
        "positions_value": positions_value,
        "total_equity": total_equity,
        "peak_equity": portfolio.peak_equity,
        "realized_pnl": portfolio.realized_pnl,
        "gross_unrealized_pnl": gross_unrealized_pnl,
        "unrealized_pnl": net_unrealized_pnl,
        "open_entry_fees": open_entry_fees,
        "total_fees_paid": portfolio.total_fees_paid,
        "open_positions_count": positions_count,
        "exposure_percent": exposure_pct,
        "drawdown_percent": drawdown_pct,
        "daily_loss_date": portfolio.daily_loss_date,
        "daily_start_equity": portfolio.daily_start_equity,
        "daily_loss_percent": daily_loss_pct,
        "daily_loss_halted": daily_loss_halted,
        "trading_halted": bool(portfolio.trading_halted),
        "halt_reason": portfolio.halt_reason,
        "limits": {
            "min_order_usdt": limits.min_order_usdt,
            "max_position_usdt": limits.max_position_usdt,
            "max_position_pct": limits.max_position_pct,
            "max_open_positions": limits.max_open_positions,
            "max_total_exposure_pct": limits.max_total_exposure_pct,
            "max_daily_loss_pct": limits.max_daily_loss_pct,
            "max_drawdown_pct": limits.max_drawdown_pct,
            "max_slippage_bps": limits.max_slippage_bps,
        },
        "updated_at": portfolio.updated_at.isoformat(),
    }


def _append_equity_snapshot(
    db: Session,
    portfolio: PaperPortfolio,
    *,
    positions_value: float,
    net_unrealized_pnl: float,
    drawdown_pct: float,
    now_dt: datetime,
) -> PaperEquitySnapshot:
    snap = PaperEquitySnapshot(
        portfolio_id=portfolio.id,
        timestamp=now_dt,
        cash_balance=portfolio.cash_balance,
        positions_value=positions_value,
        total_equity=portfolio.cash_balance + positions_value,
        unrealized_pnl=net_unrealized_pnl,
        realized_pnl=portfolio.realized_pnl,
        drawdown_percent=drawdown_pct,
    )
    db.add(snap)
    return snap


def get_portfolio_summary(
    db: Session,
    *,
    portfolio_name: str | None = None,
    mark_prices: dict[str, float] | None = None,
    price_source: str = "latest_candle",
    price_provider: PriceProvider | None = None,
    limits: RiskLimits | None = None,
    now: datetime | None = None,
) -> dict:
    active_limits = limits or RiskLimits()
    now_dt = _normalize_now(now)
    with _write_lock:
        portfolio = get_or_create_portfolio(db, portfolio_name=portfolio_name, now=now_dt)
        positions, _, positions_value, gross_upnl, open_entry_fees = _compute_positions_valuation(
            db,
            portfolio.id,
            mark_prices=mark_prices,
            price_source=price_source,
            price_provider=price_provider,
        )
        total_equity = portfolio.cash_balance + positions_value
        daily_loss_pct, drawdown_pct, _ = _sync_portfolio_risk_state(
            portfolio,
            total_equity=total_equity,
            limits=active_limits,
            now_dt=now_dt,
        )
        db.commit()
        db.refresh(portfolio)
        return _build_portfolio_summary(
            portfolio,
            positions_count=len(positions),
            positions_value=positions_value,
            gross_unrealized_pnl=gross_upnl,
            open_entry_fees=open_entry_fees,
            daily_loss_pct=daily_loss_pct,
            drawdown_pct=drawdown_pct,
            limits=active_limits,
        )


def list_positions(
    db: Session,
    *,
    portfolio_name: str | None = None,
    mark_prices: dict[str, float] | None = None,
    price_source: str = "latest_candle",
    price_provider: PriceProvider | None = None,
) -> list[dict]:
    portfolio = get_or_create_portfolio(db, portfolio_name=portfolio_name)
    _, enriched, _, _, _ = _compute_positions_valuation(
        db,
        portfolio.id,
        mark_prices=mark_prices,
        price_source=price_source,
        price_provider=price_provider,
    )
    return enriched


def list_orders(
    db: Session,
    *,
    portfolio_name: str | None = None,
    limit: int = 50,
    status: str | None = None,
    symbol: str | None = None,
) -> list[dict]:
    portfolio = get_or_create_portfolio(db, portfolio_name=portfolio_name)
    query = db.query(PaperOrder).filter(PaperOrder.portfolio_id == portfolio.id)
    if status:
        query = query.filter(PaperOrder.status == status.upper())
    if symbol:
        query = query.filter(PaperOrder.symbol == symbol.upper())
    rows = query.order_by(desc(PaperOrder.created_at), desc(PaperOrder.id)).limit(limit).all()
    return [_serialize_order(row) for row in rows]


def list_trades(
    db: Session,
    *,
    portfolio_name: str | None = None,
    limit: int = 50,
    symbol: str | None = None,
) -> list[dict]:
    portfolio = get_or_create_portfolio(db, portfolio_name=portfolio_name)
    query = db.query(PaperTrade).filter(PaperTrade.portfolio_id == portfolio.id)
    if symbol:
        query = query.filter(PaperTrade.symbol == symbol.upper())
    rows = query.order_by(desc(PaperTrade.exit_time), desc(PaperTrade.id)).limit(limit).all()
    return [_serialize_trade(row) for row in rows]


def list_equity_snapshots(
    db: Session,
    *,
    portfolio_name: str | None = None,
    limit: int = 200,
) -> list[dict]:
    portfolio = get_or_create_portfolio(db, portfolio_name=portfolio_name)
    rows = (
        db.query(PaperEquitySnapshot)
        .filter(PaperEquitySnapshot.portfolio_id == portfolio.id)
        .order_by(desc(PaperEquitySnapshot.timestamp), desc(PaperEquitySnapshot.id))
        .limit(limit)
        .all()
    )
    rows.reverse()
    return [_serialize_snapshot(row) for row in rows]


def execute_order(
    db: Session,
    *,
    symbol: str,
    side: str,
    notional_usdt: float | None = None,
    quantity: float | None = None,
    slippage_bps: float | None = None,
    fee_rate: float | None = None,
    stop_loss_price: float | None = None,
    take_profit_price: float | None = None,
    source: str = "MANUAL",
    price_source: str = "latest_candle",
    exit_reason: str = "MANUAL",
    signal_snapshot: dict | None = None,
    mark_prices: dict[str, float] | None = None,
    price_provider: PriceProvider | None = None,
    limits: RiskLimits | None = None,
    portfolio_name: str | None = None,
    now: datetime | None = None,
) -> dict:
    """Atomically execute (or reject and audit) a simulated spot LONG order."""
    active_limits = limits or RiskLimits()
    norm_symbol = symbol.strip().upper()
    norm_side = side.strip().upper()
    eff_slippage = config.PAPER_DEFAULT_SLIPPAGE_BPS if slippage_bps is None else float(slippage_bps)
    eff_fee_rate = config.PAPER_DEFAULT_FEE_RATE if fee_rate is None else float(fee_rate)
    now_dt = _normalize_now(now)

    if norm_side not in ("BUY", "SELL"):
        raise PaperTradingError(f"Unsupported side '{side}'. Expected BUY or SELL", http_status=400)
    if not math.isfinite(eff_fee_rate) or eff_fee_rate < 0.0 or eff_fee_rate >= 0.1:
        raise PaperTradingError("fee_rate must be in [0.0, 0.1)", http_status=400)
    if (notional_usdt is None) == (quantity is None):
        raise PaperTradingError(
            "Provide exactly one of notional_usdt or quantity",
            http_status=400,
        )
    if stop_loss_price is not None:
        _validate_positive_price(stop_loss_price, "stop_loss_price")
    if take_profit_price is not None:
        _validate_positive_price(take_profit_price, "take_profit_price")

    with _write_lock:
        portfolio = get_or_create_portfolio(db, portfolio_name=portfolio_name, now=now_dt)

        # Reject invalid symbol/slippage early and record audit trail.
        if norm_symbol not in active_limits.allowed_symbols:
            reason = (
                f"Symbol '{norm_symbol}' is not in allowed symbols: "
                f"{', '.join(active_limits.allowed_symbols)}"
            )
            rejected = _record_rejected_order(
                db,
                portfolio_id=portfolio.id,
                symbol=norm_symbol,
                side=norm_side,
                requested_notional_usdt=notional_usdt,
                requested_quantity=quantity,
                reference_price=None,
                fee_rate=eff_fee_rate,
                slippage_bps=eff_slippage,
                source=source,
                price_source=price_source,
                signal_snapshot=signal_snapshot,
                rejection_reason=reason,
                now_dt=now_dt,
            )
            raise PaperOrderRejectedError(
                order_id=rejected.id,
                code="INVALID_SYMBOL",
                reason=reason,
                http_status=400,
            )

        # Resolve reference price (mark_prices override allows deterministic unit testing).
        if mark_prices and norm_symbol in mark_prices:
            ref_price = _validate_positive_price(mark_prices[norm_symbol], f"Mark price for {norm_symbol}")
            resolved_price_source = price_source
        else:
            ref_price, resolved_price_source = resolve_reference_price(
                db,
                norm_symbol,
                price_source=price_source,
                price_provider=price_provider,
            )

        # Value current portfolio and sync UTC daily rollover + peak equity + drawdown halt.
        positions, enriched, positions_value, _, _ = _compute_positions_valuation(
            db,
            portfolio.id,
            mark_prices={**(mark_prices or {}), norm_symbol: ref_price},
            price_source=price_source,
            price_provider=price_provider,
        )
        total_equity = portfolio.cash_balance + positions_value
        _sync_portfolio_risk_state(
            portfolio,
            total_equity=total_equity,
            limits=active_limits,
            now_dt=now_dt,
        )

        pos_map = {pos.symbol: pos for pos in positions}
        existing_pos = pos_map.get(norm_symbol)
        existing_exposure = next(
            (item["market_value"] for item in enriched if item["symbol"] == norm_symbol),
            0.0,
        )

        if norm_side == "BUY":
            exec_price = ref_price * (1.0 + eff_slippage / 10000.0)
            if notional_usdt is not None:
                order_notional = float(notional_usdt)
                order_qty = order_notional / exec_price if order_notional > 0 and exec_price > 0 else 0.0
            else:
                order_qty = float(quantity)
                order_notional = order_qty * exec_price
            fee_amount = order_notional * eff_fee_rate if order_notional > 0 else 0.0
            total_debit = order_notional + fee_amount

            check = validate_buy_order(
                symbol=norm_symbol,
                notional_value=order_notional,
                total_debit=total_debit,
                slippage_bps=eff_slippage,
                cash_balance=portfolio.cash_balance,
                total_equity=total_equity,
                existing_symbol_exposure=existing_exposure,
                total_positions_value=positions_value,
                has_existing_position=existing_pos is not None,
                open_positions_count=len(positions),
                peak_equity=portfolio.peak_equity,
                daily_start_equity=portfolio.daily_start_equity,
                trading_halted=bool(portfolio.trading_halted),
                halt_reason=portfolio.halt_reason,
                limits=active_limits,
            )
            if not check.allowed:
                if check.halt_triggered:
                    portfolio.trading_halted = True
                    portfolio.halt_reason = check.halt_reason
                rejected = _record_rejected_order(
                    db,
                    portfolio_id=portfolio.id,
                    symbol=norm_symbol,
                    side="BUY",
                    requested_notional_usdt=notional_usdt,
                    requested_quantity=quantity,
                    reference_price=ref_price,
                    fee_rate=eff_fee_rate,
                    slippage_bps=eff_slippage,
                    source=source,
                    price_source=resolved_price_source,
                    signal_snapshot=signal_snapshot,
                    rejection_reason=check.reason or "Order rejected by risk guardrails",
                    now_dt=now_dt,
                )
                raise PaperOrderRejectedError(
                    order_id=rejected.id,
                    code=check.code or "RISK_REJECTED",
                    reason=rejected.rejection_reason or "Order rejected",
                    http_status=check.http_status,
                )

            order = PaperOrder(
                portfolio_id=portfolio.id,
                symbol=norm_symbol,
                side="BUY",
                order_type="MARKET",
                requested_notional_usdt=notional_usdt,
                requested_quantity=quantity,
                reference_price=ref_price,
                execution_price=exec_price,
                filled_quantity=order_qty,
                notional_value=order_notional,
                fee_rate=eff_fee_rate,
                fee_amount=fee_amount,
                slippage_bps=eff_slippage,
                status="FILLED",
                source=source,
                price_source=resolved_price_source,
                signal_snapshot_json=json.dumps(signal_snapshot) if signal_snapshot is not None else None,
                created_at=now_dt,
            )
            db.add(order)

            portfolio.cash_balance -= total_debit
            portfolio.total_fees_paid += fee_amount
            portfolio.updated_at = now_dt

            if existing_pos is None:
                position = PaperPosition(
                    portfolio_id=portfolio.id,
                    symbol=norm_symbol,
                    side="LONG",
                    quantity=order_qty,
                    avg_entry_price=exec_price,
                    cost_basis=order_notional,
                    entry_fee_paid=fee_amount,
                    stop_loss_price=stop_loss_price,
                    take_profit_price=take_profit_price,
                    opened_at=now_dt,
                    updated_at=now_dt,
                )
                db.add(position)
            else:
                new_qty = existing_pos.quantity + order_qty
                new_cost_basis = existing_pos.cost_basis + order_notional
                existing_pos.quantity = new_qty
                existing_pos.cost_basis = new_cost_basis
                existing_pos.avg_entry_price = new_cost_basis / new_qty
                existing_pos.entry_fee_paid += fee_amount
                if stop_loss_price is not None:
                    existing_pos.stop_loss_price = stop_loss_price
                if take_profit_price is not None:
                    existing_pos.take_profit_price = take_profit_price
                existing_pos.updated_at = now_dt

            trade_record = None

        else:
            # SELL execution — always bypasses trading_halted and daily loss halts.
            exec_price = ref_price * (1.0 - eff_slippage / 10000.0)
            if quantity is not None:
                req_qty = float(quantity)
            else:
                req_qty = float(notional_usdt) / exec_price if notional_usdt > 0 and exec_price > 0 else 0.0

            check = validate_sell_order(
                symbol=norm_symbol,
                slippage_bps=eff_slippage,
                requested_quantity=req_qty,
                position_quantity=existing_pos.quantity if existing_pos else None,
                limits=active_limits,
            )
            if not check.allowed:
                rejected = _record_rejected_order(
                    db,
                    portfolio_id=portfolio.id,
                    symbol=norm_symbol,
                    side="SELL",
                    requested_notional_usdt=notional_usdt,
                    requested_quantity=quantity,
                    reference_price=ref_price,
                    fee_rate=eff_fee_rate,
                    slippage_bps=eff_slippage,
                    source=source,
                    price_source=resolved_price_source,
                    signal_snapshot=signal_snapshot,
                    rejection_reason=check.reason or "Sell order rejected",
                    now_dt=now_dt,
                )
                raise PaperOrderRejectedError(
                    order_id=rejected.id,
                    code=check.code or "RISK_REJECTED",
                    reason=rejected.rejection_reason or "Sell order rejected",
                    http_status=check.http_status,
                )

            assert existing_pos is not None
            remaining_raw = existing_pos.quantity - req_qty
            is_full_close = remaining_raw <= DUST_QTY_EPSILON
            close_qty = existing_pos.quantity if is_full_close else req_qty
            fraction = 1.0 if is_full_close else (close_qty / existing_pos.quantity)

            exit_value = close_qty * exec_price
            exit_fee = exit_value * eff_fee_rate
            entry_cost_alloc = existing_pos.cost_basis * fraction
            entry_fee_alloc = existing_pos.entry_fee_paid * fraction
            avg_entry_price = existing_pos.avg_entry_price
            entry_time = existing_pos.opened_at

            gross_pnl = exit_value - entry_cost_alloc
            net_pnl = gross_pnl - entry_fee_alloc - exit_fee
            return_pct = (net_pnl / entry_cost_alloc) * 100.0 if entry_cost_alloc > 0 else 0.0

            last_buy = (
                db.query(PaperOrder)
                .filter(
                    PaperOrder.portfolio_id == portfolio.id,
                    PaperOrder.symbol == norm_symbol,
                    PaperOrder.side == "BUY",
                    PaperOrder.status == "FILLED",
                )
                .order_by(desc(PaperOrder.created_at), desc(PaperOrder.id))
                .first()
            )

            order = PaperOrder(
                portfolio_id=portfolio.id,
                symbol=norm_symbol,
                side="SELL",
                order_type="MARKET",
                requested_notional_usdt=notional_usdt,
                requested_quantity=quantity,
                reference_price=ref_price,
                execution_price=exec_price,
                filled_quantity=close_qty,
                notional_value=exit_value,
                fee_rate=eff_fee_rate,
                fee_amount=exit_fee,
                slippage_bps=eff_slippage,
                status="FILLED",
                source=source,
                price_source=resolved_price_source,
                signal_snapshot_json=json.dumps(signal_snapshot) if signal_snapshot is not None else None,
                created_at=now_dt,
            )
            db.add(order)
            db.flush()

            trade_record = PaperTrade(
                portfolio_id=portfolio.id,
                symbol=norm_symbol,
                side="LONG",
                buy_order_id=last_buy.id if last_buy else None,
                sell_order_id=order.id,
                quantity=close_qty,
                entry_price=avg_entry_price,
                exit_price=exec_price,
                entry_fee=entry_fee_alloc,
                exit_fee=exit_fee,
                gross_pnl=gross_pnl,
                net_pnl=net_pnl,
                return_percent=return_pct,
                entry_time=entry_time,
                exit_time=now_dt,
                exit_reason=exit_reason,
            )
            db.add(trade_record)

            portfolio.cash_balance += exit_value - exit_fee
            portfolio.realized_pnl += net_pnl
            portfolio.total_fees_paid += exit_fee
            portfolio.updated_at = now_dt

            if is_full_close:
                db.delete(existing_pos)
            else:
                existing_pos.quantity = remaining_raw
                existing_pos.cost_basis = max(0.0, existing_pos.cost_basis - entry_cost_alloc)
                existing_pos.entry_fee_paid = max(0.0, existing_pos.entry_fee_paid - entry_fee_alloc)
                existing_pos.updated_at = now_dt

        db.flush()

        # Recompute portfolio metrics & persist equity snapshot after fill.
        post_positions, post_enriched, post_pos_val, post_gross_upnl, post_open_fees = (
            _compute_positions_valuation(
                db,
                portfolio.id,
                mark_prices={**(mark_prices or {}), norm_symbol: ref_price},
                price_source=price_source,
                price_provider=price_provider,
            )
        )
        post_equity = portfolio.cash_balance + post_pos_val
        post_daily_loss_pct, post_drawdown_pct, _ = _sync_portfolio_risk_state(
            portfolio,
            total_equity=post_equity,
            limits=active_limits,
            now_dt=now_dt,
        )
        _append_equity_snapshot(
            db,
            portfolio,
            positions_value=post_pos_val,
            net_unrealized_pnl=post_gross_upnl - post_open_fees,
            drawdown_pct=post_drawdown_pct,
            now_dt=now_dt,
        )

        db.commit()
        db.refresh(order)
        db.refresh(portfolio)
        if trade_record is not None:
            db.refresh(trade_record)

        updated_pos = next((item for item in post_enriched if item["symbol"] == norm_symbol), None)
        return {
            "order": _serialize_order(order),
            "trade": _serialize_trade(trade_record) if trade_record is not None else None,
            "position": updated_pos,
            "portfolio": _build_portfolio_summary(
                portfolio,
                positions_count=len(post_positions),
                positions_value=post_pos_val,
                gross_unrealized_pnl=post_gross_upnl,
                open_entry_fees=post_open_fees,
                daily_loss_pct=post_daily_loss_pct,
                drawdown_pct=post_drawdown_pct,
                limits=active_limits,
            ),
        }


def close_position(
    db: Session,
    *,
    symbol: str,
    slippage_bps: float | None = None,
    fee_rate: float | None = None,
    source: str = "MANUAL",
    price_source: str = "latest_candle",
    exit_reason: str = "MANUAL",
    signal_snapshot: dict | None = None,
    mark_prices: dict[str, float] | None = None,
    price_provider: PriceProvider | None = None,
    limits: RiskLimits | None = None,
    portfolio_name: str | None = None,
    now: datetime | None = None,
) -> dict:
    """Close 100% of an open LONG position for the given symbol."""
    norm_symbol = symbol.strip().upper()
    portfolio = get_or_create_portfolio(db, portfolio_name=portfolio_name, now=now)
    position = (
        db.query(PaperPosition)
        .filter(
            PaperPosition.portfolio_id == portfolio.id,
            PaperPosition.symbol == norm_symbol,
            PaperPosition.side == "LONG",
        )
        .first()
    )
    if position is None:
        return execute_order(
            db,
            symbol=norm_symbol,
            side="SELL",
            quantity=1.0,
            slippage_bps=slippage_bps,
            fee_rate=fee_rate,
            source=source,
            price_source=price_source,
            exit_reason=exit_reason,
            signal_snapshot=signal_snapshot,
            mark_prices=mark_prices,
            price_provider=price_provider,
            limits=limits,
            portfolio_name=portfolio_name,
            now=now,
        )

    return execute_order(
        db,
        symbol=norm_symbol,
        side="SELL",
        quantity=position.quantity,
        slippage_bps=slippage_bps,
        fee_rate=fee_rate,
        source=source,
        price_source=price_source,
        exit_reason=exit_reason,
        signal_snapshot=signal_snapshot,
        mark_prices=mark_prices,
        price_provider=price_provider,
        limits=limits,
        portfolio_name=portfolio_name,
        now=now,
    )


def get_risk_status(
    db: Session,
    *,
    portfolio_name: str | None = None,
    mark_prices: dict[str, float] | None = None,
    price_source: str = "latest_candle",
    price_provider: PriceProvider | None = None,
    limits: RiskLimits | None = None,
    now: datetime | None = None,
) -> dict:
    summary = get_portfolio_summary(
        db,
        portfolio_name=portfolio_name,
        mark_prices=mark_prices,
        price_source=price_source,
        price_provider=price_provider,
        limits=limits,
        now=now,
    )
    return {
        "portfolio_name": summary["name"],
        "trading_halted": summary["trading_halted"],
        "daily_loss_halted": summary["daily_loss_halted"],
        "halt_reason": summary["halt_reason"],
        "open_positions_count": summary["open_positions_count"],
        "exposure_percent": summary["exposure_percent"],
        "daily_loss_percent": summary["daily_loss_percent"],
        "drawdown_percent": summary["drawdown_percent"],
        "limits": summary["limits"],
    }


def reset_halt(
    db: Session,
    *,
    confirm: bool,
    mark_prices: dict[str, float] | None = None,
    price_source: str = "latest_candle",
    price_provider: PriceProvider | None = None,
    limits: RiskLimits | None = None,
    portfolio_name: str | None = None,
    now: datetime | None = None,
) -> dict:
    """Explicitly clear persistent drawdown halt after user confirmation."""
    if not confirm:
        raise PaperTradingError("confirm=True is required to reset trading halt", http_status=400)
    now_dt = _normalize_now(now)
    with _write_lock:
        portfolio = get_or_create_portfolio(db, portfolio_name=portfolio_name, now=now_dt)
        _, _, positions_value, _, _ = _compute_positions_valuation(
            db,
            portfolio.id,
            mark_prices=mark_prices,
            price_source=price_source,
            price_provider=price_provider,
        )
        current_equity = max(portfolio.cash_balance + positions_value, 0.0)
        portfolio.trading_halted = False
        portfolio.halt_reason = None
        portfolio.peak_equity = current_equity
        # Re-baseline daily loss anchor so an explicitly confirmed halt reset can resume trading.
        portfolio.daily_start_equity = current_equity
        portfolio.updated_at = now_dt
        db.commit()
        db.refresh(portfolio)
    return get_portfolio_summary(
        db,
        portfolio_name=portfolio.name,
        mark_prices=mark_prices,
        price_source=price_source,
        price_provider=price_provider,
        limits=limits,
        now=now_dt,
    )


def reset_portfolio(
    db: Session,
    *,
    confirm: bool,
    initial_capital: float | None = None,
    portfolio_name: str | None = None,
    now: datetime | None = None,
) -> dict:
    """Reset paper-trading tables only (never touches market_candles or CSV files)."""
    if not confirm:
        raise PaperTradingError("confirm=True is required to reset paper portfolio", http_status=400)
    capital = config.PAPER_INITIAL_CAPITAL if initial_capital is None else float(initial_capital)
    _validate_positive_price(capital, "initial_capital")
    now_dt = _normalize_now(now)

    with _write_lock:
        portfolio = get_or_create_portfolio(db, portfolio_name=portfolio_name, now=now_dt)
        pid = portfolio.id
        db.query(PaperEquitySnapshot).filter(PaperEquitySnapshot.portfolio_id == pid).delete()
        db.query(PaperTrade).filter(PaperTrade.portfolio_id == pid).delete()
        db.query(PaperOrder).filter(PaperOrder.portfolio_id == pid).delete()
        db.query(PaperPosition).filter(PaperPosition.portfolio_id == pid).delete()

        portfolio.initial_capital = capital
        portfolio.cash_balance = capital
        portfolio.peak_equity = capital
        portfolio.realized_pnl = 0.0
        portfolio.total_fees_paid = 0.0
        portfolio.daily_loss_date = _date_str(now_dt)
        portfolio.daily_start_equity = capital
        portfolio.trading_halted = False
        portfolio.halt_reason = None
        portfolio.updated_at = now_dt
        db.commit()
        db.refresh(portfolio)

    return get_portfolio_summary(db, portfolio_name=portfolio.name, now=now_dt)
