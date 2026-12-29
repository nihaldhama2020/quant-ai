# QUANT AI — Subscription System & Entitlements

## Proposed Plans (Not Verified Market Prices — Sandbox Only)
| Plan | Price (INR/mo) | Watchlist Limit | AI Queries / Day | Strategy Compare | Backtest | Walk-Forward | API Access |
|---|---:|---:|---:|:---:|:---:|:---:|:---:|
| `FREE` | ₹0 | 3 | 10 | No | No | No | No |
| `STARTER` | ₹199 | 10 | 50 | No | No | No | No |
| `PRO` | ₹499 | 25 | 250 | Yes | Yes | No | No |
| `EXPERT` | ₹999 | 50 | 1,000 | Yes | Yes | Yes | No |
| `BUSINESS` | Custom | 50 | 5,000 | Yes | Yes | Yes | Yes |

## Server-Side Enforcement (`EntitlementService.java`)
- Never trusts frontend-supplied plan codes or status flags.
- Enforces limits server-side (e.g., 4th watchlist coin on `FREE` returns `402 Payment Required`).
- Supports `ACTIVE`, `TRIALING`, `PAST_DUE`, `CANCELLED`, and `EXPIRED` states. Cancelling reverts safely to `FREE`.
