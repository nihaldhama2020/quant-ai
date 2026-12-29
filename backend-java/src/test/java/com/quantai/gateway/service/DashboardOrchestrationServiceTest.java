package com.quantai.gateway.service;

import static org.assertj.core.api.Assertions.assertThat;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.quantai.gateway.client.AiEngineClient;
import com.quantai.gateway.config.AiEngineProperties;
import com.quantai.gateway.config.WebClientConfig;
import com.quantai.gateway.exception.AiEngineException;
import com.quantai.gateway.exception.AiEngineTimeoutException;
import com.quantai.gateway.exception.AiEngineUnavailableException;
import java.io.IOException;
import java.time.Duration;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.TimeUnit;
import okhttp3.mockwebserver.Dispatcher;
import okhttp3.mockwebserver.MockResponse;
import okhttp3.mockwebserver.MockWebServer;
import okhttp3.mockwebserver.RecordedRequest;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import reactor.test.StepVerifier;

class DashboardOrchestrationServiceTest {

    static final String PORTFOLIO_JSON = """
            {"id":1,"name":"default","mode":"paper-trading","base_currency":"USDT","initial_capital":500.0,"cash_balance":500.0,"positions_value":0.0,"total_equity":500.0,"peak_equity":500.0,"realized_pnl":0.0,"gross_unrealized_pnl":0.0,"unrealized_pnl":0.0,"open_entry_fees":0.0,"total_fees_paid":0.0,"open_positions_count":0,"exposure_percent":0.0,"drawdown_percent":0.0,"daily_loss_date":"2026-12-28","daily_start_equity":500.0,"daily_loss_percent":0.0,"daily_loss_halted":false,"trading_halted":false,"halt_reason":null,"limits":{"min_order_usdt":10.0,"max_position_usdt":1000.0,"max_position_pct":20.0,"max_open_positions":5,"max_total_exposure_pct":60.0,"max_daily_loss_pct":3.0,"max_drawdown_pct":10.0,"max_slippage_bps":100.0},"updated_at":"2026-12-28T18:00:00"}
            """;
    static final String RISK_JSON = """
            {"portfolio_name":"default","trading_halted":false,"daily_loss_halted":false,"halt_reason":null,"open_positions_count":0,"exposure_percent":0.0,"daily_loss_percent":0.0,"drawdown_percent":0.0,"limits":{"min_order_usdt":10.0,"max_position_usdt":1000.0,"max_position_pct":20.0,"max_open_positions":5,"max_total_exposure_pct":60.0,"max_daily_loss_pct":3.0,"max_drawdown_pct":10.0,"max_slippage_bps":100.0}}
            """;
    static final String MARKETS_JSON = """
            {"BTC/USDT":{"last_price":50000.0,"change_percent":1.2,"high_24h":51000.0,"low_24h":49000.0,"volume_24h":12345.0}}
            """;
    static final String SIGNALS_JSON = """
            {"timeframe":"15m","total_coins":1,"results":[{"symbol":"BTC/USDT","signal":"NEUTRAL","reason":"Not aligned","price":50000.0,"rsi":55.0,"ema_20":49900.0,"ema_50":49800.0,"macd":10.0,"macd_signal":8.0,"atr":100.0,"candle_timestamp":"2026-12-28T15:15:00"}]}
            """;
    static final String UPDATER_JSON = """
            {"enabled":false,"running":false,"timeframe":"15m","interval_seconds":60,"max_backfill_days":7,"started_at":null,"last_cycle_at":null,"symbols":[]}
            """;

    private MockWebServer server;
    private DashboardOrchestrationService service;

    @BeforeEach
    void setUp() throws IOException {
        server = new MockWebServer();
        server.start();
        service = buildService(server.url("/").toString().replaceAll("/$", ""), 1500);
    }

    @AfterEach
    void tearDown() throws IOException {
        server.shutdown();
    }

    private DashboardOrchestrationService buildService(String baseUrl, int timeoutMs) {
        AiEngineProperties props = new AiEngineProperties(baseUrl, 1000, timeoutMs, timeoutMs, 2097152);
        AiEngineClient client = new AiEngineClient(new WebClientConfig().aiEngineWebClient(props), new ObjectMapper());
        return new DashboardOrchestrationService(
                new MarketGatewayService(client, "quant-ai-gateway", "0.1.0"),
                new PaperTradingGatewayService(client)
        );
    }

    @Test
    void fetchesAllSixSectionsInParallelWithoutDuplicateRequests() {
        Set<String> seenPaths = ConcurrentHashMap.newKeySet();
        server.setDispatcher(new Dispatcher() {
            @Override
            public MockResponse dispatch(RecordedRequest request) {
                String path = request.getPath();
                seenPaths.add(path);
                return switch (path) {
                    case "/paper/portfolio?price_source=latest_candle" -> delayedJson(PORTFOLIO_JSON, 250);
                    case "/paper/positions?price_source=latest_candle" -> delayedJson("[]", 250);
                    case "/paper/risk/status?price_source=latest_candle" -> delayedJson(RISK_JSON, 250);
                    case "/markets" -> delayedJson(MARKETS_JSON, 250);
                    case "/scan-signals?timeframe=15m" -> delayedJson(SIGNALS_JSON, 250);
                    case "/updater/status?timeframe=15m" -> delayedJson(UPDATER_JSON, 250);
                    default -> new MockResponse().setResponseCode(404);
                };
            }
        });

        long startNanos = System.nanoTime();
        StepVerifier.create(service.getDashboardSummary("15m", "latest_candle"))
                .assertNext(summary -> {
                    assertThat(summary.status()).isEqualTo("ok");
                    assertThat(summary.availableSections()).isEqualTo(6);
                    assertThat(summary.failedSections()).isZero();
                    // Empty positions is status=ok with empty list (distinct from unavailable!).
                    assertThat(summary.sections().positions().status()).isEqualTo("ok");
                    assertThat(summary.sections().positions().data()).isEmpty();
                    assertThat(summary.sections().positions().errorCode()).isNull();
                })
                .verifyComplete();
        long elapsedMs = Duration.ofNanos(System.nanoTime() - startNanos).toMillis();

        // Sequential execution of 6 x 250ms would be >= 1500ms.
        assertThat(elapsedMs).isLessThan(1200L);
        assertThat(server.getRequestCount()).isEqualTo(6);
        assertThat(seenPaths).hasSize(6);
    }

    @Test
    void allConnectionRefusedReturnsUnavailableException() throws IOException {
        MockWebServer stopped = new MockWebServer();
        stopped.start();
        String deadUrl = stopped.url("/").toString().replaceAll("/$", "");
        stopped.shutdown();

        DashboardOrchestrationService deadService = buildService(deadUrl, 500);
        StepVerifier.create(deadService.getDashboardSummary("15m", "latest_candle"))
                .expectError(AiEngineUnavailableException.class)
                .verify();
    }

    @Test
    void allTimeoutReturnsTimeoutException() {
        DashboardOrchestrationService fastTimeout = buildService(server.url("/").toString().replaceAll("/$", ""), 400);
        server.setDispatcher(new Dispatcher() {
            @Override
            public MockResponse dispatch(RecordedRequest request) {
                return delayedJson("{}", 1200);
            }
        });

        StepVerifier.create(fastTimeout.getDashboardSummary("15m", "latest_candle"))
                .expectError(AiEngineTimeoutException.class)
                .verify();
    }

    @Test
    void all5xxReturnsAiEngine502Exception() {
        server.setDispatcher(new Dispatcher() {
            @Override
            public MockResponse dispatch(RecordedRequest request) {
                return new MockResponse().setResponseCode(500).setBody("{\"detail\":\"fail\"}");
            }
        });

        StepVerifier.create(service.getDashboardSummary("15m", "latest_candle"))
                .expectErrorSatisfies(err -> {
                    assertThat(err).isInstanceOf(AiEngineException.class);
                    assertThat(((AiEngineException) err).getStatusCode().value()).isEqualTo(502);
                })
                .verify();
    }

    private MockResponse delayedJson(String body, long delayMs) {
        return new MockResponse()
                .setHeader("Content-Type", "application/json")
                .setBodyDelay(delayMs, TimeUnit.MILLISECONDS)
                .setBody(body);
    }
}
