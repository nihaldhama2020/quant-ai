"""Pure risk-validation rules and guardrails for QUANT AI paper trading.

Zero database or network dependencies so rules are deterministic, fast, and
easy to unit test.
"""

from dataclasses import dataclass
import math

import config


@dataclass(frozen=True)
class RiskLimits:
    allowed_symbols: tuple[str, ...] = tuple(config.SYMBOLS)
    min_order_usdt: float = config.PAPER_MIN_ORDER_USDT
    max_position_usdt: float = config.PAPER_MAX_POSITION_USDT
    max_position_pct: float = config.PAPER_MAX_POSITION_PCT
    max_open_positions: int = config.PAPER_MAX_OPEN_POSITIONS
    max_total_exposure_pct: float = config.PAPER_MAX_TOTAL_EXPOSURE_PCT
    max_daily_loss_pct: float = config.PAPER_MAX_DAILY_LOSS_PCT
    max_drawdown_pct: float = config.PAPER_MAX_DRAWDOWN_PCT
    max_slippage_bps: float = config.PAPER_MAX_SLIPPAGE_BPS


@dataclass(frozen=True)
class RiskCheckResult:
    allowed: bool
    code: str | None = None
    reason: str | None = None
    http_status: int = 200
    halt_triggered: bool = False
    halt_reason: str | None = None


def _is_finite_positive(value: float | None) -> bool:
    return value is not None and math.isfinite(value) and value > 0.0


def _is_valid_slippage(slippage_bps: float, max_slippage_bps: float) -> bool:
    return math.isfinite(slippage_bps) and 0.0 <= slippage_bps <= max_slippage_bps


def calculate_drawdown_percent(peak_equity: float, total_equity: float) -> float:
    """Return non-negative drawdown percentage relative to peak equity."""
    if peak_equity <= 0.0 or total_equity >= peak_equity:
        return 0.0
    return ((peak_equity - total_equity) / peak_equity) * 100.0


def calculate_daily_loss_percent(daily_start_equity: float, total_equity: float) -> float:
    """Return non-negative UTC daily loss percentage (0.0 when flat or profitable)."""
    if daily_start_equity <= 0.0 or total_equity >= daily_start_equity:
        return 0.0
    return ((daily_start_equity - total_equity) / daily_start_equity) * 100.0


def evaluate_halt_state(
    *,
    trading_halted: bool,
    existing_halt_reason: str | None,
    peak_equity: float,
    daily_start_equity: float,
    total_equity: float,
    limits: RiskLimits,
) -> tuple[float, float, bool, str | None]:
    """Return (daily_loss_pct, drawdown_pct, should_persist_halt, halt_reason)."""
    daily_loss_pct = calculate_daily_loss_percent(daily_start_equity, total_equity)
    drawdown_pct = calculate_drawdown_percent(peak_equity, total_equity)

    if trading_halted:
        return daily_loss_pct, drawdown_pct, False, existing_halt_reason

    if drawdown_pct >= limits.max_drawdown_pct - 1e-9:
        reason = (
            f"Maximum drawdown limit breached: {drawdown_pct:.2f}% "
            f">= {limits.max_drawdown_pct:.2f}%"
        )
        return daily_loss_pct, drawdown_pct, True, reason

    return daily_loss_pct, drawdown_pct, False, None


def validate_symbol_and_slippage(
    *,
    symbol: str,
    slippage_bps: float,
    limits: RiskLimits,
) -> RiskCheckResult:
    if symbol not in limits.allowed_symbols:
        return RiskCheckResult(
            allowed=False,
            code="INVALID_SYMBOL",
            reason=f"Symbol '{symbol}' is not in allowed symbols: {', '.join(limits.allowed_symbols)}",
            http_status=400,
        )

    if not _is_valid_slippage(slippage_bps, limits.max_slippage_bps):
        return RiskCheckResult(
            allowed=False,
            code="INVALID_SLIPPAGE",
            reason=f"Slippage must be between 0 and {limits.max_slippage_bps:.1f} bps",
            http_status=400,
        )

    return RiskCheckResult(allowed=True)


def validate_buy_order(
    *,
    symbol: str,
    notional_value: float,
    total_debit: float,
    slippage_bps: float,
    cash_balance: float,
    total_equity: float,
    existing_symbol_exposure: float,
    total_positions_value: float,
    has_existing_position: bool,
    open_positions_count: int,
    peak_equity: float,
    daily_start_equity: float,
    trading_halted: bool,
    halt_reason: str | None,
    limits: RiskLimits,
) -> RiskCheckResult:
    """Validate a simulated spot LONG BUY order against all risk guardrails."""
    base_check = validate_symbol_and_slippage(
        symbol=symbol,
        slippage_bps=slippage_bps,
        limits=limits,
    )
    if not base_check.allowed:
        return base_check

    if not _is_finite_positive(notional_value) or not _is_finite_positive(total_debit):
        return RiskCheckResult(
            allowed=False,
            code="INVALID_SIZE",
            reason="Order notional value must be a finite positive number",
            http_status=400,
        )

    daily_loss_pct, drawdown_pct, should_halt, computed_halt_reason = evaluate_halt_state(
        trading_halted=trading_halted,
        existing_halt_reason=halt_reason,
        peak_equity=peak_equity,
        daily_start_equity=daily_start_equity,
        total_equity=total_equity,
        limits=limits,
    )

    if trading_halted:
        return RiskCheckResult(
            allowed=False,
            code="DRAWDOWN_HALT",
            reason=halt_reason or "Trading is halted due to maximum drawdown breach",
            http_status=409,
        )

    if should_halt:
        return RiskCheckResult(
            allowed=False,
            code="DRAWDOWN_HALT",
            reason=computed_halt_reason,
            http_status=409,
            halt_triggered=True,
            halt_reason=computed_halt_reason,
        )

    if daily_loss_pct >= limits.max_daily_loss_pct - 1e-9:
        return RiskCheckResult(
            allowed=False,
            code="DAILY_LOSS_HALT",
            reason=(
                f"Daily loss limit breached: {daily_loss_pct:.2f}% "
                f">= {limits.max_daily_loss_pct:.2f}% (resets next UTC day)"
            ),
            http_status=409,
        )

    if notional_value < limits.min_order_usdt - 1e-9:
        return RiskCheckResult(
            allowed=False,
            code="MIN_ORDER_NOTIONAL",
            reason=(
                f"Order notional {notional_value:.2f} USDT is below minimum "
                f"{limits.min_order_usdt:.2f} USDT"
            ),
            http_status=400,
        )

    if not has_existing_position and open_positions_count >= limits.max_open_positions:
        return RiskCheckResult(
            allowed=False,
            code="MAX_OPEN_POSITIONS",
            reason=f"Maximum open positions limit reached ({limits.max_open_positions})",
            http_status=409,
        )

    new_symbol_exposure = existing_symbol_exposure + notional_value
    if new_symbol_exposure > limits.max_position_usdt + 1e-9:
        return RiskCheckResult(
            allowed=False,
            code="MAX_POSITION_USDT",
            reason=(
                f"Symbol exposure {new_symbol_exposure:.2f} USDT exceeds cap "
                f"{limits.max_position_usdt:.2f} USDT"
            ),
            http_status=409,
        )

    if total_equity <= 0.0:
        return RiskCheckResult(
            allowed=False,
            code="INSUFFICIENT_EQUITY",
            reason="Portfolio equity must be positive to open or increase positions",
            http_status=409,
        )

    new_symbol_pct = (new_symbol_exposure / total_equity) * 100.0
    if new_symbol_pct > limits.max_position_pct + 1e-9:
        return RiskCheckResult(
            allowed=False,
            code="MAX_POSITION_PCT",
            reason=(
                f"Symbol exposure {new_symbol_pct:.2f}% of equity exceeds cap "
                f"{limits.max_position_pct:.2f}%"
            ),
            http_status=409,
        )

    new_total_exposure_pct = ((total_positions_value + notional_value) / total_equity) * 100.0
    if new_total_exposure_pct > limits.max_total_exposure_pct + 1e-9:
        return RiskCheckResult(
            allowed=False,
            code="MAX_TOTAL_EXPOSURE_PCT",
            reason=(
                f"Total exposure {new_total_exposure_pct:.2f}% of equity exceeds cap "
                f"{limits.max_total_exposure_pct:.2f}%"
            ),
            http_status=409,
        )

    if total_debit > cash_balance + 1e-9:
        return RiskCheckResult(
            allowed=False,
            code="INSUFFICIENT_CASH",
            reason=(
                f"Required {total_debit:.2f} USDT (including fee) exceeds "
                f"available cash {cash_balance:.2f} USDT"
            ),
            http_status=409,
        )

    return RiskCheckResult(allowed=True)


def validate_sell_order(
    *,
    symbol: str,
    slippage_bps: float,
    requested_quantity: float,
    position_quantity: float | None,
    limits: RiskLimits,
) -> RiskCheckResult:
    """Validate a simulated spot SELL (risk-reducing) order.

    SELL orders deliberately bypass trading_halted and daily loss halts so
    positions can always be closed to reduce risk.
    """
    base_check = validate_symbol_and_slippage(
        symbol=symbol,
        slippage_bps=slippage_bps,
        limits=limits,
    )
    if not base_check.allowed:
        return base_check

    if position_quantity is None or position_quantity <= 0.0:
        return RiskCheckResult(
            allowed=False,
            code="NO_POSITION",
            reason=f"No open LONG position found for {symbol}",
            http_status=409,
        )

    if not _is_finite_positive(requested_quantity):
        return RiskCheckResult(
            allowed=False,
            code="INVALID_SIZE",
            reason="Sell quantity must be a finite positive number",
            http_status=400,
        )

    if requested_quantity > position_quantity + 1e-12:
        return RiskCheckResult(
            allowed=False,
            code="INSUFFICIENT_POSITION",
            reason=(
                f"Requested sell quantity {requested_quantity:.8f} exceeds open "
                f"position quantity {position_quantity:.8f}"
            ),
            http_status=409,
        )

    return RiskCheckResult(allowed=True)
