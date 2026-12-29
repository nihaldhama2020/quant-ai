package com.quantai.gateway.saas;

import com.quantai.gateway.client.AiEngineClient;
import com.quantai.gateway.saas.SaasModels.JwtClaims;
import com.quantai.gateway.saas.SaasModels.NotificationItem;
import com.quantai.gateway.saas.SaasModels.OrgMembership;
import com.quantai.gateway.saas.SaasModels.Organization;
import com.quantai.gateway.saas.SaasModels.PaymentEvent;
import com.quantai.gateway.saas.SaasModels.PlanDefinition;
import com.quantai.gateway.saas.SaasModels.PriceAlertRule;
import com.quantai.gateway.saas.SaasModels.UserAccount;
import com.quantai.gateway.saas.SaasModels.UserProfile;
import com.quantai.gateway.saas.SaasModels.UserSubscription;
import com.quantai.gateway.saas.SaasModels.WatchlistItem;
import jakarta.validation.Valid;
import jakarta.validation.constraints.DecimalMin;
import jakarta.validation.constraints.Email;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import reactor.core.publisher.Mono;
import java.time.Instant;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatus;
import org.springframework.http.server.reactive.ServerHttpRequest;
import org.springframework.validation.annotation.Validated;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

/**
 * Multi-user SaaS control-plane REST endpoints:
 * - Auth (register, verify email, login, refresh, logout)
 * - User profile & account deletion
 * - Tenant-isolated watchlists (server-side entitlement enforced)
 * - In-app notifications
 * - Subscriptions, sandbox checkout, cancellation & verified webhooks
 * - Admin-only analytics (real records only; zero fake users/revenue)
 */
@Validated
@RestController
@RequestMapping("/api/v1")
public class SaasController {

    private static final Set<String> ALLOWED_SYMBOLS = Set.of(
            "BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT"
    );

    private final SaasStore store;
    private final AuthService authService;
    private final EntitlementService entitlements;
    private final PaymentProviderService paymentProvider;
    private final AiEngineClient aiEngineClient;

    public SaasController(
            SaasStore store,
            AuthService authService,
            EntitlementService entitlements,
            PaymentProviderService paymentProvider,
            AiEngineClient aiEngineClient
    ) {
        this.store = store;
        this.authService = authService;
        this.entitlements = entitlements;
        this.paymentProvider = paymentProvider;
        this.aiEngineClient = aiEngineClient;
    }

    // --- Authentication ---

    public record RegisterRequest(
            @NotBlank @Email String email,
            @NotBlank @Size(min = 8, max = 128) String password,
            @NotBlank @Size(min = 2, max = 80) String displayName
    ) {
    }

    public record VerifyEmailRequest(@NotBlank @Email String email, @NotBlank String token) {
    }

    public record LoginRequest(@NotBlank @Email String email, @NotBlank String password) {
    }

    public record RefreshRequest(@NotBlank String refreshToken) {
    }

    public record ForgotPasswordRequest(@NotBlank @Email String email) {
    }

    public record ResetPasswordRequest(
            @NotBlank @Email String email,
            @NotBlank String token,
            @NotBlank @Size(min = 8, max = 128) String newPassword
    ) {
    }

    public record OrgCreateRequest(
            @NotBlank @Size(min = 2, max = 80) String name,
            String region
    ) {
    }

    public record AlertCreateRequest(
            @NotBlank String symbol,
            @NotBlank String condition,
            @DecimalMin("0.0001") double targetValue
    ) {
    }

    public record ProfileUpdateRequest(
            String displayName,
            String preferredCurrency,
            String timezone,
            String theme,
            String experienceMode,
            Boolean emailNotifications,
            Boolean priceAlertsEnabled,
            Boolean riskAlertsEnabled
    ) {
    }

    public record WatchlistCreateRequest(@NotBlank String symbol, String notes) {
    }

    public record CheckoutRequest(@NotBlank String planCode, String provider) {
    }

    @PostMapping("/auth/register")
    public Map<String, Object> register(@Valid @RequestBody RegisterRequest req, ServerHttpRequest httpReq) {
        return authService.register(req.email(), req.password(), req.displayName(), clientIp(httpReq));
    }

    @PostMapping("/auth/verify-email")
    public Map<String, Object> verifyEmail(@Valid @RequestBody VerifyEmailRequest req, ServerHttpRequest httpReq) {
        return authService.verifyEmail(req.email(), req.token(), clientIp(httpReq));
    }

    @PostMapping("/auth/login")
    public Map<String, Object> login(@Valid @RequestBody LoginRequest req, ServerHttpRequest httpReq) {
        return authService.login(req.email(), req.password(), clientIp(httpReq));
    }

    @PostMapping("/auth/refresh")
    public Map<String, Object> refresh(@Valid @RequestBody RefreshRequest req, ServerHttpRequest httpReq) {
        return authService.refresh(req.refreshToken(), clientIp(httpReq));
    }

    @PostMapping("/auth/logout")
    public Map<String, Object> logout(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth,
            ServerHttpRequest httpReq
    ) {
        JwtClaims claims = authService.requireUser(auth);
        authService.logout(claims.userId(), clientIp(httpReq));
        return Map.of("logged_out", true);
    }

    @PostMapping("/auth/forgot-password")
    public Map<String, Object> forgotPassword(
            @Valid @RequestBody ForgotPasswordRequest req,
            ServerHttpRequest httpReq
    ) {
        return authService.requestPasswordReset(req.email(), clientIp(httpReq));
    }

    @PostMapping("/auth/reset-password")
    public Map<String, Object> resetPassword(
            @Valid @RequestBody ResetPasswordRequest req,
            ServerHttpRequest httpReq
    ) {
        return authService.confirmPasswordReset(req.email(), req.token(), req.newPassword(), clientIp(httpReq));
    }

    // --- Organisations & Memberships ---

    @GetMapping("/orgs")
    public Map<String, Object> listOrgs(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        JwtClaims claims = authService.requireUser(auth);
        return Map.of("organizations", store.listOrganizationsForUser(claims.userId()));
    }

    @PostMapping("/orgs")
    public Organization createOrg(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth,
            @Valid @RequestBody OrgCreateRequest req,
            ServerHttpRequest httpReq
    ) {
        JwtClaims claims = authService.requireUser(auth);
        String orgId = UUID.randomUUID().toString();
        String region = (req.region() == null || req.region().isBlank()) ? "IN" : req.region().trim().toUpperCase();
        Organization org = new Organization(orgId, req.name().trim(), claims.userId(), "FREE", region, Instant.now());
        store.saveOrganization(org, new OrgMembership(orgId, claims.userId(), "OWNER", Instant.now()));
        store.appendAudit(claims.userId(), "ORG_CREATE", "SUCCESS", "Org=" + orgId, clientIp(httpReq));
        return org;
    }

    @GetMapping("/orgs/{orgId}")
    public Organization getOrg(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth,
            @PathVariable String orgId
    ) {
        JwtClaims claims = authService.requireUser(auth);
        Organization org = store.findOrganizationById(orgId)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Organisation not found"));
        if (!store.isOrgMember(orgId, claims.userId())) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Not a member of this organisation");
        }
        return org;
    }

    // --- Price & Volatility Alert Rules ---

    @GetMapping("/alerts")
    public Map<String, Object> listAlerts(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        JwtClaims claims = authService.requireUser(auth);
        return Map.of("alerts", store.listAlertsForUser(claims.userId()));
    }

    @PostMapping("/alerts")
    public PriceAlertRule createAlert(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth,
            @Valid @RequestBody AlertCreateRequest req
    ) {
        JwtClaims claims = authService.requireUser(auth);
        String sym = req.symbol().trim().toUpperCase();
        String cond = req.condition().trim().toUpperCase();
        if (!ALLOWED_SYMBOLS.contains(sym)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Unsupported symbol: " + sym);
        }
        if (!Set.of("ABOVE", "BELOW", "MOVE_PCT_24H").contains(cond)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Unsupported condition: " + cond);
        }
        List<PriceAlertRule> existing = store.listAlertsForUser(claims.userId());
        if (existing.stream().anyMatch(a -> a.symbol().equals(sym) && a.condition().equals(cond)
                && Double.compare(a.targetValue(), req.targetValue()) == 0)) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, "Duplicate alert rule already exists");
        }
        int limit = entitlements.resolveActivePlan(claims.userId()).maxWatchlist() * 2;
        if (existing.size() >= limit) {
            throw new ResponseStatusException(HttpStatus.PAYMENT_REQUIRED, "Alert limit reached for current plan (" + limit + ").");
        }
        PriceAlertRule rule = new PriceAlertRule(
                UUID.randomUUID().toString(), claims.userId(), sym, cond, req.targetValue(), true, null, Instant.now()
        );
        store.saveAlertRule(rule);
        return rule;
    }

    @DeleteMapping("/alerts/{id}")
    public Map<String, Object> deleteAlert(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth,
            @PathVariable String id
    ) {
        JwtClaims claims = authService.requireUser(auth);
        PriceAlertRule rule = store.findAlertById(id)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Alert not found"));
        if (!rule.userId().equals(claims.userId())) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Cannot modify another user's alert");
        }
        store.deleteAlertRule(id);
        return Map.of("deleted", true, "id", id);
    }

    // --- Profile & Account ---

    @GetMapping("/profile")
    public Map<String, Object> getProfile(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        JwtClaims claims = authService.requireUser(auth);
        UserAccount user = store.findUserById(claims.userId())
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "User not found"));
        UserProfile profile = store.getProfile(claims.userId())
                .orElseGet(() -> new UserProfile(claims.userId(), "USDT", "UTC", "obsidian", "simple", false, true, true, Instant.now()));
        PlanDefinition plan = entitlements.resolveActivePlan(claims.userId());
        return Map.of(
                "id", user.id(),
                "email", user.email(),
                "display_name", user.displayName(),
                "role", user.role(),
                "email_verified", user.emailVerified(),
                "plan_code", plan.code(),
                "profile", profile
        );
    }

    @PutMapping("/profile")
    public Map<String, Object> updateProfile(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth,
            @RequestBody ProfileUpdateRequest req,
            ServerHttpRequest httpReq
    ) {
        JwtClaims claims = authService.requireUser(auth);
        UserAccount user = store.findUserById(claims.userId())
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "User not found"));
        if (req.displayName() != null && !req.displayName().isBlank()) {
            user = user.withDisplayName(req.displayName().trim());
            store.saveUser(user);
        }
        UserProfile existing = store.getProfile(claims.userId())
                .orElseGet(() -> new UserProfile(claims.userId(), "USDT", "UTC", "obsidian", "simple", false, true, true, Instant.now()));
        UserProfile updated = new UserProfile(
                claims.userId(),
                req.preferredCurrency() != null ? req.preferredCurrency() : existing.preferredCurrency(),
                req.timezone() != null ? req.timezone() : existing.timezone(),
                req.theme() != null ? req.theme() : existing.theme(),
                req.experienceMode() != null ? req.experienceMode() : existing.experienceMode(),
                req.emailNotifications() != null ? req.emailNotifications() : existing.emailNotifications(),
                req.priceAlertsEnabled() != null ? req.priceAlertsEnabled() : existing.priceAlertsEnabled(),
                req.riskAlertsEnabled() != null ? req.riskAlertsEnabled() : existing.riskAlertsEnabled(),
                Instant.now()
        );
        store.saveProfile(updated);
        store.appendAudit(claims.userId(), "PROFILE_UPDATE", "SUCCESS", "Preferences saved", clientIp(httpReq));
        return Map.of("updated", true, "display_name", user.displayName(), "profile", updated);
    }

    @DeleteMapping("/account")
    public Map<String, Object> deleteAccount(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth,
            ServerHttpRequest httpReq
    ) {
        JwtClaims claims = authService.requireUser(auth);
        store.deleteUserCascade(claims.userId());
        store.appendAudit(claims.userId(), "ACCOUNT_DELETE", "SUCCESS", "User deleted account", clientIp(httpReq));
        return Map.of("deleted", true, "message", "Your SaaS account and personal data have been deleted.");
    }

    // --- Tenant-Isolated Watchlists (Server-Side Entitlements) ---

    @GetMapping("/watchlists")
    public Map<String, Object> listWatchlists(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        JwtClaims claims = authService.requireUser(auth);
        PlanDefinition plan = entitlements.resolveActivePlan(claims.userId());
        List<WatchlistItem> items = store.listWatchlistForUser(claims.userId());
        return Map.of(
                "items", items,
                "count", items.size(),
                "limit", plan.maxWatchlist(),
                "plan_code", plan.code()
        );
    }

    @PostMapping("/watchlists")
    public WatchlistItem addWatchlist(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth,
            @Valid @RequestBody WatchlistCreateRequest req
    ) {
        JwtClaims claims = authService.requireUser(auth);
        String sym = req.symbol().trim().toUpperCase();
        if (!ALLOWED_SYMBOLS.contains(sym)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Unsupported symbol: " + sym);
        }
        List<WatchlistItem> existing = store.listWatchlistForUser(claims.userId());
        if (existing.stream().anyMatch(i -> i.symbol().equals(sym))) {
            throw new ResponseStatusException(HttpStatus.CONFLICT, sym + " is already in your watchlist");
        }
        try {
            entitlements.assertCanAddWatchlist(claims.userId(), existing.size());
        } catch (IllegalStateException ex) {
            throw new ResponseStatusException(HttpStatus.PAYMENT_REQUIRED, ex.getMessage());
        }
        WatchlistItem item = new WatchlistItem(UUID.randomUUID().toString(), claims.userId(), sym, req.notes(), Instant.now());
        store.saveWatchlistItem(item);
        return item;
    }

    @DeleteMapping("/watchlists/{id}")
    public Map<String, Object> deleteWatchlist(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth,
            @PathVariable String id
    ) {
        JwtClaims claims = authService.requireUser(auth);
        WatchlistItem item = store.findWatchlistById(id)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Watchlist item not found"));
        if (!item.userId().equals(claims.userId())) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Cannot modify another user's watchlist");
        }
        store.deleteWatchlistItem(id);
        return Map.of("deleted", true, "id", id);
    }

    // --- Notifications ---

    @GetMapping("/notifications")
    public Map<String, Object> listNotifications(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        JwtClaims claims = authService.requireUser(auth);
        return Map.of("items", store.listNotificationsForUser(claims.userId()));
    }

    @PostMapping("/notifications/{id}/read")
    public NotificationItem markRead(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth,
            @PathVariable String id
    ) {
        JwtClaims claims = authService.requireUser(auth);
        NotificationItem item = store.findNotificationById(id)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Notification not found"));
        if (!item.userId().equals(claims.userId())) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Cannot modify another user's notification");
        }
        NotificationItem updated = item.markRead();
        store.saveNotification(updated);
        return updated;
    }

    // --- Subscriptions & Sandbox Billing ---

    @GetMapping("/billing/plans")
    public Map<String, Object> listPlans() {
        return Map.of(
                "currencies", List.of("INR", "USD"),
                "pricing_status", "configurable_hypotheses_not_live",
                "plans", store.listPlans()
        );
    }

    @GetMapping("/billing/subscription")
    public Map<String, Object> getSubscription(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        JwtClaims claims = authService.requireUser(auth);
        UserSubscription sub = store.getOrCreateFreeSubscription(claims.userId());
        PlanDefinition plan = entitlements.resolveActivePlan(claims.userId());
        return Map.of(
                "subscription", sub,
                "active_plan", plan,
                "live_payments_enabled", false
        );
    }

    @PostMapping("/billing/checkout")
    public Map<String, Object> createCheckout(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth,
            @Valid @RequestBody CheckoutRequest req,
            ServerHttpRequest httpReq
    ) {
        JwtClaims claims = authService.requireUser(auth);
        PlanDefinition plan = store.getPlan(req.planCode())
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.BAD_REQUEST, "Unknown plan code"));
        if ("FREE".equals(plan.code())) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Free plan does not require checkout");
        }
        Map<String, Object> session = paymentProvider.createSandboxCheckout(
                req.provider(), claims.userId(), plan.code(), plan.monthlyPriceInr()
        );
        store.appendAudit(claims.userId(), "CHECKOUT_INIT", "SANDBOX", "Plan=" + plan.code(), clientIp(httpReq));
        return session;
    }

    @PostMapping("/billing/cancel")
    public Map<String, Object> cancelSubscription(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth,
            ServerHttpRequest httpReq
    ) {
        JwtClaims claims = authService.requireUser(auth);
        UserSubscription existing = store.getOrCreateFreeSubscription(claims.userId());
        UserSubscription cancelled = new UserSubscription(
                existing.id(), claims.userId(), "FREE", "CANCELLED",
                existing.provider(), existing.providerSubId(), null, null, Instant.now(), Instant.now()
        );
        store.saveSubscription(cancelled);
        store.appendAudit(claims.userId(), "SUBSCRIPTION_CANCEL", "SUCCESS", "Reverted to FREE", clientIp(httpReq));
        return Map.of("cancelled", true, "subscription", cancelled);
    }

    @GetMapping("/billing/history")
    public Map<String, Object> paymentHistory(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        JwtClaims claims = authService.requireUser(auth);
        return Map.of("payments", store.listPaymentsForUser(claims.userId()));
    }

    @PostMapping("/billing/webhooks/{provider}")
    public Map<String, Object> handleWebhook(
            @PathVariable String provider,
            @RequestHeader(value = "X-Webhook-Signature", required = false) String signature,
            @RequestHeader(value = "X-Webhook-Event-Id", required = false) String eventId,
            @RequestBody String rawPayload,
            ServerHttpRequest httpReq
    ) {
        if (!paymentProvider.verifyWebhook(provider, rawPayload, signature)) {
            store.appendAudit(null, "BILLING_WEBHOOK", "REJECTED", "Invalid signature for " + provider, clientIp(httpReq));
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid webhook signature");
        }
        String dedupId = (eventId != null && !eventId.isBlank()) ? eventId.trim() : UUID.randomUUID().toString();
        PaymentEvent event = new PaymentEvent(
                UUID.randomUUID().toString(), null, provider.toLowerCase(), dedupId, null, 0, "INR", "VERIFIED", Instant.now()
        );
        boolean isNew = store.recordPaymentEventIfNew(event);
        if (!isNew) {
            return Map.of("accepted", true, "duplicate_ignored", true, "event_id", dedupId);
        }
        store.appendAudit(null, "BILLING_WEBHOOK", "SUCCESS", "Verified event " + dedupId, clientIp(httpReq));
        return Map.of("accepted", true, "duplicate_ignored", false, "event_id", dedupId);
    }

    // --- Admin Analytics (Real Records Only, Strictly ADMIN Role) ---

    @GetMapping("/admin/analytics")
    public Mono<Map<String, Object>> adminAnalytics(
            @RequestHeader(value = HttpHeaders.AUTHORIZATION, required = false) String auth
    ) {
        authService.requireAdmin(auth);
        List<UserAccount> users = store.listUsers();
        List<UserSubscription> subs = store.listSubscriptions();

        Map<String, Long> planDistribution = new LinkedHashMap<>();
        long payingUsers = 0;
        long mrrInr = 0;
        long cancelledCount = 0;

        for (UserSubscription sub : subs) {
            planDistribution.merge(sub.planCode(), 1L, Long::sum);
            if ("CANCELLED".equals(sub.status())) {
                cancelledCount++;
            } else if ("ACTIVE".equals(sub.status()) && !"FREE".equals(sub.planCode())) {
                payingUsers++;
                mrrInr += store.getPlan(sub.planCode()).map(PlanDefinition::monthlyPriceInr).orElse(0);
            }
        }

        final long finalPaying = payingUsers;
        final long finalMrr = mrrInr;
        final long finalCancelled = cancelledCount;

        Mono<Object> feedHealthMono = aiEngineClient.getRealtimeStatus()
                .<Object>map(n -> n)
                .onErrorReturn(Map.of("status", "UNAVAILABLE"));
        Mono<Object> researchStatusMono = aiEngineClient.getAgentStatus()
                .<Object>map(n -> Map.of(
                        "running", n.path("running").asBoolean(false),
                        "job_status", n.path("job_status").asText("UNKNOWN"),
                        "validated_count", n.path("memory_summary").path("validated_count").asInt(0)
                ))
                .onErrorReturn(Map.of("status", "UNAVAILABLE"));

        return Mono.zip(feedHealthMono, researchStatusMono).map(tuple -> {
            Map<String, Object> out = new LinkedHashMap<>();
            out.put("data_source", "live_records_only");
            out.put("total_registered_users", users.size());
            out.put("active_users", users.stream().filter(UserAccount::active).count());
            out.put("organization_count", store.countOrganizations());
            out.put("paying_users", finalPaying);
            out.put("mrr_inr", finalMrr);
            out.put("cancelled_subscriptions", finalCancelled);
            out.put("plan_distribution", planDistribution);
            out.put("total_api_requests", store.getTotalApiRequests());
            out.put("total_error_responses", store.getTotalErrorResponses());
            out.put("total_ai_queries", store.getTotalAiQueries());
            out.put("data_feed_health", tuple.getT1());
            out.put("research_status", tuple.getT2());
            out.put("recent_audit_logs", store.listRecentAudits(25));
            return out;
        });
    }

    private String clientIp(ServerHttpRequest req) {
        return req.getRemoteAddress() != null
                ? req.getRemoteAddress().getAddress().getHostAddress()
                : "unknown";
    }
}
