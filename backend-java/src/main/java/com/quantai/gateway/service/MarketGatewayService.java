package com.quantai.gateway.service;

import com.quantai.gateway.client.AiEngineClient;
import com.quantai.gateway.client.SymbolPathEncoder;
import com.quantai.gateway.dto.MarketDtos.HistoricalDataDto;
import com.quantai.gateway.dto.MarketDtos.IndicatorsDto;
import com.quantai.gateway.dto.MarketDtos.MarketSummaryEntryDto;
import com.quantai.gateway.dto.MarketDtos.MarketTickerDto;
import com.quantai.gateway.dto.MarketDtos.SignalDto;
import com.quantai.gateway.dto.MarketDtos.SignalScanResponseDto;
import com.quantai.gateway.dto.SystemDtos.GatewayHealthResponse;
import com.quantai.gateway.dto.SystemDtos.UpdaterStatusDto;
import com.quantai.gateway.exception.AiEngineTimeoutException;
import com.quantai.gateway.exception.AiEngineUnavailableException;
import java.util.Map;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Mono;

@Service
public class MarketGatewayService {

    private final AiEngineClient aiEngineClient;
    private final String applicationName;
    private final String version;

    public MarketGatewayService(
            AiEngineClient aiEngineClient,
            @Value("${spring.application.name:quant-ai-gateway}") String applicationName,
            @Value("${quant.gateway.version:0.1.0}") String version
    ) {
        this.aiEngineClient = aiEngineClient;
        this.applicationName = applicationName;
        this.version = version;
    }

    public Mono<GatewayHealthResponse> getCombinedHealth() {
        return aiEngineClient.getEngineHealth()
                .map(engine -> new GatewayHealthResponse(
                        "healthy",
                        applicationName,
                        version,
                        "paper-trading",
                        engine.status(),
                        engine.service(),
                        "Gateway and AI engine are healthy"
                ))
                .onErrorResume(AiEngineTimeoutException.class, ex -> Mono.just(new GatewayHealthResponse(
                        "degraded",
                        applicationName,
                        version,
                        "paper-trading",
                        "timeout",
                        null,
                        "AI engine health check timed out"
                )))
                .onErrorResume(AiEngineUnavailableException.class, ex -> Mono.just(new GatewayHealthResponse(
                        "degraded",
                        applicationName,
                        version,
                        "paper-trading",
                        "unavailable",
                        null,
                        "AI engine is unreachable"
                )))
                .onErrorResume(ex -> Mono.just(new GatewayHealthResponse(
                        "degraded",
                        applicationName,
                        version,
                        "paper-trading",
                        "error",
                        null,
                        "AI engine health check failed"
                )));
    }

    public Mono<UpdaterStatusDto> getUpdaterStatus(String timeframe) {
        return aiEngineClient.getUpdaterStatus(timeframe);
    }

    public Mono<Map<String, MarketSummaryEntryDto>> getMarkets() {
        return aiEngineClient.getMarkets();
    }

    public Mono<MarketTickerDto> getMarketTicker(String base, String quote) {
        return aiEngineClient.getMarketTicker(SymbolPathEncoder.validateParts(base, quote));
    }

    public Mono<HistoricalDataDto> getHistoricalData(String base, String quote, String timeframe, int limit) {
        return aiEngineClient.getHistoricalData(SymbolPathEncoder.validateParts(base, quote), timeframe, limit);
    }

    public Mono<IndicatorsDto> getIndicators(String base, String quote, String timeframe) {
        return aiEngineClient.getIndicators(SymbolPathEncoder.validateParts(base, quote), timeframe);
    }

    public Mono<SignalDto> getSignal(String base, String quote, String timeframe) {
        return aiEngineClient.getSignal(SymbolPathEncoder.validateParts(base, quote), timeframe);
    }

    public Mono<SignalScanResponseDto> scanSignals(String timeframe) {
        return aiEngineClient.scanSignals(timeframe);
    }
}
