package com.quantai.gateway.exception;

public class AiEngineTimeoutException extends RuntimeException {

    public AiEngineTimeoutException(String message, Throwable cause) {
        super(message, cause);
    }
}
