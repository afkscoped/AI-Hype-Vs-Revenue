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

CREATE TABLE IF NOT EXISTS companies (
    ticker TEXT PRIMARY KEY,
    company_name TEXT NOT NULL,
    sector TEXT NOT NULL,
    exchange TEXT NOT NULL DEFAULT 'NSE',
    role_type TEXT NOT NULL DEFAULT 'provider_or_adopter',
    metadata_json TEXT NOT NULL DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    snapshot TEXT NOT NULL,
    ticker TEXT NOT NULL REFERENCES companies(ticker),
    title TEXT NOT NULL,
    initiative TEXT NOT NULL,
    publication_date TEXT NOT NULL,
    published_at TEXT,
    source_org TEXT NOT NULL,
    source_type TEXT NOT NULL,
    url TEXT NOT NULL,
    role TEXT NOT NULL,
    relevance_class TEXT NOT NULL DEFAULT 'material_ai_announcement',
    sha256 TEXT NOT NULL,
    provenance TEXT NOT NULL,
    body TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_documents_ticker_date ON documents(ticker, publication_date);

CREATE TABLE IF NOT EXISTS document_chunks (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    chunk_index INTEGER NOT NULL,
    start_offset INTEGER NOT NULL,
    end_offset INTEGER NOT NULL,
    page INTEGER,
    text TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS announcements (
    id TEXT PRIMARY KEY REFERENCES documents(id) ON DELETE CASCADE,
    snapshot TEXT NOT NULL,
    ticker TEXT NOT NULL REFERENCES companies(ticker),
    publication_date TEXT NOT NULL,
    category INTEGER NOT NULL,
    dqi REAL NOT NULL,
    pii REAL NOT NULL,
    relevance_class TEXT NOT NULL,
    confound_review TEXT NOT NULL DEFAULT 'unreviewed'
);

CREATE TABLE IF NOT EXISTS claims (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    ticker TEXT NOT NULL REFERENCES companies(ticker),
    initiative TEXT NOT NULL,
    publication_date TEXT NOT NULL,
    claim_type TEXT NOT NULL,
    modality TEXT NOT NULL,
    binding_strength TEXT NOT NULL DEFAULT 'unspecified',
    metric TEXT,
    period TEXT,
    deadline TEXT,
    subject TEXT,
    action TEXT,
    object TEXT,
    quote TEXT NOT NULL,
    start_offset INTEGER NOT NULL,
    end_offset INTEGER NOT NULL,
    page INTEGER,
    category INTEGER NOT NULL,
    extraction_confidence TEXT NOT NULL,
    model_version TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_claims_doc ON claims(document_id);

CREATE TABLE IF NOT EXISTS disclosure_scores (
    claim_id TEXT PRIMARY KEY REFERENCES claims(id) ON DELETE CASCADE,
    financial_specificity INTEGER NOT NULL,
    implementation_maturity INTEGER NOT NULL,
    commercial_evidence INTEGER NOT NULL,
    commitment_clarity INTEGER NOT NULL,
    verifiability INTEGER NOT NULL,
    promotional_intensity INTEGER NOT NULL,
    dqi REAL NOT NULL,
    pii REAL NOT NULL,
    dqi_financial_commercial REAL NOT NULL DEFAULT 0,
    dqi_maturity_only REAL NOT NULL DEFAULT 0,
    missing_flags_json TEXT NOT NULL,
    explanations_json TEXT NOT NULL,
    provenance TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS evidence (
    id TEXT PRIMARY KEY,
    document_id TEXT NOT NULL REFERENCES documents(id) ON DELETE CASCADE,
    publication_date TEXT NOT NULL,
    ticker TEXT NOT NULL,
    quote TEXT NOT NULL,
    start_offset INTEGER NOT NULL,
    end_offset INTEGER NOT NULL,
    page INTEGER,
    url TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS claim_evidence_relationships (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
    evidence_id TEXT NOT NULL REFERENCES evidence(id) ON DELETE CASCADE,
    rank_score REAL NOT NULL,
    decision TEXT NOT NULL,
    stance TEXT NOT NULL DEFAULT 'insufficient_evidence',
    entity_check TEXT NOT NULL,
    initiative_check TEXT NOT NULL,
    metric_check TEXT NOT NULL,
    numerical_check TEXT NOT NULL,
    temporal_check TEXT NOT NULL,
    attribution_check TEXT NOT NULL,
    reason TEXT NOT NULL,
    UNIQUE(claim_id, evidence_id)
);

CREATE TABLE IF NOT EXISTS claim_state_transitions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    claim_id TEXT NOT NULL REFERENCES claims(id) ON DELETE CASCADE,
    transition_date TEXT NOT NULL,
    previous_state TEXT,
    new_state TEXT NOT NULL,
    source_id TEXT NOT NULL,
    reason TEXT NOT NULL,
    verification_method TEXT NOT NULL DEFAULT 'rule_temporal_verifier'
);

CREATE TABLE IF NOT EXISTS company_credibility_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot TEXT NOT NULL,
    ticker TEXT NOT NULL REFERENCES companies(ticker),
    as_of_date TEXT NOT NULL,
    assessable_claims INTEGER NOT NULL,
    progress_count INTEGER NOT NULL,
    contradiction_count INTEGER NOT NULL,
    revision_count INTEGER NOT NULL,
    shrunk_credibility_score REAL,
    status TEXT NOT NULL,
    UNIQUE(snapshot, ticker, as_of_date)
);

CREATE TABLE IF NOT EXISTS market_prices (
    ticker TEXT NOT NULL,
    trade_date TEXT NOT NULL,
    close_price REAL NOT NULL,
    prev_close REAL,
    volume REAL,
    PRIMARY KEY (ticker, trade_date)
);

CREATE TABLE IF NOT EXISTS benchmark_prices (
    benchmark_name TEXT NOT NULL,
    trade_date TEXT NOT NULL,
    close_price REAL NOT NULL,
    PRIMARY KEY (benchmark_name, trade_date)
);

CREATE TABLE IF NOT EXISTS event_study_results (
    announcement_id TEXT PRIMARY KEY REFERENCES announcements(id) ON DELETE CASCADE,
    ticker TEXT NOT NULL,
    event_date TEXT NOT NULL,
    timing TEXT NOT NULL,
    alpha REAL,
    beta REAL,
    estimation_n INTEGER,
    primary_car REAL,
    alternate_primary_car REAL,
    drift_car REAL,
    volume_ratio_day_zero REAL,
    overlap INTEGER NOT NULL DEFAULT 0,
    same_day_count INTEGER NOT NULL DEFAULT 1,
    clean_event INTEGER NOT NULL DEFAULT 0,
    windows_json TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS model_experiments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot TEXT NOT NULL,
    experiment_name TEXT NOT NULL,
    model_name TEXT NOT NULL,
    split_type TEXT NOT NULL,
    metrics_json TEXT NOT NULL,
    provenance TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS research_annotations (
    id TEXT PRIMARY KEY,
    snapshot TEXT NOT NULL,
    task_type TEXT NOT NULL,
    target_id TEXT NOT NULL,
    reviewer_id TEXT NOT NULL,
    label TEXT NOT NULL,
    note TEXT NOT NULL,
    provenance TEXT NOT NULL,
    submitted_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS knowledge_graph_nodes (
    id TEXT PRIMARY KEY,
    label TEXT NOT NULL,
    kind TEXT NOT NULL,
    node_date TEXT
);

CREATE TABLE IF NOT EXISTS knowledge_graph_edges (
    id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES knowledge_graph_nodes(id) ON DELETE CASCADE,
    target_id TEXT NOT NULL REFERENCES knowledge_graph_nodes(id) ON DELETE CASCADE,
    relation TEXT NOT NULL,
    edge_date TEXT
);

CREATE TABLE IF NOT EXISTS data_quality_issues (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    snapshot TEXT NOT NULL,
    record_id TEXT NOT NULL,
    issue_type TEXT NOT NULL,
    detail_json TEXT NOT NULL
);
