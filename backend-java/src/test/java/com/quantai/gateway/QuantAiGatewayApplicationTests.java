package com.quantai.gateway;

import static org.assertj.core.api.Assertions.assertThat;

import com.quantai.gateway.config.AiEngineProperties;
import com.quantai.gateway.config.CorsProperties;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.core.env.Environment;

@SpringBootTest
class QuantAiGatewayApplicationTests {

    @Autowired
    private Environment environment;

    @Autowired
    private AiEngineProperties aiEngineProperties;

    @Autowired
    private CorsProperties corsProperties;

    @Test
    void contextLoadsWithDefaultConfiguration() {
        assertThat(environment.getProperty("spring.application.name")).isEqualTo("quant-ai-gateway");
        assertThat(environment.getProperty("server.address")).isEqualTo("127.0.0.1");
        assertThat(environment.getProperty("server.port")).isEqualTo("8080");

        assertThat(aiEngineProperties.baseUrl()).isEqualTo("http://127.0.0.1:8000");
        assertThat(aiEngineProperties.connectTimeoutMs()).isEqualTo(2000);
        assertThat(aiEngineProperties.responseTimeoutMs()).isEqualTo(8000);
        assertThat(aiEngineProperties.readTimeoutMs()).isEqualTo(8000);
        assertThat(aiEngineProperties.maxInMemorySizeBytes()).isEqualTo(2097152);

        assertThat(corsProperties.allowedOrigins())
                .containsExactly("http://localhost:5173", "http://127.0.0.1:5173");
    }
}
