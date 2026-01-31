-- 🐕 Tracehound Normalized Positions Schema
--
-- This creates the TimescaleDB hypertable for storing historical position snapshots.
-- TimescaleDB enables efficient time-series queries for backtesting and analysis.
--
-- Prerequisites:
--   - PostgreSQL 14+
--   - TimescaleDB extension installed
--
-- To run this migration:
--   psql -d tracehound -f 001_positions_schema.sql

-- Enable TimescaleDB extension (if not already enabled)
CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;

-- =============================================================================
-- Normalized Positions Table
-- =============================================================================

-- Drop existing table if running migration again
DROP TABLE IF EXISTS normalized_positions CASCADE;

CREATE TABLE normalized_positions (
    -- Time column (required for TimescaleDB hypertable)
    time TIMESTAMPTZ NOT NULL,

    -- Position identification
    account TEXT NOT NULL,
    symbol TEXT NOT NULL,

    -- Position data
    side TEXT NOT NULL CHECK (side IN ('LONG', 'SHORT')),
    entry_price NUMERIC(20,8) NOT NULL CHECK (entry_price > 0),
    size NUMERIC(20,8) NOT NULL CHECK (size > 0),
    leverage NUMERIC(5,2) NOT NULL CHECK (leverage >= 1 AND leverage <= 100),

    -- Derived data
    unrealized_pnl NUMERIC(20,8),
    liquidation_price NUMERIC(20,8),
    margin NUMERIC(20,8),
    notional_value NUMERIC(20,8),

    -- Metadata
    created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Convert to TimescaleDB hypertable
-- Chunk interval of 1 day for efficient time-range queries
SELECT create_hypertable(
    'normalized_positions',
    'time',
    chunk_time_interval => INTERVAL '1 day'
);

-- =============================================================================
-- Indexes
-- =============================================================================

-- Primary query pattern: positions by account
CREATE INDEX idx_positions_account_time
    ON normalized_positions (account, time DESC);

-- Query pattern: positions by symbol
CREATE INDEX idx_positions_symbol_time
    ON normalized_positions (symbol, time DESC);

-- Query pattern: positions by account and symbol
CREATE INDEX idx_positions_account_symbol_time
    ON normalized_positions (account, symbol, time DESC);

-- Query pattern: large positions
CREATE INDEX idx_positions_size
    ON normalized_positions (size DESC)
    WHERE size > 10;  -- Partial index for efficiency

-- Query pattern: high leverage positions
CREATE INDEX idx_positions_leverage
    ON normalized_positions (leverage DESC)
    WHERE leverage >= 10;

-- =============================================================================
-- Compression Policy
-- =============================================================================

-- Enable compression on the hypertable
ALTER TABLE normalized_positions SET (
    timescaledb.compress,
    timescaledb.compress_segmentby = 'account,symbol',
    timescaledb.compress_orderby = 'time DESC'
);

-- Compress chunks older than 7 days
SELECT add_compression_policy('normalized_positions', INTERVAL '7 days');

-- =============================================================================
-- Retention Policy
-- =============================================================================

-- Keep data for 6 months (adjust based on requirements)
SELECT add_retention_policy('normalized_positions', INTERVAL '6 months');

-- =============================================================================
-- Account Aggregates Table (Materialized View)
-- =============================================================================

-- This materialized view provides pre-computed account statistics
-- Refreshed periodically for dashboard queries

CREATE MATERIALIZED VIEW account_aggregates AS
SELECT
    account,
    COUNT(DISTINCT symbol) as position_count,
    ARRAY_AGG(DISTINCT symbol) as active_symbols,
    SUM(size * entry_price) as total_position_value,
    SUM(unrealized_pnl) as total_unrealized_pnl,
    AVG(leverage) as avg_leverage,
    MAX(time) as last_activity
FROM normalized_positions
WHERE time > NOW() - INTERVAL '24 hours'
GROUP BY account;

-- Index for fast account lookups
CREATE UNIQUE INDEX idx_account_aggregates_account
    ON account_aggregates (account);

-- Refresh function (call periodically via cron or pg_cron)
CREATE OR REPLACE FUNCTION refresh_account_aggregates()
RETURNS void AS $$
BEGIN
    REFRESH MATERIALIZED VIEW CONCURRENTLY account_aggregates;
END;
$$ LANGUAGE plpgsql;

-- =============================================================================
-- Helper Functions
-- =============================================================================

-- Get latest position for an account/symbol pair
CREATE OR REPLACE FUNCTION get_latest_position(
    p_account TEXT,
    p_symbol TEXT
) RETURNS TABLE (
    time TIMESTAMPTZ,
    account TEXT,
    symbol TEXT,
    side TEXT,
    entry_price NUMERIC,
    size NUMERIC,
    leverage NUMERIC,
    unrealized_pnl NUMERIC,
    liquidation_price NUMERIC
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        np.time,
        np.account,
        np.symbol,
        np.side,
        np.entry_price,
        np.size,
        np.leverage,
        np.unrealized_pnl,
        np.liquidation_price
    FROM normalized_positions np
    WHERE np.account = LOWER(p_account)
      AND np.symbol = UPPER(p_symbol)
    ORDER BY np.time DESC
    LIMIT 1;
END;
$$ LANGUAGE plpgsql;

-- Get position history with downsampling for long time ranges
CREATE OR REPLACE FUNCTION get_position_history_downsampled(
    p_account TEXT,
    p_symbol TEXT,
    p_start_time TIMESTAMPTZ,
    p_end_time TIMESTAMPTZ,
    p_bucket_interval INTERVAL DEFAULT '1 hour'
) RETURNS TABLE (
    bucket TIMESTAMPTZ,
    avg_entry_price NUMERIC,
    avg_size NUMERIC,
    avg_leverage NUMERIC,
    max_pnl NUMERIC,
    min_pnl NUMERIC
) AS $$
BEGIN
    RETURN QUERY
    SELECT
        time_bucket(p_bucket_interval, np.time) as bucket,
        AVG(np.entry_price) as avg_entry_price,
        AVG(np.size) as avg_size,
        AVG(np.leverage) as avg_leverage,
        MAX(np.unrealized_pnl) as max_pnl,
        MIN(np.unrealized_pnl) as min_pnl
    FROM normalized_positions np
    WHERE np.account = LOWER(p_account)
      AND np.symbol = UPPER(p_symbol)
      AND np.time BETWEEN p_start_time AND p_end_time
    GROUP BY bucket
    ORDER BY bucket;
END;
$$ LANGUAGE plpgsql;

-- =============================================================================
-- Comments
-- =============================================================================

COMMENT ON TABLE normalized_positions IS
    '🐕 Normalized whale position snapshots (TimescaleDB hypertable)';

COMMENT ON COLUMN normalized_positions.account IS
    'Whale account address (lowercase hex)';

COMMENT ON COLUMN normalized_positions.symbol IS
    'Trading pair symbol (uppercase, e.g., ETH, BTC)';

COMMENT ON COLUMN normalized_positions.side IS
    'Position side: LONG (bullish) or SHORT (bearish)';

COMMENT ON COLUMN normalized_positions.entry_price IS
    'Volume-weighted average entry price';

COMMENT ON COLUMN normalized_positions.size IS
    'Position size in base currency';

COMMENT ON COLUMN normalized_positions.leverage IS
    'Position leverage multiplier (1-100x)';

COMMENT ON COLUMN normalized_positions.unrealized_pnl IS
    'Unrealized profit/loss in USD';

COMMENT ON COLUMN normalized_positions.liquidation_price IS
    'Estimated liquidation price based on leverage';

-- =============================================================================
-- Grants (adjust roles as needed)
-- =============================================================================

-- Read-only role for SDK queries
-- CREATE ROLE tracehound_reader;
-- GRANT SELECT ON normalized_positions TO tracehound_reader;
-- GRANT SELECT ON account_aggregates TO tracehound_reader;

-- Write role for normalizer service
-- CREATE ROLE tracehound_writer;
-- GRANT SELECT, INSERT ON normalized_positions TO tracehound_writer;
-- GRANT SELECT ON account_aggregates TO tracehound_writer;

-- =============================================================================
-- Done!
-- =============================================================================

SELECT 'Migration 001_positions_schema completed successfully! 🐕' as status;
