package com.quantai.gateway.service;

import com.quantai.gateway.dto.DashboardSummaryDto;
import com.quantai.gateway.dto.DashboardSummaryDto.DashboardSectionsDto;
import com.quantai.gateway.dto.DashboardSummaryDto.SectionResult;
import com.quantai.gateway.exception.AiEngineException;
import com.quantai.gateway.exception.AiEngineTimeoutException;
import com.quantai.gateway.exception.AiEngineUnavailableException;
import java.time.Instant;
import java.util.List;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Mono;

/**
 * Non-blocking dashboard orchestration service combining existing gateway services
 * via Reactor Mono.zip with per-section degradation and zero fabricated values.
 */
@Service
public class DashboardOrchestrationService {

    private static final int TOTAL_SECTIONS = 6;

    private final MarketGatewayService marketGatewayService;
    private final PaperTradingGatewayService paperTradingGatewayService;

    public DashboardOrchestrationService(
            MarketGatewayService marketGatewayService,
            PaperTradingGatewayService paperTradingGatewayService
    ) {
        this.marketGatewayService = marketGatewayService;
        this.paperTradingGatewayService = paperTradingGatewayService;
    }

    public Mono<DashboardSummaryDto> getDashboardSummary(String timeframe, String priceSource) {
        Mono<SectionResult<com.quantai.gateway.dto.PaperDtos.PaperPortfolioDto>> portfolioMono =
                wrap(paperTradingGatewayService.getPortfolio(priceSource));
        Mono<SectionResult<List<com.quantai.gateway.dto.PaperDtos.PaperPositionDto>>> positionsMono =
                wrap(paperTradingGatewayService.getPositions(priceSource));
        Mono<SectionResult<com.quantai.gateway.dto.PaperDtos.PaperRiskStatusDto>> riskMono =
                wrap(paperTradingGatewayService.getRiskStatus(priceSource));
        Mono<SectionResult<java.util.Map<String, com.quantai.gateway.dto.MarketDtos.MarketSummaryEntryDto>>> marketsMono =
                wrap(marketGatewayService.getMarkets());
        Mono<SectionResult<com.quantai.gateway.dto.MarketDtos.SignalScanResponseDto>> signalsMono =
                wrap(marketGatewayService.scanSignals(timeframe));
        Mono<SectionResult<com.quantai.gateway.dto.SystemDtos.UpdaterStatusDto>> updaterMono =
                wrap(marketGatewayService.getUpdaterStatus(timeframe));

        return Mono.zip(portfolioMono, positionsMono, riskMono, marketsMono, signalsMono, updaterMono)
                .flatMap(tuple -> {
                    DashboardSectionsDto sections = new DashboardSectionsDto(
                            tuple.getT1(),
                            tuple.getT2(),
                            tuple.getT3(),
                            tuple.getT4(),
                            tuple.getT5(),
                            tuple.getT6()
                    );

                    List<SectionResult<?>> all = List.of(
                            sections.portfolio(),
                            sections.positions(),
                            sections.riskStatus(),
                            sections.markets(),
                            sections.signals(),
                            sections.updaterStatus()
                    );

                    int available = (int) all.stream().filter(SectionResult::isOk).count();
                    int failed = TOTAL_SECTIONS - available;

                    if (available == 0) {
                        return Mono.error(resolveTotalFailure(all));
                    }

                    String overallStatus = failed == 0 ? "ok" : "degraded";
                    return Mono.just(new DashboardSummaryDto(
                            overallStatus,
                            "paper-trading",
                            Instant.now().toString(),
                            timeframe,
                            priceSource,
                            available,
                            failed,
                            sections
                    ));
                });
    }

    private <T> Mono<SectionResult<T>> wrap(Mono<T> source) {
        return source
                .map(SectionResult::ok)
                .onErrorResume(AiEngineTimeoutException.class, ex -> Mono.just(
                        SectionResult.failed("timeout", "AI_ENGINE_TIMEOUT", "AI engine request timed out")
                ))
                .onErrorResume(AiEngineUnavailableException.class, ex -> Mono.just(
                        SectionResult.failed("unavailable", "AI_ENGINE_UNAVAILABLE", "AI engine is unreachable")
                ))
                .onErrorResume(AiEngineException.class, ex -> {
                    if (ex.getStatusCode().is4xxClientError()) {
                        return Mono.just(SectionResult.failed(
                                "error",
                                "AI_ENGINE_REJECTED",
                                "AI engine rejected the request with HTTP " + ex.getStatusCode().value()
                        ));
                    }
                    return Mono.just(SectionResult.failed(
                            "error",
                            "AI_ENGINE_ERROR",
                            "AI engine returned an internal error"
                    ));
                })
                .onErrorResume(ex -> Mono.just(
                        SectionResult.failed("error", "GATEWAY_SECTION_ERROR", "Unable to retrieve section data")
                ));
    }

    private RuntimeException resolveTotalFailure(List<SectionResult<?>> all) {
        boolean allTimeout = all.stream().allMatch(s -> "timeout".equals(s.status()));
        if (allTimeout) {
            return new AiEngineTimeoutException("All dashboard upstream requests timed out", null);
        }
        boolean anyUnavailable = all.stream().anyMatch(s -> "unavailable".equals(s.status()));
        if (anyUnavailable) {
            return new AiEngineUnavailableException("All dashboard upstream requests failed (AI engine unreachable)", null);
        }
        return new AiEngineException(HttpStatus.BAD_GATEWAY, null, "All dashboard upstream requests failed");
    }
}
