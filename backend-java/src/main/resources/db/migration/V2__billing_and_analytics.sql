-- QUANT AI SaaS Control Plane — PostgreSQL Migration V2 (Subscriptions & Billing)
-- Stores provider references only; never card numbers or private gateway keys.

CREATE TABLE IF NOT EXISTS subscription_plans (
    code               VARCHAR(32)  PRIMARY KEY,
    display_name       VARCHAR(80)  NOT NULL,
    monthly_price_inr  INTEGER      NOT NULL,
    max_watchlist      INTEGER      NOT NULL,
    max_ai_queries_day INTEGER      NOT NULL,
    strategy_compare   BOOLEAN      NOT NULL DEFAULT FALSE,
    backtest_access    BOOLEAN      NOT NULL DEFAULT FALSE,
    walk_forward       BOOLEAN      NOT NULL DEFAULT FALSE,
    api_access         BOOLEAN      NOT NULL DEFAULT FALSE,
    custom_pricing     BOOLEAN      NOT NULL DEFAULT FALSE
);

INSERT INTO subscription_plans
    (code, display_name, monthly_price_inr, max_watchlist, max_ai_queries_day, strategy_compare, backtest_access, walk_forward, api_access, custom_pricing)
VALUES
    ('FREE',     'Free',         0,    3,   10,   FALSE, FALSE, FALSE, FALSE, FALSE),
    ('STARTER',  'Starter',      199,  10,  50,   FALSE, FALSE, FALSE, FALSE, FALSE),
    ('PRO',      'Pro',          499,  25,  250,  TRUE,  TRUE,  FALSE, FALSE, FALSE),
    ('EXPERT',   'Expert',       999,  50,  1000, TRUE,  TRUE,  TRUE,  FALSE, FALSE),
    ('BUSINESS', 'Business/API', 0,    50,  5000, TRUE,  TRUE,  TRUE,  TRUE,  TRUE)
ON CONFLICT (code) DO NOTHING;

CREATE TABLE IF NOT EXISTS user_subscriptions (
    id                 UUID PRIMARY KEY,
    user_id            UUID        NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    plan_code          VARCHAR(32) NOT NULL REFERENCES subscription_plans(code),
    status             VARCHAR(24) NOT NULL CHECK (status IN ('ACTIVE','TRIALING','PAST_DUE','CANCELLED','EXPIRED')),
    provider           VARCHAR(32),
    provider_sub_id    VARCHAR(128),
    trial_ends_at      TIMESTAMPTZ,
    current_period_end TIMESTAMPTZ,
    cancelled_at       TIMESTAMPTZ,
    updated_at         TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS payment_events (
    id                 UUID PRIMARY KEY,
    user_id            UUID REFERENCES users(id) ON DELETE SET NULL,
    provider           VARCHAR(32)  NOT NULL,
    provider_event_id  VARCHAR(128) NOT NULL UNIQUE,
    plan_code          VARCHAR(32),
    amount_inr         INTEGER      NOT NULL DEFAULT 0,
    currency           VARCHAR(10)  NOT NULL DEFAULT 'INR',
    status             VARCHAR(32)  NOT NULL,
    created_at         TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_payment_events_user ON payment_events(user_id, created_at DESC);
