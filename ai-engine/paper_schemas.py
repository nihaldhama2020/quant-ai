"""Pydantic request and response schemas for QUANT AI paper-trading API routes."""

from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

PriceSource = Literal["ticker", "latest_candle"]
OrderSide = Literal["BUY", "SELL"]
OrderStatus = Literal["FILLED", "REJECTED"]
OrderSource = Literal["MANUAL", "SIGNAL"]


class PaperOrderRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    symbol: str = Field(..., min_length=1, examples=["BTC/USDT"])
    side: OrderSide
    notional_usdt: float | None = Field(default=None, examples=[50.0])
    quantity: float | None = Field(default=None)
    slippage_bps: float | None = Field(default=None, examples=[5.0])
    stop_loss_price: float | None = Field(default=None, gt=0)
    take_profit_price: float | None = Field(default=None, gt=0)
    price_source: PriceSource = "ticker"
    source: OrderSource = "MANUAL"

    @model_validator(mode="after")
    def validate_single_size_field(self):
        if (self.notional_usdt is None) == (self.quantity is None):
            raise ValueError("Provide exactly one of 'notional_usdt' or 'quantity'.")
        return self


class PaperConfirmRequest(BaseModel):
    confirm: bool = Field(default=False)


class PaperPortfolioResetRequest(BaseModel):
    confirm: bool = Field(default=False)
    initial_capital: float | None = Field(default=None, gt=0, examples=[500.0])


class RiskLimitsResponse(BaseModel):
    min_order_usdt: float
    max_position_usdt: float
    max_position_pct: float
    max_open_positions: int
    max_total_exposure_pct: float
    max_daily_loss_pct: float
    max_drawdown_pct: float
    max_slippage_bps: float


class PaperPortfolioResponse(BaseModel):
    id: int
    name: str
    mode: Literal["paper-trading"]
    base_currency: str
    initial_capital: float
    cash_balance: float
    positions_value: float
    total_equity: float
    peak_equity: float
    realized_pnl: float
    gross_unrealized_pnl: float
    unrealized_pnl: float
    open_entry_fees: float
    total_fees_paid: float
    open_positions_count: int
    exposure_percent: float
    drawdown_percent: float
    daily_loss_date: str
    daily_start_equity: float
    daily_loss_percent: float
    daily_loss_halted: bool
    trading_halted: bool
    halt_reason: str | None
    limits: RiskLimitsResponse
    updated_at: str


class PaperPositionResponse(BaseModel):
    id: int
    symbol: str
    side: Literal["LONG"]
    quantity: float
    avg_entry_price: float
    cost_basis: float
    entry_fee_paid: float
    mark_price: float
    market_value: float
    gross_unrealized_pnl: float
    unrealized_pnl: float
    unrealized_pnl_percent: float
    stop_loss_price: float | None
    take_profit_price: float | None
    opened_at: str
    updated_at: str


class PaperOrderResponse(BaseModel):
    id: int
    portfolio_id: int
    symbol: str
    side: OrderSide
    order_type: str
    requested_notional_usdt: float | None
    requested_quantity: float | None
    reference_price: float | None
    execution_price: float | None
    filled_quantity: float
    notional_value: float
    fee_rate: float
    fee_amount: float
    slippage_bps: float
    status: OrderStatus
    rejection_reason: str | None
    source: str
    price_source: str | None
    signal_snapshot: dict[str, Any] | None
    created_at: str


class PaperTradeResponse(BaseModel):
    id: int
    portfolio_id: int
    symbol: str
    side: Literal["LONG"]
    buy_order_id: int | None
    sell_order_id: int
    quantity: float
    entry_price: float
    exit_price: float
    entry_fee: float
    exit_fee: float
    gross_pnl: float
    net_pnl: float
    return_percent: float
    entry_time: str
    exit_time: str
    exit_reason: str


class PaperEquitySnapshotResponse(BaseModel):
    id: int
    portfolio_id: int
    timestamp: str
    cash_balance: float
    positions_value: float
    total_equity: float
    unrealized_pnl: float
    realized_pnl: float
    drawdown_percent: float


class PaperOrderExecutionResponse(BaseModel):
    order: PaperOrderResponse
    trade: PaperTradeResponse | None
    position: PaperPositionResponse | None
    portfolio: PaperPortfolioResponse


class PaperRiskStatusResponse(BaseModel):
    portfolio_name: str
    trading_halted: bool
    daily_loss_halted: bool
    halt_reason: str | None
    open_positions_count: int
    exposure_percent: float
    daily_loss_percent: float
    drawdown_percent: float
    limits: RiskLimitsResponse


class PaperOrderRejectedResponse(BaseModel):
    detail: str
    code: str
    order_id: int
    status: Literal["REJECTED"] = "REJECTED"


class PaperSignalOrderRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    timeframe: str = Field(default="15m", min_length=1)
    notional_usdt: float | None = Field(default=None, examples=[50.0])
    quantity: float | None = Field(default=None)
    slippage_bps: float | None = Field(default=None, examples=[5.0])
    stop_loss_price: float | None = Field(default=None, gt=0)
    take_profit_price: float | None = Field(default=None, gt=0)
    price_source: PriceSource = "ticker"
    close_on_non_long: bool = False

    @model_validator(mode="after")
    def validate_optional_single_size(self):
        if self.notional_usdt is not None and self.quantity is not None:
            raise ValueError("Provide at most one of 'notional_usdt' or 'quantity'.")
        return self


class PaperClosePositionRequest(BaseModel):
    slippage_bps: float | None = Field(default=None, examples=[5.0])
    price_source: PriceSource = "ticker"
    exit_reason: str = Field(default="MANUAL", min_length=1, max_length=32)


class PaperSignalExecutionResponse(BaseModel):
    symbol: str
    timeframe: str
    signal: dict[str, Any]
    action: Literal["BUY_EXECUTED", "CLOSED_POSITION", "SKIPPED"]
    executed: bool
    reason: str
    order: PaperOrderResponse | None = None
    trade: PaperTradeResponse | None = None
    position: PaperPositionResponse | None = None
    portfolio: PaperPortfolioResponse | None = None


class PaperSignalRejectedResponse(BaseModel):
    symbol: str
    timeframe: str
    signal: dict[str, Any]
    action: Literal["BUY_REJECTED", "CLOSE_REJECTED"]
    executed: bool = False
    status: Literal["REJECTED"] = "REJECTED"
    code: str
    detail: str
    order_id: int
