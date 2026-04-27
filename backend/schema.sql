-- Grocery AI Order Planner — PostgreSQL schema
-- Run: psql -U postgres -d grocery_planner -f schema.sql

CREATE EXTENSION IF NOT EXISTS pgcrypto;

CREATE TABLE IF NOT EXISTS users (
    id              SERIAL PRIMARY KEY,
    email           VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name       VARCHAR(255),
    phone           VARCHAR(20),
    created_at      TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS order_history (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    source          VARCHAR(50) NOT NULL,         -- amazon | blinkit | bigbasket | reliance
    order_date      DATE NOT NULL,
    raw_name        TEXT NOT NULL,
    quantity        NUMERIC(12, 3) DEFAULT 1,
    unit            VARCHAR(20),                  -- kg, g, l, ml, pcs
    price           NUMERIC(12, 2),
    raw_payload     JSONB,
    created_at      TIMESTAMP DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_order_history_user ON order_history(user_id);
CREATE INDEX IF NOT EXISTS idx_order_history_date ON order_history(order_date);

CREATE TABLE IF NOT EXISTS products (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    category        VARCHAR(100),
    base_unit       VARCHAR(20),
    created_at      TIMESTAMP DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_products_user ON products(user_id);

CREATE TABLE IF NOT EXISTS normalized_products (
    id                  SERIAL PRIMARY KEY,
    user_id             INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    product_id          INTEGER REFERENCES products(id) ON DELETE SET NULL,
    canonical_name      TEXT NOT NULL,
    aliases             JSONB DEFAULT '[]',
    avg_quantity        NUMERIC(12, 3),
    base_unit           VARCHAR(20),
    purchase_count      INTEGER DEFAULT 0,
    last_purchased_at   DATE,
    avg_interval_days   NUMERIC(8, 2),
    created_at          TIMESTAMP DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_norm_user ON normalized_products(user_id);

CREATE TABLE IF NOT EXISTS monthly_predictions (
    id                  SERIAL PRIMARY KEY,
    user_id             INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    month               DATE NOT NULL,            -- first day of the month
    canonical_name      TEXT NOT NULL,
    predicted_quantity  NUMERIC(12, 3) NOT NULL,
    base_unit           VARCHAR(20),
    confidence          NUMERIC(4, 3),
    reasoning           TEXT,
    created_at          TIMESTAMP DEFAULT NOW(),
    UNIQUE(user_id, month, canonical_name)
);

CREATE TABLE IF NOT EXISTS deals (
    id                  SERIAL PRIMARY KEY,
    user_id             INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    canonical_name      TEXT NOT NULL,
    platform            VARCHAR(50) NOT NULL,     -- amazon_fresh | blinkit | bigbasket
    matched_title       TEXT NOT NULL,
    pack_size_value     NUMERIC(12, 3),
    pack_size_unit      VARCHAR(20),
    price               NUMERIC(12, 2),
    mrp                 NUMERIC(12, 2),
    unit_price          NUMERIC(12, 4),           -- price per base unit (e.g. per kg / per L)
    product_url         TEXT,
    image_url           TEXT,
    match_score         NUMERIC(4, 3),
    is_best_price       BOOLEAN DEFAULT FALSE,
    fetched_at          TIMESTAMP DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_deals_user ON deals(user_id);
CREATE INDEX IF NOT EXISTS idx_deals_canonical ON deals(canonical_name);

CREATE TABLE IF NOT EXISTS message_logs (
    id              SERIAL PRIMARY KEY,
    user_id         INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    channel         VARCHAR(20) DEFAULT 'whatsapp',
    to_number       VARCHAR(20) NOT NULL,
    body            TEXT NOT NULL,
    twilio_sid      VARCHAR(64),
    status          VARCHAR(40),
    error_message   TEXT,
    sent_at         TIMESTAMP DEFAULT NOW()
);
CREATE INDEX IF NOT EXISTS idx_msg_user ON message_logs(user_id);
