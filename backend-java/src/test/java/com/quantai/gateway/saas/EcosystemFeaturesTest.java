package com.quantai.gateway.saas;

import static org.assertj.core.api.Assertions.assertThat;

import java.io.IOException;
import java.time.Instant;
import java.util.Map;
import java.util.concurrent.TimeUnit;
import okhttp3.mockwebserver.MockResponse;
import okhttp3.mockwebserver.MockWebServer;
import okhttp3.mockwebserver.RecordedRequest;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.reactive.server.WebTestClient;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class EcosystemFeaturesTest {

    private static MockWebServer mockEngine;

    @Autowired
    private WebTestClient webTestClient;

    @Autowired
    private SaasStore store;

    @Autowired
    private SecurityCrypto crypto;

    @BeforeAll
    static void startMock() throws IOException {
        mockEngine = new MockWebServer();
        mockEngine.start();
    }

    @AfterAll
    static void stopMock() throws IOException {
        mockEngine.shutdown();
    }

    @DynamicPropertySource
    static void props(DynamicPropertyRegistry registry) {
        registry.add("quant.ai-engine.base-url", () -> mockEngine.url("/").toString().replaceAll("/$", ""));
        registry.add("QUANT_JWT_SECRET", () -> "ecosystem-test-jwt-secret-key-minimum-32-bytes-long!!");
        registry.add("QUANT_ADMIN_EMAIL", () -> "eco-admin@quantai.local");
    }

    @Test
    void forwardsServerDerivedTenantPortfolioHeaderAndIgnoresClientSpoofing() throws InterruptedException {
        Map<?, ?> reg = webTestClient.post().uri("/api/v1/auth/register")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"email\":\"tenant@example.com\",\"password\":\"SafePass!123\",\"displayName\":\"Tenant\"}")
                .exchange().expectStatus().isOk()
                .expectBody(Map.class).returnResult().getResponseBody();
        String token = (String) reg.get("access_token");
        @SuppressWarnings("unchecked")
        String userId = (String) ((Map<?, ?>) reg.get("user")).get("id");

        mockEngine.enqueue(new MockResponse()
                .setResponseCode(200)
                .setHeader("Content-Type", "application/json")
                .setBody("{\"id\":1,\"name\":\"user:" + userId + "\",\"mode\":\"paper-trading\",\"base_currency\":\"USDT\",\"initial_capital\":500.0,\"cash_balance\":500.0,\"positions_value\":0.0,\"total_equity\":500.0,\"peak_equity\":500.0,\"realized_pnl\":0.0,\"gross_unrealized_pnl\":0.0,\"unrealized_pnl\":0.0,\"open_entry_fees\":0.0,\"total_fees_paid\":0.0,\"open_positions_count\":0,\"exposure_percent\":0.0,\"drawdown_percent\":0.0,\"daily_loss_date\":\"2026-12-29\",\"daily_start_equity\":500.0,\"daily_loss_percent\":0.0,\"daily_loss_halted\":false,\"trading_halted\":false,\"halt_reason\":null,\"limits\":{\"min_order_usdt\":10.0,\"max_position_usdt\":1000.0,\"max_position_pct\":20.0,\"max_open_positions\":5,\"max_total_exposure_pct\":60.0,\"max_daily_loss_pct\":3.0,\"max_drawdown_pct\":10.0,\"max_slippage_bps\":100.0},\"updated_at\":\"2026-12-29T00:00:00\"}"));

        // Client deliberately attempts to spoof X-Quant-Portfolio to read another tenant!
        webTestClient.get().uri("/api/v1/paper/portfolio")
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                .header("X-Quant-Portfolio", "user:victim_999")
                .exchange()
                .expectStatus().isOk();

        RecordedRequest upstream = mockEngine.takeRequest(5, TimeUnit.SECONDS);
        assertThat(upstream).isNotNull();
        assertThat(upstream.getHeader("X-Quant-Portfolio")).isEqualTo("user:" + userId);
    }

    @Test
    void supportsAntiEnumerationPasswordResetOrganizationsAlertsAndDualCurrencyPlans() {
        // Dual currency INR + USD plan hypotheses
        webTestClient.get().uri("/api/v1/billing/plans")
                .exchange().expectStatus().isOk()
                .expectBody()
                .jsonPath("$.pricing_status").isEqualTo("configurable_hypotheses_not_live")
                .jsonPath("$.plans[1].monthlyPriceInr").isEqualTo(199)
                .jsonPath("$.plans[1].monthlyPriceUsd").isEqualTo(5)
                .jsonPath("$.plans[2].monthlyPriceUsd").isEqualTo(12)
                .jsonPath("$.plans[3].monthlyPriceUsd").isEqualTo(25);

        // Register two users
        Map<?, ?> u1 = webTestClient.post().uri("/api/v1/auth/register")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"email\":\"owner@example.com\",\"password\":\"OldPass!123\",\"displayName\":\"Owner\"}")
                .exchange().expectStatus().isOk().expectBody(Map.class).returnResult().getResponseBody();
        String u1Token = (String) u1.get("access_token");
        @SuppressWarnings("unchecked")
        String u1Id = (String) ((Map<?, ?>) u1.get("user")).get("id");
        String u1Refresh = (String) u1.get("refresh_token");

        Map<?, ?> u2 = webTestClient.post().uri("/api/v1/auth/register")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"email\":\"other@example.com\",\"password\":\"OtherPass!123\",\"displayName\":\"Other\"}")
                .exchange().expectStatus().isOk().expectBody(Map.class).returnResult().getResponseBody();
        String u2Token = (String) u2.get("access_token");

        // Anti-enumeration: unknown email returns exact same response body as known email
        Map<?, ?> knownResp = webTestClient.post().uri("/api/v1/auth/forgot-password")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"email\":\"owner@example.com\"}")
                .exchange().expectStatus().isOk().expectBody(Map.class).returnResult().getResponseBody();
        Map<?, ?> unknownResp = webTestClient.post().uri("/api/v1/auth/forgot-password")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"email\":\"nobody@example.com\"}")
                .exchange().expectStatus().isOk().expectBody(Map.class).returnResult().getResponseBody();
        assertThat(knownResp).isEqualTo(unknownResp);

        // Manually seed reset token to verify confirmation rotates password & revokes sessions
        String rawReset = "tok_reset_verify_12345";
        store.saveResetToken(new SaasModels.PasswordResetToken(
                crypto.sha256Hex(rawReset), u1Id, Instant.now().plusSeconds(600), false, Instant.now()
        ));
        webTestClient.post().uri("/api/v1/auth/reset-password")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"email\":\"owner@example.com\",\"token\":\"" + rawReset + "\",\"newPassword\":\"NewStrong!999\"}")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.reset").isEqualTo(true);

        // Old refresh token MUST be revoked after password reset
        webTestClient.post().uri("/api/v1/auth/refresh")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"refreshToken\":\"" + u1Refresh + "\"}")
                .exchange().expectStatus().isUnauthorized();

        // Login works with new password
        Map<?, ?> newLogin = webTestClient.post().uri("/api/v1/auth/login")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"email\":\"owner@example.com\",\"password\":\"NewStrong!999\"}")
                .exchange().expectStatus().isOk().expectBody(Map.class).returnResult().getResponseBody();
        String newU1Token = (String) newLogin.get("access_token");

        // Org creation & strict member isolation
        Map<?, ?> org = webTestClient.post().uri("/api/v1/orgs")
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + newU1Token)
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"name\":\"Alpha Desk\",\"region\":\"SG\"}")
                .exchange().expectStatus().isOk().expectBody(Map.class).returnResult().getResponseBody();
        String orgId = (String) org.get("id");

        webTestClient.get().uri("/api/v1/orgs/" + orgId)
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + u2Token)
                .exchange().expectStatus().isForbidden();

        // Price alerts: create, dedup (409), cross-user delete forbidden (403)
        Map<?, ?> alert = webTestClient.post().uri("/api/v1/alerts")
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + newU1Token)
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"symbol\":\"BTC/USDT\",\"condition\":\"ABOVE\",\"targetValue\":60000}")
                .exchange().expectStatus().isOk().expectBody(Map.class).returnResult().getResponseBody();
        String alertId = (String) alert.get("id");

        webTestClient.post().uri("/api/v1/alerts")
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + newU1Token)
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"symbol\":\"BTC/USDT\",\"condition\":\"ABOVE\",\"targetValue\":60000}")
                .exchange().expectStatus().isEqualTo(409);

        webTestClient.delete().uri("/api/v1/alerts/" + alertId)
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + u2Token)
                .exchange().expectStatus().isForbidden();

        webTestClient.delete().uri("/api/v1/alerts/" + alertId)
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + newU1Token)
                .exchange().expectStatus().isOk();
        assertThat(u1Token).isNotBlank();
    }
}
