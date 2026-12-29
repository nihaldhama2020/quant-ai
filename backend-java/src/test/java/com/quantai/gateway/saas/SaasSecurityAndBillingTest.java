package com.quantai.gateway.saas;

import static org.assertj.core.api.Assertions.assertThat;

import java.util.Map;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.reactive.server.WebTestClient;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class SaasSecurityAndBillingTest {

    @Autowired
    private WebTestClient webTestClient;

    @Autowired
    private SecurityCrypto crypto;

    @DynamicPropertySource
    static void props(DynamicPropertyRegistry registry) {
        registry.add("QUANT_JWT_SECRET", () -> "test-only-super-long-jwt-secret-key-at-least-32-chars!!");
        registry.add("QUANT_ADMIN_EMAIL", () -> "admin@quantai.local");
        registry.add("RAZORPAY_WEBHOOK_SECRET", () -> "whsec_test_sandbox_123456");
    }

    @Test
    void fullAuthTenantIsolationEntitlementsWebhookAndAdminFlow() {
        // Security headers must be present on responses
        webTestClient.get().uri("/health")
                .exchange()
                .expectStatus().isOk()
                .expectHeader().valueEquals("X-Content-Type-Options", "nosniff")
                .expectHeader().valueEquals("X-Frame-Options", "DENY");

        // Register Alice (USER)
        Map<?, ?> aliceReg = webTestClient.post().uri("/api/v1/auth/register")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"email\":\"alice@example.com\",\"password\":\"StrongPass!123\",\"displayName\":\"Alice\"}")
                .exchange()
                .expectStatus().isOk()
                .expectBody(Map.class)
                .returnResult()
                .getResponseBody();
        assertThat(aliceReg).isNotNull();
        String aliceToken = (String) aliceReg.get("access_token");
        String aliceRefresh = (String) aliceReg.get("refresh_token");
        String verifyToken = (String) aliceReg.get("dev_verification_token");

        // Duplicate registration blocked (409)
        webTestClient.post().uri("/api/v1/auth/register")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"email\":\"alice@example.com\",\"password\":\"StrongPass!123\",\"displayName\":\"Alice2\"}")
                .exchange()
                .expectStatus().isEqualTo(409);

        // Verify email
        webTestClient.post().uri("/api/v1/auth/verify-email")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"email\":\"alice@example.com\",\"token\":\"" + verifyToken + "\"}")
                .exchange()
                .expectStatus().isOk()
                .expectBody().jsonPath("$.verified").isEqualTo(true);

        // Register Bob (USER)
        Map<?, ?> bobReg = webTestClient.post().uri("/api/v1/auth/register")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"email\":\"bob@example.com\",\"password\":\"StrongPass!456\",\"displayName\":\"Bob\"}")
                .exchange()
                .expectStatus().isOk()
                .expectBody(Map.class)
                .returnResult()
                .getResponseBody();
        String bobToken = (String) bobReg.get("access_token");

        // Alice adds 3 watchlist coins (FREE plan limit = 3)
        for (String sym : new String[]{"BTC/USDT", "ETH/USDT", "BNB/USDT"}) {
            webTestClient.post().uri("/api/v1/watchlists")
                    .header(HttpHeaders.AUTHORIZATION, "Bearer " + aliceToken)
                    .contentType(MediaType.APPLICATION_JSON)
                    .bodyValue("{\"symbol\":\"" + sym + "\"}")
                    .exchange()
                    .expectStatus().isOk();
        }
        // 4th coin blocked by server-side FREE entitlement (402)
        webTestClient.post().uri("/api/v1/watchlists")
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + aliceToken)
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"symbol\":\"SOL/USDT\"}")
                .exchange()
                .expectStatus().isEqualTo(402);

        Map<?, ?> aliceWl = webTestClient.get().uri("/api/v1/watchlists")
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + aliceToken)
                .exchange().expectStatus().isOk()
                .expectBody(Map.class).returnResult().getResponseBody();
        @SuppressWarnings("unchecked")
        String aliceItemId = (String) ((Map<?, ?>) ((java.util.List<?>) aliceWl.get("items")).get(0)).get("id");

        // Bob MUST NOT delete Alice's watchlist item (403 Forbidden)
        webTestClient.delete().uri("/api/v1/watchlists/" + aliceItemId)
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + bobToken)
                .exchange()
                .expectStatus().isForbidden();

        // Bob's watchlist stays isolated and empty
        webTestClient.get().uri("/api/v1/watchlists")
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + bobToken)
                .exchange()
                .expectStatus().isOk()
                .expectBody().jsonPath("$.count").isEqualTo(0);

        // Normal user MUST NOT access Admin Analytics (403)
        webTestClient.get().uri("/api/v1/admin/analytics")
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + aliceToken)
                .exchange()
                .expectStatus().isForbidden();

        // Refresh rotation works once, then old token is rejected
        webTestClient.post().uri("/api/v1/auth/refresh")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"refreshToken\":\"" + aliceRefresh + "\"}")
                .exchange()
                .expectStatus().isOk()
                .expectBody().jsonPath("$.access_token").isNotEmpty();

        webTestClient.post().uri("/api/v1/auth/refresh")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"refreshToken\":\"" + aliceRefresh + "\"}")
                .exchange()
                .expectStatus().isUnauthorized();

        // Plans & sandbox checkout (honest unconfigured mode)
        webTestClient.get().uri("/api/v1/billing/plans")
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.plans.length()").isEqualTo(5);

        webTestClient.post().uri("/api/v1/billing/checkout")
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + aliceToken)
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"planCode\":\"PRO\",\"provider\":\"razorpay\"}")
                .exchange().expectStatus().isOk()
                .expectBody()
                .jsonPath("$.live_payments_enabled").isEqualTo(false)
                .jsonPath("$.mode").isEqualTo("sandbox_unconfigured");

        // Webhook signature verification & duplicate event idempotency
        String rawPayload = "{\"event\":\"subscription.activated\"}";
        webTestClient.post().uri("/api/v1/billing/webhooks/razorpay")
                .header("X-Webhook-Signature", "invalid")
                .header("X-Webhook-Event-Id", "evt_001")
                .bodyValue(rawPayload)
                .exchange()
                .expectStatus().isUnauthorized();

        String validSig = crypto.hmacSha256Hex(rawPayload, "whsec_test_sandbox_123456");
        webTestClient.post().uri("/api/v1/billing/webhooks/razorpay")
                .header("X-Webhook-Signature", validSig)
                .header("X-Webhook-Event-Id", "evt_001")
                .bodyValue(rawPayload)
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.duplicate_ignored").isEqualTo(false);

        webTestClient.post().uri("/api/v1/billing/webhooks/razorpay")
                .header("X-Webhook-Signature", validSig)
                .header("X-Webhook-Event-Id", "evt_001")
                .bodyValue(rawPayload)
                .exchange().expectStatus().isOk()
                .expectBody().jsonPath("$.duplicate_ignored").isEqualTo(true);

        // Admin user can access real-records analytics
        Map<?, ?> adminReg = webTestClient.post().uri("/api/v1/auth/register")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"email\":\"admin@quantai.local\",\"password\":\"AdminPass!789\",\"displayName\":\"Admin\"}")
                .exchange().expectStatus().isOk()
                .expectBody(Map.class).returnResult().getResponseBody();
        String adminToken = (String) adminReg.get("access_token");

        webTestClient.get().uri("/api/v1/admin/analytics")
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + adminToken)
                .exchange().expectStatus().isOk()
                .expectBody()
                .jsonPath("$.data_source").isEqualTo("live_records_only")
                .jsonPath("$.total_registered_users").isEqualTo(3)
                .jsonPath("$.paying_users").isEqualTo(0)
                .jsonPath("$.mrr_inr").isEqualTo(0);

        // Account lockout after 5 wrong password attempts for Bob
        for (int i = 0; i < 5; i++) {
            webTestClient.post().uri("/api/v1/auth/login")
                    .contentType(MediaType.APPLICATION_JSON)
                    .bodyValue("{\"email\":\"bob@example.com\",\"password\":\"wrong\"}")
                    .exchange()
                    .expectStatus().isUnauthorized();
        }
        webTestClient.post().uri("/api/v1/auth/login")
                .contentType(MediaType.APPLICATION_JSON)
                .bodyValue("{\"email\":\"bob@example.com\",\"password\":\"StrongPass!456\"}")
                .exchange()
                .expectStatus().isEqualTo(429);

        // Account deletion removes user cleanly
        webTestClient.delete().uri("/api/v1/account")
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + aliceToken)
                .exchange()
                .expectStatus().isOk()
                .expectBody().jsonPath("$.deleted").isEqualTo(true);
    }

    @Test
    void cryptoHashesPasswordsRandomlyAndVerifiesCorrectly() {
        String h1 = crypto.hashPassword("SecretPass!99");
        String h2 = crypto.hashPassword("SecretPass!99");
        assertThat(h1).isNotEqualTo(h2);
        assertThat(crypto.verifyPassword("SecretPass!99", h1)).isTrue();
        assertThat(crypto.verifyPassword("WrongPass", h1)).isFalse();
    }
}
