package com.quantai.gateway;

import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.web.reactive.server.WebTestClient;

@SpringBootTest(webEnvironment = SpringBootTest.WebEnvironment.RANDOM_PORT)
class HealthControllerTest {

    @Autowired
    private WebTestClient webTestClient;

    @Test
    void rootEndpointReturnsGatewayMetadata() {
        webTestClient.get()
                .uri("/")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.service").isEqualTo("quant-ai-gateway")
                .jsonPath("$.status").isEqualTo("running")
                .jsonPath("$.mode").isEqualTo("paper-trading")
                .jsonPath("$.version").isEqualTo("0.1.0");
    }

    @Test
    void healthEndpointReturnsHealthyStatus() {
        webTestClient.get()
                .uri("/health")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.service").isEqualTo("quant-ai-gateway")
                .jsonPath("$.status").isEqualTo("healthy")
                .jsonPath("$.mode").isEqualTo("paper-trading");
    }

    @Test
    void actuatorHealthEndpointIsUp() {
        webTestClient.get()
                .uri("/actuator/health")
                .exchange()
                .expectStatus().isOk()
                .expectBody()
                .jsonPath("$.status").isEqualTo("UP");
    }

    @Test
    void corsAllowsConfiguredLocalFrontendOrigins() {
        for (String origin : new String[]{"http://localhost:5173", "http://127.0.0.1:5173"}) {
            webTestClient.options()
                    .uri("/health")
                    .header("Origin", origin)
                    .header("Access-Control-Request-Method", "GET")
                    .exchange()
                    .expectStatus().isOk()
                    .expectHeader().valueEquals("Access-Control-Allow-Origin", origin);
        }
    }

    @Test
    void corsRejectsUnconfiguredOrigin() {
        webTestClient.options()
                .uri("/health")
                .header("Origin", "https://evil.example.com")
                .header("Access-Control-Request-Method", "GET")
                .exchange()
                .expectStatus().isForbidden()
                .expectHeader().doesNotExist("Access-Control-Allow-Origin");
    }
}
