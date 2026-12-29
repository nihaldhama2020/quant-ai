# API Reference Index

Frontend calls **Java Gateway (`http://127.0.0.1:8080`) exclusively**.

## Java Gateway Endpoint Groups
| Group | Routes | Method(s) |
|---|---|---|
| Health | `/`, `/health`, `/actuator/health`, `/api/v1/health`, `/api/v1/updater/status` | `GET` |
| Realtime | `/api/v1/realtime/status`, `/api/v1/realtime/snapshot`, `/api/v1/realtime/stream` (SSE) | `GET` |
| Markets & Signals | `/api/v1/markets`, `/api/v1/market/{base}/{quote}`, `/api/v1/historical/{base}/{quote}`, `/api/v1/indicators/{base}/{quote}`, `/api/v1/signals/{base}/{quote}`, `/api/v1/signals/scan` | `GET` |
| Dashboard | `/api/v1/dashboard/summary` | `GET` |
| Paper Trading | `/api/v1/paper/{portfolio,positions,orders,trades,equity-curve,risk/status}` | `GET` |
| Paper Mutations | `/api/v1/paper/{orders,portfolio/reset,risk/reset-halt,orders/from-signal/{base}/{quote},positions/{base}/{quote}/close}` | `POST` |
| AI Agent | `/api/v1/agent/{status,analysis,history,strategies,strategies/compare,strategies/{id},monitoring,report}` | `GET` |
| AI Agent Actions | `/api/v1/agent/{chat,research/start,research/pause,research/resume,research/cancel}` | `POST` |
| Auth | `/api/v1/auth/{register,verify-email,login,refresh,logout,forgot-password,reset-password}` | `POST` |
| Profile / Account | `/api/v1/profile` (`GET`/`PUT`), `/api/v1/account` (`DELETE`) | `GET`/`PUT`/`DELETE` |
| Orgs / Alerts / Watchlists | `/api/v1/orgs`, `/api/v1/orgs/{orgId}`, `/api/v1/watchlists`, `/api/v1/alerts`, `/api/v1/notifications` | `GET`/`POST`/`DELETE` |
| Billing & Admin | `/api/v1/billing/{plans,subscription,history}` (`GET`), `/api/v1/billing/{checkout,cancel,webhooks/{provider}}` (`POST`), `/api/v1/admin/analytics` (`GET`) | `GET`/`POST` |

## Detailed Upstream & Payload Specs
- [`../java-gateway-api.md`](../java-gateway-api.md)
- [`../paper-trading-api.md`](../paper-trading-api.md)
- [`../phase5-api-reference.md`](../phase5-api-reference.md)
- Additional FastAPI endpoint added on ecosystem branch: `GET /agent/strategies/{strategy_id}/export` (reproducible research JSON with methodology, assumptions, and provenance).
