package com.quantai.gateway.exception;

import com.fasterxml.jackson.databind.JsonNode;
import org.springframework.http.HttpStatusCode;

public class AiEngineException extends RuntimeException {

    private final HttpStatusCode statusCode;
    private final JsonNode upstreamBody;

    public AiEngineException(HttpStatusCode statusCode, JsonNode upstreamBody, String message) {
        super(message);
        this.statusCode = statusCode;
        this.upstreamBody = upstreamBody;
    }

    public HttpStatusCode getStatusCode() {
        return statusCode;
    }

    public JsonNode getUpstreamBody() {
        return upstreamBody;
    }
}
