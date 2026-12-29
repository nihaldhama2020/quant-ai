package com.quantai.gateway.service;

import com.fasterxml.jackson.databind.JsonNode;
import com.quantai.gateway.client.AiEngineClient;
import com.quantai.gateway.dto.AgentDtos.AgentChatRequest;
import com.quantai.gateway.dto.AgentDtos.AgentResearchRequest;
import org.springframework.stereotype.Service;
import reactor.core.publisher.Mono;

@Service
public class AgentGatewayService {

    private final AiEngineClient aiEngineClient;

    public AgentGatewayService(AiEngineClient aiEngineClient) {
        this.aiEngineClient = aiEngineClient;
    }

    public Mono<JsonNode> getStatus() {
        return aiEngineClient.getAgentStatus();
    }

    public Mono<JsonNode> getAnalysis(String symbol, String timeframe) {
        return aiEngineClient.getAgentAnalysis(symbol, timeframe);
    }

    public Mono<JsonNode> startResearch(AgentResearchRequest request) {
        return aiEngineClient.startAgentResearch(request);
    }

    public Mono<JsonNode> getResearchJob(String runId) {
        return aiEngineClient.getAgentResearchJob(runId);
    }

    public Mono<JsonNode> pauseResearch() {
        return aiEngineClient.pauseAgentResearch();
    }

    public Mono<JsonNode> resumeResearch() {
        return aiEngineClient.resumeAgentResearch();
    }

    public Mono<JsonNode> cancelResearch() {
        return aiEngineClient.cancelAgentResearch();
    }

    public Mono<JsonNode> getHistory(int limit) {
        return aiEngineClient.getAgentHistory(limit);
    }

    public Mono<JsonNode> listStrategies(
            String runId,
            String acceptanceStatus,
            String timeframe,
            String strategyFamily,
            int limit
    ) {
        return aiEngineClient.listAgentStrategies(runId, acceptanceStatus, timeframe, strategyFamily, limit);
    }

    public Mono<JsonNode> compareStrategies(String timeframe, int limit) {
        return aiEngineClient.compareAgentStrategies(timeframe, limit);
    }

    public Mono<JsonNode> getStrategyDetail(long strategyId) {
        return aiEngineClient.getAgentStrategyDetail(strategyId);
    }

    public Mono<JsonNode> getMonitoring(boolean persist) {
        return aiEngineClient.getAgentMonitoring(persist);
    }

    public Mono<JsonNode> getReport() {
        return aiEngineClient.getAgentReport();
    }

    public Mono<JsonNode> chat(AgentChatRequest request) {
        return aiEngineClient.sendAgentChat(request);
    }

    public Mono<JsonNode> getChatHistory(String sessionId, int limit) {
        return aiEngineClient.getAgentChatHistory(sessionId, limit);
    }
}
