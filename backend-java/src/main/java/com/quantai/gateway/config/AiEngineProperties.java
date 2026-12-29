package com.quantai.gateway.config;

import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import org.springframework.boot.context.properties.ConfigurationProperties;
import org.springframework.validation.annotation.Validated;

@Validated
@ConfigurationProperties(prefix = "quant.ai-engine")
public record AiEngineProperties(
        @NotBlank String baseUrl,
        @Min(100) int connectTimeoutMs,
        @Min(100) int responseTimeoutMs,
        @Min(100) int readTimeoutMs,
        @Min(65536) int maxInMemorySizeBytes
) {
}
