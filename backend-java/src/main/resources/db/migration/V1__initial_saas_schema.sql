-- QUANT AI SaaS Control Plane — PostgreSQL Migration V1
-- Separate from Python's quantitative SQLite database (quant_ai.db).
-- Zero plaintext passwords, API keys, or payment card numbers.

CREATE TABLE IF NOT EXISTS users (
    id              UUID PRIMARY KEY,
    email           VARCHAR(255) NOT NULL UNIQUE,
    password_hash   VARCHAR(512) NOT NULL,
    display_name    VARCHAR(120) NOT NULL,
    role            VARCHAR(32)  NOT NULL DEFAULT 'USER' CHECK (role IN ('USER', 'ADMIN')),
    email_verified  BOOLEAN      NOT NULL DEFAULT FALSE,
    verification_token VARCHAR(128),
    failed_attempts INTEGER      NOT NULL DEFAULT 0,
    locked_until    TIMESTAMPTZ,
    active          BOOLEAN      NOT NULL DEFAULT TRUE,
    created_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW(),
    updated_at      TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS user_profiles (
    user_id               UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    preferred_currency    VARCHAR(10) NOT NULL DEFAULT 'USDT',
    timezone              VARCHAR(64) NOT NULL DEFAULT 'UTC',
    theme                 VARCHAR(20) NOT NULL DEFAULT 'obsidian',
    experience_mode       VARCHAR(20) NOT NULL DEFAULT 'simple',
    email_notifications   BOOLEAN     NOT NULL DEFAULT FALSE,
    price_alerts_enabled  BOOLEAN     NOT NULL DEFAULT TRUE,
    risk_alerts_enabled   BOOLEAN     NOT NULL DEFAULT TRUE,
    updated_at            TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS auth_sessions (
    id                 UUID PRIMARY KEY,
    user_id            UUID         NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    refresh_token_hash VARCHAR(128) NOT NULL UNIQUE,
    expires_at         TIMESTAMPTZ  NOT NULL,
    revoked            BOOLEAN      NOT NULL DEFAULT FALSE,
    user_agent         VARCHAR(255),
    created_at         TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_auth_sessions_user ON auth_sessions(user_id);

CREATE TABLE IF NOT EXISTS user_watchlists (
    id         UUID PRIMARY KEY,
    user_id    UUID        NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    symbol     VARCHAR(24) NOT NULL,
    notes      TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    CONSTRAINT uq_user_watchlist_symbol UNIQUE (user_id, symbol)
);
CREATE INDEX IF NOT EXISTS ix_watchlists_user ON user_watchlists(user_id);

CREATE TABLE IF NOT EXISTS saved_research (
    id          UUID PRIMARY KEY,
    user_id     UUID         NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    strategy_id INTEGER      NOT NULL,
    label       VARCHAR(160) NOT NULL,
    notes       TEXT,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_saved_research_user ON saved_research(user_id);

CREATE TABLE IF NOT EXISTS notifications (
    id         UUID PRIMARY KEY,
    user_id    UUID         NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    category   VARCHAR(32)  NOT NULL,
    title      VARCHAR(160) NOT NULL,
    message    TEXT         NOT NULL,
    read       BOOLEAN      NOT NULL DEFAULT FALSE,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_notifications_user_created ON notifications(user_id, created_at DESC);

CREATE TABLE IF NOT EXISTS audit_logs (
    id          UUID PRIMARY KEY,
    user_id     UUID,
    action      VARCHAR(64) NOT NULL,
    outcome     VARCHAR(24) NOT NULL,
    detail      TEXT,
    ip_address  VARCHAR(64),
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS ix_audit_logs_created ON audit_logs(created_at DESC);
