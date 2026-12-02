

# Dataset inventory and implementation audit

**Audited 29 November 2026 · Code commit `2bb80f5` · Research snapshot `pilot-v2`**

The audit records the baseline pilot. Read `IMPLEMENTATION_DELTA_2026-12-01.md` for the guarded verification, current snapshot, dashboard and data-refresh changes made on 1 December 2026.

AI Reality Ledger works end to end as a local pilot. The original plan also calls for a substantially larger research system. This audit covers all 41 plan sections, all 13 requested views, all eight hypotheses, all 25 proposed figures, and each item of the original execution checklist. Each status describes the implementation at the audited commit.

**Verified** means the requested scope is present and supported by code, outputs, or a direct check. **Partial** means a working subset or documented design remains short of the requested scope. **Missing** means the requested implementation or output is absent. **Unverified** means the audit could not establish that a specific claim or runtime works. **Optional** identifies a plan item explicitly made conditional or optional.

## Datasets used

### Empirical inputs and research references

| Dataset | Coverage in the retained input | How it was used |
|---|---|---|
| Official corporate disclosure excerpts | 24 attributed records, 36 archived excerpts, 23 distinct public URLs and 12 listed issuers. The records comprise 22 announcement events, one Airtel annual-report follow-up and one TCS earnings context record. | Main extraction, scoring and retrieval corpus. Some later announcements also serve as evidence. One NVIDIA release supplies separately attributed records for TCS and Tata Communications. The corpus spans 23 May 2023 to 1 April 2026. [Source register](data/exports/pilot-v2/document_provenance.csv) |
| TejHQ NSE equity OHLCV | 12 ticker files and 12,134 rows. Eleven series have 1,030 rows each from 3 October 2022 to 27 November 2026. LTIM has 804 rows from 5 December 2022 to 26 February 2026. | Daily close, previous close and volume feed the market model, data checks and volume ratios. The analysis uses unadjusted close-to-close price returns. [Market source register](data/exports/pilot-v2/market_provenance.csv) |
| TejHQ corporate actions | 12 ticker responses, with 495 historical action records of which 414 are labelled NSE. 109 NSE records fall inside the requested acquisition interval. The LTIM response contains zero records. | NSE action flags help detect discontinuities. The loader currently labels the LTIM feed available because a file exists. [Market source register](data/exports/pilot-v2/market_provenance.csv) |
| NIFTY 50 daily index, NSE data compiled by ChartMine | One CSV with 6,690 rows from 3 January 2000 to 27 November 2026. The equity acquisition interval contains 1,030 index rows. | Index close is the sole benchmark for all frozen market-model estimates. [ChartMine source and attribution](https://chartmine.ai/open-data/) |
| Curated retrieval probes | Seven hand-selected query and expected-source pairs. | Four retrieval variants use the same seven probes. This yields 28 case-by-variant rows and four performance summaries. The expected links share the corpus curation process. [Probe definitions](data/annotations/retrieval_cases.json) |
| Supplied PowerPoint and literature PDF | One event-study presentation and one six-page reading guide covering ten papers. | Background, research design, taxonomy and bibliography. The PowerPoint’s numerical worked example appears as an isolated test fixture. |
| Literature metadata | 22 DOI records in the source log and 25 entries in the comparison matrix. | Literature review and bibliography. Method and finding verification varies with full-text access. [Source log](research/source_verification_log.csv) · [Matrix](research/literature_matrix.csv) |
| Synthetic test inputs | The worked example, fabricated extraction and evidence prompts, temporary price examples and temporary API review entries. | Test execution only. The audit’s adverse cases ran in memory. The sealed empirical corpus contains zero synthetic records. [Research tests](tests/test_research.py) · [API tests](tests/test_api.py) |

**Issuer tickers used** are BHARTIARTL, COFORGE, HCLTECH, INFY, LTIM, MPHASIS, PERSISTENT, RELIANCE, TATACOMM, TCS, TECHM and WIPRO. The market manifest lists 25 data files used in the frozen financial run. The extra downloaded `HDFCBANK.ohlcv.json` is outside the study and outside that manifest. Raw market files are held in the local ignored cache. [Market source register](data/exports/pilot-v2/market_provenance.csv)

The original plan also proposed alternative market and sector indices, size or float data, possible daily factors, press/social attention feeds, broader corporate filings and independently annotated NLP datasets. Those inputs are absent from the pilot. There are **zero** persisted human reviews, zero independently annotated examples and zero independently verified fulfillments.

### Derived research datasets

| Dataset | Size | Contents |
|---|---:|---|
| [Documents](data/exports/pilot-v2/documents.json) and [document provenance](data/exports/pilot-v2/document_provenance.csv) | 24 each | Source metadata, normalized excerpts and source pointers |
| [Announcements](data/exports/pilot-v2/announcements.csv) | 22 | Event IDs, categories, issuer details, scores and follow-up cohort eligibility |
| [Claims](data/exports/pilot-v2/claims.csv) | 34 | Extracted types, modalities, quantities, source quotes and character offsets |
| [Disclosure scores](data/exports/pilot-v2/scores.csv) | 34 | Six rubric values, DQI, PII, explanations and missing fields |
| [Evidence candidates](data/exports/pilot-v2/evidence.csv) | 31 | Nine progress pairs, three related-activity pairs and 19 insufficient-evidence pairs, all provisional |
| [Claim lifecycles](data/exports/pilot-v2/lifecycles.csv) | 34 | Seven claims with a progress signal and 27 with insufficient follow-up in the archive |
| [Graph](data/exports/pilot-v2/graph.json) | 92 nodes, 121 edges | 12 issuers, 24 documents, 18 initiatives, four partners and 34 claims |
| [Financial events](data/exports/pilot-v2/financial_events.json) and [event CARs](data/exports/pilot-v2/event_cars.csv) | 22 each | Event-day mapping, fitted market model, CAR windows, alternative timing, volume and flags |
| [Daily event returns](data/exports/pilot-v2/event_returns.csv) | 902 | Relative days, stock and index returns, fitted returns, abnormal returns and relative volume. One daily abnormal return and 18 cumulative path values are missing. |
| [Retrieval runs](data/exports/pilot-v2/benchmark_cases.csv) and [metrics](data/exports/pilot-v2/benchmark_results.csv) | 28 runs, four summaries | Target ranks, ranks across ranking variants and comparable metrics on the seven probes |
| [Market provenance](data/exports/pilot-v2/market_provenance.csv) and [exclusions](data/exports/pilot-v2/exclusions.csv) | 25 source rows, one exclusion row | Input hashes and retrieval times. The one issue concerns incomplete longer windows for the Persistent SASVA event. |
| [Summary](data/exports/pilot-v2/summary.json) | One snapshot | Cross-event distributions, balanced CAAR path, grouped and sensitivity summaries and benchmark results |

## Fresh verification and defects

- **Reproducibility.** All 45 listed output hashes and all 25 manifest-linked raw market hashes matched. A fresh build of the research snapshot reproduced 43 files byte for byte. The two differences were the outputs that carry the newly assigned snapshot name. [Frozen manifest](data/exports/pilot-v2/manifest.json)
- **Source and temporal checks.** The audit checked the wording of all 36 archived snippets against issuer or named counterparty publications, using official alternate versions where needed and allowing formatting differences. All 34 claim spans and 31 candidate-evidence spans matched their archived bodies. The audit confirmed issuer and date bounds in both retrieval modes for all 34 claims. These checks establish text traceability and calendar-date bounds. Intraday publication times and comprehensive market-news screening remain unverified. Only two of the 36 archive snippets carry a page number. [Document register](data/exports/pilot-v2/document_provenance.csv) · [NVIDIA release PDF](https://nvidianews.nvidia.com/_gallery/download_pdf/64fb2d103d6332d5c7ad597b/) · [HCLTech AI Force release](https://www.hcltech.com/en-us/press-releases/hcltech-launches-ai-force-accelerate-time-value-software-development-and-engineering) · [Airtel annual report section](https://www.airtel.in/airtel-annual-report-2024-25/pdf/22_Airtel_IAR_2024-25_Intellectual%20Capital.pdf)
- **Application verification.** Re-ran 19 passing Python tests, a production frontend build and TypeScript checks. Opened all 13 app views against localhost and exercised search, source detail, evidence cutoff switching, the graph and document analysis with source highlighting. The CSV export was available in the UI and the export route passed its API test. Text extraction returned content from all six pages of the supplied PDF. Compose configuration passed. Docker runtime was unverified because the Docker Desktop engine was unavailable.
- **Verification false positives.** In a fictional same-issuer follow-up, a negated launch was tagged as completed and as documented progress. A signed non-binding memorandum was tagged as contractually agreed and as documented progress. These failures affect how a user should interpret the seven recorded progress signals. The probes do not establish that any particular pilot signal is false. [Modality rules](backend/nlp.py) · [Verification decision](backend/verification.py)
- **Financial language limitations.** Bookings and total contract value resolve to the same metric. An upper-bound amount was tagged exact and a negative monetary amount lost its negative sign. The checks also leave reporting-period alignment to review. Use the source language for financial comparability. [Quantity and metric rules](backend/nlp.py) · [Consistency checks](backend/verification.py)
- **Rubric limitations.** Commitment clarity and verifiability use the same implemented inputs and values across all 34 claims. All 22 event-level PII values were zero. The promotion hypothesis therefore has no variation in this snapshot. [Rubric code](backend/nlp.py) · [Score export](data/exports/pilot-v2/scores.csv)
- **Market limitations.** All 22 event records use date-only timing and have unreviewed confounds. The strict clean sample has zero events. The aggregate path is the mean of cumulative returns and no separate aggregate AAR series is exported. The benchmark name comes from configuration, while the loader always reads `nifty50.csv`. Changing the name alone cannot run an alternative benchmark. [Market code](backend/finance.py) · [Financial results](data/exports/pilot-v2/summary.json)

## Original plan crosswalk

| Plan section | Requirement | Status | Audit findings |
|---:|---|---|---|
| 1 | Role and overarching instructions | Partial | Implemented a reproducible pilot with source and result controls. The plan’s complete research-grade system and publication-ready validation exceed the audited scope. |
| 2 | Original project context | Verified | Both supplied files exist and are hashed. The original run records full inspection, including presentation notes. The taxonomy and worked calculation are traceable to the project foundations. The six-page PDF extraction was rechecked. |
| 3 | Proposed title, product name and tagline | Partial | The manuscript uses the proposed title and the app uses AI Reality Ledger. The exact suggested tagline is absent from the main app. |
| 4 | Central research problem | Partial | Inspectable claims, announcements, scores, evidence and returns answer descriptive questions. Commercial fulfillment, causal market effects and verified separation of promotion from commercial reality remain open. |
| 5 | Research objectives | Partial | A real corpus, evidence interface, scoring and descriptive event study exist. Independent extraction benchmarks, nested models, verified long-run progress, richer graphs and publishable causal or inferential conclusions are absent. |
| 6 | Literature and academic grounding | Partial | All five named artifacts exist and DOI metadata was obtained for all ten supplied papers. The matrix contains 25 items and documents caveats. Full texts and empirical claims for several sources, including the Indian comparator, remain unverified. |
| 7 | Research hypotheses | Verified | H1 to H8, roles, sample gates and intended tests are written in the protocol. Execution of these tests is audited separately below. Commit history for this repository does not independently establish the timing of the earlier protocol freeze. |
| 8 | System architecture | Partial | The corpus and return pipelines join by event ID. APIs, UI, graphs and publication artifacts work. Enterprise ingestion, full persistence and separately validated models remain incomplete. |
| 9 | Technology stack | Partial | Next.js, React, TypeScript, ECharts, Cytoscape.js, Python, FastAPI, Pydantic, REST/OpenAPI, SQLite reviews, Parquet, scikit-learn TF–IDF, BM25, pandas, NumPy, SciPy, matplotlib, TejHQ/ChartMine, JSON experiment records, pytest, Git and YAML are used. Jupyter file and Compose config exist. Tailwind, shadcn/ui, D3, Framer Motion, SQLAlchemy, PostgreSQL, pgvector, FAISS, model runtimes in the project, spaCy, FinBERT, NLI, BGE, Plotly, full-model statsmodels use and structured application logging are absent. Redis, Neo4j and linearmodels depend on use. The CPU-only local operation is verified and no enhanced LLM mode is present. |
| 10 | Repository structure | Verified | The monorepo separates backend, frontend, data, research, tests, scripts, and config. It adapts the prescribed subdirectories around a smaller implementation. |
| 11 | Real-world data collection | Partial | Pilot achieved 12 issuers, 22 announcements and 34 claims. This meets the issuer and event targets and falls short of the pilot requirement of 40–80 claims. The larger targets, population-based screening, balanced sectors, full archived documents and exact market-facing publication times remain outstanding. Provenance is strongest for excerpt hashes and the 25 market files. |
| 12 | Document ingestion and preprocessing | Partial | Text-layer PDF, HTML and text parsing, archived JSON, normalization, fixed chunks, exact hashes and offsets work. Generic CSV or DOCX ingestion, persistent import workstation, OCR, tables and layout extraction, near-duplicate detection, issuer resolution, automatic publication-date extraction, and configurable semantic overlap are absent. |
| 13 | Announcement relevance | Partial | AI terminology and rules select candidate text. Corpus inclusion and roles are curated. A five-class relevance classifier, materiality/novelty gating, uncertain-relevance work queue and qualified baseline accuracy results are absent. |
| 14 | Atomic claim extraction | Partial | Rules and Pydantic schema cover common claims, modalities, value/currency/scale, limited time expressions and auditable excerpts. Subject/action/object fields, explicit binding strength, full customer and partner extraction, baselines, structured geographic/operational scope, normalized deadlines, extraction confidence and wider taxonomy coverage remain incomplete. Audit probes found polarity and modality errors. |
| 15 | Disclosure quality index | Partial | Six visible dimensions, DQI and PII formulas, explanations and the five-level baseline are present. Two dimensions use identical inputs and all event-level PII values are zero. Full rubric calibration, independent ratings and prescribed alternative formula comparisons are absent. One exploratory weighting control is available in the UI. |
| 16 | Temporal evidence verification | Partial | BM25, character TF–IDF, weighted lexical/initiative ranking, date and issuer gates, evidence excerpts and provisional decisions work. Dense embeddings, reciprocal-rank fusion, reranking, component scores, NLI, full stance classes and actual period matching are absent. Scope/attribution matching depends on curated labels and simple fields. Negative polarity, non-binding modality, amount bounds and metric granularity failures are documented above. |
| 17 | Commitment lifecycles | Partial | The app shows the initial assessment and later progress through the selected date. Normalized dates, deployment and commercial milestones as distinct transitions, revised/withdrawn/contradicted states and numeric fulfillment ratios are absent. A dormant not-yet-due branch needs deadline values, which the extractor leaves empty. |
| 18 | Corporate AI Reality Gap | Partial | The observatory presents disclosure-day DQI/PII, elapsed cohorts, evidence counts and short/drift CARs. It lacks full measurability and contradiction panels, comparable realized outcomes and a discrepancy analysis. |
| 19 | Historical credibility | Missing | The protocol describes a historical credibility hypothesis. No date-safe score, smoothing, credibility table, UI trend or empirical estimate exists. |
| 20 | Temporal knowledge graph | Partial | Cytoscape visualizes dated issuer, initiative, partner, claim and source-document relationships. Subsidiaries, products, partnerships as entities, customers, investment, metrics, evidence passages, reporting periods and market events lack separate nodes. No generalized provenance model, renamed-initiative disambiguation, graph traversal controls or graph retrieval experiment. |
| 21 | Database schema | Partial | Only local annotations are relational. All other graph, corpus and analytical entities are JSON/CSV/Parquet exports. Company credibility snapshots and claim/evidence relationship tables are absent as requested relational entities. |
| 22 | Financial event-study engine | Partial | Verified daily, market-model, event-level AR/CAR, aggregate CAAR, volume ratios, configured windows, action flags, shared dates and overlap checks. No standalone daily AAR export, systematic confound screening, verified intraday times, adjusted or total-return series, ticker-history validation, alternative benchmarks, market caps or complete action coverage. The code accepts offset-aware timestamps, while every pilot event is date-only. |
| 23 | Statistics and econometrics | Partial | Window/sector/category distributions, t reference intervals, exact sign tests, day mapping, shared dates, overlap and leave-one-company-out are present. Independent H1 inference, Welch/Mann–Whitney, rank/BMP/correlation corrections, bootstrap, multiplicity correction, six regressions, power estimates, group-based reversal/progress inference and most robustness variants are absent. |
| 24 | ML and NLP benchmarks | Partial | Seven provisional examples compare four lexical/metadata retrieval setups. Keyword claim rules and character TF–IDF retrieval are present. Supervised TF–IDF plus logistic regression, financial encoders, zero-shot extraction, standard RAG and comparable verification labels/results are absent. |
| 25 | Annotation and evaluation | Partial | A codebook, machine outputs, seven curated relevance probes and a reviewer ID flow exist. The current endpoint supports claim review only and upserts the same reviewer’s latest submission. There are no independently annotated items, adjudication, agreement, grouped/chronological supervised splits, precision/recall/F1 verification, confusion matrices or calibration. |
| 26 | Ablation studies | Partial | Filtering and retrieval variants are compared on the same seven diagnostic probes. The unfiltered comparison changes more than one eligibility component. Isolated numerical/metric, uncertainty, entity, reranker and graph ablations, full challenge cases and comprehensive error metrics are absent. |
| 27 | Optional financial prediction | Optional | No return or reversal prediction model, prospective split or directional prediction benchmark was run. |
| 28 | Frontend platform quality | Partial | Responsive CSS, functional local routing, charts, interactive graph and empty states work. The project uses a light main view and a dark sidebar without a user-selectable dark mode. Keyboard and responsive behavior lack a comprehensive test suite. |
| 29 | Required platform pages | Partial | All 13 views rendered in the fresh smoke test. Feature-level coverage varies. See the view matrix below. |
| 30 | API design | Partial | 18 custom FastAPI routes serve local research and OpenAPI docs. Several listed routes have narrower equivalents. Company/document detail, persistent uploads, independent run endpoints, model runs, credibility, paginated listings, graph neighborhood endpoints and dedicated data-quality routes are absent. |
| 31 | Academic manuscript | Partial | The draft covers rationale, methods, data, actual results, limitations and reproduction. The conclusions are scoped to the pilot. Fields requested for the complete study such as regression and systematic validation stay incomplete, and there is no typeset publication package. |
| 32 | Research visualizations | Partial | Four figures have standalone SVG and PNG variants. More views are interactive, and a conceptual Mermaid architecture diagram exists. Several requested eligible descriptive charts and all blocked inferential charts remain outstanding. See the figure matrix below. |
| 33 | Reproducibility | Partial | A cached acquisition CLI, pipeline, Git, JSON/CSV/Parquet exports, notebook, Makefile, content hashes and deterministic rerun work. Fine-grained stage commands, scheduled growth, exception-aware resumption beyond download caching/snapshot sealing, experiment-version UX and independent kernel/host reproduction were not established. |
| 34 | Tests and quality assurance | Partial | 19 automated tests pass, and this audit rechecked the UI, quote spans and cutoff on all claims. Timestamp truth, full-source imports, near-duplicates, all statistical analyses, accessibility and complete interpretation/stance behavior remain outside the suite. New adverse probes fail the expected research semantics. |
| 35 | Execution checklist | Partial | The existing checklist exists and marks pilot steps. Some checked rows overstate coverage, such as separate AAR output and full ablation or power analysis. A fresh item-level assessment appears below. |
| 36 | Execution strategy and decision gates | Partial | Implemented the small-sample and local CPU fallbacks with real data. The data target was reached for issuers and events. It was missed for claims. Limited follow-up and no human labels restrict the analysis to descriptive and provisional output. |
| 37 | Final deliverables | Partial | Working pilot source, foundation and acquisition records, derived datasets, four figure pairs, manuscript, literature review, annotation codebook, notebook and docs exist. Full SQL schema, original document archive, external validation, advanced experiments and several publication figures are missing. |
| 38 | Research integrity | Partial | Real inputs, reference links, separation from tests, version metadata, as-of gates and cautions appear throughout. Independent confirmation of broad completeness and disclosure timing is unavailable. The verifier’s observed false-positive paths require caution in interpreting progress. |
| 39 | Definition of successful completion | Partial | The essential demonstration works from a source announcement to visible claims, scores, evidence, lifecycle, market model and export. Richer cross-event comparison, stronger substantive verification and independent NLP validation remain incomplete. |
| 40 | Final execution report | Verified | The status report lists implemented/partial/missing work, counts, experiment limits, startup and publication readiness. This audit adds current tests and specific implementation defects. |
| 41 | Final instruction to implement the full lifecycle | Partial | The delivered pilot executes the workflow from collection through results and audit. Significant research, validation and production scope remains outside the completed pilot. |

## Application views

Each view opened in the fresh browser smoke run. The coverage below compares its actual controls, data and outputs with the full page specification.

| View | Status | Verified behavior and remaining scope |
|---|---|---|
| 1. Research overview | Partial | Headline issuer/document/claim/progress/return counts, annual frequency, balanced CAAR path and drill-down work. Sector and DQI distributions, evidence availability over time, richer data-collection and verification summaries, and methodology overview are limited or absent. |
| 2. Announcement explorer | Partial | Text search, issuer, sector, category, year and minimum DQI filters. Detail shows source, classification, scores, claims and primary CAR. Exact date range, PII, maturity, commercial evidence and verification filters are absent. |
| 3. Announcement analyzer | Partial | In-session text, HTML and text-layer PDF support, split display, claims and quantities, score rationale and selected-span highlighting. No extracted entity service, verification candidates, source archive or versioned review. |
| 4. Disclosure quality | Partial | Radar, DQI versus PII scatter, quote-backed details and one exploratory financial-specificity weighting. No full dimension bar comparisons, company/sector and time distributions, or commercial-maturity breakdown. |
| 5. Commitment lifecycle | Partial | Claim timelines and server-side date cutoffs work. Original numeric claims are inspectable. Deadlines, distinct deployment/commercial states, revision history and meaningful incomplete-observation handling remain limited. |
| 6. Evidence verification | Partial | Claim, combined evidence rank, date settings and structured checks work. Separate retrieval channels, printed query, variant toggles, reranking and NLI results are absent. |
| 7. Knowledge graph | Partial | Cytoscape nodes, dated relationships, issuer/date filters and selection work. Missing entity types, evidence popovers, text search, neighborhood expansion, highlighting controls and side-by-side comparisons. |
| 8. Financial event study | Partial | Announcement selection, result arithmetic, relative volume, base and alternate primary CAR, and event path. No configurable benchmark, estimation/event-window or cohort selectors in this view. Figures for aggregate daily AAR and CI are absent. CSV is linked through the hub. |
| 9. Hype versus reality | Partial | The table joins announcement scores, elapsed cohorts, evidence availability, progress and CAR. No maturity matrix, heatmap, DQI–CAR scatter in this view, drift comparison curves or historical credibility trends. |
| 10. NLP benchmarks | Partial | Four lexical/metadata ranking variants, case and rank inspection and provisional labels. No classifier accuracy, F1, stance confusion matrix, latency, broad model configuration comparison or independent numerical/temporal benchmark. |
| 11. Econometrics and statistics | Partial | Descriptive windows and paired sensitivity summaries work. The pilot sample gate is shown. Model specifications, fitted coefficients, robust errors, diagnostics and regression exports are absent. |
| 12. Annotation studio | Partial | Claim source snippets, reviewer IDs, latest submission and local SQLite writes. The data hub has relevant exports. No integrated full-data explorer, wider label tasks, full review version history, independent disagreement or adjudication. |
| 13. Research and publication | Partial | Links and downloads cover protocol, codebook, manuscript, literature, provenance, figures and derived data. Rich manuscript preview, on-demand model/output generation and an integrated full reproduction interface are absent. |

## Research hypotheses

| Hypothesis | Status | What the pilot establishes |
|---|---|---|
| H1. Announcement effect | Partial | The descriptive primary CAAR is −0.212% for 22 events. Conventional reference interval and sign summary are calculated; shared dates and date-only timing preclude the planned confirmatory interpretation. |
| H2. Disclosure substance | Partial | DQI and its dimensions can be joined to the returns and the five-category baseline. No prespecified incremental association or adjusted group-inference model was run. |
| H3. Promotional intensity and reversal | Missing | Drift windows exist, though PII is zero for all 22 events. No high-promotion contrast or reversal test was possible. |
| H4. Subsequent documented progress | Partial | Progress candidates and elapsed 3/6/12-month cohorts are tabulated. An eligible group comparison and formal retrospective estimate are absent. |
| H5. NLP representation value | Missing | The diagnostic retrieval experiment compares rankings. The planned nested return models, sentiment comparison and out-of-sample test were not run. |
| H6. Historical credibility | Missing | No point-in-time issuer credibility feature or corresponding test exists. |
| H7. Sector heterogeneity | Partial | Descriptive CAR by sector is exported. Sample balance, provider-versus-adopter classification and group inference are missing. |
| H8. Investor attention | Partial | Relative volume is available. The association with announcement-day text or validated independent attention measures remains untested. |

## Requested figures

| # | Figure | Status | Output or dependency |
|---:|---|---|---|
| 1 | Overall architecture | Verified | Conceptual Mermaid diagram in architecture documentation. |
| 2 | Data acquisition and sample selection | Partial | The architecture and prose describe the flow. Dedicated selection counts and a standalone pipeline figure are absent. |
| 3 | Announcement classification distribution | Missing | Category-level counts can be derived from data. No dedicated figure was found. |
| 4 | Company and sector coverage | Missing | Counts are available in data. No dedicated figure was found. |
| 5 | Annual announcement frequency | Verified | Interactive overview bar chart. |
| 6 | Disclosure quality distributions | Partial | Disclosure radar and score scatter exist. Dedicated distribution plots are absent. |
| 7 | Promotional intensity distributions | Missing | PII has zero observed variation. |
| 8 | Disclosure quality versus promotion | Verified | SVG and PNG plus interactive scatter. |
| 9 | Example real commitment lifecycle | Verified | Interactive viewer shows an actual claim and dated evidence sequence. |
| 10 | Temporal verification architecture | Partial | General system diagram includes temporal evidence. Detailed standalone architecture figure is absent. |
| 11 | Example real evidence relationship graph | Verified | Interactive graph with real source and claim relationships. |
| 12 | Average abnormal returns | Missing | Event-level daily AR is available to derive AAR. |
| 13 | CAAR with confidence intervals | Partial | SVG/PNG and chart show the balanced CAAR path. The figure lacks bands; reference intervals exist in the data. |
| 14 | CAAR by announcement category | Missing | Group summary is exported without a figure. |
| 15 | CAAR by disclosure quality | Missing | DQI and event outcomes are available for future grouping. |
| 16 | Post-announcement drift comparison | Partial | Drift values appear in the table. Group comparison curves are absent. |
| 17 | Abnormal trading volume analysis | Partial | Relative volume is tabulated. Dedicated analytical figure is absent. |
| 18 | Regression coefficient plot | Missing | No fitted regression. |
| 19 | NLP baseline comparison | Partial | Retrieval baseline comparison only. |
| 20 | Retrieval benchmark comparison | Verified | Standalone SVG and PNG for the four provisional methods. |
| 21 | Verification confusion matrix | Missing | Independent verification labels are unavailable. |
| 22 | Ablation figure | Partial | The retrieval measurements cover limited variants; no wider standalone ablation figure. |
| 23 | Model error analysis visual | Partial | Case-level rows and error documentation. No dedicated visual. |
| 24 | Follow-up evidence and censoring | Partial | Elapsed cohorts and coverage counts appear in the observatory. A censoring visualization is absent. |
| 25 | Data quality and missingness | Missing | The exclusions and output data exist without a dedicated figure. |

The standalone figures are [disclosure scores](data/exports/pilot-v2/disclosure_scores.svg), [balanced CAAR](data/exports/pilot-v2/market_path.svg), [individual primary CAR](data/exports/pilot-v2/primary_event_cars.svg) and [retrieval performance](data/exports/pilot-v2/retrieval_probe.svg). All have PNG counterparts. No PDF figures were exported.

## Original execution checklist

The rows below follow the original checklist in order. Ratings are for this audit, so a working pilot feature can receive a partial rating even when the old checklist is checked.

The audit rates **70 of 153** checklist items verified, **73** partial and **10** missing. These counts describe the plan's checklist and give each item equal weight.

### Phase 0 · Project initialisation

| Original checklist item | Rating | Evidence or gap |
|---|---|---|
| Inspect the supplied PPT and PDF completely. | Verified | Both files exist, hashes are documented, and the record covers text and speaker notes. The audit reread the six-page PDF through the importer. |
| Inspect existing repository files. | Verified | Workspace and Git tree inventoried. |
| Check available tools, runtime, CPU/GPU and credentials. | Partial | Python, Node, Docker CLI and CPU-only operation were checked. No hardware or available-credential inventory is retained. |
| Check external data-access capabilities. | Verified | Vendor acquisition and official source checks were exercised. Direct workspace egress was restricted. |
| Establish the repository structure. | Verified | Monorepo directories and Git commit verified. |
| Create configuration files. | Verified | YAML research configuration and local startup config are present. |
| Create dependency files. | Verified | Python requirements and Node lockfile are present. The local build works. |
| Create environment-variable template. | Verified | Environment template exists and current settings have documented defaults. |
| Define research objectives. | Verified | Objectives are covered in the protocol and manuscript. |
| Define hypotheses. | Verified | H1 through H8 are explicitly recorded. |
| Define research protocol. | Verified | Versioned protocol file exists. The recorded timing of its original freeze is not independently timestamped in commit history. |
| Initialise progress and issue logs. | Verified | Run log and error analysis files exist. |

### Phase 1 · Literature verification

| Original checklist item | Rating | Evidence or gap |
|---|---|---|
| Verify supplied paper references. | Partial | All ten supplied DOI metadata records are resolved. Several primary full texts and findings remain unverified. |
| Search related AI-washing literature. | Verified | The review identifies an AI-washing working-paper lead and limits the claims drawn from it. |
| Search financial NLP literature. | Verified | Financial NLP and numerical finance references are included. |
| Search temporal verification literature. | Verified | Temporal retrieval benchmark literature is included. |
| Search event-study methodology literature. | Verified | Core event-study references are included. |
| Construct literature comparison matrix. | Verified | 25-item structured matrix is present. |
| Identify actual methodological overlap. | Verified | The prior Indian event study and other overlapping methods are explicitly acknowledged. |
| Formulate a defensible candidate research gap. | Verified | The gap is framed as a candidate integration contribution. |
| Generate verified bibliography. | Partial | Bibliography and source metadata exist. Full-text empirical verification varies by reference. |
| Record inaccessible full texts. | Verified | Availability and pending primary-text checks are recorded. |

### Phase 2 · Pilot data acquisition

| Original checklist item | Rating | Evidence or gap |
|---|---|---|
| Define candidate company universe. | Missing | There is no systematic candidate issuer universe or discovery register. |
| Identify permitted public data sources. | Verified | Issuer and vendor sources and raw-data terms are documented. |
| Collect real corporate AI announcements. | Verified | 22 sourced announcement events. |
| Collect official follow-up documents. | Verified | One annual-report follow-up and one earnings context record, alongside later announcement evidence. |
| Collect real historical stock data. | Verified | 12 manifest-linked stock histories. Input hashes match. |
| Collect benchmark data. | Verified | One NIFTY 50 history. Input hash matches. |
| Verify publication timestamps. | Missing | All 22 events are date-only. Earliest public intraday timing is unresolved. |
| Validate document provenance. | Partial | The audit matched all 36 excerpts in official sources or official alternate versions. Original full-document hashes and most page numbers are unavailable. |
| Deduplicate announcements. | Partial | Exact ID, issuer/URL and issuer/text guards are present. Cross-post and near-duplicate adjudication is incomplete. |
| Produce pilot dataset summary. | Verified | Dataset counts and event coverage reproduce. |
| Evaluate whether meaningful follow-up evidence exists. | Verified | Coverage and unresolved states are reported, with provisional interpretation. |
| Record data-access limitations. | Verified | Acquisition, timing, licensing, sample and access limits are recorded. |

### Phase 3 · Data infrastructure

| Original checklist item | Rating | Evidence or gap |
|---|---|---|
| Implement database schema. | Partial | SQLite schema covers reviewer records only. File-based exports hold other entities. |
| Implement document ingestion. | Partial | Local import and curated JSON ingestion work. Broader formats and persistent acquisition are incomplete. |
| Implement PDF and HTML extraction. | Verified | HTML is tested and all six pages of the user-supplied text-layer PDF extracted. OCR and layout are separate, outstanding requirements. |
| Implement text preprocessing. | Verified | Unicode whitespace normalization and rule-based segmentation are implemented. |
| Implement chunking. | Partial | Saved excerpt units and fixed-size upload segments support offsets. Paragraph-aware overlap is missing. |
| Implement company resolution. | Partial | Tickers and entities are supplied by curate/import metadata. No generalized resolution service is present. |
| Implement provenance tracking. | Partial | Archive and market hashes, source links and dates work. Full-document provenance fields remain sparse. |
| Implement duplicate detection. | Partial | Exact matching works. Near-duplicate detection is absent. |
| Implement data-quality checks. | Partial | Positive price, duplicate, offset and window checks run. Coverage and systematic source QC remain incomplete. |
| Implement caching and resumability. | Partial | Successful market files are cached and sealed results are reusable. Fine-grained restart and recovery are limited. |

### Phase 4 · AIML pipeline

| Original checklist item | Rating | Evidence or gap |
|---|---|---|
| Implement relevance detection. | Partial | AI text detection works on the rules path. No broader materiality classifier and gold evaluation. |
| Implement atomic claim extraction. | Partial | 34 source-backed claims and decomposition tests pass. Extraction scope and polarity remain incomplete. |
| Implement financial entity extraction. | Partial | Financial metric patterns and amount parsing exist. Named financial entity and role extraction are incomplete. |
| Implement numerical extraction. | Partial | Amounts, units and currencies parse on tested formats. Bounds and signed values failed adverse probes. |
| Implement temporal expression extraction. | Partial | Period strings are detected. Normalized deadlines and temporal resolution are absent. |
| Implement claim categorisation. | Partial | Type and modality rules are present. Non-binding agreements and negation are misclassified in probes. |
| Implement original taxonomy baseline. | Verified | The five-level baseline is mapped to announcement records. |
| Implement disclosure quality dimensions. | Partial | Scoring and rationales exist. Clarity and verifiability are functionally identical. |
| Implement promotional intensity assessment. | Partial | PII is calculated. Frozen announcements all score zero and the measure was not independently validated. |
| Implement structured explanations. | Verified | Reasons and source quotations are available. |
| Generate initial claim dataset. | Verified | 34 machine-generated records are reproducible. |
| Generate annotation-review queue. | Partial | Claim review selection works. Other annotation tasks and adjudication are absent. |

### Phase 5 · Temporal verification

| Original checklist item | Rating | Evidence or gap |
|---|---|---|
| Implement BM25 retrieval. | Verified | BM25 retrieval and its benchmark runs are present. |
| Implement dense embedding retrieval. | Missing | No dense model/index or embedding retrieval variant. |
| Implement metadata filtering. | Verified | Date, issuer, source exclusion and related-initiative fields affect retrieval. |
| Implement as-of-date filtering. | Verified | Rechecked both temporal modes for all 34 archived claims. |
| Implement entity matching. | Partial | Issuer ticker and curated scope match. Alias/subsidiary resolution is absent. |
| Implement initiative matching. | Partial | Curated initiative and related identifiers are used. Automatic disambiguation is absent. |
| Implement hybrid ranking. | Verified | Weighted BM25, character TF–IDF and initiative ranking runs. Advanced plan features are separate. |
| Implement evidence reranking where feasible. | Missing | No independent reranking stage. |
| Implement NLI or structured verification. | Partial | Structured rules emit evidence reasons and abstain. NLI/LLM, full stance taxonomy and reliable polarity are absent. |
| Implement numerical consistency checks. | Partial | Unit/currency and value comparisons work on some formats. Missing negatives, bounds and period alignment limit accuracy. |
| Implement financial metric checks. | Partial | Several metric categories exist. Bookings and total contract value coalesce. |
| Implement attribution checks. | Partial | Source type and manually supplied scope are checked. Causal and economic attribution are not established. |
| Implement uncertainty handling. | Partial | Unresolved outcomes stay unresolved. There is no calibrated uncertainty, and the adverse cases expose progress false positives. |
| Generate commitment lifecycle histories. | Partial | Initial and progress states exist. Revision, withdrawal, fulfillment and usable deadline states are absent. |
| Generate evidence-linked knowledge graph. | Partial | Five node types and dated evidence edges are rendered. A richer entity and relationship model is missing. |

### Phase 6 · Financial methodology

| Original checklist item | Rating | Evidence or gap |
|---|---|---|
| Implement trading calendar alignment. | Partial | Observed sessions and after-close logic are tested. All empirical events lack timestamps and special-session verification. |
| Verify market data. | Partial | Provenance, date series and threshold checks pass. LTIM actions are empty and independent action/source coverage is incomplete. |
| Implement return calculation. | Verified | Close-to-close price returns reproduce. |
| Implement market model. | Verified | The OLS market model and minimum-estimation window are tested. |
| Implement abnormal returns. | Verified | Daily abnormal return observations are exported and arithmetic is verified. |
| Implement CAR. | Verified | Complete-window CARs and missing-window behavior are tested. |
| Implement AAR and CAAR. | Partial | Balanced CAAR works. Aggregate daily AAR is not separately implemented or exported. |
| Implement volume analysis. | Partial | Relative volume works. Cross-group attention analysis and standardized volume are absent. |
| Implement event-overlap detection. | Verified | Same-issuer overlap and same-date flags exist for the chosen event definition. |
| Implement confounding-event flags. | Partial | Action flags exist. No systematic news/earnings screening and no strict clean cohort. |
| Implement primary statistical tests. | Partial | Reference intervals and sign tests exist. Planned confirmatory testing and many robust test variants are absent. |
| Implement regression specifications. | Missing | Sample gate exists. No nested regression specification or fitted analysis. |
| Implement appropriate robustness checks. | Partial | Alternative event windows, next-session mapping, overlap/shared-date and leave-one-company-out checks. Other proposed robustness checks are absent. |
| Export actual financial results. | Verified | Actual financial results and their integrity hashes reproduce. |

### Phase 7 · Experiments and evaluation

| Original checklist item | Rating | Evidence or gap |
|---|---|---|
| Freeze evaluation protocol. | Partial | Versioned research protocol and fixed cases exist; no independently verified prospective evaluation freeze or full benchmark protocol. |
| Construct labelled or provisionally labelled datasets. | Verified | Seven explicitly provisional diagnostic labels are available. |
| Create leakage-resistant splits. | Missing | No issuer/initiative-grouped or chronological train/validation/test datasets. |
| Implement rule-based baselines. | Verified | Keyword rules and unfiltered BM25 diagnostic baseline exist. |
| Implement TF-IDF baseline where feasible. | Partial | Character TF–IDF retrieval exists. The specified supervised TF–IDF plus logistic regression baseline is absent. |
| Implement financial encoder baseline. | Missing | No FinBERT or comparable financial-domain experiments. |
| Implement zero-shot baseline where feasible. | Missing | No zero-shot model experiment. |
| Implement standard RAG baseline. | Missing | The unfiltered BM25 diagnostic is retrieval-only, and no standard RAG benchmark is implemented. |
| Evaluate proposed methodology. | Partial | Seven curated ranking probes and integrity tests. No independent extraction, scoring or verification evaluation. |
| Perform ablation studies. | Partial | Limited retrieval/metadata variants. No isolated full ablation series. |
| Evaluate numerical challenge cases. | Partial | Selected currencies, units and amount comparators are tested. Broader financial consistency cases remain incomplete. |
| Evaluate temporal challenge cases. | Partial | Date filter, after-hours fixture, and archived cutoff behavior are checked. No full temporal challenge set. |
| Record unsuccessful experiments. | Partial | Error and skipped-model notes exist. An experiment registry covering all variant failures is absent. |
| Generate error analysis. | Verified | Ranking failure and research-limit notes identify concrete case errors. |
| Evaluate statistical power and limitations. | Partial | Small-sample limitations and a regression gate are documented. No statistical power calculation. |

### Phase 8 · Full-stack platform

| Original checklist item | Rating | Evidence or gap |
|---|---|---|
| Build application shell. | Verified | Desktop app shell and data-backed view switching were exercised. |
| Build responsive navigation. | Verified | Responsive navigation CSS and links are present. Comprehensive mobile accessibility remains a separate test gap. |
| Build research overview. | Partial | Overview renders. Several requested distributions, longitudinal metrics and research progress controls are absent. |
| Build announcement explorer. | Partial | Search and key filters work. Several requested filters are absent. |
| Build document analyser. | Partial | Import and exact highlight work. No persistent archive, entities view, evidence candidates or versioned review. |
| Build disclosure quality laboratory. | Partial | Radar, score scatter, explanations and one exploratory weight exist. Other prescribed comparisons are absent. |
| Build commitment lifecycle explorer. | Partial | Dated timeline and progress. No complete milestone taxonomy or deadline screen. |
| Build verification laboratory. | Partial | Dated retrieval with combined score and checks. No advanced component switches or outputs. |
| Build knowledge graph. | Partial | Interactive dated graph works. Rich entity/network exploration features are absent. |
| Build event-study laboratory. | Partial | Event arithmetic and chart work. Missing benchmark/window/cohort controls and several planned panels. |
| Build hype versus reality observatory. | Partial | Disclosure/progress/CAR table works. No historical credibility or richer figures. |
| Build benchmark laboratory. | Partial | Provisional retrieval views work. Higher-level benchmark panel content is absent. |
| Build econometrics laboratory. | Partial | Window summaries and sensitivity work. Regression design and outputs are absent. |
| Build annotation studio. | Partial | Claim-review flow works. Broader annotation and independent adjudication are absent. |
| Build publication hub. | Partial | Downloads and resource listing work. Inline preview and automated generation are limited. |
| Connect all pages to backend APIs. | Verified | All 13 current views rendered with backend data. |
| Implement data exports. | Verified | Existing CSV/Parquet and figure exports are served and allowlisted. |
| Implement informative empty states. | Verified | Tested search/cutoff and import empty states. Views include pending/error messaging. |
| Test all critical user flows. | Partial | Fresh UI smoke and API checks pass. No exhaustive cross-browser, mobile, or all-control regression suite. |

### Phase 9 · Dataset expansion

| Original checklist item | Rating | Evidence or gap |
|---|---|---|
| Expand company coverage. | Partial | Issuer count reached 12. A broader, balanced universe is absent. |
| Acquire additional announcements. | Partial | 22 announcements meet the minimum event target. Larger stages remain open. |
| Acquire additional follow-up evidence. | Partial | Some official later records exist. Follow-up is sparse and no systematic cohort archive exists. |
| Process newly acquired documents. | Verified | Retained documents processed into sealed claims and evidence. |
| Validate event eligibility. | Partial | Mathematical eligibility was checked. Timestamp and confound requirements for strict eligibility remain open. |
| Rerun empirical analysis. | Verified | Fresh empirical rerun reproduced derived data. |
| Record final achieved sample sizes. | Verified | Achieved sample sizes are accurately exported and documented. |
| Freeze final research dataset snapshot. | Verified | Sealed pilot-v2 is intact and reproducible. |

### Phase 10 · Research deliverables

| Original checklist item | Rating | Evidence or gap |
|---|---|---|
| Generate descriptive statistics. | Partial | Core counts, means, medians and standard deviations exist. Some quantiles and missingness summaries are unavailable. |
| Generate publication-quality figures. | Partial | Four figure pairs and several interactive charts exist. The full requested figure list is incomplete. |
| Generate regression tables. | Missing | Regression results and tables are absent. |
| Generate methodology documentation. | Verified | Protocol, data dictionary, codebook and manuscript explain pilot methodology. |
| Generate dataset documentation. | Verified | Provenance and actual data dictionary are present. |
| Generate experiment documentation. | Verified | Experiment notes and case outputs describe the completed diagnostics. |
| Generate research manuscript draft. | Verified | Manuscript draft with actual results and limitations exists. |
| Generate verified references. | Partial | DOI metadata and 25-entry matrix exist. Full-text findings remain open for some articles. |
| Generate limitations section. | Verified | Research limitations are described in the status report and manuscript. |
| Generate reproducibility package. | Partial | The rerun works with retained cache. A turnkey portable package and independent environment reproduction are unverified. |
| Generate architecture documentation. | Verified | Architecture diagram and API documentation exist. |
| Generate installation guide. | Verified | Windows native startup was verified. Other hosts and container runtime remain unverified. |
| Generate presentation-ready research summary. | Verified | The concise pilot briefing is present. |

### Phase 11 · Final verification

| Original checklist item | Rating | Evidence or gap |
|---|---|---|
| Run automated tests. | Verified | Re-ran all 19 tests successfully. |
| Resolve critical backend errors. | Partial | Core API and pipeline run. The audit found substantive verifier and numeric defects still present. |
| Resolve critical frontend errors. | Partial | Fresh build and 13 views pass. Exhaustive frontend verification and unimplemented controls remain open. |
| Verify source quotations. | Verified | All 36 archived excerpts and 65 downstream quote offsets were checked. Publication time and original PDF locator completeness are separate. |
| Check financial arithmetic. | Verified | Frozen checks, test fixtures and fresh rerun support market arithmetic. |
| Check temporal leakage. | Verified | Tested issuer and date gating across all 34 extracted claims in both modes. Supervised split design is separate. |
| Check model evaluation validity. | Partial | Provisional metrics reproduce and caveats are explicit. No independent benchmark accuracy. |
| Check real versus synthetic data separation. | Verified | Test fixtures stay outside empirical exports. |
| Check manuscript against actual result files. | Verified | Main manuscript counts and pilot findings match the frozen data. |
| Check bibliography. | Partial | Bibliographic artifacts and DOI records exist. Primary-text verification is incomplete. |
| Build production frontend. | Verified | Production Next.js build and TypeScript check were rerun. |
| Verify local deployment instructions. | Partial | Native local server and UI startup verified. Compose config passes and Docker execution is unverified. |
| Produce final research status report. | Verified | Existing status report and this audit are available. |
