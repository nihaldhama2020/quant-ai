package com.quantai.gateway.client;

import static org.assertj.core.api.Assertions.assertThat;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.quantai.gateway.config.AiEngineProperties;
import com.quantai.gateway.config.WebClientConfig;
import com.quantai.gateway.exception.AiEngineException;
import com.quantai.gateway.exception.AiEngineTimeoutException;
import com.quantai.gateway.exception.AiEngineUnavailableException;
import java.io.IOException;
import java.util.concurrent.TimeUnit;
import okhttp3.mockwebserver.MockResponse;
import okhttp3.mockwebserver.MockWebServer;
import okhttp3.mockwebserver.RecordedRequest;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import reactor.test.StepVerifier;

class AiEngineClientTest {

    private MockWebServer mockWebServer;
    private AiEngineClient client;

    @BeforeEach
    void setUp() throws IOException {
        mockWebServer = new MockWebServer();
        mockWebServer.start();
        AiEngineProperties props = new AiEngineProperties(
                mockWebServer.url("/").toString().replaceAll("/$", ""),
                1500,
                1200,
                1200,
                2097152
        );
        var webClient = new WebClientConfig().aiEngineWebClient(props);
        client = new AiEngineClient(webClient, new ObjectMapper());
    }

    @AfterEach
    void tearDown() throws IOException {
        mockWebServer.shutdown();
    }

    @Test
    void forwardsLiteralSlashSymbolPathForMarketTicker() throws InterruptedException {
        mockWebServer.enqueue(new MockResponse()
                .setHeader("Content-Type", "application/json")
                .setBody("""
                        {"symbol":"BTC/USDT","last_price":50123.4,"change_percent":1.5,"high_24h":51000.0,"low_24h":49000.0,"volume_24h":98765.0}
                        """));

        StepVerifier.create(client.getMarketTicker(SymbolPathEncoder.validateParts("btc", "usdt")))
                .assertNext(ticker -> {
                    assertThat(ticker.symbol()).isEqualTo("BTC/USDT");
                    assertThat(ticker.lastPrice()).isEqualTo(50123.4);
                    assertThat(ticker.volume24h()).isEqualTo(98765.0);
                })
                .verifyComplete();

        RecordedRequest recorded = mockWebServer.takeRequest();
        assertThat(recorded.getMethod()).isEqualTo("GET");
        assertThat(recorded.getPath()).isEqualTo("/market/BTC/USDT");
    }

    @Test
    void forwardsHistoricalQueryParametersWithoutEncodingSlash() throws InterruptedException {
        mockWebServer.enqueue(new MockResponse()
                .setHeader("Content-Type", "application/json")
                .setBody("""
                        {"symbol":"ETH/USDT","timeframe":"1h","total":1,"candles":[{"timestamp":"2026-12-28T15:00:00","open":2000.0,"high":2010.0,"low":1990.0,"close":2005.0,"volume":50.0}]}
                        """));

        StepVerifier.create(client.getHistoricalData(SymbolPathEncoder.parsePair("ETH/USDT"), "1h", 25))
                .assertNext(data -> {
                    assertThat(data.symbol()).isEqualTo("ETH/USDT");
                    assertThat(data.total()).isEqualTo(1);
                    assertThat(data.candles().getFirst().close()).isEqualTo(2005.0);
                })
                .verifyComplete();

        RecordedRequest recorded = mockWebServer.takeRequest();
        assertThat(recorded.getPath()).isEqualTo("/historical/ETH/USDT?timeframe=1h&limit=25");
    }

    @Test
    void forwardsSignalScanIncludingInsufficientDataEntries() throws InterruptedException {
        mockWebServer.enqueue(new MockResponse()
                .setHeader("Content-Type", "application/json")
                .setBody("""
                        {"timeframe":"4h","total_coins":2,"results":[{"symbol":"BTC/USDT","signal":"LONG","reason":"Bullish","price":50000.0,"rsi":67.0,"ema_20":49500.0,"ema_50":49000.0,"macd":100.0,"macd_signal":80.0,"atr":250.0,"candle_timestamp":"2026-12-28T12:00:00"},{"symbol":"XRP/USDT","signal":"INSUFFICIENT_DATA","reason":"Not enough saved candles"}]}
                        """));

        StepVerifier.create(client.scanSignals("4h"))
                .assertNext(scan -> {
                    assertThat(scan.totalCoins()).isEqualTo(2);
                    assertThat(scan.results().getFirst().signal()).isEqualTo("LONG");
                    assertThat(scan.results().get(1).signal()).isEqualTo("INSUFFICIENT_DATA");
                    assertThat(scan.results().get(1).price()).isNull();
                })
                .verifyComplete();

        assertThat(mockWebServer.takeRequest().getPath()).isEqualTo("/scan-signals?timeframe=4h");
    }

    @Test
    void preservesUpstream409PayloadAndStatus() {
        mockWebServer.enqueue(new MockResponse()
                .setResponseCode(409)
                .setHeader("Content-Type", "application/json")
                .setBody("""
                        {"detail":"Maximum drawdown limit breached","code":"DRAWDOWN_HALT","order_id":7,"status":"REJECTED"}
                        """));

        StepVerifier.create(client.getSignal(SymbolPathEncoder.parsePair("BTC/USDT"), "15m"))
                .expectErrorSatisfies(err -> {
                    assertThat(err).isInstanceOf(AiEngineException.class);
                    AiEngineException ex = (AiEngineException) err;
                    assertThat(ex.getStatusCode().value()).isEqualTo(409);
                    assertThat(ex.getUpstreamBody().get("code").asText()).isEqualTo("DRAWDOWN_HALT");
                    assertThat(ex.getUpstreamBody().get("order_id").asInt()).isEqualTo(7);
                })
                .verify();

        assertThat(mockWebServer.getRequestCount()).isEqualTo(1);
    }

    @Test
    void mapsTimeoutAndDoesNotRetry() {
        mockWebServer.enqueue(new MockResponse()
                .setHeader("Content-Type", "application/json")
                .setBodyDelay(2000, TimeUnit.MILLISECONDS)
                .setBody("{\"status\":\"healthy\"}"));

        StepVerifier.create(client.getEngineHealth())
                .expectError(AiEngineTimeoutException.class)
                .verify();

        assertThat(mockWebServer.getRequestCount()).isEqualTo(1);
    }

    @Test
    void mapsConnectionRefusedToUnavailable() throws IOException {
        mockWebServer.shutdown();

        StepVerifier.create(client.getEngineHealth())
                .expectError(AiEngineUnavailableException.class)
                .verify();
    }

    @Test
    void mapsUpstream500WithoutRetrying() {
        mockWebServer.enqueue(new MockResponse()
                .setResponseCode(500)
                .setHeader("Content-Type", "application/json")
                .setBody("{\"detail\":\"boom\"}"));

        StepVerifier.create(client.getMarkets())
                .expectErrorSatisfies(err -> {
                    assertThat(err).isInstanceOf(AiEngineException.class);
                    assertThat(((AiEngineException) err).getStatusCode().value()).isEqualTo(500);
                })
                .verify();

        assertThat(mockWebServer.getRequestCount()).isEqualTo(1);
    }
}
