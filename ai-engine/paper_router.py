"""FastAPI router for QUANT AI simulated paper trading (Stage 2.3).

Strictly paper-trading only — zero private exchange credentials or real orders.
Signal-triggered auto-execution is intentionally excluded from this stage.
"""

from typing import Callable, Generator
import re

from fastapi import APIRouter, Body, Depends, Header, HTTPException, Query
from fastapi.responses import JSONResponse
from sqlalchemy import desc
from sqlalchemy.orm import Session

import config
import database
import pandas as pd
import paper_service
from database import MarketCandle
from indicators import calculate_indicators
from paper_models import PaperPosition
from paper_schemas import (
    OrderStatus,
    PaperClosePositionRequest,
    PaperConfirmRequest,
    PaperEquitySnapshotResponse,
    PaperOrderExecutionResponse,
    PaperOrderRejectedResponse,
    PaperOrderRequest,
    PaperOrderResponse,
    PaperPortfolioResetRequest,
    PaperPortfolioResponse,
    PaperPositionResponse,
    PaperRiskStatusResponse,
    PaperSignalExecutionResponse,
    PaperSignalOrderRequest,
    PaperSignalRejectedResponse,
    PaperTradeResponse,
    PriceSource,
)
from paper_service import PaperOrderRejectedError, PaperTradingError, PriceProvider
from signals import generate_signal

router = APIRouter(prefix="/paper", tags=["paper-trading"])


def get_db() -> Generator[Session, None, None]:
    """Yield a SQLAlchemy session from the single FastAPI SQLite writer."""
    db = database.SessionLocal()
    try:
        yield db
    finally:
        db.close()


_TENANT_PORTFOLIO_RE = re.compile(r"^(default|user:[a-zA-Z0-9_-]{4,64})$")


def get_portfolio_name(
    x_quant_portfolio: str | None = Header(default=None, alias="X-Quant-Portfolio"),
) -> str:
    """Resolve isolated tenant paper portfolio name from gateway header (default: 'default')."""
    if not x_quant_portfolio or not x_quant_portfolio.strip():
        return config.PAPER_DEFAULT_PORTFOLIO_NAME
    candidate = x_quant_portfolio.strip()
    if not _TENANT_PORTFOLIO_RE.match(candidate):
        raise HTTPException(
            status_code=400,
            detail="Invalid X-Quant-Portfolio identifier",
        )
    return candidate


def get_price_provider() -> PriceProvider:
    """Resolve live public ticker price using main.py's 5s cached market endpoint."""
    import main

    def _fetch_last_price(symbol: str) -> float:
        ticker = main.get_market(symbol)
        return float(ticker["last_price"])

    return _fetch_last_price


def _handle_order_rejection(error: PaperOrderRejectedError) -> JSONResponse:
    payload = PaperOrderRejectedResponse(
        detail=error.reason,
        code=error.code,
        order_id=error.order_id,
    )
    return JSONResponse(status_code=error.http_status, content=payload.model_dump())


@router.get("/portfolio", response_model=PaperPortfolioResponse)
def get_portfolio(
    price_source: PriceSource = Query(default="latest_candle"),
    portfolio_name: str = Depends(get_portfolio_name),
    db: Session = Depends(get_db),
    price_provider: Callable[[str], float] = Depends(get_price_provider),
):
    try:
        return paper_service.get_portfolio_summary(
            db,
            portfolio_name=portfolio_name,
            price_source=price_source,
            price_provider=price_provider,
        )
    except PaperTradingError as error:
        raise HTTPException(status_code=error.http_status, detail=error.message)


@router.post("/portfolio/reset", response_model=PaperPortfolioResponse)
def reset_portfolio(
    request: PaperPortfolioResetRequest,
    portfolio_name: str = Depends(get_portfolio_name),
    db: Session = Depends(get_db),
):
    try:
        return paper_service.reset_portfolio(
            db,
            portfolio_name=portfolio_name,
            confirm=request.confirm,
            initial_capital=request.initial_capital,
        )
    except PaperTradingError as error:
        raise HTTPException(status_code=error.http_status, detail=error.message)


@router.get("/positions", response_model=list[PaperPositionResponse])
def get_positions(
    price_source: PriceSource = Query(default="latest_candle"),
    portfolio_name: str = Depends(get_portfolio_name),
    db: Session = Depends(get_db),
    price_provider: Callable[[str], float] = Depends(get_price_provider),
):
    return paper_service.list_positions(
        db,
        portfolio_name=portfolio_name,
        price_source=price_source,
        price_provider=price_provider,
    )


@router.post(
    "/orders",
    response_model=PaperOrderExecutionResponse,
    responses={
        400: {"model": PaperOrderRejectedResponse},
        409: {"model": PaperOrderRejectedResponse},
    },
)
def submit_order(
    request: PaperOrderRequest,
    portfolio_name: str = Depends(get_portfolio_name),
    db: Session = Depends(get_db),
    price_provider: Callable[[str], float] = Depends(get_price_provider),
):
    try:
        return paper_service.execute_order(
            db,
            portfolio_name=portfolio_name,
            symbol=request.symbol,
            side=request.side,
            notional_usdt=request.notional_usdt,
            quantity=request.quantity,
            slippage_bps=request.slippage_bps,
            stop_loss_price=request.stop_loss_price,
            take_profit_price=request.take_profit_price,
            source=request.source,
            price_source=request.price_source,
            price_provider=price_provider,
        )
    except PaperOrderRejectedError as error:
        return _handle_order_rejection(error)
    except PaperTradingError as error:
        raise HTTPException(status_code=error.http_status, detail=error.message)


@router.get("/orders", response_model=list[PaperOrderResponse])
def get_orders(
    limit: int = Query(default=50, ge=1, le=500),
    status: OrderStatus | None = Query(default=None),
    symbol: str | None = Query(default=None),
    portfolio_name: str = Depends(get_portfolio_name),
    db: Session = Depends(get_db),
):
    return paper_service.list_orders(
        db,
        portfolio_name=portfolio_name,
        limit=limit,
        status=status,
        symbol=symbol,
    )


@router.get("/trades", response_model=list[PaperTradeResponse])
def get_trades(
    limit: int = Query(default=50, ge=1, le=500),
    symbol: str | None = Query(default=None),
    portfolio_name: str = Depends(get_portfolio_name),
    db: Session = Depends(get_db),
):
    return paper_service.list_trades(
        db,
        portfolio_name=portfolio_name,
        limit=limit,
        symbol=symbol,
    )


@router.get("/equity-curve", response_model=list[PaperEquitySnapshotResponse])
def get_equity_curve(
    limit: int = Query(default=200, ge=1, le=1000),
    portfolio_name: str = Depends(get_portfolio_name),
    db: Session = Depends(get_db),
):
    return paper_service.list_equity_snapshots(db, portfolio_name=portfolio_name, limit=limit)


@router.get("/risk/status", response_model=PaperRiskStatusResponse)
def get_risk_status(
    price_source: PriceSource = Query(default="latest_candle"),
    portfolio_name: str = Depends(get_portfolio_name),
    db: Session = Depends(get_db),
    price_provider: Callable[[str], float] = Depends(get_price_provider),
):
    return paper_service.get_risk_status(
        db,
        portfolio_name=portfolio_name,
        price_source=price_source,
        price_provider=price_provider,
    )


@router.post("/risk/reset-halt", response_model=PaperPortfolioResponse)
def reset_trading_halt(
    request: PaperConfirmRequest,
    price_source: PriceSource = Query(default="latest_candle"),
    portfolio_name: str = Depends(get_portfolio_name),
    db: Session = Depends(get_db),
    price_provider: Callable[[str], float] = Depends(get_price_provider),
):
    try:
        return paper_service.reset_halt(
            db,
            portfolio_name=portfolio_name,
            confirm=request.confirm,
            price_source=price_source,
            price_provider=price_provider,
        )
    except PaperTradingError as error:
        raise HTTPException(status_code=error.http_status, detail=error.message)


@router.post(
    "/positions/{symbol:path}/close",
    response_model=PaperOrderExecutionResponse,
    responses={
        400: {"model": PaperOrderRejectedResponse},
        409: {"model": PaperOrderRejectedResponse},
    },
)
def close_position_endpoint(
    symbol: str,
    request: PaperClosePositionRequest = Body(default_factory=PaperClosePositionRequest),
    portfolio_name: str = Depends(get_portfolio_name),
    db: Session = Depends(get_db),
    price_provider: Callable[[str], float] = Depends(get_price_provider),
):
    try:
        return paper_service.close_position(
            db,
            portfolio_name=portfolio_name,
            symbol=symbol,
            slippage_bps=request.slippage_bps,
            source="MANUAL",
            price_source=request.price_source,
            exit_reason=request.exit_reason,
            price_provider=price_provider,
        )
    except PaperOrderRejectedError as error:
        return _handle_order_rejection(error)
    except PaperTradingError as error:
        raise HTTPException(status_code=error.http_status, detail=error.message)


@router.post(
    "/orders/from-signal/{symbol:path}",
    response_model=PaperSignalExecutionResponse,
    responses={
        400: {"model": PaperSignalRejectedResponse},
        409: {"model": PaperSignalRejectedResponse},
    },
)
def submit_order_from_signal(
    symbol: str,
    request: PaperSignalOrderRequest = Body(default_factory=PaperSignalOrderRequest),
    db: Session = Depends(get_db),
    price_provider: Callable[[str], float] = Depends(get_price_provider),
):
    """Manual-trigger endpoint: evaluates existing signals.py on latest completed SQLite candle."""
    norm_symbol = symbol.strip().upper()
    if norm_symbol not in config.SYMBOLS:
        raise HTTPException(
            status_code=400,
            detail=f"Symbol '{norm_symbol}' is not in allowed symbols: {', '.join(config.SYMBOLS)}",
        )

    candles = (
        db.query(MarketCandle)
        .filter(
            MarketCandle.symbol == norm_symbol,
            MarketCandle.timeframe == request.timeframe,
            MarketCandle.exchange == config.EXCHANGE_ID,
        )
        .order_by(desc(MarketCandle.timestamp))
        .limit(config.INDICATOR_LOOKBACK_CANDLES)
        .all()
    )
    candles.reverse()

    if len(candles) < config.MIN_REQUIRED_CANDLES:
        raise HTTPException(
            status_code=400,
            detail=f"At least {config.MIN_REQUIRED_CANDLES} candles are required",
        )

    df = pd.DataFrame([
        {
            "timestamp": c.timestamp,
            "open": c.open,
            "high": c.high,
            "low": c.low,
            "close": c.close,
            "volume": c.volume,
        }
        for c in candles
    ])
    df = calculate_indicators(df)
    # Database stores completed candles only, so latest_is_completed=True avoids double exclusion.
    signal_result = generate_signal(df, latest_is_completed=True)
    sig_label = signal_result["signal"]

    if sig_label == "LONG":
        if request.notional_usdt is None and request.quantity is None:
            raise HTTPException(
                status_code=400,
                detail="Provide notional_usdt or quantity to execute a LONG signal BUY order",
            )
        try:
            exec_result = paper_service.execute_order(
                db,
                symbol=norm_symbol,
                side="BUY",
                notional_usdt=request.notional_usdt,
                quantity=request.quantity,
                slippage_bps=request.slippage_bps,
                stop_loss_price=request.stop_loss_price,
                take_profit_price=request.take_profit_price,
                source="SIGNAL",
                price_source=request.price_source,
                signal_snapshot=signal_result,
                price_provider=price_provider,
            )
        except PaperOrderRejectedError as error:
            payload = PaperSignalRejectedResponse(
                symbol=norm_symbol,
                timeframe=request.timeframe,
                signal=signal_result,
                action="BUY_REJECTED",
                code=error.code,
                detail=error.reason,
                order_id=error.order_id,
            )
            return JSONResponse(status_code=error.http_status, content=payload.model_dump())
        except PaperTradingError as error:
            raise HTTPException(status_code=error.http_status, detail=error.message)

        return {
            "symbol": norm_symbol,
            "timeframe": request.timeframe,
            "signal": signal_result,
            "action": "BUY_EXECUTED",
            "executed": True,
            "reason": f"LONG signal executed simulated BUY order #{exec_result['order']['id']}",
            **exec_result,
        }

    # NEUTRAL / SHORT / INSUFFICIENT_DATA never auto-open positions.
    if request.close_on_non_long and sig_label in ("NEUTRAL", "SHORT"):
        portfolio = paper_service.get_or_create_portfolio(db)
        open_pos = (
            db.query(PaperPosition)
            .filter(
                PaperPosition.portfolio_id == portfolio.id,
                PaperPosition.symbol == norm_symbol,
                PaperPosition.side == "LONG",
            )
            .first()
        )
        if open_pos is not None:
            try:
                exec_result = paper_service.close_position(
                    db,
                    symbol=norm_symbol,
                    slippage_bps=request.slippage_bps,
                    source="SIGNAL",
                    price_source=request.price_source,
                    exit_reason="SIGNAL",
                    signal_snapshot=signal_result,
                    price_provider=price_provider,
                )
            except PaperOrderRejectedError as error:
                payload = PaperSignalRejectedResponse(
                    symbol=norm_symbol,
                    timeframe=request.timeframe,
                    signal=signal_result,
                    action="CLOSE_REJECTED",
                    code=error.code,
                    detail=error.reason,
                    order_id=error.order_id,
                )
                return JSONResponse(status_code=error.http_status, content=payload.model_dump())
            except PaperTradingError as error:
                raise HTTPException(status_code=error.http_status, detail=error.message)

            return {
                "symbol": norm_symbol,
                "timeframe": request.timeframe,
                "signal": signal_result,
                "action": "CLOSED_POSITION",
                "executed": True,
                "reason": f"{sig_label} signal closed open LONG position",
                **exec_result,
            }

    return {
        "symbol": norm_symbol,
        "timeframe": request.timeframe,
        "signal": signal_result,
        "action": "SKIPPED",
        "executed": False,
        "reason": f"Signal is {sig_label} — no simulated order executed",
    }
