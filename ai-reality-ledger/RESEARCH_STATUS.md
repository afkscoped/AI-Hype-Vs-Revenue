# AI Reality Ledger research status

**2 December 2026 · Sealed `pilot-v8`** (previous: `pilot-v7`, 31 events; kept unchanged for the current manuscript)

## What changed in pilot-v8

- **Corpus built by rule, not by hand.** `scripts/discover_corporate_sources.py` listed 2,823 AI-keyword URLs in the issuers' official sitemaps; 219 are press releases. `scripts/screen_press_releases.py` fetched each one, read its publication date from page metadata (cross-checked against the printed dateline) and applied fixed inclusion rules. 150 releases passed and were added to the 34 curated records. Every decision and reason is in `data/corpus/screening/press_release_screen.csv`; counts are in `flow.json`. Added records carry `curation: rule_screened` (machine-screened, not human-reviewed).
- **Market data refreshed** on 2 December 2026: NIFTY 50 through 1 December, all 15 equities through 30 November (the provider runs one session behind). `scripts/audit_market_data.py` reports no duplicates, gaps, stale series or broken price chains.
- **LTIMindtree symbol change.** NSE renamed LTIM to LTM on 27 February 2026. The two series chain exactly (LTM's first prev_close equals LTIM's last close) and are joined through `symbol_successors` in `configs/research.yaml`; a join that does not chain is refused.
- **Residual correlation fix.** The Kolari–Pynnönen r̄ now uses pairs of *different* firms only. Same-firm pairs share one stock's residuals and correlate almost perfectly by construction, which overstated dependence (0.54 → 0.38 on pilot-v8). r̄ ≤ 0 now leaves the BMP statistic unadjusted instead of producing an undefined value.
- **API** gained the spec's remaining routes: `/api/retrieval/search`, `/api/verification/run`, `/api/verification/compare`, `/api/event-study/results[/{id}]`, `/api/event-study/run`, `/api/experiments/results`, `/api/annotations/review-queue`, `/api/documents/upload`, `/api/announcements/analyze`.

## Dataset (`pilot-v8`)

| Metric | Result |
|---|---:|
| Indian listed issuers in corpus | 13 |
| Official disclosure records | 184 (34 curated + 150 rule-screened) |
| Announcements | 182 |
| Announcements by year | 2022: 5 · 2023: 19 · 2024: 54 · 2025: 52 · 2026: 52 |
| Eligible primary-window events | 176 (12 issuers, 154 trading dates) |
| Machine-extracted claims | 500 |
| Claims with documented follow-up progress | 10 (follow-up links exist only for the curated records) |
| Independent human annotations | 0 |
| Strict clean events | 0 |

## Event study (`pilot-v8`, N = 176)

- Primary [−1, +1] mean CAR **+0.165%**, median +0.191%, 95/176 positive; bootstrap 95% CI [−0.21%, +0.54%].
- No window is significant under any test. Primary window: BMP p = 0.484, Kolari–Pynnönen p = 0.946 (r̄ = 0.38, 2,457 cross-firm pairs), Corrado p = 0.216, generalized sign p = 0.135, date-cluster randomization p = 0.440. Next-session mapping and the market + IT-peer model (r̄ = −0.05, so no KP deflation) agree.
- With 154 mostly distinct event dates, the KP correction (designed for clustered event dates) is very conservative; the date-clustered randomization test is the most appropriate primary test here.
- Power: SD 2.56%; minimum detectable mean CAR at N = 176 is **0.54%** (was 1.48% at N = 31). Required N: 0.25% → 822, 0.5% → 206, 1% → 52.
- Regressions (Models 1–5, HC3) ran on N = 176 but remain flagged `exploratory_underpowered` because only 12 issuers have market events (protocol gate: 15). All F-test p > 0.89.

## Remaining limitations

- **No human annotation.** Extraction, scoring, verification and the screening rules themselves need a reviewed sample before accuracy can be claimed.
- **Follow-up evidence** is curated only for the original 34 records, so documented-progress counts did not scale with the corpus.
- **Issuer concentration.** 150 of the new records come from four IT/telecom issuers (HCLTech, Tech Mahindra, Wipro, Tata Communications); Infosys and TCS block sitemap access (HTTP 403) and Persistent has none (404).
- **Timing.** Dates only; no exchange receipt times. Same-issuer events overlap in 44 cases.
- **Optional model weights.** FinBERT/NLI and LLM baselines are not run (offline CPU mode).

## Reproduction

```powershell
.\.venv\Scripts\python scripts/acquire_market.py --refresh --from-corpus data/corpus/disclosures_screened.json
.\.venv\Scripts\python scripts/audit_market_data.py
.\.venv\Scripts\python scripts/discover_corporate_sources.py
.\.venv\Scripts\python scripts/screen_press_releases.py
.\.venv\Scripts\python scripts/run_research_pipeline.py
.\.venv\Scripts\python -m pytest tests --basetemp=tmp/pytest -q
.\.venv\Scripts\python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

Frontend: `npm --prefix frontend run build` then `npm --prefix frontend run start -- --hostname 127.0.0.1 --port 3000`.

Verified on 2 December 2026: 39 Python tests pass; frontend production build succeeds.
