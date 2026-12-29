package com.quantai.gateway.client;

import java.util.Locale;
import java.util.regex.Pattern;

public final class SymbolPathEncoder {

    private static final Pattern SEGMENT_PATTERN = Pattern.compile("^[A-Z0-9]{2,10}$");

    private SymbolPathEncoder() {
    }

    public record SymbolParts(String base, String quote) {
        public String asPair() {
            return base + "/" + quote;
        }
    }

    public static SymbolParts parsePair(String symbol) {
        if (symbol == null || symbol.isBlank()) {
            throw new IllegalArgumentException("Symbol must not be blank");
        }
        String normalized = symbol.trim().toUpperCase(Locale.ROOT);
        String[] parts = normalized.split("/", -1);
        if (parts.length != 2) {
            throw new IllegalArgumentException("Symbol must match BASE/QUOTE format (e.g., BTC/USDT)");
        }
        return validateParts(parts[0], parts[1]);
    }

    public static SymbolParts validateParts(String base, String quote) {
        if (base == null || quote == null) {
            throw new IllegalArgumentException("Symbol base and quote must not be null");
        }
        String normBase = base.trim().toUpperCase(Locale.ROOT);
        String normQuote = quote.trim().toUpperCase(Locale.ROOT);
        if (!SEGMENT_PATTERN.matcher(normBase).matches() || !SEGMENT_PATTERN.matcher(normQuote).matches()) {
            throw new IllegalArgumentException("Invalid symbol segment; expected alphanumeric BASE/QUOTE pair");
        }
        return new SymbolParts(normBase, normQuote);
    }
}
