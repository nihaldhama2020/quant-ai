package com.quantai.gateway.controller;

import com.quantai.gateway.dto.MarketDtos.HistoricalDataDto;
import com.quantai.gateway.dto.MarketDtos.IndicatorsDto;
import com.quantai.gateway.dto.MarketDtos.MarketSummaryEntryDto;
import com.quantai.gateway.dto.MarketDtos.MarketTickerDto;
import com.quantai.gateway.dto.MarketDtos.SignalDto;
import com.quantai.gateway.dto.MarketDtos.SignalScanResponseDto;
import com.quantai.gateway.dto.SystemDtos.GatewayHealthResponse;
import com.quantai.gateway.dto.SystemDtos.UpdaterStatusDto;
import com.quantai.gateway.service.MarketGatewayService;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import java.util.Map;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import reactor.core.publisher.Mono;

@Validated
@RestController
@RequestMapping("/api/v1")
public class MarketController {

    private final MarketGatewayService marketGatewayService;

    public MarketController(MarketGatewayService marketGatewayService) {
        this.marketGatewayService = marketGatewayService;
    }

    @GetMapping("/health")
    public Mono<GatewayHealthResponse> health() {
        return marketGatewayService.getCombinedHealth();
    }

    @GetMapping("/updater/status")
    public Mono<UpdaterStatusDto> updaterStatus(
            @RequestParam(defaultValue = "15m") String timeframe
    ) {
        return marketGatewayService.getUpdaterStatus(timeframe);
    }

    @GetMapping("/markets")
    public Mono<Map<String, MarketSummaryEntryDto>> markets() {
        return marketGatewayService.getMarkets();
    }

    @GetMapping("/market/{base}/{quote}")
    public Mono<MarketTickerDto> marketTicker(
            @PathVariable String base,
            @PathVariable String quote
    ) {
        return marketGatewayService.getMarketTicker(base, quote);
    }

    @GetMapping("/historical/{base}/{quote}")
    public Mono<HistoricalDataDto> historical(
            @PathVariable String base,
            @PathVariable String quote,
            @RequestParam(defaultValue = "15m") String timeframe,
            @RequestParam(defaultValue = "100") @Min(1) @Max(500) int limit
    ) {
        return marketGatewayService.getHistoricalData(base, quote, timeframe, limit);
    }

    @GetMapping("/indicators/{base}/{quote}")
    public Mono<IndicatorsDto> indicators(
            @PathVariable String base,
            @PathVariable String quote,
            @RequestParam(defaultValue = "15m") String timeframe
    ) {
        return marketGatewayService.getIndicators(base, quote, timeframe);
    }

    @GetMapping("/signals/{base}/{quote}")
    public Mono<SignalDto> signal(
            @PathVariable String base,
            @PathVariable String quote,
            @RequestParam(defaultValue = "15m") String timeframe
    ) {
        return marketGatewayService.getSignal(base, quote, timeframe);
    }

    @GetMapping("/signals/scan")
    public Mono<SignalScanResponseDto> scanSignals(
            @RequestParam(defaultValue = "15m") String timeframe
    ) {
        return marketGatewayService.scanSignals(timeframe);
    }
}
