package com.quantai.gateway.saas;

import java.time.Instant;
import java.util.List;

/** Immutable domain models for the QUANT AI SaaS control plane. */
public final class SaasModels {

    private SaasModels() {
    }

    public record UserAccount(
            String id,
            String email,
            String passwordHash,
            String displayName,
            String role,
            boolean emailVerified,
            String verificationToken,
            int failedAttempts,
            Instant lockedUntil,
            boolean active,
            Instant createdAt,
            Instant updatedAt
    ) {
        public UserAccount withFailedAttempts(int count, Instant lock) {
            return new UserAccount(id, email, passwordHash, displayName, role, emailVerified,
                    verificationToken, count, lock, active, createdAt, Instant.now());
        }

        public UserAccount withVerified() {
            return new UserAccount(id, email, passwordHash, displayName, role, true,
                    null, 0, null, active, createdAt, Instant.now());
        }

        public UserAccount withDisplayName(String name) {
            return new UserAccount(id, email, passwordHash, name, role, emailVerified,
                    verificationToken, failedAttempts, lockedUntil, active, createdAt, Instant.now());
        }

        public UserAccount withPasswordHash(String newHash) {
            return new UserAccount(id, email, newHash, displayName, role, emailVerified,
                    verificationToken, 0, null, active, createdAt, Instant.now());
        }
    }

    public record UserProfile(
            String userId,
            String preferredCurrency,
            String timezone,
            String theme,
            String experienceMode,
            boolean emailNotifications,
            boolean priceAlertsEnabled,
            boolean riskAlertsEnabled,
            Instant updatedAt
    ) {
    }

    public record AuthSession(
            String id,
            String userId,
            String refreshTokenHash,
            Instant expiresAt,
            boolean revoked,
            Instant createdAt
    ) {
        public AuthSession revoke() {
            return new AuthSession(id, userId, refreshTokenHash, expiresAt, true, createdAt);
        }
    }

    public record PasswordResetToken(
            String tokenHash,
            String userId,
            Instant expiresAt,
            boolean used,
            Instant createdAt
    ) {
        public PasswordResetToken markUsed() {
            return new PasswordResetToken(tokenHash, userId, expiresAt, true, createdAt);
        }
    }

    public record Organization(
            String id,
            String name,
            String ownerId,
            String planCode,
            String region,
            Instant createdAt
    ) {
    }

    public record OrgMembership(
            String orgId,
            String userId,
            String role,
            Instant joinedAt
    ) {
    }

    public record PriceAlertRule(
            String id,
            String userId,
            String symbol,
            String condition,
            double targetValue,
            boolean active,
            Instant lastFiredAt,
            Instant createdAt
    ) {
    }

    public record WatchlistItem(
            String id,
            String userId,
            String symbol,
            String notes,
            Instant createdAt
    ) {
    }

    public record NotificationItem(
            String id,
            String userId,
            String category,
            String title,
            String message,
            boolean read,
            Instant createdAt
    ) {
        public NotificationItem markRead() {
            return new NotificationItem(id, userId, category, title, message, true, createdAt);
        }
    }

    public record AuditLogEntry(
            String id,
            String userId,
            String action,
            String outcome,
            String detail,
            String ipAddress,
            Instant createdAt
    ) {
    }

    public record PlanDefinition(
            String code,
            String displayName,
            int monthlyPriceInr,
            int monthlyPriceUsd,
            int maxWatchlist,
            int maxAiQueriesDay,
            boolean strategyCompare,
            boolean backtestAccess,
            boolean walkForward,
            boolean apiAccess,
            boolean customPricing,
            List<String> highlights
    ) {
    }

    public record UserSubscription(
            String id,
            String userId,
            String planCode,
            String status,
            String provider,
            String providerSubId,
            Instant trialEndsAt,
            Instant currentPeriodEnd,
            Instant cancelledAt,
            Instant updatedAt
    ) {
    }

    public record PaymentEvent(
            String id,
            String userId,
            String provider,
            String providerEventId,
            String planCode,
            int amountInr,
            String currency,
            String status,
            Instant createdAt
    ) {
    }

    public record JwtClaims(
            String userId,
            String email,
            String role,
            String tokenType,
            long expEpochSec
    ) {
    }
}
