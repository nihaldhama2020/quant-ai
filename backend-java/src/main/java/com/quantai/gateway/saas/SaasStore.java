package com.quantai.gateway.saas;

import com.quantai.gateway.saas.SaasModels.AuditLogEntry;
import com.quantai.gateway.saas.SaasModels.AuthSession;
import com.quantai.gateway.saas.SaasModels.NotificationItem;
import com.quantai.gateway.saas.SaasModels.OrgMembership;
import com.quantai.gateway.saas.SaasModels.Organization;
import com.quantai.gateway.saas.SaasModels.PasswordResetToken;
import com.quantai.gateway.saas.SaasModels.PaymentEvent;
import com.quantai.gateway.saas.SaasModels.PlanDefinition;
import com.quantai.gateway.saas.SaasModels.PriceAlertRule;
import com.quantai.gateway.saas.SaasModels.UserAccount;
import com.quantai.gateway.saas.SaasModels.UserProfile;
import com.quantai.gateway.saas.SaasModels.UserSubscription;
import com.quantai.gateway.saas.SaasModels.WatchlistItem;
import java.time.Instant;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.CopyOnWriteArrayList;
import java.util.concurrent.atomic.AtomicLong;
import org.springframework.stereotype.Component;

/**
 * Thread-safe SaaS Control-Plane Store (local zero-dependency implementation).
 *
 * Production PostgreSQL schema & migrations are provided under:
 *   src/main/resources/db/migration/V1__initial_saas_schema.sql
 *   src/main/resources/db/migration/V2__billing_and_analytics.sql
 *   src/main/resources/db/migration/V3__orgs_alerts_and_global_pricing.sql
 *
 * Never accesses Python's quantitative SQLite database (quant_ai.db).
 * Zero fake users or fake revenue are seeded.
 */
@Component
public class SaasStore {

    private final Map<String, UserAccount> usersById = new ConcurrentHashMap<>();
    private final Map<String, String> userIdByEmail = new ConcurrentHashMap<>();
    private final Map<String, UserProfile> profilesByUserId = new ConcurrentHashMap<>();
    private final Map<String, AuthSession> sessionsByTokenHash = new ConcurrentHashMap<>();
    private final Map<String, PasswordResetToken> resetTokensByHash = new ConcurrentHashMap<>();
    private final Map<String, Organization> orgsById = new ConcurrentHashMap<>();
    private final List<OrgMembership> orgMemberships = new CopyOnWriteArrayList<>();
    private final Map<String, PriceAlertRule> alertsById = new ConcurrentHashMap<>();
    private final Map<String, WatchlistItem> watchlistsById = new ConcurrentHashMap<>();
    private final Map<String, NotificationItem> notificationsById = new ConcurrentHashMap<>();
    private final Map<String, UserSubscription> subscriptionsByUserId = new ConcurrentHashMap<>();
    private final Map<String, PaymentEvent> paymentsByProviderEventId = new ConcurrentHashMap<>();
    private final List<AuditLogEntry> auditLogs = new CopyOnWriteArrayList<>();
    private final Map<String, PlanDefinition> plans = new LinkedHashMap<>();
    private final Map<String, AtomicLong> aiUsageCounters = new ConcurrentHashMap<>();
    private final AtomicLong totalApiRequests = new AtomicLong(0);
    private final AtomicLong totalErrorResponses = new AtomicLong(0);

    public SaasStore() {
        plans.put("FREE", new PlanDefinition(
                "FREE", "Free", 0, 0, 3, 10, false, false, false, false, false,
                List.of("Basic market dashboard", "3 saved watchlist coins", "10 AI explanations / day", "Full Learn academy", "Paper trading (500 USDT virtual)")
        ));
        plans.put("STARTER", new PlanDefinition(
                "STARTER", "Starter", 199, 5, 10, 50, false, false, false, false, false,
                List.of("10 saved watchlist coins", "50 AI explanations / day", "Enhanced chart features", "Price & volatility alerts", "Additional portfolio analytics")
        ));
        plans.put("PRO", new PlanDefinition(
                "PRO", "Pro", 499, 12, 25, 250, true, true, false, false, false,
                List.of("25 saved watchlist coins", "250 AI explanations / day", "Strategy comparison matrix", "Backtesting access", "Advanced technical indicators")
        ));
        plans.put("EXPERT", new PlanDefinition(
                "EXPERT", "Expert", 999, 25, 50, 1000, true, true, true, false, false,
                List.of("50 saved watchlist coins", "1,000 AI explanations / day", "Walk-forward analysis", "Downloadable research reports", "Priority background research queue")
        ));
        plans.put("BUSINESS", new PlanDefinition(
                "BUSINESS", "Business / API", 0, 0, 50, 5000, true, true, true, true, true,
                List.of("Custom enterprise pricing", "Research API access", "Organisation workspaces", "Developer integrations", "Dedicated onboarding")
        ));
    }

    public List<PlanDefinition> listPlans() {
        return List.copyOf(plans.values());
    }

    public Optional<PlanDefinition> getPlan(String code) {
        return Optional.ofNullable(plans.get(code == null ? "" : code.toUpperCase()));
    }

    public void saveUser(UserAccount user) {
        usersById.put(user.id(), user);
        userIdByEmail.put(user.email().toLowerCase(), user.id());
    }

    public Optional<UserAccount> findUserByEmail(String email) {
        if (email == null) return Optional.empty();
        String id = userIdByEmail.get(email.toLowerCase());
        return id == null ? Optional.empty() : Optional.ofNullable(usersById.get(id));
    }

    public Optional<UserAccount> findUserById(String id) {
        return id == null ? Optional.empty() : Optional.ofNullable(usersById.get(id));
    }

    public void deleteUserCascade(String userId) {
        UserAccount removed = usersById.remove(userId);
        if (removed != null) {
            userIdByEmail.remove(removed.email().toLowerCase());
        }
        profilesByUserId.remove(userId);
        subscriptionsByUserId.remove(userId);
        sessionsByTokenHash.entrySet().removeIf(e -> e.getValue().userId().equals(userId));
        resetTokensByHash.entrySet().removeIf(e -> e.getValue().userId().equals(userId));
        watchlistsById.entrySet().removeIf(e -> e.getValue().userId().equals(userId));
        alertsById.entrySet().removeIf(e -> e.getValue().userId().equals(userId));
        notificationsById.entrySet().removeIf(e -> e.getValue().userId().equals(userId));
        orgMemberships.removeIf(m -> m.userId().equals(userId));
        orgsById.entrySet().removeIf(e -> e.getValue().ownerId().equals(userId));
    }

    public List<UserAccount> listUsers() {
        return new ArrayList<>(usersById.values());
    }

    public void saveProfile(UserProfile profile) {
        profilesByUserId.put(profile.userId(), profile);
    }

    public Optional<UserProfile> getProfile(String userId) {
        return Optional.ofNullable(profilesByUserId.get(userId));
    }

    public void saveSession(AuthSession session) {
        sessionsByTokenHash.put(session.refreshTokenHash(), session);
    }

    public Optional<AuthSession> findSessionByTokenHash(String tokenHash) {
        return Optional.ofNullable(sessionsByTokenHash.get(tokenHash));
    }

    public void revokeAllUserSessions(String userId) {
        sessionsByTokenHash.replaceAll((k, v) -> v.userId().equals(userId) ? v.revoke() : v);
    }

    public void saveResetToken(PasswordResetToken token) {
        resetTokensByHash.put(token.tokenHash(), token);
    }

    public Optional<PasswordResetToken> findResetToken(String tokenHash) {
        return Optional.ofNullable(resetTokensByHash.get(tokenHash));
    }

    public void saveOrganization(Organization org, OrgMembership ownerMembership) {
        orgsById.put(org.id(), org);
        orgMemberships.add(ownerMembership);
    }

    public List<Organization> listOrganizationsForUser(String userId) {
        List<String> orgIds = orgMemberships.stream()
                .filter(m -> m.userId().equals(userId))
                .map(OrgMembership::orgId)
                .toList();
        return orgIds.stream()
                .map(orgsById::get)
                .filter(o -> o != null)
                .toList();
    }

    public int countOrganizations() {
        return orgsById.size();
    }

    public Optional<Organization> findOrganizationById(String orgId) {
        return Optional.ofNullable(orgsById.get(orgId));
    }

    public boolean isOrgMember(String orgId, String userId) {
        return orgMemberships.stream().anyMatch(m -> m.orgId().equals(orgId) && m.userId().equals(userId));
    }

    public void saveAlertRule(PriceAlertRule rule) {
        alertsById.put(rule.id(), rule);
    }

    public List<PriceAlertRule> listAlertsForUser(String userId) {
        return alertsById.values().stream()
                .filter(a -> a.userId().equals(userId))
                .sorted(Comparator.comparing(PriceAlertRule::createdAt).reversed())
                .toList();
    }

    public Optional<PriceAlertRule> findAlertById(String id) {
        return Optional.ofNullable(alertsById.get(id));
    }

    public void deleteAlertRule(String id) {
        alertsById.remove(id);
    }

    public List<WatchlistItem> listWatchlistForUser(String userId) {
        return watchlistsById.values().stream()
                .filter(item -> item.userId().equals(userId))
                .sorted(Comparator.comparing(WatchlistItem::createdAt))
                .toList();
    }

    public Optional<WatchlistItem> findWatchlistById(String id) {
        return Optional.ofNullable(watchlistsById.get(id));
    }

    public void saveWatchlistItem(WatchlistItem item) {
        watchlistsById.put(item.id(), item);
    }

    public void deleteWatchlistItem(String id) {
        watchlistsById.remove(id);
    }

    public void saveNotification(NotificationItem item) {
        notificationsById.put(item.id(), item);
    }

    public List<NotificationItem> listNotificationsForUser(String userId) {
        return notificationsById.values().stream()
                .filter(n -> n.userId().equals(userId))
                .sorted(Comparator.comparing(NotificationItem::createdAt).reversed())
                .limit(50)
                .toList();
    }

    public Optional<NotificationItem> findNotificationById(String id) {
        return Optional.ofNullable(notificationsById.get(id));
    }

    public void saveSubscription(UserSubscription sub) {
        subscriptionsByUserId.put(sub.userId(), sub);
    }

    public UserSubscription getOrCreateFreeSubscription(String userId) {
        return subscriptionsByUserId.computeIfAbsent(userId, uid -> new UserSubscription(
                UUID.randomUUID().toString(), uid, "FREE", "ACTIVE",
                "internal", null, null, null, null, Instant.now()
        ));
    }

    public List<UserSubscription> listSubscriptions() {
        return new ArrayList<>(subscriptionsByUserId.values());
    }

    public boolean recordPaymentEventIfNew(PaymentEvent event) {
        return paymentsByProviderEventId.putIfAbsent(event.providerEventId(), event) == null;
    }

    public List<PaymentEvent> listPaymentsForUser(String userId) {
        return paymentsByProviderEventId.values().stream()
                .filter(p -> userId.equals(p.userId()))
                .sorted(Comparator.comparing(PaymentEvent::createdAt).reversed())
                .toList();
    }

    public void appendAudit(String userId, String action, String outcome, String detail, String ipAddress) {
        auditLogs.add(new AuditLogEntry(
                UUID.randomUUID().toString(), userId, action, outcome, detail, ipAddress, Instant.now()
        ));
        if (auditLogs.size() > 2000) {
            auditLogs.remove(0);
        }
    }

    public List<AuditLogEntry> listRecentAudits(int limit) {
        int size = auditLogs.size();
        int from = Math.max(0, size - limit);
        List<AuditLogEntry> slice = new ArrayList<>(auditLogs.subList(from, size));
        slice.sort(Comparator.comparing(AuditLogEntry::createdAt).reversed());
        return slice;
    }

    public void incrementApiRequests() {
        totalApiRequests.incrementAndGet();
    }

    public long getTotalApiRequests() {
        return totalApiRequests.get();
    }

    public void incrementErrorResponses() {
        totalErrorResponses.incrementAndGet();
    }

    public long getTotalErrorResponses() {
        return totalErrorResponses.get();
    }

    public long incrementAndGetAiUsage(String userId, String utcDate) {
        String key = userId + ":" + utcDate;
        return aiUsageCounters.computeIfAbsent(key, k -> new AtomicLong(0)).incrementAndGet();
    }

    public long getTotalAiQueries() {
        return aiUsageCounters.values().stream().mapToLong(AtomicLong::get).sum();
    }
}
