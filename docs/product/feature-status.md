# Feature Status Matrix

| Capability | Status | Evidence / Notes |
|---|---|---|
| Simple / Advanced Mode & Light/Dark Themes | Implemented and locally verified | `AppContext.jsx`, `theme.css`, `redesign.css`, Vitest |
| 5-Step Onboarding Tour | Implemented and locally verified | `OnboardingModal.jsx`, replayable in Settings |
| Public Binance REST Market Data & Candles | Implemented and locally verified | `main.py`, `43,210` rows in `quant_ai.db` |
| Real-Time Binance WS + Java SSE Relay | Implemented and locally verified (opt-in) | `realtime/`, `RealtimeController.java` (`QUANT_AI_ENABLE_REALTIME=false` default) |
| Paper Trading & Risk Guardrails | Implemented and locally verified | `paper_service.py`, `paper_risk.py`, `pytest` |
| JWT Tenant Portfolio Isolation | Implemented and locally verified | `PaperTradingController.java`, `EcosystemFeaturesTest.java` |
| AI Research Agent & Walk-Forward Engine | Implemented and locally verified | `ai_agent/`, `30` stored experiments, JSON export |
| Auth, Password Reset, Orgs, RBAC | Implemented (in-memory local store) | `SaasStore.java`, `SaasSecurityAndBillingTest.java` |
| Watchlists & Price Alerts | Partially implemented | CRUD + ownership verified; background live-alert evaluator pending |
| Subscriptions & Razorpay/Stripe Abstraction | Implemented (sandbox-only) | Live payments disabled; missing merchant credentials |
| PostgreSQL (`V1`–`V3`) & Redis | Planned runtime wiring | SQL migration files exist; not wired to `SaasStore` |
| SMTP Email Verification / Alerts | Planned | Requires external SMTP credentials |
| Public Deployment & Legal Approvals | Planned | Not deployed; no approvals obtained |
