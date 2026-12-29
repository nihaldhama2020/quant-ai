package com.quantai.gateway.service;

import com.quantai.gateway.client.AiEngineClient;
import com.quantai.gateway.client.SymbolPathEncoder;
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
import java.util.List;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Mono;

/**
 * Stateless pass-through service for FastAPI paper-trading endpoints.
 * Forwards server-derived X-Quant-Portfolio tenant scoping only — never trusts
 * client-supplied portfolio IDs. No trading logic or SQLite access lives in Java.
 */
@Service
public class PaperTradingGatewayService {

    private final AiEngineClient aiEngineClient;

    public PaperTradingGatewayService(AiEngineClient aiEngineClient) {
        this.aiEngineClient = aiEngineClient;
    }

    public Mono<PaperPortfolioDto> getPortfolio(String priceSource) {
        return getPortfolio(priceSource, "default");
    }

    public Mono<PaperPortfolioDto> getPortfolio(String priceSource, String tenant) {
        return aiEngineClient.getPaperPortfolioForTenant(priceSource, tenant);
    }

    public Mono<PaperPortfolioDto> resetPortfolio(PaperPortfolioResetRequest request) {
        return resetPortfolio(request, "default");
    }

    public Mono<PaperPortfolioDto> resetPortfolio(PaperPortfolioResetRequest request, String tenant) {
        return aiEngineClient.resetPaperPortfolioForTenant(request, tenant);
    }

    public Mono<List<PaperPositionDto>> getPositions(String priceSource) {
        return getPositions(priceSource, "default");
    }

    public Mono<List<PaperPositionDto>> getPositions(String priceSource, String tenant) {
        return aiEngineClient.getPaperPositionsForTenant(priceSource, tenant);
    }

    public Mono<PaperOrderExecutionDto> submitOrder(PaperOrderRequest request) {
        return submitOrder(request, "default");
    }

    public Mono<PaperOrderExecutionDto> submitOrder(PaperOrderRequest request, String tenant) {
        return aiEngineClient.submitPaperOrderForTenant(request, tenant);
    }

    public Mono<List<PaperOrderDto>> getOrders(int limit, String status, String symbol) {
        return getOrders(limit, status, symbol, "default");
    }

    public Mono<List<PaperOrderDto>> getOrders(int limit, String status, String symbol, String tenant) {
        return aiEngineClient.getPaperOrdersForTenant(limit, status, symbol, tenant);
    }

    public Mono<List<PaperTradeDto>> getTrades(int limit, String symbol) {
        return getTrades(limit, symbol, "default");
    }

    public Mono<List<PaperTradeDto>> getTrades(int limit, String symbol, String tenant) {
        return aiEngineClient.getPaperTradesForTenant(limit, symbol, tenant);
    }

    public Mono<List<PaperEquitySnapshotDto>> getEquityCurve(int limit) {
        return getEquityCurve(limit, "default");
    }

    public Mono<List<PaperEquitySnapshotDto>> getEquityCurve(int limit, String tenant) {
        return aiEngineClient.getPaperEquityCurveForTenant(limit, tenant);
    }

    public Mono<PaperRiskStatusDto> getRiskStatus(String priceSource) {
        return getRiskStatus(priceSource, "default");
    }

    public Mono<PaperRiskStatusDto> getRiskStatus(String priceSource, String tenant) {
        return aiEngineClient.getPaperRiskStatusForTenant(priceSource, tenant);
    }

    public Mono<PaperPortfolioDto> resetHalt(String priceSource, PaperConfirmRequest request) {
        return resetHalt(priceSource, request, "default");
    }

    public Mono<PaperPortfolioDto> resetHalt(String priceSource, PaperConfirmRequest request, String tenant) {
        return aiEngineClient.resetPaperHaltForTenant(priceSource, request, tenant);
    }

    public Mono<PaperSignalExecutionDto> submitOrderFromSignal(
            String base, String quote, PaperSignalOrderRequest request
    ) {
        return submitOrderFromSignal(base, quote, request, "default");
    }

    public Mono<PaperSignalExecutionDto> submitOrderFromSignal(
            String base, String quote, PaperSignalOrderRequest request, String tenant
    ) {
        var parts = SymbolPathEncoder.validateParts(base, quote);
        PaperSignalOrderRequest safeBody = request != null
                ? request
                : new PaperSignalOrderRequest(null, null, null, null, null, null, null, null);
        return aiEngineClient.submitPaperOrderFromSignalForTenant(parts, safeBody, tenant);
    }

    public Mono<PaperOrderExecutionDto> closePosition(
            String base, String quote, PaperClosePositionRequest request
    ) {
        return closePosition(base, quote, request, "default");
    }

    public Mono<PaperOrderExecutionDto> closePosition(
            String base, String quote, PaperClosePositionRequest request, String tenant
    ) {
        var parts = SymbolPathEncoder.validateParts(base, quote);
        PaperClosePositionRequest safeBody = request != null
                ? request
                : new PaperClosePositionRequest(null, null, null);
        return aiEngineClient.closePaperPositionForTenant(parts, safeBody, tenant);
    }
}
