package com.quantai.gateway.client;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.quantai.gateway.client.SymbolPathEncoder.SymbolParts;
import com.quantai.gateway.dto.AgentDtos.AgentChatRequest;
import com.quantai.gateway.dto.AgentDtos.AgentResearchRequest;
import com.quantai.gateway.dto.MarketDtos.HistoricalDataDto;
import com.quantai.gateway.dto.MarketDtos.IndicatorsDto;
import com.quantai.gateway.dto.MarketDtos.MarketSummaryEntryDto;
import com.quantai.gateway.dto.MarketDtos.MarketTickerDto;
import com.quantai.gateway.dto.MarketDtos.SignalDto;
import com.quantai.gateway.dto.MarketDtos.SignalScanResponseDto;
import com.quantai.gateway.dto.PaperDtos.PaperClosePositionRequest;
import com.quantai.gateway.dto.PaperDtos.PaperConfirmRequest;
import com.quantai.gateway.dto.PaperDtos.PaperEquitySnapshotDto;
import com.quantai.gateway.dto.PaperDtos.PaperOrderDto;
import com.quantai.gateway.dto.PaperDtos.PaperOrderExecutionDto;
import com.quantai.gateway.dto.PaperDtos.PaperOrderRequest;
import com.quantai.gateway.dto.PaperDtos.PaperPortfolioDto;
import com.quantai.gateway.dto.PaperDtos.PaperPortfolioResetRequest;
import com.quantai.gateway.dto.PaperDtos.PaperPositionDto;
import com.quantai.gateway.dto.PaperDtos.PaperRiskStatusDto;
import com.quantai.gateway.dto.PaperDtos.PaperSignalExecutionDto;
import com.quantai.gateway.dto.PaperDtos.PaperSignalOrderRequest;
import com.quantai.gateway.dto.PaperDtos.PaperTradeDto;
import com.quantai.gateway.dto.SystemDtos.AiEngineHealthDto;
import com.quantai.gateway.dto.SystemDtos.UpdaterStatusDto;
import com.quantai.gateway.exception.AiEngineException;
import com.quantai.gateway.exception.AiEngineTimeoutException;
import com.quantai.gateway.exception.AiEngineUnavailableException;
import io.netty.handler.timeout.ReadTimeoutException;
import io.netty.handler.timeout.WriteTimeoutException;
import java.net.ConnectException;
import java.net.UnknownHostException;
import java.nio.channels.ClosedChannelException;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.TimeoutException;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.reactive.function.client.ClientResponse;
import org.springframework.web.reactive.function.client.WebClient;
import org.springframework.web.reactive.function.client.WebClientRequestException;
import reactor.core.publisher.Mono;

@Component
public class AiEngineClient {

    private static final ParameterizedTypeReference<Map<String, MarketSummaryEntryDto>> MARKETS_MAP_TYPE =
            new ParameterizedTypeReference<>() {
            };
    private static final ParameterizedTypeReference<List<PaperPositionDto>> POSITIONS_LIST_TYPE =
            new ParameterizedTypeReference<>() {
            };
    private static final ParameterizedTypeReference<List<PaperOrderDto>> ORDERS_LIST_TYPE =
            new ParameterizedTypeReference<>() {
            };
    private static final ParameterizedTypeReference<List<PaperTradeDto>> TRADES_LIST_TYPE =
            new ParameterizedTypeReference<>() {
            };
    private static final ParameterizedTypeReference<List<PaperEquitySnapshotDto>> EQUITY_LIST_TYPE =
            new ParameterizedTypeReference<>() {
            };

    private final WebClient webClient;
    private final ObjectMapper objectMapper;

    public AiEngineClient(WebClient aiEngineWebClient, ObjectMapper objectMapper) {
        this.webClient = aiEngineWebClient;
        this.objectMapper = objectMapper;
    }

    public Mono<AiEngineHealthDto> getEngineHealth() {
        return get("/health", AiEngineHealthDto.class);
    }

    public Mono<UpdaterStatusDto> getUpdaterStatus(String timeframe) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/updater/status")
                        .queryParam("timeframe", timeframe)
                        .build())
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(UpdaterStatusDto.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<Map<String, MarketSummaryEntryDto>> getMarkets() {
        return webClient.get()
                .uri("/markets")
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(MARKETS_MAP_TYPE)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<MarketTickerDto> getMarketTicker(SymbolParts parts) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/market/{base}/{quote}")
                        .build(parts.base(), parts.quote()))
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(MarketTickerDto.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<HistoricalDataDto> getHistoricalData(SymbolParts parts, String timeframe, int limit) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/historical/{base}/{quote}")
                        .queryParam("timeframe", timeframe)
                        .queryParam("limit", limit)
                        .build(parts.base(), parts.quote()))
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(HistoricalDataDto.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<IndicatorsDto> getIndicators(SymbolParts parts, String timeframe) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/indicators/{base}/{quote}")
                        .queryParam("timeframe", timeframe)
                        .build(parts.base(), parts.quote()))
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(IndicatorsDto.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<SignalDto> getSignal(SymbolParts parts, String timeframe) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/signals/{base}/{quote}")
                        .queryParam("timeframe", timeframe)
                        .build(parts.base(), parts.quote()))
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(SignalDto.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<SignalScanResponseDto> scanSignals(String timeframe) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/scan-signals")
                        .queryParam("timeframe", timeframe)
                        .build())
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(SignalScanResponseDto.class)
                .onErrorMap(this::mapTransportError);
    }

    // --- Paper-trading proxy methods (strictly single-attempt; zero retries on POST) ---

    public Mono<PaperPortfolioDto> getPaperPortfolio(String priceSource) {
        return getPaperPortfolioForTenant(priceSource, "default");
    }

    public Mono<PaperPortfolioDto> resetPaperPortfolio(PaperPortfolioResetRequest request) {
        return resetPaperPortfolioForTenant(request, "default");
    }

    public Mono<PaperPortfolioDto> resetPaperPortfolioForTenant(PaperPortfolioResetRequest request, String tenant) {
        return webClient.post()
                .uri("/paper/portfolio/reset")
                .header("X-Quant-Portfolio", safeTenant(tenant))
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(request)
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(PaperPortfolioDto.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<List<PaperPositionDto>> getPaperPositions(String priceSource) {
        return getPaperPositionsForTenant(priceSource, "default");
    }

    public Mono<List<PaperPositionDto>> getPaperPositionsForTenant(String priceSource, String tenant) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/paper/positions")
                        .queryParam("price_source", priceSource)
                        .build())
                .header("X-Quant-Portfolio", safeTenant(tenant))
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(POSITIONS_LIST_TYPE)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<PaperOrderExecutionDto> submitPaperOrder(PaperOrderRequest request) {
        return submitPaperOrderForTenant(request, "default");
    }

    public Mono<PaperOrderExecutionDto> submitPaperOrderForTenant(PaperOrderRequest request, String tenant) {
        return webClient.post()
                .uri("/paper/orders")
                .header("X-Quant-Portfolio", safeTenant(tenant))
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(request)
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(PaperOrderExecutionDto.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<List<PaperOrderDto>> getPaperOrders(int limit, String status, String symbol) {
        return getPaperOrdersForTenant(limit, status, symbol, "default");
    }

    public Mono<List<PaperOrderDto>> getPaperOrdersForTenant(int limit, String status, String symbol, String tenant) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/paper/orders")
                        .queryParam("limit", limit)
                        .queryParamIfPresent("status", Optional.ofNullable(status))
                        .queryParamIfPresent("symbol", Optional.ofNullable(symbol))
                        .build())
                .header("X-Quant-Portfolio", safeTenant(tenant))
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(ORDERS_LIST_TYPE)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<List<PaperTradeDto>> getPaperTrades(int limit, String symbol) {
        return getPaperTradesForTenant(limit, symbol, "default");
    }

    public Mono<List<PaperTradeDto>> getPaperTradesForTenant(int limit, String symbol, String tenant) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/paper/trades")
                        .queryParam("limit", limit)
                        .queryParamIfPresent("symbol", Optional.ofNullable(symbol))
                        .build())
                .header("X-Quant-Portfolio", safeTenant(tenant))
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(TRADES_LIST_TYPE)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<List<PaperEquitySnapshotDto>> getPaperEquityCurve(int limit) {
        return getPaperEquityCurveForTenant(limit, "default");
    }

    public Mono<List<PaperEquitySnapshotDto>> getPaperEquityCurveForTenant(int limit, String tenant) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/paper/equity-curve")
                        .queryParam("limit", limit)
                        .build())
                .header("X-Quant-Portfolio", safeTenant(tenant))
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(EQUITY_LIST_TYPE)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<PaperRiskStatusDto> getPaperRiskStatus(String priceSource) {
        return getPaperRiskStatusForTenant(priceSource, "default");
    }

    public Mono<PaperRiskStatusDto> getPaperRiskStatusForTenant(String priceSource, String tenant) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/paper/risk/status")
                        .queryParam("price_source", priceSource)
                        .build())
                .header("X-Quant-Portfolio", safeTenant(tenant))
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(PaperRiskStatusDto.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<PaperPortfolioDto> resetPaperHalt(String priceSource, PaperConfirmRequest request) {
        return resetPaperHaltForTenant(priceSource, request, "default");
    }

    public Mono<PaperPortfolioDto> resetPaperHaltForTenant(String priceSource, PaperConfirmRequest request, String tenant) {
        return webClient.post()
                .uri(uriBuilder -> uriBuilder
                        .path("/paper/risk/reset-halt")
                        .queryParam("price_source", priceSource)
                        .build())
                .header("X-Quant-Portfolio", safeTenant(tenant))
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(request)
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(PaperPortfolioDto.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<PaperSignalExecutionDto> submitPaperOrderFromSignal(
            SymbolParts parts,
            PaperSignalOrderRequest request
    ) {
        return submitPaperOrderFromSignalForTenant(parts, request, "default");
    }

    public Mono<PaperSignalExecutionDto> submitPaperOrderFromSignalForTenant(
            SymbolParts parts,
            PaperSignalOrderRequest request,
            String tenant
    ) {
        return webClient.post()
                .uri(uriBuilder -> uriBuilder
                        .path("/paper/orders/from-signal/{base}/{quote}")
                        .build(parts.base(), parts.quote()))
                .header("X-Quant-Portfolio", safeTenant(tenant))
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(request)
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(PaperSignalExecutionDto.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<PaperOrderExecutionDto> closePaperPosition(
            SymbolParts parts,
            PaperClosePositionRequest request
    ) {
        return closePaperPositionForTenant(parts, request, "default");
    }

    public Mono<PaperOrderExecutionDto> closePaperPositionForTenant(
            SymbolParts parts,
            PaperClosePositionRequest request,
            String tenant
    ) {
        return webClient.post()
                .uri(uriBuilder -> uriBuilder
                        .path("/paper/positions/{base}/{quote}/close")
                        .build(parts.base(), parts.quote()))
                .header("X-Quant-Portfolio", safeTenant(tenant))
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(request)
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(PaperOrderExecutionDto.class)
                .onErrorMap(this::mapTransportError);
    }

    private String safeTenant(String tenant) {
        return (tenant == null || tenant.isBlank()) ? "default" : tenant;
    }

    // --- Phase 5 AI Research Agent proxy methods (zero retries on POST) ---

    public Mono<JsonNode> getAgentStatus() {
        return get("/agent/status", JsonNode.class);
    }

    public Mono<JsonNode> getAgentAnalysis(String symbol, String timeframe) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/agent/analysis")
                        .queryParamIfPresent("symbol", Optional.ofNullable(symbol))
                        .queryParam("timeframe", timeframe)
                        .build())
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(JsonNode.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<JsonNode> startAgentResearch(AgentResearchRequest request) {
        return post("/agent/research/start", request, JsonNode.class);
    }

    public Mono<JsonNode> getAgentResearchJob(String runId) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/agent/research/jobs/{runId}")
                        .build(runId))
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(JsonNode.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<JsonNode> pauseAgentResearch() {
        return postEmpty("/agent/research/pause", JsonNode.class);
    }

    public Mono<JsonNode> resumeAgentResearch() {
        return postEmpty("/agent/research/resume", JsonNode.class);
    }

    public Mono<JsonNode> cancelAgentResearch() {
        return postEmpty("/agent/research/cancel", JsonNode.class);
    }

    public Mono<JsonNode> getAgentHistory(int limit) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/agent/history")
                        .queryParam("limit", limit)
                        .build())
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(JsonNode.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<JsonNode> listAgentStrategies(
            String runId,
            String acceptanceStatus,
            String timeframe,
            String strategyFamily,
            int limit
    ) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/agent/strategies")
                        .queryParamIfPresent("run_id", Optional.ofNullable(runId))
                        .queryParamIfPresent("acceptance_status", Optional.ofNullable(acceptanceStatus))
                        .queryParamIfPresent("timeframe", Optional.ofNullable(timeframe))
                        .queryParamIfPresent("strategy_family", Optional.ofNullable(strategyFamily))
                        .queryParam("limit", limit)
                        .build())
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(JsonNode.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<JsonNode> compareAgentStrategies(String timeframe, int limit) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/agent/strategies/compare")
                        .queryParamIfPresent("timeframe", Optional.ofNullable(timeframe))
                        .queryParam("limit", limit)
                        .build())
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(JsonNode.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<JsonNode> getAgentStrategyDetail(long strategyId) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/agent/strategies/{strategyId}")
                        .build(strategyId))
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(JsonNode.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<JsonNode> getAgentMonitoring(boolean persist) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/agent/monitoring")
                        .queryParam("persist", persist)
                        .build())
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(JsonNode.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<JsonNode> getAgentReport() {
        return get("/agent/report", JsonNode.class);
    }

    public Mono<JsonNode> sendAgentChat(AgentChatRequest request) {
        return post("/agent/chat", request, JsonNode.class);
    }

    public Mono<JsonNode> getAgentChatHistory(String sessionId, int limit) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/agent/chat/history")
                        .queryParam("session_id", sessionId)
                        .queryParam("limit", limit)
                        .build())
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(JsonNode.class)
                .onErrorMap(this::mapTransportError);
    }

    public Mono<JsonNode> getRealtimeStatus() {
        return get("/realtime/status", JsonNode.class);
    }

    public Mono<JsonNode> getRealtimeSnapshot() {
        return get("/realtime/snapshot", JsonNode.class);
    }

    public Mono<PaperPortfolioDto> getPaperPortfolioForTenant(String priceSource, String tenantHeader) {
        return webClient.get()
                .uri(uriBuilder -> uriBuilder
                        .path("/paper/portfolio")
                        .queryParam("price_source", priceSource)
                        .build())
                .header("X-Quant-Portfolio", safeTenant(tenantHeader))
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(PaperPortfolioDto.class)
                .onErrorMap(this::mapTransportError);
    }

    private <T> Mono<T> postEmpty(String path, Class<T> responseType) {
        return webClient.post()
                .uri(path)
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(responseType)
                .onErrorMap(this::mapTransportError);
    }

    private <T> Mono<T> post(String path, Object body, Class<T> responseType) {
        return webClient.post()
                .uri(path)
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue(body)
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(responseType)
                .onErrorMap(this::mapTransportError);
    }

    private <T> Mono<T> get(String path, Class<T> responseType) {
        return webClient.get()
                .uri(path)
                .retrieve()
                .onStatus(HttpStatusCode::isError, this::toAiEngineException)
                .bodyToMono(responseType)
                .onErrorMap(this::mapTransportError);
    }

    private Mono<? extends Throwable> toAiEngineException(ClientResponse response) {
        HttpStatusCode status = response.statusCode();
        return response.bodyToMono(String.class)
                .defaultIfEmpty("")
                .map(rawBody -> {
                    JsonNode jsonNode = tryParseJson(rawBody);
                    String message = extractDetailMessage(jsonNode, rawBody, status);
                    return new AiEngineException(status, jsonNode, message);
                });
    }

    private JsonNode tryParseJson(String rawBody) {
        if (rawBody == null || rawBody.isBlank()) {
            return null;
        }
        try {
            return objectMapper.readTree(rawBody);
        } catch (Exception ignored) {
            return null;
        }
    }

    private String extractDetailMessage(JsonNode jsonNode, String rawBody, HttpStatusCode status) {
        if (jsonNode != null && jsonNode.hasNonNull("detail")) {
            return jsonNode.get("detail").asText();
        }
        if (rawBody != null && !rawBody.isBlank()) {
            return "AI engine responded with HTTP " + status.value();
        }
        return "AI engine request failed with HTTP " + status.value();
    }

    private Throwable mapTransportError(Throwable error) {
        if (error instanceof AiEngineException
                || error instanceof AiEngineTimeoutException
                || error instanceof AiEngineUnavailableException) {
            return error;
        }
        if (hasCause(error, TimeoutException.class)
                || hasCause(error, ReadTimeoutException.class)
                || hasCause(error, WriteTimeoutException.class)) {
            return new AiEngineTimeoutException("AI engine request timed out", error);
        }
        if (hasCause(error, ConnectException.class)
                || hasCause(error, ClosedChannelException.class)
                || hasCause(error, UnknownHostException.class)
                || error instanceof WebClientRequestException) {
            return new AiEngineUnavailableException("Unable to connect to AI engine", error);
        }
        return error;
    }

    private boolean hasCause(Throwable error, Class<? extends Throwable> targetType) {
        Throwable cursor = error;
        while (cursor != null) {
            if (targetType.isInstance(cursor)) {
                return true;
            }
            cursor = cursor.getCause();
        }
        return false;
    }
}
