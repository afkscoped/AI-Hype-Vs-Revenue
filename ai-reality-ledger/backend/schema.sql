PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS annotation (
    id TEXT PRIMARY KEY,
    snapshot TEXT NOT NULL,
    claim_id TEXT NOT NULL,
    reviewer TEXT NOT NULL,
    label TEXT NOT NULL CHECK(label IN ('accurate', 'needs_revision', 'insufficient_context')),
    note TEXT NOT NULL,
    submitted_at TEXT NOT NULL,
    provenance TEXT NOT NULL DEFAULT 'user_submitted_unadjudicated',
    UNIQUE(snapshot, claim_id, reviewer)
);
CREATE INDEX IF NOT EXISTS annotation_snapshot ON annotation(snapshot, submitted_at);
