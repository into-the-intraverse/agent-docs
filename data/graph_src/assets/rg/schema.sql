-- Research graph schema (SQLite). Domain-neutral store for iterative research.
-- Applied idempotently by `python3 rg.py init`. All statements use IF NOT EXISTS so
-- re-running init never destroys data.
--
-- Pragmas: journal_mode is persisted in the database file; foreign_keys, busy_timeout
-- and synchronous are per-connection and are also set by rg.py on every connection.

PRAGMA journal_mode = WAL;
PRAGMA synchronous = NORMAL;
PRAGMA foreign_keys = ON;
PRAGMA busy_timeout = 5000;

-- ---------------------------------------------------------------------------
-- nodes: one row per idea/result. `type` and `status` are open vocabularies.
--   type:   hypothesis | finding | dead_end | question | artifact | note
--   status: open | confirmed | refuted | inconclusive | abandoned | deleted (soft-delete)
--   id = "rg_" + first 12 hex chars of content_hash
--   content_hash = sha256 of the normalized type+title+body (dedup key)
--   tags     = JSON array of strings
--   metadata = arbitrary JSON object (extensibility without migrations)
--   created_at / updated_at = epoch milliseconds
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS nodes (
    id           TEXT PRIMARY KEY,
    type         TEXT NOT NULL,
    title        TEXT NOT NULL,
    body         TEXT,
    outcome      TEXT,
    status       TEXT NOT NULL DEFAULT 'open',
    confidence   REAL,
    tags         TEXT,
    metadata     TEXT,
    content_hash TEXT NOT NULL,
    created_at   INTEGER NOT NULL,
    updated_at   INTEGER NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_nodes_content_hash ON nodes(content_hash);
CREATE INDEX IF NOT EXISTS idx_nodes_type        ON nodes(type);
CREATE INDEX IF NOT EXISTS idx_nodes_status      ON nodes(status);
CREATE INDEX IF NOT EXISTS idx_nodes_updated_at  ON nodes(updated_at);

-- ---------------------------------------------------------------------------
-- edges: directed, typed links between nodes. `kind` is an open vocabulary:
--   derived_from | contradicts | supports | refines | duplicate_of |
--   blocks | depends_on | related_to | answers
-- No CHECK constraint on kind so callers may introduce new relation types.
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS edges (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    source     TEXT NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    target     TEXT NOT NULL REFERENCES nodes(id) ON DELETE CASCADE,
    kind       TEXT NOT NULL,
    note       TEXT,
    metadata   TEXT,
    created_at INTEGER NOT NULL
);

-- One edge per (source, target, kind): add-edge is idempotent.
CREATE UNIQUE INDEX IF NOT EXISTS idx_edges_unique  ON edges(source, target, kind);
-- Composite indexes cover left-prefix traversal in both directions; no narrow
-- single-column indexes are needed.
CREATE INDEX IF NOT EXISTS idx_edges_source ON edges(source, kind);
CREATE INDEX IF NOT EXISTS idx_edges_target ON edges(target, kind);

-- ---------------------------------------------------------------------------
-- meta: key/value store for schema_version and bookkeeping (future migrations).
-- ---------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS meta (
    key   TEXT PRIMARY KEY,
    value TEXT
);

-- ---------------------------------------------------------------------------
-- Full-text index over node text. A stored (UNINDEXED) node_id column maps FTS
-- rows back to nodes; triggers keep it synchronized with the nodes table.
-- ---------------------------------------------------------------------------
CREATE VIRTUAL TABLE IF NOT EXISTS nodes_fts USING fts5(
    node_id UNINDEXED,
    title,
    body,
    outcome,
    tokenize = 'unicode61'
);

CREATE TRIGGER IF NOT EXISTS nodes_fts_ai AFTER INSERT ON nodes BEGIN
    INSERT INTO nodes_fts(node_id, title, body, outcome)
    VALUES (new.id, new.title, COALESCE(new.body, ''), COALESCE(new.outcome, ''));
END;

CREATE TRIGGER IF NOT EXISTS nodes_fts_ad AFTER DELETE ON nodes BEGIN
    DELETE FROM nodes_fts WHERE node_id = old.id;
END;

CREATE TRIGGER IF NOT EXISTS nodes_fts_au AFTER UPDATE ON nodes BEGIN
    DELETE FROM nodes_fts WHERE node_id = old.id;
    INSERT INTO nodes_fts(node_id, title, body, outcome)
    VALUES (new.id, new.title, COALESCE(new.body, ''), COALESCE(new.outcome, ''));
END;
