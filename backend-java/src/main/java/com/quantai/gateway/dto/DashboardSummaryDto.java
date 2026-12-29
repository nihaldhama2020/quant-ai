package com.quantai.gateway.dto;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import com.quantai.gateway.dto.MarketDtos.MarketSummaryEntryDto;
import com.quantai.gateway.dto.MarketDtos.SignalScanResponseDto;
import com.quantai.gateway.dto.PaperDtos.PaperPortfolioDto;
import com.quantai.gateway.dto.PaperDtos.PaperPositionDto;
import com.quantai.gateway.dto.PaperDtos.PaperRiskStatusDto;
import com.quantai.gateway.dto.SystemDtos.UpdaterStatusDto;
import java.util.List;
import java.util.Map;

/**
 * Aggregated dashboard response wrapping each upstream source in a SectionResult.
 *
 * Distinction between empty data and unavailable source:
 * - Successful empty response: status = "ok", data = [] (or empty map), error_code = null.
 * - Failed / unavailable source: status = "unavailable" | "timeout" | "error", data = null,
 *   with sanitized error_code and error_detail populated (never fabricated zeros).
 */
public record DashboardSummaryDto(
        String status,
        String mode,
        @JsonProperty("generated_at") String generatedAt,
        String timeframe,
        @JsonProperty("price_source") String priceSource,
        @JsonProperty("available_sections") int availableSections,
        @JsonProperty("failed_sections") int failedSections,
        DashboardSectionsDto sections
) {

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record SectionResult<T>(
            String status,
            T data,
            @JsonProperty("error_code") String errorCode,
            @JsonProperty("error_detail") String errorDetail
    ) {
        public static <T> SectionResult<T> ok(T data) {
            return new SectionResult<>("ok", data, null, null);
        }

        public static <T> SectionResult<T> failed(String status, String errorCode, String errorDetail) {
            return new SectionResult<>(status, null, errorCode, errorDetail);
        }

        public boolean isOk() {
            return "ok".equals(status);
        }
    }

    public record DashboardSectionsDto(
            SectionResult<PaperPortfolioDto> portfolio,
            SectionResult<List<PaperPositionDto>> positions,
            @JsonProperty("risk_status") SectionResult<PaperRiskStatusDto> riskStatus,
            SectionResult<Map<String, MarketSummaryEntryDto>> markets,
            SectionResult<SignalScanResponseDto> signals,
            @JsonProperty("updater_status") SectionResult<UpdaterStatusDto> updaterStatus
    ) {
    }
}
