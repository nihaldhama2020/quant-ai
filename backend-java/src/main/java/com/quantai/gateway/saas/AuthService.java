package com.quantai.gateway.saas;

import com.quantai.gateway.saas.SaasModels.AuthSession;
import com.quantai.gateway.saas.SaasModels.JwtClaims;
import com.quantai.gateway.saas.SaasModels.NotificationItem;
import com.quantai.gateway.saas.SaasModels.PasswordResetToken;
import com.quantai.gateway.saas.SaasModels.UserAccount;
import com.quantai.gateway.saas.SaasModels.UserProfile;
import java.time.Duration;
import java.time.Instant;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

/**
 * Multi-user authentication & session management service.
 * Enforces password hashing, email-verification tokens, account lockout after
 * repeated failed logins, refresh-token rotation, and audit logging.
 */
@Service
public class AuthService {

    private static final int MAX_FAILED_ATTEMPTS = 5;
    private static final Duration LOCKOUT_DURATION = Duration.ofMinutes(15);

    private final SaasStore store;
    private final SecurityCrypto crypto;
    private final long accessTtlSec;
    private final long refreshTtlSec;
    private final String bootstrapAdminEmail;

    public AuthService(
            SaasStore store,
            SecurityCrypto crypto,
            @Value("${QUANT_JWT_ACCESS_TTL_SECONDS:900}") long accessTtlSec,
            @Value("${QUANT_JWT_REFRESH_TTL_SECONDS:604800}") long refreshTtlSec,
            @Value("${QUANT_ADMIN_EMAIL:}") String bootstrapAdminEmail
    ) {
        this.store = store;
        this.crypto = crypto;
        this.accessTtlSec = accessTtlSec;
        this.refreshTtlSec = refreshTtlSec;
        this.bootstrapAdminEmail = bootstrapAdminEmail == null ? "" : bootstrapAdminEmail.trim().toLowerCase();
    }

    public Map<String, Object> register(String email, String password, String displayName, String ip) {
        String normEmail = email.trim().toLowerCase();
        if (store.findUserByEmail(normEmail).isPresent()) {
            store.appendAudit(null, "REGISTER", "DENIED", "Duplicate email", ip);
            throw new ResponseStatusException(HttpStatus.CONFLICT, "An account with this email already exists");
        }

        String userId = UUID.randomUUID().toString();
        String role = (!bootstrapAdminEmail.isEmpty() && bootstrapAdminEmail.equals(normEmail)) ? "ADMIN" : "USER";
        String verificationToken = crypto.randomToken();
        Instant now = Instant.now();

        UserAccount user = new UserAccount(
                userId, normEmail, crypto.hashPassword(password), displayName.trim(),
                role, false, verificationToken, 0, null, true, now, now
        );
        store.saveUser(user);
        store.saveProfile(new UserProfile(userId, "USDT", "UTC", "obsidian", "simple", false, true, true, now));
        store.getOrCreateFreeSubscription(userId);

        store.saveNotification(new NotificationItem(
                UUID.randomUUID().toString(), userId, "WELCOME",
                "Welcome to QUANT AI",
                "Your private paper-trading account is ready (500 USDT virtual capital, zero real money).",
                false, now
        ));
        store.appendAudit(userId, "REGISTER", "SUCCESS", "Account created (role=" + role + ")", ip);

        return issueTokensPayload(user, verificationToken);
    }

    public Map<String, Object> verifyEmail(String email, String token, String ip) {
        UserAccount user = store.findUserByEmail(email)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Account not found"));
        if (user.emailVerified()) {
            return Map.of("verified", true, "message", "Email already verified");
        }
        if (user.verificationToken() == null || !user.verificationToken().equals(token)) {
            store.appendAudit(user.id(), "VERIFY_EMAIL", "DENIED", "Invalid verification token", ip);
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid verification token");
        }
        store.saveUser(user.withVerified());
        store.appendAudit(user.id(), "VERIFY_EMAIL", "SUCCESS", "Email verified", ip);
        return Map.of("verified", true, "message", "Email verified successfully");
    }

    public Map<String, Object> login(String email, String password, String ip) {
        String normEmail = email.trim().toLowerCase();
        UserAccount user = store.findUserByEmail(normEmail).orElseThrow(() -> {
            store.appendAudit(null, "LOGIN", "DENIED", "Unknown email", ip);
            return new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid email or password");
        });

        if (user.lockedUntil() != null && user.lockedUntil().isAfter(Instant.now())) {
            store.appendAudit(user.id(), "LOGIN", "LOCKED", "Account temporarily locked", ip);
            throw new ResponseStatusException(HttpStatus.TOO_MANY_REQUESTS,
                    "Account temporarily locked after repeated failed attempts. Try again later.");
        }

        if (!crypto.verifyPassword(password, user.passwordHash())) {
            int nextAttempts = user.failedAttempts() + 1;
            Instant lock = nextAttempts >= MAX_FAILED_ATTEMPTS ? Instant.now().plus(LOCKOUT_DURATION) : null;
            store.saveUser(user.withFailedAttempts(nextAttempts, lock));
            store.appendAudit(user.id(), "LOGIN", "DENIED", "Wrong password (attempt " + nextAttempts + ")", ip);
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid email or password");
        }

        UserAccount cleared = user.withFailedAttempts(0, null);
        store.saveUser(cleared);
        store.appendAudit(cleared.id(), "LOGIN", "SUCCESS", "Login succeeded", ip);
        return issueTokensPayload(cleared, null);
    }

    public Map<String, Object> refresh(String refreshToken, String ip) {
        JwtClaims claims = crypto.verifyJwt(refreshToken)
                .filter(c -> "refresh".equals(c.tokenType()))
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Invalid or expired refresh token"));

        String hash = crypto.sha256Hex(refreshToken);
        AuthSession session = store.findSessionByTokenHash(hash)
                .filter(s -> !s.revoked() && s.expiresAt().isAfter(Instant.now()))
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Refresh session revoked or expired"));

        // Rotate refresh token immediately
        store.saveSession(session.revoke());
        UserAccount user = store.findUserById(claims.userId())
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Account no longer exists"));
        store.appendAudit(user.id(), "TOKEN_REFRESH", "SUCCESS", "Session rotated", ip);
        return issueTokensPayload(user, null);
    }

    public void logout(String userId, String ip) {
        store.revokeAllUserSessions(userId);
        store.appendAudit(userId, "LOGOUT", "SUCCESS", "All sessions revoked", ip);
    }

    /**
     * Anti-enumeration password reset request: always returns the same generic
     * confirmation message regardless of whether the email exists.
     */
    public Map<String, Object> requestPasswordReset(String email, String ip) {
        String normEmail = email.trim().toLowerCase();
        Optional<UserAccount> maybeUser = store.findUserByEmail(normEmail);
        if (maybeUser.isPresent()) {
            UserAccount user = maybeUser.get();
            String rawToken = crypto.randomToken();
            store.saveResetToken(new PasswordResetToken(
                    crypto.sha256Hex(rawToken),
                    user.id(),
                    Instant.now().plus(Duration.ofMinutes(30)),
                    false,
                    Instant.now()
            ));
            store.appendAudit(user.id(), "PASSWORD_RESET_REQUEST", "ACCEPTED", "Reset token generated", ip);
        } else {
            store.appendAudit(null, "PASSWORD_RESET_REQUEST", "NOOP", "Unknown email (anti-enumeration)", ip);
        }
        return Map.of(
                "accepted", true,
                "message", "If an account exists for that email, password reset instructions have been prepared."
        );
    }

    /**
     * Confirm password reset with one-time hashed token; revokes all active sessions.
     */
    public Map<String, Object> confirmPasswordReset(String email, String rawToken, String newPassword, String ip) {
        String normEmail = email.trim().toLowerCase();
        UserAccount user = store.findUserByEmail(normEmail)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid or expired reset token"));
        String hash = crypto.sha256Hex(rawToken);
        PasswordResetToken record = store.findResetToken(hash)
                .filter(t -> !t.used() && t.userId().equals(user.id()) && t.expiresAt().isAfter(Instant.now()))
                .orElseThrow(() -> {
                    store.appendAudit(user.id(), "PASSWORD_RESET_CONFIRM", "DENIED", "Invalid or expired token", ip);
                    return new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid or expired reset token");
                });
        store.saveResetToken(record.markUsed());
        store.saveUser(user.withPasswordHash(crypto.hashPassword(newPassword)));
        store.revokeAllUserSessions(user.id());
        store.appendAudit(user.id(), "PASSWORD_RESET_CONFIRM", "SUCCESS", "Password updated; sessions revoked", ip);
        return Map.of("reset", true, "message", "Password updated successfully. Please sign in again.");
    }

    public Optional<JwtClaims> parseAccessToken(String authHeader) {
        if (authHeader == null || !authHeader.startsWith("Bearer ")) {
            return Optional.empty();
        }
        String token = authHeader.substring(7).trim();
        return crypto.verifyJwt(token).filter(c -> "access".equals(c.tokenType()));
    }

    public JwtClaims requireUser(String authHeader) {
        return parseAccessToken(authHeader)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Authentication required"));
    }

    public JwtClaims requireAdmin(String authHeader) {
        JwtClaims claims = requireUser(authHeader);
        if (!"ADMIN".equals(claims.role())) {
            throw new ResponseStatusException(HttpStatus.FORBIDDEN, "Admin access required");
        }
        return claims;
    }

    /** Derives isolated Python portfolio identifier strictly from verified server JWT. */
    public String resolveTenantPortfolioHeader(String authHeader) {
        return parseAccessToken(authHeader)
                .map(c -> "user:" + c.userId())
                .orElse("default");
    }

    private Map<String, Object> issueTokensPayload(UserAccount user, String devVerificationToken) {
        String accessToken = crypto.issueJwt(user.id(), user.email(), user.role(), "access", accessTtlSec);
        String refreshToken = crypto.issueJwt(user.id(), user.email(), user.role(), "refresh", refreshTtlSec);

        AuthSession session = new AuthSession(
                UUID.randomUUID().toString(),
                user.id(),
                crypto.sha256Hex(refreshToken),
                Instant.now().plusSeconds(refreshTtlSec),
                false,
                Instant.now()
        );
        store.saveSession(session);

        Map<String, Object> userSummary = Map.of(
                "id", user.id(),
                "email", user.email(),
                "display_name", user.displayName(),
                "role", user.role(),
                "email_verified", user.emailVerified()
        );
        if (devVerificationToken != null) {
            return Map.of(
                    "access_token", accessToken,
                    "refresh_token", refreshToken,
                    "token_type", "Bearer",
                    "expires_in", accessTtlSec,
                    "user", userSummary,
                    "verification_pending", true,
                    "dev_verification_note", "Email provider not configured; use verify-email endpoint in sandbox testing.",
                    "dev_verification_token", devVerificationToken
            );
        }
        return Map.of(
                "access_token", accessToken,
                "refresh_token", refreshToken,
                "token_type", "Bearer",
                "expires_in", accessTtlSec,
                "user", userSummary
        );
    }
}
