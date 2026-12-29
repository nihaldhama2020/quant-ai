package com.quantai.gateway.controller;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.util.concurrent.TimeUnit;
import okhttp3.mockwebserver.Dispatcher;
import okhttp3.mockwebserver.MockResponse;
import okhttp3.mockwebserver.MockWebServer;
import okhttp3.mockwebserver.RecordedRequest;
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
class DashboardControllerIntegrationTest {

    private static final String PORTFOLIO_JSON = """
            {"id":1,"name":"default","mode":"paper-trading","base_currency":"USDT","initial_capital":500.0,"cash_balance":450.0,"positions_value":50.0,"total_equity":500.0,"peak_equity":500.0,"realized_pnl":0.0,"gross_unrealized_pnl":0.0,"unrealized_pnl":-0.05,"open_entry_fees":0.05,"total_fees_paid":0.05,"open_positions_count":1,"exposure_percent":10.0,"drawdown_percent":0.0,"daily_loss_date":"2026-12-28","daily_start_equity":500.0,"daily_loss_percent":0.0,"daily_loss_halted":false,"trading_halted":false,"halt_reason":null,"limits":{"min_order_usdt":10.0,"max_position_usdt":1000.0,"max_position_pct":20.0,"max_open_positions":5,"max_total_exposure_pct":60.0,"max_daily_loss_pct":3.0,"max_drawdown_pct":10.0,"max_slippage_bps":100.0},"updated_at":"2026-12-28T18:00:00"}
            """;
    private static final String RISK_JSON = """
            {"portfolio_name":"default","trading_halted":false,"daily_loss_halted":false,"halt_reason":null,"open_positions_count":1,"exposure_percent":10.0,"daily_loss_percent":0.0,"drawdown_percent":0.0,"limits":{"min_order_usdt":10.0,"max_position_usdt":1000.0,"max_position_pct":20.0,"max_open_positions":5,"max_total_exposure_pct":60.0,"max_daily_loss_pct":3.0,"max_drawdown_pct":10.0,"max_slippage_bps":100.0}}
            """;
    private static final String MARKETS_JSON = """
            {"BTC/USDT":{"last_price":50000.0,"change_percent":1.2,"high_24h":51000.0,"low_24h":49000.0,"volume_24h":12345.0}}
            """;
    private static final String SIGNALS_JSON = """
            {"timeframe":"1h","total_coins":1,"results":[{"symbol":"BTC/USDT","signal":"LONG","reason":"Bullish","price":50000.0,"rsi":67.0,"ema_20":49500.0,"ema_50":49000.0,"macd":100.0,"macd_signal":80.0,"atr":250.0,"candle_timestamp":"2026-12-28T15:00:00"}]}
            """;
    private static final String UPDATER_JSON = """
            {"enabled":false,"running":false,"timeframe":"1h","interval_seconds":60,"max_backfill_days":7,"started_at":null,"last_cycle_at":null,"symbols":[{"symbol":"BTC/USDT","latest_candle_ts":"2026-12-28T15:00:00","lag_candles":2,"empty_db":false,"backfilled_candles":0,"last_new_candles":0,"last_sync_at":null,"last_error":null}]}
            """;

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
        registry.add("quant.ai-engine.connect-timeout-ms", () -> 1000);
        registry.add("quant.ai-engine.response-timeout-ms", () -> 700);
        registry.add("quant.ai-engine.read-timeout-ms", () -> 700);
    }

    @BeforeEach
    void resetDispatcher() {
        mockAiEngine.setDispatcher(new Dispatcher() {
            @Override
            public MockResponse dispatch(RecordedRequest request) {
                return new MockResponse().setResponseCode(404);
            }
        });
    }

    @Test
    void returnsCompleteAggregatedDashboardWhenAllSourcesSucceed() {
        int before = mockAiEngine.getRequestCount();
        mockAiEngine.setDispatcher(new Dispatcher() {
            @Override
            public MockResponse dispatch(RecordedRequest request) {
                return switch (request.getPath()) {
                    case "/paper/portfolio?price_source=ticker" -> json(PORTFOLIO_JSON);
                    case "/paper/positions?price_source=ticker" -> json("[]");
                    case "/paper/risk/status?price_source=ticker" -> json(RISK_JSON);
                    case "/markets" -> json(MARKETS_JSON);
                    case "/scan-signals?timeframe=1h" -> json(SIGNALS_JSON);
                    case "/updater/status?timeframe=1h" -> json(UPDATER_JSON);
                    default -> new MockResponse().setResponseCode(404);
                };
            }
        });

        webTestClient.get()
                .uri("/api/v1/dashboard/summary?timeframe=1h&price_source=ticker")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.status").isEqualTo("ok")
                .jsonPath("$.mode").isEqualTo("paper-trading")
                .jsonPath("$.timeframe").isEqualTo("1h")
                .jsonPath("$.price_source").isEqualTo("ticker")
                .jsonPath("$.available_sections").isEqualTo(6)
                .jsonPath("$.failed_sections").isEqualTo(0)
                .jsonPath("$.sections.portfolio.status").isEqualTo("ok")
                .jsonPath("$.sections.portfolio.data.initial_capital").isEqualTo(500.0)
                .jsonPath("$.sections.positions.status").isEqualTo("ok")
                .jsonPath("$.sections.positions.data").isArray()
                .jsonPath("$.sections.positions.data.length()").isEqualTo(0)
                .jsonPath("$.sections.risk_status.data.trading_halted").isEqualTo(false)
                .jsonPath("$.sections.markets.data['BTC/USDT'].last_price").isEqualTo(50000.0)
                .jsonPath("$.sections.signals.data.results[0].signal").isEqualTo("LONG")
                .jsonPath("$.sections.updater_status.data.enabled").isEqualTo(false);

        assertThat(mockAiEngine.getRequestCount() - before).isEqualTo(6);
    }

    @Test
    void degradesGracefullyWithoutFabricatingZerosOnPartialFailure() {
        mockAiEngine.setDispatcher(new Dispatcher() {
            @Override
            public MockResponse dispatch(RecordedRequest request) {
                return switch (request.getPath()) {
                    case "/paper/portfolio?price_source=latest_candle" ->
                            new MockResponse().setResponseCode(500).setBody("{\"detail\":\"internal\"}");
                    case "/paper/positions?price_source=latest_candle" -> json("[]");
                    case "/paper/risk/status?price_source=latest_candle" -> json(RISK_JSON);
                    case "/markets" ->
                            new MockResponse().setBodyDelay(1500, TimeUnit.MILLISECONDS).setBody("{}");
                    case "/scan-signals?timeframe=15m" -> json(SIGNALS_JSON);
                    case "/updater/status?timeframe=15m" -> json(UPDATER_JSON);
                    default -> new MockResponse().setResponseCode(404);
                };
            }
        });

        webTestClient.get()
                .uri("/api/v1/dashboard/summary")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.status").isEqualTo("degraded")
                .jsonPath("$.available_sections").isEqualTo(4)
                .jsonPath("$.failed_sections").isEqualTo(2)
                // Failed portfolio omits data (never fabricated zero balances!).
                .jsonPath("$.sections.portfolio.status").isEqualTo("error")
                .jsonPath("$.sections.portfolio.error_code").isEqualTo("AI_ENGINE_ERROR")
                .jsonPath("$.sections.portfolio.data").doesNotExist()
                // Timed-out markets clearly flagged as timeout.
                .jsonPath("$.sections.markets.status").isEqualTo("timeout")
                .jsonPath("$.sections.markets.error_code").isEqualTo("AI_ENGINE_TIMEOUT")
                .jsonPath("$.sections.markets.data").doesNotExist()
                // Healthy empty positions clearly marked ok with empty array.
                .jsonPath("$.sections.positions.status").isEqualTo("ok")
                .jsonPath("$.sections.positions.data.length()").isEqualTo(0);
    }

    @Test
    void returns502WhenAllUpstreamSourcesReturn5xx() {
        mockAiEngine.setDispatcher(new Dispatcher() {
            @Override
            public MockResponse dispatch(RecordedRequest request) {
                return new MockResponse().setResponseCode(500).setBody("{\"detail\":\"down\"}");
            }
        });

        webTestClient.get()
                .uri("/api/v1/dashboard/summary")
                .exchange()
                .expectStatus().isEqualTo(502)
                .expectBody()
                .jsonPath("$.code").isEqualTo("AI_ENGINE_ERROR");
    }

    @Test
    void returns504WhenAllUpstreamSourcesTimeout() {
        mockAiEngine.setDispatcher(new Dispatcher() {
            @Override
            public MockResponse dispatch(RecordedRequest request) {
                return new MockResponse().setBodyDelay(1500, TimeUnit.MILLISECONDS).setBody("{}");
            }
        });

        webTestClient.get()
                .uri("/api/v1/dashboard/summary")
                .exchange()
                .expectStatus().isEqualTo(504)
                .expectBody()
                .jsonPath("$.code").isEqualTo("AI_ENGINE_TIMEOUT");
    }

    private MockResponse json(String body) {
        return new MockResponse()
                .setHeader("Content-Type", "application/json")
                .setBody(body);
    }
}
