# QUANT AI — User Authentication & Tenant Isolation

## Password & Token Security (`SecurityCrypto.java`)
- **Password Hashing:** `PBKDF2WithHmacSHA256`, 120,000 iterations, random 16-byte per-user salt, constant-time `MessageDigest.isEqual` verification.
- **Tokens:** HMAC-SHA256 signed JWT access tokens (`15 min` default) and refresh tokens (`7 days` default). Refresh tokens are stored as SHA-256 hashes and **rotated on every refresh**.
- **Account Lockout:** 5 consecutive failed logins trigger a 15-minute lockout (`429 Too Many Requests`).
- **Ephemeral vs Production Secret:** If `QUANT_JWT_SECRET` (≥ 32 bytes) is unset locally, an ephemeral random secret is generated per boot. Production MUST set `QUANT_JWT_SECRET`.

## Endpoints
- `POST /api/v1/auth/register` — Creates user, profile, FREE subscription, welcome notification, and verification token (`409` on duplicate email).
- `POST /api/v1/auth/verify-email` — Verifies account token.
- `POST /api/v1/auth/login` — Verifies password, enforces lockout, issues token pair.
- `POST /api/v1/auth/refresh` — Rotates refresh token and issues new pair.
- `POST /api/v1/auth/logout` — Revokes all user sessions.
- `GET/PUT /api/v1/profile` & `DELETE /api/v1/account` — Profile preferences & cascade deletion.

## Tenant Isolation
- Every watchlist and notification endpoint verifies `item.userId.equals(authenticatedUserId)` (`403` on mismatch).
- Python paper-trading endpoints isolate portfolios via `X-Quant-Portfolio: user:<id>` validated by strict regex `^(default|user:[a-zA-Z0-9_-]{4,64})$`.
