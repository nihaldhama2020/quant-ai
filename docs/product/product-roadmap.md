# Product Roadmap

## Completed Locally
- Phases 1–5: Safeguards, Paper-Trading Core, Java 21 Gateway, React Dashboard, AI Research Agent (`30` experiments).
- UX Redesign: Simple/Advanced Mode, Light/Dark themes, Onboarding, Learn Academy.
- SaaS Foundation: Opt-in real-time WS+SSE, Auth + `jti` JWT + password reset, tenant isolation, orgs, alerts CRUD, INR/USD sandbox billing, PostgreSQL `V1`–`V3` SQL, reproducible JSON export.

## Upcoming Technical Milestones
1. Wire PostgreSQL (`V1`–`V3`) and Redis behind `SaasStore` and rate limiting.
2. Add SMTP delivery for email verification, password reset, and alert notifications.
3. Build the background live price/volatility alert evaluator.
4. Expand historical candles from ~90 days to ≥ 12–24 months.
5. Re-run bounded walk-forward strategy research across longer history.
6. Complete legal/compliance review, merchant onboarding, TLS, pen-testing, and staged cloud rollout.
