# AI Reality Ledger research status

**29 November 2026 · Sealed pilot-v2**

AI Reality Ledger is a working local research pilot. The production Next.js build and FastAPI API were verified with the frozen data. The corpus reaches the requested pilot range for companies and announcements. The extracted claim count remains below the 40–80 target.

## Dataset and experiments

| Metric | Result |
|---|---:|
| Indian listed issuers | 12 |
| Official disclosure records | 24 |
| Announcements with a primary market window | 22 |
| Additional follow-up or context records | 2 |
| Distinct primary-window trading dates | 20 |
| Machine-extracted claim records | 34 |
| Ranked evidence candidates | 31 |
| Claims with source-reported follow-up progress | 7 |
| Claims with insufficient follow-up evidence in the archive | 27 |
| Independently annotated examples | 0 |
| Independently verified fulfilments | 0 |
| Synthetic records in empirical exports | 0 |

The 22 primary event-window estimates have a mean CAR of **−0.212%** and median **−0.549%**. The same events mapped to the next trading session average **−0.476%**. The clean sample has zero events after the protocol's timestamp and confound-review requirements. One corporate action discontinuity affects the long-window sample. Ordinary t intervals and sign tests are explicitly labelled as independence-reference statistics.

All 22 announcement-level PII values are zero in the short archived excerpts. This measure has no variation for testing promotional intensity in the pilot.

On seven provisional probes, mean reciprocal rank at 8 was 0.806 for unfiltered BM25, 0.929 for as-of BM25, 0.857 for date-filtered character TF–IDF and 0.929 for the temporal hybrid. The label design shares source curation and initiative mappings with the system. No independent accuracy or predictive result was estimated. [Generated results](data/exports/pilot-v2/RESULTS.md)

## Implementation

| Area | Verified scope | Outstanding |
|---|---|---|
| App and APIs | Thirteen research views, search, PDFs with text layers and HTML imports, exact excerpt spans, analyzer source highlighting, six-dimension explanations, charts, temporal evidence, filtered graph, statistics, local claim review and exports | Versioned review UI, deeper filters and hosted access |
| Corporate corpus | Source-linked issuer and counterparty excerpts, publication date precision, text hashes, quotes and exclusions | Corpus-wide full documents, exchange receipt/publication timestamps, issuer universe and recall audit |
| Claim and evidence models | Rules, numeric units, modality, run-rate versus recognised revenue, BM25/TF–IDF and as-of filter, relevance and scope checks, documented progress/abstention | Transformer/NLI and LLM experiments, trained relevance model, deadline inference, verified revisions/fulfilment, historical credibility |
| Market and statistics | NIFTY 50, time mapping and sensitivity, validated daily prices, OLS, CAR/AAR inputs/CAAR paths, volume ratios, action checks and leave-one-issuer-out summaries | Full concurrent-news screening, broad sample, alternative benchmarks, confirmatory inference, clustered correlations, multivariable regression and causal identification |
| Persistence and reproducibility | SQLite review writes, CSV/Parquet/JSON extracts, local price cache, checksums and deterministic rerun | PostgreSQL and vector indexing, notebook execution in a dedicated Jupyter kernel (its cells and assertions ran in Python) |
| Literature and manuscript | Supplied sources inspected, all ten DOI records resolved, annotated 25-item matrix, bibliography and manuscript | Primary full-text verification of the Indian comparator and other access-limited articles, independent validation and journal preparation |

## Verification

- 19 Python tests passed, including arithmetic from the supplied slide, synthetic decomposition and unit checks, duplicate detection, timestamp alignment, quote hashes, API filters, upload and annotation isolation. The Windows host's installed FastAPI stack emits dependency deprecation warnings.
- Next.js production build and TypeScript checks passed. Browser checks covered all views and exercised search, source detail, evidence date filtering, the financial chart, the graph, the analyzer and visibility of exports.
- All snapshot artifacts were verified against their checksums. Excerpts and financial exports have separate provenance. Draft text reports only the selected snapshot.
- The optional Compose definition is supplied for local deployment. Native startup was verified. Compose configuration validation passed. Container runtime execution is unverified.

## Publication readiness

The manuscript documents the protocol, corpus, methods, results, error cases and limitations. Publication work requires a systematically enumerated event sample, reliable session times, independent double annotation, comparable follow-up coverage and a validated design for firm/date dependence. Candidate novelty is the integrated claim-to-evidence-to-market workflow. Prior Indian AI event studies and general temporal financial NLP already exist.

## Reproduction and startup

```powershell
python -m pip install -r requirements.txt
python scripts/run_research_pipeline.py
python -m pytest -q
python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

In another terminal:

```powershell
cd frontend
npm ci
npm run build
npm run start -- --hostname 127.0.0.1 --port 3000
```

The frontend is at [localhost:3000](http://127.0.0.1:3000/) and the backend docs are at [localhost:8000/docs](http://127.0.0.1:8000/docs). Required credentials are zero. Leave `LEDGER_SNAPSHOT` at its default `pilot-v2` for the delivered results. SQLite creates the review database on first use. [Setup and operation](README.md)
