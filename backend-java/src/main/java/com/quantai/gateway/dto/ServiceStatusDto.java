package com.quantai.gateway.dto;

public record ServiceStatusDto(
        String service,
        String status,
        String mode,
        String version,
        String message
) {
}
