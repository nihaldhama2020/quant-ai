package com.quantai.gateway.saas;

import com.quantai.gateway.saas.SaasModels.PlanDefinition;
import com.quantai.gateway.saas.SaasModels.UserSubscription;
import java.time.Instant;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import org.springframework.stereotype.Service;

/**
 * Central server-side subscription entitlement enforcement.
 * Never trusts frontend-supplied plan codes or status values.
 */
@Service
public class EntitlementService {

    private final SaasStore store;

    public EntitlementService(SaasStore store) {
        this.store = store;
    }

    public PlanDefinition resolveActivePlan(String userId) {
        UserSubscription sub = store.getOrCreateFreeSubscription(userId);
        boolean active = "ACTIVE".equals(sub.status()) || "TRIALING".equals(sub.status());
        if (!active) {
            return store.getPlan("FREE").orElseThrow();
        }
        return store.getPlan(sub.planCode()).orElseGet(() -> store.getPlan("FREE").orElseThrow());
    }

    public void assertCanAddWatchlist(String userId, int currentCount) {
        PlanDefinition plan = resolveActivePlan(userId);
        if (currentCount >= plan.maxWatchlist()) {
            throw new IllegalStateException(
                    "Watchlist limit reached for " + plan.displayName()
                            + " plan (" + plan.maxWatchlist() + " coins). Upgrade to save more."
            );
        }
    }

    public void assertAiQuotaAvailable(String userId) {
        PlanDefinition plan = resolveActivePlan(userId);
        String today = DateTimeFormatter.ISO_LOCAL_DATE.format(Instant.now().atOffset(ZoneOffset.UTC));
        long count = store.incrementAndGetAiUsage(userId, today);
        if (count > plan.maxAiQueriesDay()) {
            throw new IllegalStateException(
                    "Daily AI query limit reached for " + plan.displayName()
                            + " plan (" + plan.maxAiQueriesDay() + "/day)."
            );
        }
    }

    public boolean canAccessStrategyCompare(String userId) {
        return resolveActivePlan(userId).strategyCompare();
    }

    public boolean canAccessWalkForward(String userId) {
        return resolveActivePlan(userId).walkForward();
    }
}
