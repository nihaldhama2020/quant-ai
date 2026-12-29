# QUANT AI — Security Review & Controls

## Implemented Controls
- **Passwords:** PBKDF2WithHmacSHA256, 120,000 iterations, random 16-byte salt, constant-time compare.
- **Sessions:** HMAC-SHA256 JWT (15-min access, 7-day refresh rotated on use, SHA-256 hashed in store).
- **Brute-force protection:** 5-attempt lockout (15 min) + per-IP sliding-window rate limiter (`30/min` on `/api/v1/auth/*`, `240/min` general).
- **Security Headers (`SecurityHeadersFilter`):** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`.
- **Tenant Isolation:** Watchlists/notifications enforce `userId` ownership (`403` on mismatch); Python paper portfolios validate `X-Quant-Portfolio` via strict regex.
- **Billing Webhooks:** Constant-time HMAC-SHA256 verification + `providerEventId` idempotency.
- **Zero Private Keys / Zero Live Orders:** No exchange private API keys, no card numbers, no secrets committed. `.env.example` files contain placeholders only.
- **AI Chat Safety:** Read-only allowlisted tools only — zero shell, `eval`/`exec`, raw SQL, or filesystem access.
- **Audit Logging:** Auth events, profile updates, account deletion, checkouts, and webhook verifications recorded without logging secrets.

## Remaining Hardening Before Public Launch
- Enforce TLS termination (HTTPS) + HTTP-only secure cookies where applicable.
- Set strong `QUANT_JWT_SECRET` (≥ 32 random bytes) from a secret manager.
- Replace in-memory rate-limit/store adapters with Redis + PostgreSQL.
- Add independent penetration testing and legal/regulatory review before enabling live billing or real exchange integrations.
