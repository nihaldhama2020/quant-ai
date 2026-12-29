package com.quantai.gateway.controller;

import com.quantai.gateway.dto.DashboardSummaryDto;
import com.quantai.gateway.service.DashboardOrchestrationService;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import reactor.core.publisher.Mono;

@RestController
@RequestMapping("/api/v1/dashboard")
public class DashboardController {

    private final DashboardOrchestrationService dashboardOrchestrationService;

    public DashboardController(DashboardOrchestrationService dashboardOrchestrationService) {
        this.dashboardOrchestrationService = dashboardOrchestrationService;
    }

    @GetMapping("/summary")
    public Mono<DashboardSummaryDto> summary(
            @RequestParam(defaultValue = "15m") String timeframe,
            @RequestParam(name = "price_source", defaultValue = "latest_candle") String priceSource
    ) {
        return dashboardOrchestrationService.getDashboardSummary(timeframe, priceSource);
    }
}
