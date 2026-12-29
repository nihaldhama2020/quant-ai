package com.quantai.gateway.controller;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.util.concurrent.TimeUnit;
import okhttp3.mockwebserver.MockResponse;
import okhttp3.mockwebserver.MockWebServer;
import okhttp3.mockwebserver.RecordedRequest;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.reactive.server.WebTestClient;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class AgentControllerIntegrationTest {

    private static MockWebServer mockAiEngine;

    @Autowired
    private WebTestClient webTestClient;

    @BeforeAll
    static void startServer() throws IOException {
        mockAiEngine = new MockWebServer();
        mockAiEngine.start();
    }

    @AfterAll
    static void stopServer() throws IOException {
        mockAiEngine.shutdown();
    }

    @DynamicPropertySource
    static void registerProps(DynamicPropertyRegistry registry) {
        registry.add("quant.ai-engine.base-url", () -> mockAiEngine.url("/").toString().replaceAll("/$", ""));
        registry.add("quant.ai-engine.connect-timeout-ms", () -> 1200);
        registry.add("quant.ai-engine.response-timeout-ms", () -> 1000);
        registry.add("quant.ai-engine.read-timeout-ms", () -> 1000);
    }

    @BeforeEach
    void drainRequests() {
        while (mockAiEngine.getRequestCount() > 0) {
            try {
                if (mockAiEngine.takeRequest(1, TimeUnit.MILLISECONDS) == null) {
                    break;
                }
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                break;
            }
        }
    }

    @Test
    void proxiesStatusAnalysisStrategiesMonitoringReportAndChat() throws InterruptedException {
        mockAiEngine.enqueue(jsonResponse("{\"agent_name\":\"QUANT AI Research Agent\",\"mode\":\"ANALYSIS\",\"paper_trading_only\":true}"));
        webTestClient.get().uri("/api/v1/agent/status")
                .exchange().expectStatus().isOk()
                .expectBody()
                .jsonPath("$.paper_trading_only").isEqualTo(true);
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/agent/status");

        mockAiEngine.enqueue(jsonResponse("{\"mode\":\"ANALYSIS\",\"timeframe\":\"1h\",\"symbols\":{}}"));
        webTestClient.get().uri("/api/v1/agent/analysis?symbol=BTC/USDT&timeframe=1h")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.timeframe").isEqualTo("1h");
        assertThat(mockAiEngine.takeRequest().getPath()).contains("/agent/analysis");

        mockAiEngine.enqueue(jsonResponse("{\"total\":1,\"strategies\":[{\"id\":1,\"oos_profit_factor\":1.12}]}"));
        webTestClient.get().uri("/api/v1/agent/strategies/compare?timeframe=4h&limit=25")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.strategies[0].oos_profit_factor").isEqualTo(1.12);
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/agent/strategies/compare?timeframe=4h&limit=25");

        mockAiEngine.enqueue(jsonResponse("{\"id\":7,\"strategy_family\":\"ema_crossover\"}"));
        webTestClient.get().uri("/api/v1/agent/strategies/7")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.id").isEqualTo(7);
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/agent/strategies/7");

        mockAiEngine.enqueue(jsonResponse("{\"paper_trade_count\":0,\"deterioration_detected\":false}"));
        webTestClient.get().uri("/api/v1/agent/monitoring?persist=false")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.paper_trade_count").isEqualTo(0);
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/agent/monitoring?persist=false");

        mockAiEngine.enqueue(jsonResponse("{\"mode\":\"REPORT\"}"));
        webTestClient.get().uri("/api/v1/agent/report")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.mode").isEqualTo("REPORT");
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/agent/report");

        mockAiEngine.enqueue(jsonResponse("{\"reply\":\"Deterministic answer\",\"mode\":\"deterministic\",\"llm_used\":false}"));
        webTestClient.post().uri("/api/v1/agent/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"question\":\"Why did baseline lose?\",\"session_id\":\"default\"}")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.mode").isEqualTo("deterministic");
        RecordedRequest chatReq = mockAiEngine.takeRequest();
        assertThat(chatReq.getMethod()).isEqualTo("POST");
        assertThat(chatReq.getPath()).isEqualTo("/agent/chat");
    }

    @Test
    void doesNotRetryResearchStartPostOnConflictOrError() throws InterruptedException {
        int before = mockAiEngine.getRequestCount();
        mockAiEngine.enqueue(new MockResponse()
                .setResponseCode(409)
                .setHeader("Content-Type", "application/json")
                .setBody("{\"detail\":\"Another research job is already running\"}"));

        webTestClient.post().uri("/api/v1/agent/research/start")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"mode\":\"RESEARCH\",\"timeframes\":[\"1h\"],\"max_experiments\":10}")
                .exchange()
                .expectStatus().isEqualTo(409)
                .expectBody()
                .jsonPath("$.detail").isEqualTo("Another research job is already running");

        assertThat(mockAiEngine.getRequestCount() - before).isEqualTo(1);
        RecordedRequest req = mockAiEngine.takeRequest();
        assertThat(req.getMethod()).isEqualTo("POST");
        assertThat(req.getPath()).isEqualTo("/agent/research/start");

        // Upstream 5xx maps to 502 with ZERO retries
        mockAiEngine.enqueue(new MockResponse()
                .setResponseCode(500)
                .setHeader("Content-Type", "application/json")
                .setBody("{\"detail\":\"boom\"}"));

        webTestClient.post().uri("/api/v1/agent/research/start")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"mode\":\"RESEARCH\",\"timeframes\":[\"1h\"],\"max_experiments\":10}")
                .exchange()
                .expectStatus().isEqualTo(502);

        assertThat(mockAiEngine.getRequestCount() - before).isEqualTo(2);
    }

    @Test
    void rejectsInvalidValidationBeforeCallingUpstream() {
        int before = mockAiEngine.getRequestCount();
        webTestClient.post().uri("/api/v1/agent/chat")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"question\":\"a\"}")
                .exchange()
                .expectStatus().isBadRequest();

        assertThat(mockAiEngine.getRequestCount() - before).isZero();
    }

    @Test
    void proxiesPauseResumeCancelAndHistory() throws InterruptedException {
        mockAiEngine.enqueue(jsonResponse("{\"changed\":true,\"status\":\"PAUSED\"}"));
        webTestClient.post().uri("/api/v1/agent/research/pause")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.status").isEqualTo("PAUSED");
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/agent/research/pause");

        mockAiEngine.enqueue(jsonResponse("{\"changed\":true,\"status\":\"RUNNING\"}"));
        webTestClient.post().uri("/api/v1/agent/research/resume")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.status").isEqualTo("RUNNING");
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/agent/research/resume");

        mockAiEngine.enqueue(jsonResponse("{\"changed\":true,\"status\":\"CANCELLING\"}"));
        webTestClient.post().uri("/api/v1/agent/research/cancel")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.status").isEqualTo("CANCELLING");
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/agent/research/cancel");

        mockAiEngine.enqueue(jsonResponse("{\"runs\":[]}"));
        webTestClient.get().uri("/api/v1/agent/history?limit=15")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.runs").isArray();
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/agent/history?limit=15");
    }

    private MockResponse jsonResponse(String body) {
        return new MockResponse()
                .setResponseCode(200)
                .setHeader("Content-Type", "application/json")
                .setBody(body);
    }
}
