package com.quantai.gateway.controller;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.util.concurrent.TimeUnit;
import okhttp3.mockwebserver.MockResponse;
import okhttp3.mockwebserver.MockWebServer;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.reactive.server.WebTestClient;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class MarketControllerIntegrationTest {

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
        registry.add("quant.ai-engine.connect-timeout-ms", () -> 500);
        registry.add("quant.ai-engine.response-timeout-ms", () -> 500);
        registry.add("quant.ai-engine.read-timeout-ms", () -> 500);
    }

    @BeforeEach
    void drainRequests() {
        // Ensure each test reads its own dispatched request deterministically.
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
    void forwardsMarketsTickerIndicatorsSignalsAndUpdaterStatus() throws InterruptedException {
        mockAiEngine.enqueue(jsonResponse("{\"status\":\"healthy\",\"service\":\"quant-ai-engine\",\"mode\":\"paper-trading\"}"));
        webTestClient.get().uri("/api/v1/health")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.status").isEqualTo("healthy")
                .jsonPath("$.ai_engine_status").isEqualTo("healthy")
                .jsonPath("$.ai_engine_service").isEqualTo("quant-ai-engine");
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/health");

        mockAiEngine.enqueue(jsonResponse("{\"BTC/USDT\":{\"last_price\":50000.0,\"change_percent\":1.1,\"high_24h\":51000.0,\"low_24h\":49000.0,\"volume_24h\":10000.0}}"));
        webTestClient.get().uri("/api/v1/markets")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$['BTC/USDT'].last_price").isEqualTo(50000.0);
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/markets");

        mockAiEngine.enqueue(jsonResponse("{\"symbol\":\"BTC/USDT\",\"last_price\":50000.0,\"change_percent\":1.1,\"high_24h\":51000.0,\"low_24h\":49000.0,\"volume_24h\":10000.0}"));
        webTestClient.get().uri("/api/v1/market/btc/usdt")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.symbol").isEqualTo("BTC/USDT");
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/market/BTC/USDT");

        mockAiEngine.enqueue(jsonResponse("{\"symbol\":\"BTC/USDT\",\"timeframe\":\"15m\",\"candle_timestamp\":\"2026-12-28T15:15:00\",\"price\":50000.0,\"ema_20\":49900.0,\"ema_50\":49800.0,\"rsi_14\":55.5,\"macd\":10.0,\"macd_signal\":8.0,\"atr_14\":120.0}"));
        webTestClient.get().uri("/api/v1/indicators/BTC/USDT?timeframe=15m")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.rsi_14").isEqualTo(55.5);
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/indicators/BTC/USDT?timeframe=15m");

        mockAiEngine.enqueue(jsonResponse("{\"symbol\":\"BTC/USDT\",\"timeframe\":\"15m\",\"signal\":\"NEUTRAL\",\"reason\":\"Not aligned\",\"price\":50000.0,\"rsi\":55.5,\"ema_20\":49900.0,\"ema_50\":49800.0,\"macd\":10.0,\"macd_signal\":8.0,\"atr\":120.0,\"candle_timestamp\":\"2026-12-28T15:15:00\"}"));
        webTestClient.get().uri("/api/v1/signals/BTC/USDT?timeframe=15m")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.signal").isEqualTo("NEUTRAL");
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/signals/BTC/USDT?timeframe=15m");

        mockAiEngine.enqueue(jsonResponse("{\"enabled\":false,\"running\":false,\"timeframe\":\"15m\",\"interval_seconds\":60,\"max_backfill_days\":7,\"started_at\":null,\"last_cycle_at\":null,\"symbols\":[]}"));
        webTestClient.get().uri("/api/v1/updater/status?timeframe=15m")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.enabled").isEqualTo(false);
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/updater/status?timeframe=15m");
    }

    @Test
    void validatesInvalidSymbolAndLimitLocally() {
        webTestClient.get().uri("/api/v1/market/BAD$/USDT")
                .exchange()
                .expectStatus().isBadRequest()
                .expectBody()
                .jsonPath("$.code").isEqualTo("VALIDATION_ERROR");

        webTestClient.get().uri("/api/v1/historical/BTC/USDT?limit=999")
                .exchange()
                .expectStatus().isBadRequest()
                .expectBody()
                .jsonPath("$.code").isEqualTo("VALIDATION_ERROR");
    }

    @Test
    void preserves400And409AndMaps5xxAndTimeoutProperly() {
        mockAiEngine.enqueue(new MockResponse()
                .setResponseCode(400)
                .setHeader("Content-Type", "application/json")
                .setBody("{\"detail\":\"At least 60 candles are required\"}"));
        webTestClient.get().uri("/api/v1/indicators/BTC/USDT?timeframe=4h")
                .exchange()
                .expectStatus().isBadRequest()
                .expectBody()
                .jsonPath("$.detail").isEqualTo("At least 60 candles are required");

        mockAiEngine.enqueue(new MockResponse()
                .setResponseCode(409)
                .setHeader("Content-Type", "application/json")
                .setBody("{\"detail\":\"Limit breached\",\"code\":\"DRAWDOWN_HALT\",\"status\":\"REJECTED\"}"));
        webTestClient.get().uri("/api/v1/signals/BTC/USDT")
                .exchange()
                .expectStatus().isEqualTo(409)
                .expectBody()
                .jsonPath("$.code").isEqualTo("DRAWDOWN_HALT");

        mockAiEngine.enqueue(new MockResponse()
                .setResponseCode(500)
                .setHeader("Content-Type", "application/json")
                .setBody("{\"detail\":\"C:/internal/secret/traceback\"}"));
        webTestClient.get().uri("/api/v1/markets")
                .exchange()
                .expectStatus().isEqualTo(502)
                .expectBody()
                .jsonPath("$.code").isEqualTo("AI_ENGINE_ERROR")
                .jsonPath("$.detail").isEqualTo("AI engine returned an internal error");

        mockAiEngine.enqueue(new MockResponse()
                .setBodyDelay(900, TimeUnit.MILLISECONDS)
                .setHeader("Content-Type", "application/json")
                .setBody("{}"));
        webTestClient.get().uri("/api/v1/markets")
                .exchange()
                .expectStatus().isEqualTo(504)
                .expectBody()
                .jsonPath("$.code").isEqualTo("AI_ENGINE_TIMEOUT");
    }

    @Test
    void healthEndpointDegradesGracefullyOnTimeout() {
        mockAiEngine.enqueue(new MockResponse()
                .setBodyDelay(900, TimeUnit.MILLISECONDS)
                .setHeader("Content-Type", "application/json")
                .setBody("{}"));

        webTestClient.get().uri("/api/v1/health")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.status").isEqualTo("degraded")
                .jsonPath("$.ai_engine_status").isEqualTo("timeout");
    }

    private MockResponse jsonResponse(String body) {
        return new MockResponse()
                .setHeader("Content-Type", "application/json")
                .setBody(body);
    }
}
