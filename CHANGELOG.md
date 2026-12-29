# Changelog

All notable development milestones included in the initial public release of QUANT AI are summarized below.

## Initial Public Release — Ecosystem & Repository Preparation
- End-to-end server-derived `X-Quant-Portfolio` JWT tenant forwarding across all `/api/v1/paper/*` endpoints.
- Fixed same-second JWT replay/collision bug by adding unique `jti` UUID claims in `SecurityCrypto`.
- Added anti-enumeration password reset (`forgot-password` / `reset-password`), organisations, price alert rules, dual INR/USD pricing hypotheses, `V3` PostgreSQL migration, reproducible strategy JSON export, and Academy progress tracking.
- Prepared root `README.md`, GitHub community files, issue/PR templates, and `docs/{architecture,technical,product,research}/` documentation.

## SaaS Foundation Milestone
- Added opt-in shared Binance public WebSocket collector (`aiohttp`), bounded `MarketHub`, FastAPI `WS /ws/market`, and Java SSE `/api/v1/realtime/stream`.
- Added SaaS control-plane auth, RBAC, watchlists, notifications, sandbox Razorpay/Stripe abstraction, webhook verification, security headers, rate limiting, `V1`–`V2` PostgreSQL migrations, and multi-tenant paper portfolio scoping.

## UX Redesign Milestone
- Added persistent Simple Mode (default) / Advanced Mode, Light & Dark themes, 5-step Onboarding tour, 5-item primary navigation, plain-language translation layer, and Learn Academy.

## Phase 5 — AI Research Agent
- Added modular CPU-first `ai_agent/` package (10 strategy families, 30 stored experiments, regime detection, walk-forward validation, risk acceptance gate, deterministic chat tools), Java `/api/v1/agent/*` proxy, and React `/ai-agent` page.

## Phase 4 — React Dashboard
- Completed 9-route React + Vite trading dashboard (`Dashboard`, `Markets`, `Signals`, `Paper Trading`, `Positions`, `Orders`, `Trade History`, `Risk`, `Settings`).

## Phase 3 — Java 21 Spring Boot Gateway
- Built Spring WebFlux gateway, `WebClient` proxy, symbol path encoder, centralized error mapping, paper-trading proxy, and parallel `Mono.zip` dashboard orchestration.

## Phase 2 — Paper-Trading Core
- Added simulated spot LONG-only portfolio, risk guardrails, fee/slippage accounting, FastAPI paper endpoints, gap backfill, and disabled-by-default market updater.

## Phase 1 — Safeguards & Baseline
- Initialized baseline preserving all 12 historical CSV files, fixed DB-backed completed-candle timing, and added offline pytest checks.
