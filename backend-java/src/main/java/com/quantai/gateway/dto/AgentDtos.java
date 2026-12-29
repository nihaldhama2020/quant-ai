package com.quantai.gateway.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.DecimalMax;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Max;
import jakarta.validation.constraints.Min;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import java.util.List;

/**
 * Validated request DTOs for Phase 5 AI Research Agent gateway endpoints.
 * Response payloads are forwarded faithfully as JsonNode so Java never invents
 * or silently strips quantitative research fields.
 */
public final class AgentDtos {

    private AgentDtos() {
    }

    public record AgentResearchRequest(
            String mode,
            List<String> symbols,
            List<String> timeframes,
            @JsonProperty("strategy_families") List<String> strategyFamilies,
            @JsonProperty("fee_rate") @DecimalMin("0.0") @DecimalMax("0.02") Double feeRate,
            @JsonProperty("slippage_bps") @DecimalMin("0.0") @DecimalMax("100.0") Double slippageBps,
            @JsonProperty("research_capital") @DecimalMin("100.0") @DecimalMax("100000.0") Double researchCapital,
            @JsonProperty("max_experiments") @Min(1) @Max(60) Integer maxExperiments,
            @JsonProperty("random_seed") @Min(0) @Max(999999) Integer randomSeed,
            @JsonProperty("skip_duplicates") Boolean skipDuplicates
    ) {
    }

    public record AgentChatRequest(
            @NotBlank @Size(min = 2, max = 600) String question,
            @JsonProperty("session_id") @Size(min = 1, max = 64) String sessionId
    ) {
    }
}
