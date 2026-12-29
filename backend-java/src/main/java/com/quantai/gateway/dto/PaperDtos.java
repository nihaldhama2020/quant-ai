package com.quantai.gateway.dto;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.fasterxml.jackson.databind.JsonNode;

public final class PaperDtos {

    private PaperDtos() {
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record PaperOrderRequest(
            String symbol,
            String side,
            @JsonProperty("notional_usdt") Double notionalUsdt,
            Double quantity,
            @JsonProperty("slippage_bps") Double slippageBps,
            @JsonProperty("stop_loss_price") Double stopLossPrice,
            @JsonProperty("take_profit_price") Double takeProfitPrice,
            @JsonProperty("price_source") String priceSource,
            String source
    ) {
    }

    public record PaperConfirmRequest(boolean confirm) {
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record PaperPortfolioResetRequest(
            boolean confirm,
            @JsonProperty("initial_capital") Double initialCapital
    ) {
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record PaperSignalOrderRequest(
            String timeframe,
            @JsonProperty("notional_usdt") Double notionalUsdt,
            Double quantity,
            @JsonProperty("slippage_bps") Double slippageBps,
            @JsonProperty("stop_loss_price") Double stopLossPrice,
            @JsonProperty("take_profit_price") Double takeProfitPrice,
            @JsonProperty("price_source") String priceSource,
            @JsonProperty("close_on_non_long") Boolean closeOnNonLong
    ) {
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record PaperClosePositionRequest(
            @JsonProperty("slippage_bps") Double slippageBps,
            @JsonProperty("price_source") String priceSource,
            @JsonProperty("exit_reason") String exitReason
    ) {
    }

    public record RiskLimitsDto(
            @JsonProperty("min_order_usdt") double minOrderUsdt,
            @JsonProperty("max_position_usdt") double maxPositionUsdt,
            @JsonProperty("max_position_pct") double maxPositionPct,
            @JsonProperty("max_open_positions") int maxOpenPositions,
            @JsonProperty("max_total_exposure_pct") double maxTotalExposurePct,
            @JsonProperty("max_daily_loss_pct") double maxDailyLossPct,
            @JsonProperty("max_drawdown_pct") double maxDrawdownPct,
            @JsonProperty("max_slippage_bps") double maxSlippageBps
    ) {
    }

    public record PaperPortfolioDto(
            int id,
            String name,
            String mode,
            @JsonProperty("base_currency") String baseCurrency,
            @JsonProperty("initial_capital") double initialCapital,
            @JsonProperty("cash_balance") double cashBalance,
            @JsonProperty("positions_value") double positionsValue,
            @JsonProperty("total_equity") double totalEquity,
            @JsonProperty("peak_equity") double peakEquity,
            @JsonProperty("realized_pnl") double realizedPnl,
            @JsonProperty("gross_unrealized_pnl") double grossUnrealizedPnl,
            @JsonProperty("unrealized_pnl") double unrealizedPnl,
            @JsonProperty("open_entry_fees") double openEntryFees,
            @JsonProperty("total_fees_paid") double totalFeesPaid,
            @JsonProperty("open_positions_count") int openPositionsCount,
            @JsonProperty("exposure_percent") double exposurePercent,
            @JsonProperty("drawdown_percent") double drawdownPercent,
            @JsonProperty("daily_loss_date") String dailyLossDate,
            @JsonProperty("daily_start_equity") double dailyStartEquity,
            @JsonProperty("daily_loss_percent") double dailyLossPercent,
            @JsonProperty("daily_loss_halted") boolean dailyLossHalted,
            @JsonProperty("trading_halted") boolean tradingHalted,
            @JsonProperty("halt_reason") String haltReason,
            RiskLimitsDto limits,
            @JsonProperty("updated_at") String updatedAt
    ) {
    }

    public record PaperPositionDto(
            int id,
            String symbol,
            String side,
            double quantity,
            @JsonProperty("avg_entry_price") double avgEntryPrice,
            @JsonProperty("cost_basis") double costBasis,
            @JsonProperty("entry_fee_paid") double entryFeePaid,
            @JsonProperty("mark_price") double markPrice,
            @JsonProperty("market_value") double marketValue,
            @JsonProperty("gross_unrealized_pnl") double grossUnrealizedPnl,
            @JsonProperty("unrealized_pnl") double unrealizedPnl,
            @JsonProperty("unrealized_pnl_percent") double unrealizedPnlPercent,
            @JsonProperty("stop_loss_price") Double stopLossPrice,
            @JsonProperty("take_profit_price") Double takeProfitPrice,
            @JsonProperty("opened_at") String openedAt,
            @JsonProperty("updated_at") String updatedAt
    ) {
    }

    public record PaperOrderDto(
            int id,
            @JsonProperty("portfolio_id") int portfolioId,
            String symbol,
            String side,
            @JsonProperty("order_type") String orderType,
            @JsonProperty("requested_notional_usdt") Double requestedNotionalUsdt,
            @JsonProperty("requested_quantity") Double requestedQuantity,
            @JsonProperty("reference_price") Double referencePrice,
            @JsonProperty("execution_price") Double executionPrice,
            @JsonProperty("filled_quantity") double filledQuantity,
            @JsonProperty("notional_value") double notionalValue,
            @JsonProperty("fee_rate") double feeRate,
            @JsonProperty("fee_amount") double feeAmount,
            @JsonProperty("slippage_bps") double slippageBps,
            String status,
            @JsonProperty("rejection_reason") String rejectionReason,
            String source,
            @JsonProperty("price_source") String priceSource,
            @JsonProperty("signal_snapshot") JsonNode signalSnapshot,
            @JsonProperty("created_at") String createdAt
    ) {
    }

    public record PaperTradeDto(
            int id,
            @JsonProperty("portfolio_id") int portfolioId,
            String symbol,
            String side,
            @JsonProperty("buy_order_id") Integer buyOrderId,
            @JsonProperty("sell_order_id") int sellOrderId,
            double quantity,
            @JsonProperty("entry_price") double entryPrice,
            @JsonProperty("exit_price") double exitPrice,
            @JsonProperty("entry_fee") double entryFee,
            @JsonProperty("exit_fee") double exitFee,
            @JsonProperty("gross_pnl") double grossPnl,
            @JsonProperty("net_pnl") double netPnl,
            @JsonProperty("return_percent") double returnPercent,
            @JsonProperty("entry_time") String entryTime,
            @JsonProperty("exit_time") String exitTime,
            @JsonProperty("exit_reason") String exitReason
    ) {
    }

    public record PaperEquitySnapshotDto(
            int id,
            @JsonProperty("portfolio_id") int portfolioId,
            String timestamp,
            @JsonProperty("cash_balance") double cashBalance,
            @JsonProperty("positions_value") double positionsValue,
            @JsonProperty("total_equity") double totalEquity,
            @JsonProperty("unrealized_pnl") double unrealizedPnl,
            @JsonProperty("realized_pnl") double realizedPnl,
            @JsonProperty("drawdown_percent") double drawdownPercent
    ) {
    }

    public record PaperOrderExecutionDto(
            PaperOrderDto order,
            PaperTradeDto trade,
            PaperPositionDto position,
            PaperPortfolioDto portfolio
    ) {
    }

    public record PaperRiskStatusDto(
            @JsonProperty("portfolio_name") String portfolioName,
            @JsonProperty("trading_halted") boolean tradingHalted,
            @JsonProperty("daily_loss_halted") boolean dailyLossHalted,
            @JsonProperty("halt_reason") String haltReason,
            @JsonProperty("open_positions_count") int openPositionsCount,
            @JsonProperty("exposure_percent") double exposurePercent,
            @JsonProperty("daily_loss_percent") double dailyLossPercent,
            @JsonProperty("drawdown_percent") double drawdownPercent,
            RiskLimitsDto limits
    ) {
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record PaperSignalExecutionDto(
            String symbol,
            String timeframe,
            JsonNode signal,
            String action,
            boolean executed,
            String reason,
            PaperOrderDto order,
            PaperTradeDto trade,
            PaperPositionDto position,
            PaperPortfolioDto portfolio
    ) {
    }
}
