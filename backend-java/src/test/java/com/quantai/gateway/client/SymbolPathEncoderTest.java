package com.quantai.gateway.client;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;

import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

class SymbolPathEncoderTest {

    @Test
    void parsesAndNormalizesValidPair() {
        var parts = SymbolPathEncoder.parsePair(" btc/usdt ");
        assertThat(parts.base()).isEqualTo("BTC");
        assertThat(parts.quote()).isEqualTo("USDT");
        assertThat(parts.asPair()).isEqualTo("BTC/USDT");
    }

    @ParameterizedTest
    @ValueSource(strings = {"", "   ", "BTCUSDT", "BTC/USDT/ETH", "../USDT", "BTC/US$T", "A/USDT"})
    void rejectsInvalidPairs(String input) {
        assertThatThrownBy(() -> SymbolPathEncoder.parsePair(input))
                .isInstanceOf(IllegalArgumentException.class);
    }
}
