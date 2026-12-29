package com.quantai.gateway.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.quantai.gateway.dto.AgentDtos.AgentChatRequest;
import com.quantai.gateway.dto.AgentDtos.AgentResearchRequest;
import com.quantai.gateway.service.AgentGatewayService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import reactor.core.publisher.Mono;

/**
 * Stateless API gateway endpoints for Phase 5 AI Quant Research Agent.
 * Zero direct SQLite access and zero automatic retries on POST operations.
 */
@Validated
@RestController
@RequestMapping("/api/v1/agent")
public class AgentController {

    private final AgentGatewayService agentGatewayService;

    public AgentController(AgentGatewayService agentGatewayService) {
        this.agentGatewayService = agentGatewayService;
    }

    @GetMapping("/status")
    public Mono<JsonNode> status() {
        return agentGatewayService.getStatus();
    }

    @GetMapping("/analysis")
    public Mono<JsonNode> analysis(
            @RequestParam(required = false) String symbol,
            @RequestParam(defaultValue = "1h") String timeframe
    ) {
        return agentGatewayService.getAnalysis(symbol, timeframe);
    }

    @PostMapping("/research/start")
    public Mono<JsonNode> startResearch(@Valid @RequestBody AgentResearchRequest request) {
        return agentGatewayService.startResearch(request);
    }

    @GetMapping("/research/jobs/{runId}")
    public Mono<JsonNode> getResearchJob(@PathVariable String runId) {
        return agentGatewayService.getResearchJob(runId);
    }

    @PostMapping("/research/pause")
    public Mono<JsonNode> pauseResearch() {
        return agentGatewayService.pauseResearch();
    }

    @PostMapping("/research/resume")
    public Mono<JsonNode> resumeResearch() {
        return agentGatewayService.resumeResearch();
    }

    @PostMapping("/research/cancel")
    public Mono<JsonNode> cancelResearch() {
        return agentGatewayService.cancelResearch();
    }

    @GetMapping("/history")
    public Mono<JsonNode> history(
            @RequestParam(defaultValue = "20") @Min(1) @Max(100) int limit
    ) {
        return agentGatewayService.getHistory(limit);
    }

    @GetMapping("/strategies")
    public Mono<JsonNode> listStrategies(
            @RequestParam(name = "run_id", required = false) String runId,
            @RequestParam(name = "acceptance_status", required = false) String acceptanceStatus,
            @RequestParam(required = false) String timeframe,
            @RequestParam(name = "strategy_family", required = false) String strategyFamily,
            @RequestParam(defaultValue = "100") @Min(1) @Max(200) int limit
    ) {
        return agentGatewayService.listStrategies(runId, acceptanceStatus, timeframe, strategyFamily, limit);
    }

    @GetMapping("/strategies/compare")
    public Mono<JsonNode> compareStrategies(
            @RequestParam(required = false) String timeframe,
            @RequestParam(defaultValue = "50") @Min(1) @Max(150) int limit
    ) {
        return agentGatewayService.compareStrategies(timeframe, limit);
    }

    @GetMapping("/strategies/{strategyId}")
    public Mono<JsonNode> strategyDetail(@PathVariable long strategyId) {
        return agentGatewayService.getStrategyDetail(strategyId);
    }

    @GetMapping("/monitoring")
    public Mono<JsonNode> monitoring(
            @RequestParam(defaultValue = "false") boolean persist
    ) {
        return agentGatewayService.getMonitoring(persist);
    }

    @GetMapping("/report")
    public Mono<JsonNode> report() {
        return agentGatewayService.getReport();
    }

    @PostMapping("/chat")
    public Mono<JsonNode> chat(@Valid @RequestBody AgentChatRequest request) {
        return agentGatewayService.chat(request);
    }

    @GetMapping("/chat/history")
    public Mono<JsonNode> chatHistory(
            @RequestParam(name = "session_id", defaultValue = "default") String sessionId,
            @RequestParam(defaultValue = "50") @Min(1) @Max(200) int limit
    ) {
        return agentGatewayService.getChatHistory(sessionId, limit);
    }
}
