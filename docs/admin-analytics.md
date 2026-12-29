# QUANT AI — Admin Analytics (`GET /api/v1/admin/analytics`)

## Access Control
Strictly restricted to authenticated users with role **`ADMIN`** (`403 Forbidden` for `USER`, `401 Unauthorized` when unauthenticated). Assign an admin email via `QUANT_ADMIN_EMAIL` env var before registration — zero hardcoded passwords exist.

## Metrics Returned (100% Real Application Records)
- `total_registered_users`
- `active_users`
- `paying_users` (active non-FREE subscriptions only)
- `mrr_inr` (sum of `monthlyPriceInr` across active paid subscriptions — `0` when none!)
- `cancelled_subscriptions`
- `plan_distribution`
- `total_api_requests`
- `total_ai_queries`
- `recent_audit_logs`

Zero fake users, synthetic subscriptions, or fabricated revenue are ever seeded.
