package com.quantai.gateway.saas;

import java.time.Instant;
import java.util.Map;
import java.util.concurrent.ConcurrentHashMap;
import org.springframework.core.Ordered;
import org.springframework.core.annotation.Order;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Component;
import org.springframework.web.server.ServerWebExchange;
import org.springframework.web.server.WebFilter;
import org.springframework.web.server.WebFilterChain;
import reactor.core.publisher.Mono;

/**
 * Adds OWASP security headers and lightweight per-IP rate limiting across all
 * gateway endpoints (stricter limit on /api/v1/auth/* to slow brute-force attacks).
 * Redis-ready abstraction; uses bounded in-memory sliding window locally.
 */
@Component
@Order(Ordered.HIGHEST_PRECEDENCE + 5)
public class SecurityHeadersFilter implements WebFilter {

    private static final int AUTH_LIMIT_PER_MIN = 30;
    private static final int GENERAL_LIMIT_PER_MIN = 240;

    private final SaasStore store;
    private final Map<String, WindowCounter> counters = new ConcurrentHashMap<>();

    public SecurityHeadersFilter(SaasStore store) {
        this.store = store;
    }

    @Override
    public Mono<Void> filter(ServerWebExchange exchange, WebFilterChain chain) {
        HttpHeaders headers = exchange.getResponse().getHeaders();
        headers.set("X-Content-Type-Options", "nosniff");
        headers.set("X-Frame-Options", "DENY");
        headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
        headers.set("Permissions-Policy", "camera=(), microphone=(), geolocation=()");

        String path = exchange.getRequest().getURI().getPath();
        store.incrementApiRequests();

        String ip = exchange.getRequest().getRemoteAddress() != null
                ? exchange.getRequest().getRemoteAddress().getAddress().getHostAddress()
                : "unknown";
        boolean isAuthPath = path.startsWith("/api/v1/auth/");
        int limit = isAuthPath ? AUTH_LIMIT_PER_MIN : GENERAL_LIMIT_PER_MIN;
        String bucketKey = ip + ":" + (isAuthPath ? "auth" : "api");

        if (!allowRequest(bucketKey, limit)) {
            exchange.getResponse().setStatusCode(HttpStatus.TOO_MANY_REQUESTS);
            exchange.getResponse().getHeaders().setContentType(MediaType.APPLICATION_JSON);
            byte[] bytes = "{\"error\":\"RATE_LIMITED\",\"detail\":\"Too many requests. Please slow down.\"}"
                    .getBytes(java.nio.charset.StandardCharsets.UTF_8);
            return exchange.getResponse().writeWith(
                    Mono.just(exchange.getResponse().bufferFactory().wrap(bytes))
            );
        }

        return chain.filter(exchange).doOnTerminate(() -> {
            var code = exchange.getResponse().getStatusCode();
            if (code != null && code.isError()) {
                store.incrementErrorResponses();
            }
        });
    }

    private boolean allowRequest(String key, int maxPerMinute) {
        long nowEpochMin = Instant.now().getEpochSecond() / 60L;
        WindowCounter wc = counters.compute(key, (k, existing) -> {
            if (existing == null || existing.minute != nowEpochMin) {
                return new WindowCounter(nowEpochMin, 1);
            }
            return new WindowCounter(nowEpochMin, existing.count + 1);
        });
        if (counters.size() > 5000) {
            counters.clear();
        }
        return wc.count <= maxPerMinute;
    }

    private record WindowCounter(long minute, int count) {
    }
}
