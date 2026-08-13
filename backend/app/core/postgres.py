"""PostgreSQL client for the company semantic layer.

Everything here degrades gracefully: if PostgreSQL is unreachable or disabled,
callers get None / False and the app falls back to plain PDF-only RAG.
"""

from __future__ import annotations

import atexit
import logging

from psycopg_pool import ConnectionPool

from ..config import settings

# The pool logs a warning on every reconnect attempt; when Postgres simply isn't
# running that's expected (we degrade to PDF-only RAG), so keep it quiet.
logging.getLogger("psycopg.pool").setLevel(logging.ERROR)

_pool: ConnectionPool | None = None
_schema_ready = False


def get_pool() -> ConnectionPool | None:
    """Return a lazily-created connection pool, or None if disabled/unreachable."""
    global _pool
    if not settings.semantic_enabled:
        return None
    if _pool is None:
        try:
            # Short timeouts so a missing database never stalls a chat request.
            _pool = ConnectionPool(
                settings.postgres_uri,
                min_size=0,
                max_size=4,
                timeout=2.0,
                reconnect_timeout=5.0,
                num_workers=1,
                kwargs={"connect_timeout": 2},
                open=False,
            )
            _pool.open()
            atexit.register(close)
        except Exception:
            _pool = None
    return _pool


def close() -> None:
    """Close the pool (registered atexit so worker threads shut down cleanly)."""
    global _pool
    if _pool is not None:
        try:
            _pool.close()
        except Exception:
            pass
        _pool = None


def available() -> bool:
    """True only if the semantic layer is enabled AND Postgres is reachable."""
    pool = get_pool()
    if pool is None:
        return False
    try:
        with pool.connection(timeout=2.0) as conn:
            conn.execute("SELECT 1")
        return True
    except Exception:
        return False


# --------------------------------------------------------------------------- #
# Schema
# --------------------------------------------------------------------------- #
# JSONB keeps the flexible parts of the knowledge graph (plc details, aliases,
# attribute/KPI lists) while the relational columns carry the parts we filter on.
_SCHEMA = """
CREATE TABLE IF NOT EXISTS machines (
    code            TEXT PRIMARY KEY,
    name            TEXT NOT NULL DEFAULT '',
    plc             JSONB NOT NULL DEFAULT '{}'::jsonb,
    aliases         JSONB NOT NULL DEFAULT '[]'::jsonb,
    description     TEXT NOT NULL DEFAULT '',
    program_blocks  JSONB NOT NULL DEFAULT '[]'::jsonb,
    data_blocks     JSONB NOT NULL DEFAULT '[]'::jsonb
);

CREATE TABLE IF NOT EXISTS tags (
    machine_code  TEXT NOT NULL REFERENCES machines(code) ON DELETE CASCADE,
    name          TEXT NOT NULL,
    description   TEXT NOT NULL DEFAULT '',
    unit          TEXT NOT NULL DEFAULT '',
    address       TEXT NOT NULL DEFAULT '',
    data_type     TEXT NOT NULL DEFAULT '',
    raw_address   TEXT NOT NULL DEFAULT '',
    default_value TEXT NOT NULL DEFAULT '',
    kind          TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (machine_code, name)
);

CREATE TABLE IF NOT EXISTS alarms (
    machine_code      TEXT NOT NULL REFERENCES machines(code) ON DELETE CASCADE,
    number            TEXT NOT NULL,
    description       TEXT NOT NULL DEFAULT '',
    bit_address       TEXT NOT NULL DEFAULT '',
    severity          TEXT NOT NULL DEFAULT '',
    trigger_condition TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (machine_code, number)
);

CREATE TABLE IF NOT EXISTS parameters (
    machine_code TEXT NOT NULL REFERENCES machines(code) ON DELETE CASCADE,
    name         TEXT NOT NULL,
    category     TEXT NOT NULL DEFAULT '',
    description  TEXT NOT NULL DEFAULT '',
    attributes   JSONB NOT NULL DEFAULT '[]'::jsonb,
    kpis         JSONB NOT NULL DEFAULT '[]'::jsonb,
    PRIMARY KEY (machine_code, name)
);

CREATE INDEX IF NOT EXISTS tags_fts_idx ON tags
    USING GIN (to_tsvector('english', replace(name, '_', ' ') || ' ' || description));
CREATE INDEX IF NOT EXISTS alarms_fts_idx ON alarms
    USING GIN (to_tsvector('english', number || ' ' || description || ' ' || trigger_condition));
CREATE INDEX IF NOT EXISTS parameters_fts_idx ON parameters
    USING GIN (to_tsvector('english', replace(name, '_', ' ') || ' ' || description));
"""


def ensure_schema() -> None:
    """Create the semantic-layer tables/indexes once per process (best effort)."""
    global _schema_ready
    if _schema_ready:
        return
    pool = get_pool()
    if pool is None:
        return
    try:
        with pool.connection() as conn:
            conn.execute(_SCHEMA)
        _schema_ready = True
    except Exception:
        pass
