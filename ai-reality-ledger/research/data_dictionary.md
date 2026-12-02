# Research data dictionary

| Dataset | Unit and key | Important fields |
|---|---|---|
| `documents.json` | Archived source association by `id` | Ticker, source organization, original URL, publication day, excerpt body, page, chunk positions and checksum |
| `announcements.*` | Eligible announcement by `id` | Initiative, ticker, sector, five-point category, mean DQI and PII, elapsed 3/6/12-month cohorts, claim IDs |
| `claims.*` | Atomic candidate by `id` | Document, date, archive offsets, quote, type, modality, metric, period, currency, unit, comparator and normalized quantities |
| `scores.*` | Assessment by claim `id` | A–F values on 0–4 scale, 0–100 DQI and PII, criteria and missing flags |
| `evidence.*` | Candidate passage per claim and `id` | Evidence document, date, similarity, excerpt, page, metric/scope/quantity checks and result |
| `lifecycles.*` | Claim and cutoff | Source-reported initial state, dated progress links, terminal state at archived cutoff |
| `event_cars.*` | Company announcement by `id` | Publication day, assigned session, benchmark model, CAR windows, event-day volume ratio, overlap and corporate-action flags |
| `event_returns.*` | Event ID and relative trading day | Actual stock and benchmark returns, fitted expected return, AR, cumulative AR from day −10 and volume ratio |
| `event_aar.*` | Cross-event daily aggregation | Trading day, average abnormal return, cumulative average abnormal return, bootstrap interval and reference diagnostics |
| `benchmark_cases.*` | Method and curated query source | Relevant source, rank, dated cutoff, complete ranked IDs, case rationale |
| `exclusions.*` | Identified issue | Affected record, window or reason |
| `market_provenance.*` | Source file | Request URL, retrieval time, raw bytes, SHA-256 |
| `graph.json` | Node and edge IDs | Issuer, release, initiative, partner, claim, dated relationship and assessment |
| `summary.json` | Frozen snapshot | Cohorts, reference statistics, window sensitivity and benchmark results |

Returns are fractions. For example, `0.012` represents 1.2%. DQI, PII and rubric dimensions are unitless. A missing value marks a field unavailable or inapplicable. Nested structures appear as objects in JSON and JSON-encoded strings in flat exports. Domain labels and scores are provisional machine annotations. UI submissions are stored in the local SQLite database and remain outside these frozen exports.
