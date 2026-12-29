package com.quantai.gateway.dto;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;

public final class SystemDtos {

    private SystemDtos() {
    }

    public record AiEngineHealthDto(
            String status,
            String service,
            String mode
    ) {
    }

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record GatewayHealthResponse(
            String status,
            String gateway,
            @JsonProperty("gateway_version") String gatewayVersion,
            String mode,
            @JsonProperty("ai_engine_status") String aiEngineStatus,
            @JsonProperty("ai_engine_service") String aiEngineService,
            String message
    ) {
    }

    public record UpdaterSymbolStatusDto(
            String symbol,
            @JsonProperty("latest_candle_ts") String latestCandleTs,
            @JsonProperty("lag_candles") Integer lagCandles,
            @JsonProperty("empty_db") boolean emptyDb,
            @JsonProperty("backfilled_candles") int backfilledCandles,
            @JsonProperty("last_new_candles") int lastNewCandles,
            @JsonProperty("last_sync_at") String lastSyncAt,
            @JsonProperty("last_error") String lastError
    ) {
    }

    public record UpdaterStatusDto(
            boolean enabled,
            boolean running,
            String timeframe,
            @JsonProperty("interval_seconds") int intervalSeconds,
            @JsonProperty("max_backfill_days") int maxBackfillDays,
            @JsonProperty("started_at") String startedAt,
            @JsonProperty("last_cycle_at") String lastCycleAt,
            List<UpdaterSymbolStatusDto> symbols
    ) {
    }
}
