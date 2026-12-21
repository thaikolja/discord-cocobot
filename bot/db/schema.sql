-- bot/db/schema.sql - SQLite schema of cocobot
--
-- WHAT THIS FILE DOES:
--   Defines the database tables. core/database.py runs this file automatically on every startup.
--
-- WHAT YOU MUST / CAN DO HERE:
--   - MUST: Use CREATE TABLE IF NOT EXISTS (and CREATE INDEX IF NOT EXISTS) so existing data is kept.
--   - CAN:  Add your own tables and indexes below.
--   - CAN:  Add columns to existing tables with care: CREATE TABLE IF NOT EXISTS does not change existing tables.
--
-- AVAILABLE VARIABLES / EXPORTS:
--   Table greetings        - /hello greeting counter (from the cocobot template)
--   Table cache_entries    - TTL cache for API responses (replaces Redis / SQLAlchemy cache of v3.9.0)
--   Table visa_reminders   - users who already got the "mention your nationality" reminder in #visa
--   Table warning_entries  - moderator warnings (/warn, /unwarn), three active warnings = kick
--   Table rate_limits      - kept from v3.9.0 for compatibility (not used by any command)

-- Table for stored greetings (from the starter template, used by /hello)
CREATE TABLE IF NOT EXISTS greetings (
    -- Unique ID that counts up automatically
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    -- Discord ID of the user
    user_id    INTEGER NOT NULL,
    -- Name of the user at the time of the greeting
    username   TEXT    NOT NULL,
    -- Time of the greeting (UTC)
    created_at TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Index so queries by user are faster
CREATE INDEX IF NOT EXISTS idx_greetings_user_id ON greetings (user_id);

-- Cache for API responses (weather, time, exchange rates, pollution), 10 minutes by default
CREATE TABLE IF NOT EXISTS cache_entries (
    -- The cache key, e.g. "weather:bangkok:metric"
    cache_key  TEXT PRIMARY KEY,
    -- The cached value (usually JSON text)
    value      TEXT NOT NULL,
    -- Unix timestamp (seconds) when the entry expires
    expires_at REAL NOT NULL,
    -- When the entry was written (UTC)
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Users who were already reminded to mention their nationality in the #visa channel
CREATE TABLE IF NOT EXISTS visa_reminders (
    -- Unique ID that counts up automatically
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    -- Discord ID of the reminded user (as text, like in v3.9.0)
    user_discord_id  TEXT NOT NULL UNIQUE,
    -- When the reminder was sent (UTC)
    reminded_at      TEXT NOT NULL DEFAULT (datetime('now')),
    -- When the row was created (UTC)
    created_at       TEXT NOT NULL DEFAULT (datetime('now'))
);

-- Moderator warnings
CREATE TABLE IF NOT EXISTS warning_entries (
    -- Unique ID that counts up automatically
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    -- Server ID (as text)
    guild_id        TEXT    NOT NULL,
    -- Warned user ID (as text)
    user_id         TEXT    NOT NULL,
    -- Display name of the warned user
    username        TEXT    NOT NULL,
    -- ID of the moderator who warned
    moderator_id    TEXT    NOT NULL,
    -- Display name of the moderator
    moderator_name  TEXT    NOT NULL,
    -- Reason for the warning
    reason          TEXT,
    -- Number of this warning in the active cycle (1-3)
    warning_number  INTEGER NOT NULL,
    -- 1 if this warning triggered a kick
    triggered_kick  INTEGER NOT NULL DEFAULT 0,
    -- 1 while the warning counts, 0 after it was cleared or the user was kicked
    is_active       INTEGER NOT NULL DEFAULT 1,
    -- When the warning was issued (UTC)
    created_at      TEXT    NOT NULL DEFAULT (datetime('now'))
);

-- Index for looking up a member's active warnings
CREATE INDEX IF NOT EXISTS idx_warning_entries_guild_user ON warning_entries (guild_id, user_id, is_active);

-- Rate limit tracking table from v3.9.0 (kept so old databases stay compatible)
CREATE TABLE IF NOT EXISTS rate_limits (
    -- Unique ID that counts up automatically
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    -- User ID, IP or guild ID
    identifier     TEXT    NOT NULL,
    -- The resource being limited
    resource       TEXT    NOT NULL,
    -- Number of requests
    requests_count INTEGER DEFAULT 1,
    -- When the limit resets
    reset_at       TEXT    NOT NULL,
    -- When the row was created
    created_at     TEXT    DEFAULT (datetime('now')),
    -- When the row was last updated
    updated_at     TEXT    DEFAULT (datetime('now'))
);

-- Index for rate limit lookups
CREATE INDEX IF NOT EXISTS idx_rate_limits_identifier ON rate_limits (identifier);
