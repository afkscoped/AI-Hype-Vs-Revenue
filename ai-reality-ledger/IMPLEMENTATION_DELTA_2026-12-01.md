# Implementation delta — 1 December 2026

This note records the changes made after the full implementation audit. It does not replace the detailed plan crosswalk in `IMPLEMENTATION_AUDIT.md`.

## What is now improved

- `pilot-v5` is the default local snapshot. It was sealed from the retained 24 public-source excerpts, 12 issuers, 22 announcements, 34 claims, 31 evidence candidates and 22 eligible financial events.
- The dashboard starts with a guided Wipro ai360 path and supplies sensible defaults in the announcement explorer, disclosure and verification views, graph, document analyser and annotation studio.
- Each tab contains an interpretation note. Claim panels explain rule-based extraction, score panels show their rubric inputs, retrieved evidence exposes ranking components and market panels disclose the event-study calculation and warnings.
- Verification no longer treats a negated launch or a non-binding memorandum as completion/progress. Non-binding agreements are excluded from realised-evidence decisions.
- Numeric parsing now retains negative values and distinguishes upper bounds, lower bounds and exact values.
- Disclosure clarity and verifiability now use different rule inputs instead of duplicating the same calculation.
- `acquire_market.py --refresh` uses the current local date by default, preserves the prior manifest when downloading fails and stages downloads before adopting them. `--repair-manifest` reconstructs a valid manifest from cached file metadata.
- Event-study exports now include a daily AAR/CAAR path, deterministic bootstrap mean intervals, signed-rank reference diagnostics, volume summaries and dependence diagnostics. These are visible in the Econometrics & statistics view and remain descriptive because the sample has repeated issuers, shared dates and no strict clean events.

## Current-data status

The retained market inputs were last retrieved on 29 November 2026 and end on 27 November 2026. A refresh through 1 December 2026 was attempted on 1 December but could not resolve `api.tejhq.dev` or `chartmine.ai` from this execution environment. The refresh accepted no new observations and the prior validated cache was restored.

When network access is available, refresh the sources and create a separate sealed snapshot:

```powershell
python scripts/acquire_market.py --refresh
python scripts/run_research_pipeline.py --snapshot pilot-refresh-YYYYMMDD
```

## Plan adherence

The original plan is not fully implemented. The detailed audit remains accurate in its overall finding: the project is a complete local pilot with several substantial research-system components still partial. The highest-priority outstanding work remains independent annotations and adjudication, document discovery and collection beyond the curated corpus, dense/financial-model retrieval baselines, NLI verification, intraday release timing and confound review, adjusted market data, and econometric inference once the sample is large enough.

The technology requirements also remain partial. The current implementation uses Next.js, React, TypeScript, ECharts, Cytoscape, FastAPI, Pydantic, SQLite, Parquet, scikit-learn, pandas, NumPy, SciPy, matplotlib, pytest, Docker Compose and YAML. It does not currently require Tailwind/shadcn, D3, Framer Motion, SQLAlchemy, PostgreSQL/pgvector, FAISS, spaCy, FinBERT, a pretrained NLI model or Redis/Neo4j. Adding these solely to claim stack completeness would not establish the missing empirical validation.
