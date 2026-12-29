-- QUANT AI Global SaaS Ecosystem — PostgreSQL Migration V3 (Additive)
-- Adds organisations, memberships, password reset tokens, price/volatility alert
-- rules, and international USD pricing hypotheses. Zero destructive changes.

ALTER TABLE subscription_plans
    ADD COLUMN IF NOT EXISTS monthly_price_usd INTEGER NOT NULL DEFAULT 0;

UPDATE subscription_plans SET monthly_price_usd = 0  WHERE code = 'FREE';
UPDATE subscription_plans SET monthly_price_usd = 5  WHERE code = 'STARTER';
UPDATE subscription_plans SET monthly_price_usd = 12 WHERE code = 'PRO';
UPDATE subscription_plans SET monthly_price_usd = 25 WHERE code = 'EXPERT';
UPDATE subscription_plans SET monthly_price_usd = 0  WHERE code = 'BUSINESS';

CREATE TABLE IF NOT EXISTS organizations (
    id         UUID PRIMARY KEY,
    name       VARCHAR(120) NOT NULL,
    owner_id   UUID         NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    plan_code  VARCHAR(32)  NOT NULL DEFAULT 'FREE' REFERENCES subscription_plans(code),
    region     VARCHAR(32)  NOT NULL DEFAULT 'IN',
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS organization_members (
    org_id    UUID        NOT NULL REFERENCES organizations(id) ON DELETE CASCADE,
    user_id   UUID        NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role      VARCHAR(24) NOT NULL DEFAULT 'MEMBER' CHECK (role IN ('OWNER', 'ADMIN', 'MEMBER')),
    joined_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    PRIMARY KEY (org_id, user_id)
);

CREATE TABLE IF NOT EXISTS password_reset_tokens (
    token_hash VARCHAR(128) PRIMARY KEY,
    user_id    UUID         NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    expires_at TIMESTAMPTZ  NOT NULL,
    used       BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_pwd_reset_user ON password_reset_tokens(user_id);

CREATE TABLE IF NOT EXISTS price_alert_rules (
    id            UUID PRIMARY KEY,
    user_id       UUID           NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    symbol        VARCHAR(24)    NOT NULL,
    condition     VARCHAR(24)    NOT NULL CHECK (condition IN ('ABOVE', 'BELOW', 'MOVE_PCT_24H')),
    target_value  NUMERIC(20, 6) NOT NULL CHECK (target_value > 0),
    active        BOOLEAN        NOT NULL DEFAULT TRUE,
    last_fired_at TIMESTAMPTZ,
    created_at    TIMESTAMPTZ    NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_user_alert_rule UNIQUE (user_id, symbol, condition, target_value)
);
CREATE INDEX IF NOT EXISTS ix_alert_rules_user ON price_alert_rules(user_id);

-- Retention policy metadata table (documents planned pruning windows)
CREATE TABLE IF NOT EXISTS data_retention_policies (
    table_name     VARCHAR(64) PRIMARY KEY,
    retention_days INTEGER     NOT NULL,
    notes          TEXT
);

INSERT INTO data_retention_policies (table_name, retention_days, notes) VALUES
    ('audit_logs',             365, 'Security and compliance audit trail'),
    ('password_reset_tokens',  7,   'Expired/used reset tokens pruned weekly'),
    ('notifications',          90,  'In-app alerts retained 90 days'),
    ('auth_sessions',          30,  'Revoked/expired sessions pruned monthly')
ON CONFLICT (table_name) DO NOTHING;
