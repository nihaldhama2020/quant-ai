# QUANT AI — Payment Integration (Sandbox-Ready Architecture)

## Current Status
**Live payments are NOT enabled.** No payment gateway credentials are stored or committed. When `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` (or Stripe equivalents) are unset, `POST /api/v1/billing/checkout` honestly responds with:
```json
{
  "mode": "sandbox_unconfigured",
  "live_payments_enabled": false,
  "configured": false
}
```

## Provider Abstraction (`PaymentProviderService.java`)
- Supports **Razorpay** (India) and **Stripe** (International) placeholders via env vars.
- **Webhook Verification:** `POST /api/v1/billing/webhooks/{provider}` validates `X-Webhook-Signature` via constant-time HMAC-SHA256 (`401` on invalid signature).
- **Idempotency:** Deduplicates events by `X-Webhook-Event-Id` in `payment_events` (`duplicate_ignored: true`).

## Missing External Credentials for Production
- `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`
- `STRIPE_SECRET_KEY`, `STRIPE_WEBHOOK_SECRET` (optional international provider)
- Legal/GST/tax setup before activating live charges.
