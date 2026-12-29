package com.quantai.gateway.dto;

import java.time.Instant;

public record ApiErrorResponse(
        String timestamp,
        int status,
        String code,
        String detail,
        String source,
        String path
) {
    public static ApiErrorResponse of(int status, String code, String detail, String source, String path) {
        return new ApiErrorResponse(Instant.now().toString(), status, code, detail, source, path);
    }
}
