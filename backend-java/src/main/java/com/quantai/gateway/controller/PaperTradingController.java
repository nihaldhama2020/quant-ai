package com.quantai.gateway.controller;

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
import com.quantai.gateway.saas.AuthService;
import com.quantai.gateway.service.PaperTradingGatewayService;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import java.util.List;
import org.springframework.http.HttpHeaders;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import reactor.core.publisher.Mono;

/**
 * Paper-trading API proxy with server-side JWT tenant scoping.
 * Client-supplied X-Quant-Portfolio headers are strictly ignored.
 */
@Validated
@RestController
@RequestMapping("/api/v1/paper")
public class PaperTradingController {

    private final PaperTradingGatewayService paperTradingGatewayService;
    private final AuthService authService;

    public PaperTradingController(
            PaperTradingGatewayService paperTradingGatewayService,
            AuthService authService
    ) {
        this.paperTradingGatewayService = paperTradingGatewayService;
        this.authService = authService;
    }

    @GetMapping("/portfolio")
    public Mono<PaperPortfolioDto> portfolio(
            @RequestParam(name = "price_source", defaultValue = "latest_candle") String priceSource,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        return paperTradingGatewayService.getPortfolio(priceSource, authService.resolveTenantPortfolioHeader(auth));
    }

    @PostMapping("/portfolio/reset")
    public Mono<PaperPortfolioDto> resetPortfolio(
            @RequestBody PaperPortfolioResetRequest request,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        return paperTradingGatewayService.resetPortfolio(request, authService.resolveTenantPortfolioHeader(auth));
    }

    @GetMapping("/positions")
    public Mono<List<PaperPositionDto>> positions(
            @RequestParam(name = "price_source", defaultValue = "latest_candle") String priceSource,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        return paperTradingGatewayService.getPositions(priceSource, authService.resolveTenantPortfolioHeader(auth));
    }

    @PostMapping("/orders")
    public Mono<PaperOrderExecutionDto> submitOrder(
            @RequestBody PaperOrderRequest request,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        return paperTradingGatewayService.submitOrder(request, authService.resolveTenantPortfolioHeader(auth));
    }

    @GetMapping("/orders")
    public Mono<List<PaperOrderDto>> orders(
            @RequestParam(defaultValue = "50") @Min(1) @Max(500) int limit,
            @RequestParam(required = false) String status,
            @RequestParam(required = false) String symbol,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        return paperTradingGatewayService.getOrders(limit, status, symbol, authService.resolveTenantPortfolioHeader(auth));
    }

    @GetMapping("/trades")
    public Mono<List<PaperTradeDto>> trades(
            @RequestParam(defaultValue = "50") @Min(1) @Max(500) int limit,
            @RequestParam(required = false) String symbol,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        return paperTradingGatewayService.getTrades(limit, symbol, authService.resolveTenantPortfolioHeader(auth));
    }

    @GetMapping("/equity-curve")
    public Mono<List<PaperEquitySnapshotDto>> equityCurve(
            @RequestParam(defaultValue = "200") @Min(1) @Max(1000) int limit,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        return paperTradingGatewayService.getEquityCurve(limit, authService.resolveTenantPortfolioHeader(auth));
    }

    @GetMapping("/risk/status")
    public Mono<PaperRiskStatusDto> riskStatus(
            @RequestParam(name = "price_source", defaultValue = "latest_candle") String priceSource,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        return paperTradingGatewayService.getRiskStatus(priceSource, authService.resolveTenantPortfolioHeader(auth));
    }

    @PostMapping("/risk/reset-halt")
    public Mono<PaperPortfolioDto> resetHalt(
            @RequestParam(name = "price_source", defaultValue = "latest_candle") String priceSource,
            @RequestBody PaperConfirmRequest request,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        return paperTradingGatewayService.resetHalt(priceSource, request, authService.resolveTenantPortfolioHeader(auth));
    }

    @PostMapping("/orders/from-signal/{base}/{quote}")
    public Mono<PaperSignalExecutionDto> submitOrderFromSignal(
            @PathVariable String base,
            @PathVariable String quote,
            @RequestBody(required = false) PaperSignalOrderRequest request,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        return paperTradingGatewayService.submitOrderFromSignal(base, quote, request, authService.resolveTenantPortfolioHeader(auth));
    }

    @PostMapping("/positions/{base}/{quote}/close")
    public Mono<PaperOrderExecutionDto> closePosition(
            @PathVariable String base,
            @PathVariable String quote,
            @RequestBody(required = false) PaperClosePositionRequest request,
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        return paperTradingGatewayService.closePosition(base, quote, request, authService.resolveTenantPortfolioHeader(auth));
    }
}
