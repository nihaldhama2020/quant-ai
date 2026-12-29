package com.quantai.gateway.controller;

import com.fasterxml.jackson.databind.JsonNode;
import com.quantai.gateway.client.AiEngineClient;
import java.time.Duration;
import org.springframework.http.MediaType;
import org.springframework.http.codec.ServerSentEvent;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import reactor.core.publisher.Flux;
import reactor.core.publisher.Mono;

/**
 * Real-time public market-data gateway endpoints.
 * Relays shared snapshots from FastAPI without opening per-user exchange sockets.
 * Uses reactive Server-Sent Events (zero extra Maven dependencies, CORS-safe).
 */
@RestController
@RequestMapping("/api/v1/realtime")
public class RealtimeController {

    private final AiEngineClient aiEngineClient;

    public RealtimeController(AiEngineClient aiEngineClient) {
        this.aiEngineClient = aiEngineClient;
    }

    @GetMapping("/status")
    public Mono<JsonNode> status() {
        return aiEngineClient.getRealtimeStatus();
    }

    @GetMapping("/snapshot")
    public Mono<JsonNode> snapshot() {
        return aiEngineClient.getRealtimeSnapshot();
    }

    @GetMapping(value = "/stream", produces = MediaType.TEXT_EVENT_STREAM_VALUE)
    public Flux<ServerSentEvent<JsonNode>> stream() {
        return Flux.interval(Duration.ZERO, Duration.ofSeconds(3))
                .flatMap(tick -> aiEngineClient.getRealtimeSnapshot()
                        .map(node -> ServerSentEvent.<JsonNode>builder()
                                .event("market")
                                .id(String.valueOf(tick))
                                .data(node)
                                .build())
                        .onErrorResume(err -> Mono.just(ServerSentEvent.<JsonNode>builder()
                                .event("status")
                                .comment("ai-engine unavailable")
                                .build())));
    }
}
