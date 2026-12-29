package com.quantai.gateway;

import static org.assertj.core.api.Assertions.assertThat;

import com.quantai.gateway.config.AiEngineProperties;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.core.env.Environment;

@SpringBootTest(properties = {
        "server.address=0.0.0.0",
        "server.port=9090",
        "quant.ai-engine.base-url=http://127.0.0.1:9001"
})
class ConfigurationOverrideTest {

    @Autowired
    private Environment environment;

    @Autowired
    private AiEngineProperties aiEngineProperties;

    @Test
    void allowsPortAndAiEngineUrlOverrides() {
        assertThat(environment.getProperty("server.address")).isEqualTo("0.0.0.0");
        assertThat(environment.getProperty("server.port")).isEqualTo("9090");
        assertThat(aiEngineProperties.baseUrl()).isEqualTo("http://127.0.0.1:9001");
    }
}
