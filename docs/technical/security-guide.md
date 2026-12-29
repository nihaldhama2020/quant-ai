# Security Guide

## Implemented Controls
1. **Password Storage:** `PBKDF2WithHmacSHA256` (120,000 iterations, 16-byte random salt, constant-time verify).
2. **JWT & Refresh Lifecycle:** HS256 JWTs with unique UUID `jti` (prevents same-second replay/collision), 15-min access TTL, 7-day refresh TTL hashed with SHA-256 and rotated on every refresh.
3. **Brute-Force & Enumeration Defense:** 5-attempt / 15-min lockout (`429`), per-IP rate limiting (`30/min` auth, `240/min` general), identical generic response for `forgot-password` regardless of email existence.
4. **Tenant Isolation:** Watchlists, alerts, notifications, and orgs enforce ownership (`403`); paper portfolios forward server-derived `X-Quant-Portfolio: user:<jwtSub>` and ignore spoofed client headers.
5. **Webhooks & Payments:** Constant-time HMAC-SHA256 signature verification (`401` on mismatch) + `providerEventId` idempotency; live payments disabled.
6. **Headers:** `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`.
7. **AI Chat Safety:** Predefined read-only allowlisted tools only — zero shell, `eval`/`exec`, raw SQL, or filesystem access.

## Hardening Required Before Public Production
- Configure managed `QUANT_JWT_SECRET`, HTTPS/TLS termination, and `HttpOnly; Secure; SameSite=Strict` cookies.
- Wire PostgreSQL (`V1`–`V3`) and Redis for persistent multi-instance sessions and rate limits.
- Add automated dependency scanning (`pip-audit`, `npm audit`, OWASP Dependency-Check) and external penetration testing.
