# Execution checklist

Updated **2 December 2026** (`pilot-v6`). Checked items are genuinely implemented and verified by code, outputs, or tests in this repository. Items requiring external human annotators, paid/restricted exchange feeds, or live GPU checkpoints remain unchecked.

## Phase 0 — Project initialisation

- [x] Inspect the supplied PPT and PDF completely.
- [x] Inspect existing repository files.
- [x] Check available tools, runtime, CPU/GPU and credentials.
- [x] Check external data-access capabilities.
- [x] Establish the repository structure.
- [x] Create configuration files.
- [x] Create dependency files.
- [x] Create environment-variable template.
- [x] Define research objectives.
- [x] Define hypotheses.
- [x] Define research protocol.
- [x] Initialise progress and issue logs.

## Phase 1 — Literature verification

- [x] Verify supplied paper references (DOI metadata resolved; full-text gaps logged).
- [x] Search related AI-washing literature.
- [x] Search financial NLP literature.
- [x] Search temporal verification literature.
- [x] Search event-study methodology literature.
- [x] Construct literature comparison matrix.
- [x] Identify actual methodological overlap.
- [x] Formulate a defensible candidate research gap.
- [x] Generate verified bibliography.
- [x] Record inaccessible full texts.

## Phase 2 — Pilot data acquisition

- [x] Define candidate company universe (13 NSE issuers across IT, Telecom, Diversified, Banking).
- [x] Identify permitted public data sources.
- [x] Collect real corporate AI announcements (32 announcements).
- [x] Collect official follow-up documents (plus annual report & earnings context).
- [x] Collect real historical stock data (refreshed through 2026-12-01).
- [x] Collect benchmark data (NIFTY 50 refreshed through 2026-12-01).
- [ ] Verify publication timestamps (date-only precision; intraday exchange timestamps require paid feed).
- [x] Validate document provenance.
- [x] Deduplicate announcements (exact + near-duplicate 5-gram Jaccard detector).
- [x] Produce pilot dataset summary.
- [x] Evaluate whether meaningful follow-up evidence exists.
- [x] Record data-access limitations.

## Phase 3 — Data infrastructure

- [x] Implement database schema (18-table SQLite schema populated in `ledger.sqlite3`).
- [x] Implement document ingestion (PDF, HTML, TXT, CSV, JSON, DOCX).
- [x] Implement PDF and HTML extraction.
- [x] Implement text preprocessing.
- [x] Implement chunking.
- [x] Implement company resolution (`COMPANY_ALIASES` & ticker normalization).
- [x] Implement provenance tracking.
- [x] Implement duplicate detection.
- [x] Implement data-quality checks.
- [x] Implement caching and resumability.

## Phase 4 — AIML pipeline

- [x] Implement relevance detection (5-class relevance classifier).
- [x] Implement atomic claim extraction (53 claims with SAO, modality, binding strength, normalized deadlines).
- [x] Implement financial entity extraction.
- [x] Implement numerical extraction.
- [x] Implement temporal expression extraction.
- [x] Implement claim categorisation.
- [x] Implement original taxonomy baseline.
- [x] Implement disclosure quality dimensions (plus 3 alternative DQI formulations).
- [x] Implement promotional intensity assessment.
- [x] Implement structured explanations.
- [x] Generate initial claim dataset.
- [x] Generate annotation-review queue.

## Phase 5 — Temporal verification

- [x] Implement BM25 retrieval.
- [x] Implement dense embedding retrieval (CPU-compatible TruncatedSVD LSA semantic embeddings).
- [x] Implement metadata filtering.
- [x] Implement as-of-date filtering.
- [x] Implement entity matching.
- [x] Implement initiative matching.
- [x] Implement hybrid ranking (plus Reciprocal Rank Fusion).
- [x] Implement evidence reranking (cross-feature lexical/metric/modality reranker).
- [x] Implement structured verification & 8-class stance taxonomy.
- [x] Implement numerical consistency checks.
- [x] Implement financial metric checks.
- [x] Implement attribution checks.
- [x] Implement uncertainty handling (abstention guard).
- [x] Generate commitment lifecycle histories (with fulfilment ratio & deadline states).
- [x] Generate evidence-linked knowledge graph (issuers, documents, initiatives, partners, claims, metrics, periods, market events).

## Phase 6 — Financial methodology

- [x] Implement trading calendar alignment.
- [x] Verify market data.
- [x] Implement return calculation.
- [x] Implement market model.
- [x] Implement abnormal returns.
- [x] Implement CAR.
- [x] Implement AAR and CAAR (including daily `event_aar` export).
- [x] Implement volume analysis (relative volume & standardized log-volume).
- [x] Implement event-overlap detection.
- [x] Implement confounding-event flags (corporate actions & earnings context; systematic news screening remains open).
- [x] Implement primary statistical tests (t, BMP, Kolari–Pynnönen, Corrado rank, Holm, sign, Wilcoxon, Welch, Mann–Whitney).
- [x] Implement regression specifications (Models 1–5 OLS with HC3 SEs & VIFs, exploratory/underpowered gated).
- [x] Implement appropriate robustness checks (next-session, `[-120,-11]`, `-30` placebo, winsorized, leave-one-out).
- [x] Export actual financial results.

## Phase 7 — Experiments and evaluation

- [x] Freeze evaluation protocol.
- [x] Construct labelled or provisionally labelled datasets.
- [x] Create leakage-resistant splits (`GroupKFold` by issuer & chronological split).
- [x] Implement rule-based baselines.
- [x] Implement TF-IDF + LogisticRegression supervised baseline.
- [ ] Implement financial encoder baseline (FinBERT checkpoint not downloaded in offline CPU runtime).
- [ ] Implement zero-shot LLM baseline (no external LLM API key configured).
- [x] Implement standard dense RAG baseline (LSA semantic RAG).
- [x] Evaluate proposed methodology.
- [x] Perform ablation studies (9-variant ablation table).
- [x] Evaluate numerical challenge cases (8 isolated synthetic challenge cases).
- [x] Evaluate temporal challenge cases.
- [x] Record unsuccessful experiments.
- [x] Generate error analysis.
- [x] Evaluate statistical power and limitations.

## Phase 8 — Full-stack platform

- [x] Build application shell (with light/dark theme toggle).
- [x] Build responsive navigation.
- [x] Build research overview.
- [x] Build announcement explorer.
- [x] Build document analyser (with relevance class & 6 file formats).
- [x] Build disclosure quality laboratory.
- [x] Build commitment lifecycle explorer.
- [x] Build verification laboratory (live ranker & component ablation toggles).
- [x] Build knowledge graph (search & dated filtering).
- [x] Build event-study laboratory (window selector & CSV export).
- [x] Build hype versus reality observatory (with Reality Gap & Historical Credibility).
- [x] Build benchmark laboratory (retrieval, ablations, supervised splits, challenge cases).
- [x] Build econometrics laboratory (BMP/KP/Corrado/Holm, subgroup tests, nested HC3 regressions).
- [x] Build annotation studio.
- [x] Build publication hub.
- [x] Connect all pages to backend APIs.
- [x] Implement data exports.
- [x] Implement informative empty states.
- [x] Test all critical user flows.

## Phase 9 — Dataset expansion

- [x] Expand company coverage (13 issuers).
- [x] Acquire additional announcements (32 announcements).
- [x] Acquire additional follow-up evidence (10 progress-linked claims).
- [x] Process newly acquired documents.
- [x] Validate event eligibility.
- [x] Rerun empirical analysis.
- [x] Record final achieved sample sizes.
- [x] Freeze final research dataset snapshot (`pilot-v6`).

## Phase 10 — Research deliverables

- [x] Generate descriptive statistics.
- [x] Generate publication-quality figures (11 SVG/PNG/PDF figure sets).
- [x] Generate regression tables.
- [x] Generate methodology documentation.
- [x] Generate dataset documentation.
- [x] Generate experiment documentation.
- [x] Generate research manuscript draft (`paper.md`, `limitations.md`, `reviewer_questions.md`, Overleaf `main.tex`).
- [x] Generate verified references.
- [x] Generate limitations section.
- [x] Generate reproducibility package.
- [x] Generate architecture documentation.
- [x] Generate installation guide.
- [x] Generate presentation-ready research summary.

## Phase 11 — Final verification

- [x] Run automated tests (`test_research.py` + `test_api.py`).
- [x] Resolve critical backend errors.
- [x] Resolve critical frontend errors.
- [x] Verify source quotations & newly fetched official URLs.
- [x] Check financial arithmetic.
- [x] Check temporal leakage.
- [x] Check model evaluation validity.
- [x] Check real versus synthetic data separation.
- [x] Check manuscript against actual result files.
- [x] Check bibliography.
- [x] Build production frontend (`tsc --noEmit` + `next build`).
- [x] Verify local deployment instructions.
- [x] Produce final research status report.
