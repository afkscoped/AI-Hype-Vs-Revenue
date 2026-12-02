# AI Reality Ledger research status

**2 December 2026 · Sealed `pilot-v6`**

AI Reality Ledger is a complete, end-to-end local computational finance and temporal NLP research platform. Market data was refreshed live through **1 December 2026** (`2022-10-03` to `2026-12-01`) across NIFTY 50 and 13 NSE equities, and the curated official corporate corpus was expanded with 10 newly fetched and verified official press releases (`HDFCBANK`, `TECHM`, `WIPRO`, `COFORGE`), reaching **53 atomic claims** (within the 40–80 pilot target).

## Dataset and experiments (`pilot-v6`)

| Metric | Result |
|---|---:|
| Indian listed issuers | 13 |
| Official disclosure records | 34 |
| Announcements in study window | 32 |
| Eligible primary-window market events | 31 |
| Distinct primary-window trading dates | 29 |
| Machine-extracted atomic claims | 53 |
| Ranked evidence candidates | 79 |
| Claims with source-reported follow-up progress | 10 |
| Claims with insufficient follow-up evidence | 43 |
| Synthetic challenge cases (isolated) | 8 (100% pass) |
| Independently annotated human examples | 0 |
| Synthetic records in empirical corpus | 0 |

- **Event Study (`N = 31`)**: Primary `[-1, +1]` mean CAR = **+0.026%**, median = **−0.220%**, 15/31 positive, 95% reference interval = `[-1.052%, +1.103%]`, bootstrap 95% CI = `[-0.959%, +1.078%]`, BMP $p = 0.994$, Kolari–Pynnönen $p = 0.996$, Corrado rank $p = 0.592$, Holm-adjusted $p = 1.000$. Next-session sensitivity mean = **−0.215%**. Post-announcement drift `[+2, +20]` (`N = 29`) = **−2.019%**.
- **Econometrics**: Nested HC3 OLS Models 1–5 (`N = 31`) and Welch/Mann–Whitney subgroup comparisons ran and exported; all remain explicitly flagged `exploratory_underpowered` below the 50-event / 15-issuer protocol gate.
- **Retrieval & Ablations (`10` curated probes)**: As-of RRF fusion achieved **1.000 MRR@8**, Temporal hybrid + rerank achieved **0.950 MRR@8**, As-of BM25 / Char TF–IDF / Dense LSA RAG achieved **0.900 MRR@8**, and Unfiltered BM25 achieved **0.717 MRR@8**. A 9-variant ablation suite and leakage-resistant `GroupKFold` / chronological TF–IDF+LogReg supervised baselines (`0.434` / `0.400` accuracy) are exported.

## Remaining external / non-automatable limitations

- **Independent human annotation & adjudication**: Requires human domain reviewers (currently `0` independent labels).
- **Intraday exchange receipt timestamps & comprehensive news-confound screening**: Public press releases provide dates without exchange receipt times, leaving `clean_events = 0` under strict criteria.
- **Optional GPU/API model weights**: FinBERT/NLI checkpoints and paid LLM API keys are not bundled so the platform runs 100% offline on CPU; CPU-native TruncatedSVD LSA dense vectors and deterministic linguistic/numerical guards are active instead.

## Verification

- `tests/test_research.py` and `tests/test_api.py` (covering arithmetic, schema, `pilot-v2`, `pilot-v5`, `pilot-v6` SQLite/JSON/Parquet outputs, API endpoints, and ablation toggles).
- `npm --prefix frontend run check` (`tsc --noEmit`) and `npm --prefix frontend run build` (`next build`).
- 11 publication figure sets generated in SVG, PNG, and PDF in `data/exports/pilot-v6/`.

## Reproduction and startup

```powershell
.\.venv\Scripts\python scripts/acquire_market.py --refresh
.\.venv\Scripts\python scripts/run_research_pipeline.py
.\.venv\Scripts\python -m pytest tests/test_research.py --basetemp=tmp/pytest -q
.\.venv\Scripts\python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

In a second terminal:

```powershell
cd frontend
npm run build
npm run start -- --hostname 127.0.0.1 --port 3000
```

Frontend: [http://127.0.0.1:3000/](http://127.0.0.1:3000/) · API docs: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
