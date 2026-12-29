package com.quantai.gateway.controller;

import com.quantai.gateway.dto.ServiceStatusDto;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RestController;

@RestController
public class HealthController {

    private final String applicationName;
    private final String version;

    public HealthController(
            @Value("${spring.application.name:quant-ai-gateway}") String applicationName,
            @Value("${quant.gateway.version:0.1.0}") String version
    ) {
        this.applicationName = applicationName;
        this.version = version;
    }

    @GetMapping("/")
    public ServiceStatusDto root() {
        return new ServiceStatusDto(
                applicationName,
                "running",
                "paper-trading",
                version,
                "QUANT AI Java API Gateway is running"
        );
    }

    @GetMapping("/health")
    public ServiceStatusDto health() {
        return new ServiceStatusDto(
                applicationName,
                "healthy",
                "paper-trading",
                version,
                "Gateway process is healthy"
        );
    }
}
