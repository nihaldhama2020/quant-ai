package com.quantai.gateway.controller;

import static org.assertj.core.api.Assertions.assertThat;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.quantai.gateway.client.AiEngineClient;
import com.quantai.gateway.config.AiEngineProperties;
import com.quantai.gateway.config.WebClientConfig;
import com.quantai.gateway.dto.PaperDtos.PaperOrderRequest;
import com.quantai.gateway.exception.AiEngineUnavailableException;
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
import reactor.test.StepVerifier;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class PaperTradingControllerIntegrationTest {

    private static final String PORTFOLIO_JSON = """
            {"id":1,"name":"default","mode":"paper-trading","base_currency":"USDT","initial_capital":500.0,"cash_balance":449.95,"positions_value":49.98,"total_equity":499.93,"peak_equity":500.0,"realized_pnl":0.0,"gross_unrealized_pnl":-0.02,"unrealized_pnl":-0.07,"open_entry_fees":0.05,"total_fees_paid":0.05,"open_positions_count":1,"exposure_percent":10.0,"drawdown_percent":0.014,"daily_loss_date":"2026-12-28","daily_start_equity":500.0,"daily_loss_percent":0.014,"daily_loss_halted":false,"trading_halted":false,"halt_reason":null,"limits":{"min_order_usdt":10.0,"max_position_usdt":1000.0,"max_position_pct":20.0,"max_open_positions":5,"max_total_exposure_pct":60.0,"max_daily_loss_pct":3.0,"max_drawdown_pct":10.0,"max_slippage_bps":100.0},"updated_at":"2026-12-28T18:00:00"}
            """;

    private static final String POSITION_JSON = """
            {"id":1,"symbol":"BTC/USDT","side":"LONG","quantity":0.001,"avg_entry_price":50025.0,"cost_basis":50.0,"entry_fee_paid":0.05,"mark_price":50000.0,"market_value":49.98,"gross_unrealized_pnl":-0.02,"unrealized_pnl":-0.07,"unrealized_pnl_percent":-0.14,"stop_loss_price":48000.0,"take_profit_price":54000.0,"opened_at":"2026-12-28T18:00:00","updated_at":"2026-12-28T18:00:00"}
            """;

    private static final String ORDER_JSON = """
            {"id":1,"portfolio_id":1,"symbol":"BTC/USDT","side":"BUY","order_type":"MARKET","requested_notional_usdt":50.0,"requested_quantity":null,"reference_price":50000.0,"execution_price":50025.0,"filled_quantity":0.001,"notional_value":50.0,"fee_rate":0.001,"fee_amount":0.05,"slippage_bps":5.0,"status":"FILLED","rejection_reason":null,"source":"MANUAL","price_source":"ticker","signal_snapshot":{"signal":"LONG","rsi":67.2},"created_at":"2026-12-28T18:00:00"}
            """;

    private static final String TRADE_JSON = """
            {"id":1,"portfolio_id":1,"symbol":"BTC/USDT","side":"LONG","buy_order_id":1,"sell_order_id":2,"quantity":0.001,"entry_price":50025.0,"exit_price":51000.0,"entry_fee":0.05,"exit_fee":0.051,"gross_pnl":0.975,"net_pnl":0.874,"return_percent":1.748,"entry_time":"2026-12-28T18:00:00","exit_time":"2026-12-28T18:30:00","exit_reason":"MANUAL"}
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
    void proxiesPortfolioResetPositionsOrdersTradesEquityAndRisk() throws InterruptedException {
        // GET /paper/portfolio
        mockAiEngine.enqueue(jsonResponse(PORTFOLIO_JSON));
        webTestClient.get().uri("/api/v1/paper/portfolio?price_source=ticker")
                .exchange().expectStatus().isOk()
                .expectBody()
                .jsonPath("$.mode").isEqualTo("paper-trading")
                .jsonPath("$.initial_capital").isEqualTo(500.0)
                .jsonPath("$.limits.max_open_positions").isEqualTo(5);
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/paper/portfolio?price_source=ticker");

        // POST /paper/portfolio/reset
        mockAiEngine.enqueue(jsonResponse(PORTFOLIO_JSON));
        webTestClient.post().uri("/api/v1/paper/portfolio/reset")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"confirm\":true,\"initial_capital\":600.0}")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.name").isEqualTo("default");
        RecordedRequest resetReq = mockAiEngine.takeRequest();
        assertThat(resetReq.getMethod()).isEqualTo("POST");
        assertThat(resetReq.getPath()).isEqualTo("/paper/portfolio/reset");
        assertThat(resetReq.getBody().readUtf8()).contains("\"confirm\":true").contains("\"initial_capital\":600.0");

        // GET /paper/positions
        mockAiEngine.enqueue(jsonResponse("[" + POSITION_JSON + "]"));
        webTestClient.get().uri("/api/v1/paper/positions?price_source=latest_candle")
                .exchange().expectStatus().isOk()
                .expectBody()
                .jsonPath("$[0].symbol").isEqualTo("BTC/USDT")
                .jsonPath("$[0].stop_loss_price").isEqualTo(48000.0);
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/paper/positions?price_source=latest_candle");

        // GET /paper/orders with query filters
        mockAiEngine.enqueue(jsonResponse("[" + ORDER_JSON + "]"));
        webTestClient.get().uri("/api/v1/paper/orders?limit=25&status=FILLED&symbol=BTC/USDT")
                .exchange().expectStatus().isOk()
                .expectBody()
                .jsonPath("$[0].status").isEqualTo("FILLED")
                .jsonPath("$[0].signal_snapshot.rsi").isEqualTo(67.2);
        RecordedRequest ordersReq = mockAiEngine.takeRequest();
        assertThat(ordersReq.getPath()).startsWith("/paper/orders?");
        assertThat(ordersReq.getPath()).contains("limit=25").contains("status=FILLED").contains("symbol=BTC");

        // GET /paper/trades
        mockAiEngine.enqueue(jsonResponse("[" + TRADE_JSON + "]"));
        webTestClient.get().uri("/api/v1/paper/trades?limit=10&symbol=BTC/USDT")
                .exchange().expectStatus().isOk()
                .expectBody()
                .jsonPath("$[0].net_pnl").isEqualTo(0.874)
                .jsonPath("$[0].exit_reason").isEqualTo("MANUAL");
        RecordedRequest tradesReq = mockAiEngine.takeRequest();
        assertThat(tradesReq.getPath()).startsWith("/paper/trades?").contains("limit=10");

        // GET /paper/equity-curve
        mockAiEngine.enqueue(jsonResponse("[{\"id\":1,\"portfolio_id\":1,\"timestamp\":\"2026-12-28T18:00:00\",\"cash_balance\":449.95,\"positions_value\":49.98,\"total_equity\":499.93,\"unrealized_pnl\":-0.07,\"realized_pnl\":0.0,\"drawdown_percent\":0.014}]"));
        webTestClient.get().uri("/api/v1/paper/equity-curve?limit=50")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$[0].total_equity").isEqualTo(499.93);
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/paper/equity-curve?limit=50");

        // GET /paper/risk/status
        mockAiEngine.enqueue(jsonResponse("{\"portfolio_name\":\"default\",\"trading_halted\":false,\"daily_loss_halted\":false,\"halt_reason\":null,\"open_positions_count\":1,\"exposure_percent\":10.0,\"daily_loss_percent\":0.014,\"drawdown_percent\":0.014,\"limits\":{\"min_order_usdt\":10.0,\"max_position_usdt\":1000.0,\"max_position_pct\":20.0,\"max_open_positions\":5,\"max_total_exposure_pct\":60.0,\"max_daily_loss_pct\":3.0,\"max_drawdown_pct\":10.0,\"max_slippage_bps\":100.0}}"));
        webTestClient.get().uri("/api/v1/paper/risk/status?price_source=ticker")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.limits.max_total_exposure_pct").isEqualTo(60.0);
        assertThat(mockAiEngine.takeRequest().getPath()).isEqualTo("/paper/risk/status?price_source=ticker");

        // POST /paper/risk/reset-halt
        mockAiEngine.enqueue(jsonResponse(PORTFOLIO_JSON));
        webTestClient.post().uri("/api/v1/paper/risk/reset-halt?price_source=ticker")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"confirm\":true}")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.trading_halted").isEqualTo(false);
        RecordedRequest haltReq = mockAiEngine.takeRequest();
        assertThat(haltReq.getMethod()).isEqualTo("POST");
        assertThat(haltReq.getPath()).isEqualTo("/paper/risk/reset-halt?price_source=ticker");
        assertThat(haltReq.getBody().readUtf8()).isEqualTo("{\"confirm\":true}");
    }

    @Test
    void proxiesSubmitOrderSignalOrderAndClosePositionWithLiteralSlash() throws InterruptedException {
        String execJson = "{\"order\":" + ORDER_JSON + ",\"trade\":null,\"position\":" + POSITION_JSON + ",\"portfolio\":" + PORTFOLIO_JSON + "}";
        mockAiEngine.enqueue(jsonResponse(execJson));
        webTestClient.post().uri("/api/v1/paper/orders")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"symbol\":\"BTC/USDT\",\"side\":\"BUY\",\"notional_usdt\":50.0,\"slippage_bps\":5.0,\"price_source\":\"ticker\"}")
                .exchange().expectStatus().isOk()
                .expectBody()
                .jsonPath("$.order.status").isEqualTo("FILLED")
                .jsonPath("$.position.symbol").isEqualTo("BTC/USDT");
        RecordedRequest orderReq = mockAiEngine.takeRequest();
        assertThat(orderReq.getMethod()).isEqualTo("POST");
        assertThat(orderReq.getPath()).isEqualTo("/paper/orders");
        assertThat(orderReq.getBody().readUtf8()).contains("\"notional_usdt\":50.0").contains("\"symbol\":\"BTC/USDT\"");

        // Manual signal order with literal slash path
        String sigJson = "{\"symbol\":\"BTC/USDT\",\"timeframe\":\"15m\",\"signal\":{\"signal\":\"LONG\",\"rsi\":67.2},\"action\":\"BUY_EXECUTED\",\"executed\":true,\"reason\":\"LONG signal executed\",\"order\":" + ORDER_JSON + ",\"trade\":null,\"position\":" + POSITION_JSON + ",\"portfolio\":" + PORTFOLIO_JSON + "}";
        mockAiEngine.enqueue(jsonResponse(sigJson));
        webTestClient.post().uri("/api/v1/paper/orders/from-signal/btc/usdt")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"notional_usdt\":50.0,\"close_on_non_long\":false}")
                .exchange().expectStatus().isOk()
                .expectBody()
                .jsonPath("$.action").isEqualTo("BUY_EXECUTED")
                .jsonPath("$.executed").isEqualTo(true)
                .jsonPath("$.signal.rsi").isEqualTo(67.2);
        RecordedRequest sigReq = mockAiEngine.takeRequest();
        assertThat(sigReq.getMethod()).isEqualTo("POST");
        assertThat(sigReq.getPath()).isEqualTo("/paper/orders/from-signal/BTC/USDT");

        // Close position with empty body
        String closeJson = "{\"order\":" + ORDER_JSON + ",\"trade\":" + TRADE_JSON + ",\"position\":null,\"portfolio\":" + PORTFOLIO_JSON + "}";
        mockAiEngine.enqueue(jsonResponse(closeJson));
        webTestClient.post().uri("/api/v1/paper/positions/eth/usdt/close")
                .exchange().expectStatus().isOk()
                .expectBody()
                .jsonPath("$.trade.net_pnl").isEqualTo(0.874)
                .jsonPath("$.position").isEmpty();
        RecordedRequest closeReq = mockAiEngine.takeRequest();
        assertThat(closeReq.getMethod()).isEqualTo("POST");
        assertThat(closeReq.getPath()).isEqualTo("/paper/positions/ETH/USDT/close");
    }

    @Test
    void preserves400And409RejectionsAndNeverRetriesPosts() throws InterruptedException {
        // 400 rejection preserved
        mockAiEngine.enqueue(new MockResponse()
                .setResponseCode(400)
                .setHeader("Content-Type", "application/json")
                .setBody("{\"detail\":\"Order notional 5.00 USDT is below minimum 10.00 USDT\",\"code\":\"MIN_ORDER_NOTIONAL\",\"order_id\":2,\"status\":\"REJECTED\"}"));
        webTestClient.post().uri("/api/v1/paper/orders")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"symbol\":\"BTC/USDT\",\"side\":\"BUY\",\"notional_usdt\":5.0}")
                .exchange().expectStatus().isBadRequest()
                .expectBody()
                .jsonPath("$.code").isEqualTo("MIN_ORDER_NOTIONAL")
                .jsonPath("$.order_id").isEqualTo(2)
                .jsonPath("$.status").isEqualTo("REJECTED");
        assertThat(mockAiEngine.takeRequest().getMethod()).isEqualTo("POST");

        // 409 signal rejection preserved
        mockAiEngine.enqueue(new MockResponse()
                .setResponseCode(409)
                .setHeader("Content-Type", "application/json")
                .setBody("{\"symbol\":\"BTC/USDT\",\"timeframe\":\"15m\",\"signal\":{\"signal\":\"LONG\"},\"action\":\"BUY_REJECTED\",\"executed\":false,\"status\":\"REJECTED\",\"code\":\"DRAWDOWN_HALT\",\"detail\":\"Maximum drawdown limit breached\",\"order_id\":3}"));
        webTestClient.post().uri("/api/v1/paper/orders/from-signal/BTC/USDT")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"notional_usdt\":20.0}")
                .exchange().expectStatus().isEqualTo(409)
                .expectBody()
                .jsonPath("$.action").isEqualTo("BUY_REJECTED")
                .jsonPath("$.code").isEqualTo("DRAWDOWN_HALT");
        assertThat(mockAiEngine.takeRequest().getMethod()).isEqualTo("POST");

        // 500 -> 502 with ZERO retries
        int before500 = mockAiEngine.getRequestCount();
        mockAiEngine.enqueue(new MockResponse().setResponseCode(500).setBody("{\"detail\":\"secret traceback\"}"));
        webTestClient.post().uri("/api/v1/paper/orders")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"symbol\":\"BTC/USDT\",\"side\":\"BUY\",\"notional_usdt\":20.0}")
                .exchange().expectStatus().isEqualTo(502)
                .expectBody().jsonPath("$.code").isEqualTo("AI_ENGINE_ERROR");
        assertThat(mockAiEngine.getRequestCount() - before500).isEqualTo(1);

        // Timeout -> 504 with ZERO retries
        int beforeTimeout = mockAiEngine.getRequestCount();
        mockAiEngine.enqueue(new MockResponse()
                .setBodyDelay(1800, TimeUnit.MILLISECONDS)
                .setHeader("Content-Type", "application/json")
                .setBody("{}"));
        webTestClient.post().uri("/api/v1/paper/orders")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"symbol\":\"BTC/USDT\",\"side\":\"BUY\",\"notional_usdt\":20.0}")
                .exchange().expectStatus().isEqualTo(504)
                .expectBody().jsonPath("$.code").isEqualTo("AI_ENGINE_TIMEOUT");
        assertThat(mockAiEngine.getRequestCount() - beforeTimeout).isEqualTo(1);
    }

    @Test
    void validatesPathSymbolLocally() {
        webTestClient.post().uri("/api/v1/paper/positions/BAD$/USDT/close")
                .exchange().expectStatus().isBadRequest()
                .expectBody().jsonPath("$.code").isEqualTo("VALIDATION_ERROR");
    }

    @Test
    void connectionRefusedMapsToUnavailableWithoutRetry() throws IOException {
        MockWebServer stopped = new MockWebServer();
        stopped.start();
        String deadUrl = stopped.url("/").toString().replaceAll("/$", "");
        stopped.shutdown();

        AiEngineProperties props = new AiEngineProperties(deadUrl, 500, 500, 500, 2097152);
        AiEngineClient deadClient = new AiEngineClient(new WebClientConfig().aiEngineWebClient(props), new ObjectMapper());
        PaperOrderRequest req = new PaperOrderRequest("BTC/USDT", "BUY", 20.0, null, null, null, null, "ticker", "MANUAL");

        StepVerifier.create(deadClient.submitPaperOrder(req))
                .expectError(AiEngineUnavailableException.class)
                .verify();
    }

    private MockResponse jsonResponse(String body) {
        return new MockResponse()
                .setHeader("Content-Type", "application/json")
                .setBody(body);
    }
}
