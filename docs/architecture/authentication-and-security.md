# Authentication, Authorization & Tenant Isolation

```mermaid
sequenceDiagram
    participant C as Client
    participant GW as Java Gateway (AuthService)
    participant S as SaasStore
    participant PY as FastAPI paper_router
    C->>GW: POST /api/v1/auth/login (email, password)
    GW->>S: Lookup user & verify PBKDF2-HMAC-SHA256
    alt 5 consecutive failures
        GW-->>C: 429 Locked (15 minutes)
    else Valid credentials
        GW->>S: Save SHA-256 hash of refresh token
        GW-->>C: Access JWT (15m, jti) + Refresh JWT (7d, jti)
    end
    C->>GW: GET /api/v1/paper/portfolio (Authorization: Bearer <access>)
    GW->>GW: Verify HS256 sig & exp -> derive "user:<subId>"
    GW->>PY: Forward X-Quant-Portfolio: user:<subId>
    PY->>PY: Regex-validate ^(default|user:[a-zA-Z0-9_-]{4,64})$
```

## Implemented Controls
- **Passwords:** `PBKDF2WithHmacSHA256` (120,000 iterations, random 16-byte salt, constant-time verify).
- **Unique JWT `jti`:** Every token includes a random UUID `jti` so same-second refresh rotation never collides with a revoked token hash.
- **Password Reset:** `forgot-password` returns identical output for known/unknown emails (anti-enumeration); `reset-password` requires a one-time SHA-256-hashed token and revokes all active sessions.
- **Ownership Enforcement:** Watchlists, alerts, notifications, and organisations enforce `userId`/membership checks (`403` on mismatch).
- **Role-Based Access:** `/api/v1/admin/analytics` requires `ADMIN` (`403` for `USER`).
- **Spoofing Prevention:** Client-supplied `X-Quant-Portfolio` headers are ignored by `PaperTradingController`.

## Target Production Hardening
- Move browser refresh tokens to `HttpOnly; Secure; SameSite=Strict` cookies over HTTPS.
- Persist sessions/lockouts in PostgreSQL/Redis with managed `QUANT_JWT_SECRET`.
