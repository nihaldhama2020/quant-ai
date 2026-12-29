# QUANT AI — SaaS Product Roadmap

## Completed SaaS Foundation Milestones
- **Simple/Advanced UX & Learn Academy:** Onboarding, Light/Dark themes, 5 primary nav items, plain-language translations.
- **Real-Time Market-Data Foundation:** Shared public Binance WS collector (`aiohttp`), in-memory bounded `MarketHub`, FastAPI `WS /ws/market`, Java SSE `/api/v1/realtime/stream`, React `useRealtimeMarket` hook with tab-visibility pause.
- **Multi-User SaaS Control Plane:** Auth (register/verify/login/refresh rotation/logout/lockout), RBAC (`USER`/`ADMIN`), tenant-isolated watchlists & paper portfolios (`X-Quant-Portfolio`), server-side entitlements, sandbox Razorpay/Stripe checkout & verified webhook handler, real-records admin analytics, security headers, rate limiting, and audit logs.
- **PostgreSQL Migration Scripts:** `V1__initial_saas_schema.sql` & `V2__billing_and_analytics.sql`.

## Next Production Milestones (Requires External Infra/Credentials)
1. Provision managed PostgreSQL + Redis and wire JDBC/Redis adapters behind `SaasStore`.
2. Configure `QUANT_JWT_SECRET`, SMTP provider for email verification/alerts, and Razorpay/Stripe sandbox keys.
3. Run legal/tax/compliance review before enabling live billing.
4. Collect ≥ 12 months of historical candles and continue walk-forward validation before promoting any strategy for paper-trading monitoring.
5. Set up cloud CDN, container orchestration, TLS termination, monitoring, and automated backup drills.
