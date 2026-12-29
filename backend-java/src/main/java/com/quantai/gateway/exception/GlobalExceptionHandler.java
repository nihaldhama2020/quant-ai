package com.quantai.gateway.exception;

import com.fasterxml.jackson.databind.JsonNode;
import com.quantai.gateway.dto.ApiErrorResponse;
import jakarta.validation.ConstraintViolationException;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.http.HttpStatus;
import org.springframework.http.ResponseEntity;
import org.springframework.http.server.reactive.ServerHttpRequest;
import org.springframework.web.bind.annotation.ExceptionHandler;
import org.springframework.web.bind.annotation.RestControllerAdvice;
import org.springframework.web.bind.support.WebExchangeBindException;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.server.ServerWebInputException;

@RestControllerAdvice
public class GlobalExceptionHandler {

    private static final Logger log = LoggerFactory.getLogger(GlobalExceptionHandler.class);

    @ExceptionHandler(AiEngineException.class)
    public ResponseEntity<?> handleAiEngineException(AiEngineException ex, ServerHttpRequest request) {
        int status = ex.getStatusCode().value();
        String path = request.getURI().getPath();

        if (ex.getStatusCode().is4xxClientError()) {
            JsonNode body = ex.getUpstreamBody();
            if (body != null && body.isObject()) {
                return ResponseEntity.status(status).body(body);
            }
            return ResponseEntity.status(status).body(
                    ApiErrorResponse.of(status, "AI_ENGINE_REJECTED", ex.getMessage(), "ai-engine", path)
            );
        }

        log.warn("Upstream AI engine 5xx error on {} (status={})", path, status);
        return ResponseEntity.status(HttpStatus.BAD_GATEWAY).body(
                ApiErrorResponse.of(
                        HttpStatus.BAD_GATEWAY.value(),
                        "AI_ENGINE_ERROR",
                        "AI engine returned an internal error",
                        "ai-engine",
                        path
                )
        );
    }

    @ExceptionHandler(AiEngineUnavailableException.class)
    public ResponseEntity<ApiErrorResponse> handleUnavailable(
            AiEngineUnavailableException ex,
            ServerHttpRequest request
    ) {
        String path = request.getURI().getPath();
        log.warn("AI engine unavailable on {}: {}", path, ex.getMessage());
        return ResponseEntity.status(HttpStatus.SERVICE_UNAVAILABLE).body(
                ApiErrorResponse.of(
                        HttpStatus.SERVICE_UNAVAILABLE.value(),
                        "AI_ENGINE_UNAVAILABLE",
                        "AI engine is unreachable",
                        "ai-engine",
                        path
                )
        );
    }

    @ExceptionHandler(AiEngineTimeoutException.class)
    public ResponseEntity<ApiErrorResponse> handleTimeout(
            AiEngineTimeoutException ex,
            ServerHttpRequest request
    ) {
        String path = request.getURI().getPath();
        log.warn("AI engine timeout on {}: {}", path, ex.getMessage());
        return ResponseEntity.status(HttpStatus.GATEWAY_TIMEOUT).body(
                ApiErrorResponse.of(
                        HttpStatus.GATEWAY_TIMEOUT.value(),
                        "AI_ENGINE_TIMEOUT",
                        "AI engine request timed out",
                        "ai-engine",
                        path
                )
        );
    }

    @ExceptionHandler({
            IllegalArgumentException.class,
            ConstraintViolationException.class,
            WebExchangeBindException.class,
            ServerWebInputException.class
    })
    public ResponseEntity<ApiErrorResponse> handleValidation(Exception ex, ServerHttpRequest request) {
        String detail = ex instanceof IllegalArgumentException
                ? ex.getMessage()
                : "Invalid request parameters";
        return ResponseEntity.status(HttpStatus.BAD_REQUEST).body(
                ApiErrorResponse.of(
                        HttpStatus.BAD_REQUEST.value(),
                        "VALIDATION_ERROR",
                        detail,
                        "gateway",
                        request.getURI().getPath()
                )
        );
    }

    @ExceptionHandler(ResponseStatusException.class)
    public ResponseEntity<ApiErrorResponse> handleResponseStatus(
            ResponseStatusException ex,
            ServerHttpRequest request
    ) {
        int status = ex.getStatusCode().value();
        String reason = ex.getReason() != null ? ex.getReason() : ex.getStatusCode().toString();
        return ResponseEntity.status(status).body(
                ApiErrorResponse.of(
                        status,
                        HttpStatus.valueOf(status).name(),
                        reason,
                        "gateway",
                        request.getURI().getPath()
                )
        );
    }

    @ExceptionHandler(Exception.class)
    public ResponseEntity<ApiErrorResponse> handleUnexpected(Exception ex, ServerHttpRequest request) {
        String path = request.getURI().getPath();
        log.error("Unexpected gateway error on {}", path, ex);
        return ResponseEntity.status(HttpStatus.INTERNAL_SERVER_ERROR).body(
                ApiErrorResponse.of(
                        HttpStatus.INTERNAL_SERVER_ERROR.value(),
                        "GATEWAY_INTERNAL_ERROR",
                        "An unexpected gateway error occurred",
                        "gateway",
                        path
                )
        );
    }
}
