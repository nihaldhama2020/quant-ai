package com.quantai.gateway.dto;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;

public final class MarketDtos {

    private MarketDtos() {
    }

    public record MarketTickerDto(
            String symbol,
            @JsonProperty("last_price") Double lastPrice,
            @JsonProperty("change_percent") Double changePercent,
            @JsonProperty("high_24h") Double high24h,
            @JsonProperty("low_24h") Double low24h,
            @JsonProperty("volume_24h") Double volume24h
    ) {
    }

    public record MarketSummaryEntryDto(
            @JsonProperty("last_price") Double lastPrice,
            @JsonProperty("change_percent") Double changePercent,
            @JsonProperty("high_24h") Double high24h,
            @JsonProperty("low_24h") Double low24h,
            @JsonProperty("volume_24h") Double volume24h
    ) {
    }

    public record CandleDto(
            String timestamp,
            double open,
            double high,
            double low,
            double close,
            double volume
    ) {
    }

    public record HistoricalDataDto(
            String symbol,
            String timeframe,
            int total,
            List<CandleDto> candles
    ) {
    }

    public record IndicatorsDto(
            String symbol,
            String timeframe,
            @JsonProperty("candle_timestamp") String candleTimestamp,
            double price,
            @JsonProperty("ema_20") double ema20,
            @JsonProperty("ema_50") double ema50,
            @JsonProperty("rsi_14") double rsi14,
            double macd,
            @JsonProperty("macd_signal") double macdSignal,
            @JsonProperty("atr_14") double atr14
    ) {
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record SignalDto(
            String symbol,
            String timeframe,
            String signal,
            String reason,
            Double price,
            Double rsi,
            @JsonProperty("ema_20") Double ema20,
            @JsonProperty("ema_50") Double ema50,
            Double macd,
            @JsonProperty("macd_signal") Double macdSignal,
            Double atr,
            @JsonProperty("candle_timestamp") String candleTimestamp
    ) {
    }

    public record SignalScanResponseDto(
            String timeframe,
            @JsonProperty("total_coins") int totalCoins,
            List<SignalDto> results
    ) {
    }
}
