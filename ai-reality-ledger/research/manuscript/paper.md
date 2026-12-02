# Beyond AI Hype: An Evidence-Grounded Temporal NLP Framework for Tracking Corporate AI Commitments and Market Reactions in Indian Equities

**Working Research Draft · Snapshot `pilot-v6` · 2 December 2026**

## Abstract

Corporate disclosures regarding artificial intelligence (AI) combine broad strategic intent, non-binding partnerships, capital commitments, platform launches, and realized operational outcomes. This paper presents **AI Reality Ledger**, an end-to-end, reproducible computational finance and temporal NLP platform for extracting atomic corporate AI claims, assessing disclosure specificity and promotional intensity, retrieving strictly time-bounded corroborating evidence, modeling commitment lifecycles, and estimating stock-market abnormal returns. Evaluated on an expanded exploratory corpus of **34 official disclosures** (32 announcements and two follow-up/contextual records) across **13 Indian listed issuers** through 1 December 2026, rule-based decomposition extracted **53 atomic claims**, of which **10** surfaced source-reported follow-up progress signals and **43** remained with insufficient follow-up evidence in the archived corpus. Across **31 eligible market events** modeled against NIFTY 50, mean cumulative abnormal return (CAR) over trading days $[-1, +1]$ was **+0.026%** (median **−0.220%**, 15 positive out of 31; 95% reference interval $[-1.052\%, +1.103\%]$; BMP $p = 0.994$, Corrado rank $p = 0.592$). Remapping events strictly to the next trading session yielded a mean CAR of **−0.215%**, and post-announcement drift $[+2, +20]$ averaged **−2.019%** ($n = 29$). Across 10 curated temporal retrieval probes, Reciprocal Rank Fusion (RRF) achieved **1.000 MRR@8** and temporal hybrid retrieval achieved **0.950 MRR@8**, outperforming unfiltered BM25 (**0.717 MRR@8**). On eight isolated synthetic challenge cases testing financial terminology, entity scope, negation, and currency mismatches, the deterministic verification guards achieved **100% accuracy**. Because the convenience sample contains repeated issuers, date-only timestamps, zero independently double-annotated labels, and `n = 31` events below the protocol's 50-event multivariable threshold, all inferential and regression outputs are explicitly reported as exploratory rather than confirmatory causal evidence.

## 1. Introduction

Corporate AI announcements vary substantially in economic substance. A workforce reskilling pledge, a memorandum of understanding, an enterprise platform launch, a multi-year investment commitment, and a disclosed paid-deployment count carry distinct implications for future cash flows and verifiability. Conventional dictionary sentiment tools treat positive AI announcements uniformly, while standard event studies often assign a single headline category to an entire release. AI Reality Ledger resolves both limitations by linking extracted atomic claims, multidimensional disclosure rubrics, strictly date-gated evidence retrieval, point-in-time historical credibility, and announcement-level market models within one auditable pipeline.

## 2. Literature Review

Empirical event studies examine whether public technology announcements convey value-relevant information under Fama's efficient-market framework [1] and Spence's signalling model [2], contrasted against behavioral investor attention [3], dot-com domain rebrandings [4], and speculative blockchain 8-K disclosures [5]. Recent AI-specific studies show that equity responses depend on implementation detail [6], configuration of substantive versus rhetorical signals [7], alliance structures [8], regional context [9], and generative-AI timing [10]. Within Indian equity markets, Kohli et al. [11] examine 119 AI announcements across 62 firms, establishing prior precedent in Indian markets; complementary work addresses AI investment valuation [12], annual report disclosures [13], firm-level productivity [14], measurement frameworks [15], and task-level productivity heterogeneity [16]. Computationally, FinDVer [17] and MRAG [18] advance explainable financial claim verification and time-sensitive retrieval, while event-study econometrics rely on market models and cross-sectional dependence/variance adjustments [19]–[23].

## 3. Research Gap

While Indian AI event studies and general temporal financial NLP benchmarks exist separately, the candidate contribution of this work is the unified, source-traceable pipeline connecting atomic AI commitment extraction, financial terminology consistency checking (distinguishing bookings/TCV, run rates, planned capex, and realized revenue), strictly as-of-dated evidence lifecycles, and econometric event-study diagnostics.

## 4. Research Questions and Hypotheses

As recorded in the frozen protocol (`research/protocol/v1.md`), H1 tests the primary two-sided announcement effect over $[-1, +1]$; H2 tests disclosure substance (DQI and concrete vs. general tiers); H3 tests promotional intensity and post-announcement reversal $[+2, +20]$; H4 compares retrospective documented progress cohorts; H5 evaluates incremental NLP representation value; H6 evaluates historical corporate credibility; H7 examines IT vs. non-IT sector heterogeneity; and H8 analyzes abnormal trading volume.

## 5. Dataset Construction

The corpus (`data/corpus/disclosures.json`) comprises **34 official issuer or named-counterparty records** across **13 NSE-listed issuers** (10 IT services firms, two telecommunications operators, one diversified conglomerate, and one private-sector bank, `HDFCBANK`). Historical daily equity OHLCV and corporate actions were acquired from TejHQ, and NIFTY 50 index closes from ChartMine, refreshed through **1 December 2026** (`2022-10-03` to `2026-12-01`). Of 32 study-window announcements, `hdfc-microsoft` (`2023-01-03`) was excluded from market modeling due to insufficient pre-event estimation observations (`< 100` sessions from October 2022), leaving **31 eligible primary-window events** across **12 issuers** and **29 unique trading dates** (`3` shared-date events, `0` same-issuer overlaps, `0` strict clean events pending intraday timestamp and news-confound screening). Complete long-window paths (`[-10, +30]`) cover **29 events** due to corporate-action discontinuities (`persistent-sasva`) and window proximity (`wipro-servicenow-2026`).

## 6. Proposed Methodology

Pipeline A (Corporate Intelligence) performs text extraction (`.pdf`, `.html`, `.txt`, `.csv`, `.json`, `.docx`), near-duplicate checking, 5-class relevance classification, atomic claim decomposition (subject, action, object, binding strength, normalized deadlines, signed/bounded quantities), and 6-dimension rubric scoring (`DQI` and `PII` plus financial-commercial, maturity-only, and verifiability-weighted variants). Temporal verification combines BM25, character 3–5-gram TF–IDF, TruncatedSVD dense LSA semantic vectors, Reciprocal Rank Fusion (RRF), cross-feature reranking, and deterministic entity/metric/numerical/modality guards to produce 8-class stances and commitment lifecycle state transitions. Point-in-time historical credibility uses Bayesian shrinkage `(progress + 1) / (assessable + 3)` strictly over prior assessable claims (`n >= 2`), and all entities populate a normalized 18-table SQLite schema (`ledger.sqlite3`) and Cytoscape knowledge graph.

## 7. Financial Event-Study Methodology

Pipeline B fits an OLS market model against NIFTY 50 over `[-130, -11]` (`min_estimation = 100`), excluding corporate-action and >1% basis-discontinuity days from stock returns. It computes CARs across nine windows, daily AAR/CAAR, relative and standardized log-volume, parametric $t$, Boehmer–Musumeci–Poulsen (BMP), Kolari–Pynnönen (KP), Corrado rank, Holm–Bonferroni multiple-test adjustment, Welch $t$ and Mann–Whitney $U$ subgroup tests, nested HC3 OLS regressions with VIF checks, and robustness specifications (next-session mapping, `[-120, -11]` estimation, `-30` placebo dates, 5%/95% winsorization, leave-one-issuer-out).

## 8. Experimental Setup

Retrieval evaluation compares six methods across 10 curated probes (`data/annotations/retrieval_cases.json`), alongside a 9-variant component ablation sweep and leakage-resistant supervised baselines (3-fold `GroupKFold` by issuer and chronological split at `2025-01-01`, fit strictly inside training folds on provisional machine labels). Eight synthetic challenge cases (`provenance: synthetic_challenge_case`) independently verify terminology and polarity safeguards.

## 9. Results

### 9.1 Financial Event-Study & Econometrics (Exploratory)

- **Primary Window $[-1, +1]$ ($N = 31$)**: Mean CAR = **+0.026%**, median = **−0.220%**, 15/31 positive, 95% $t$-interval = $[-1.052\%, +1.103\%]$, bootstrap 95% CI = $[-0.959\%, +1.078\%]$, $t$ $p = 0.962$, BMP $p = 0.994$, KP $p = 0.996$, Corrado rank $p = 0.592$, Holm-adjusted $p = 1.000$.
- **Alternative Windows**: Day zero $[0, 0]$ mean = **+0.083%**; Week $[-3, +3]$ = **+0.869%**; Extended $[-5, +5]$ ($N=30$) = **+1.025%**; Drift $[+2, +20]$ ($N=29$) = **−2.019%**; Late drift $[+2, +30]$ ($N=29$) = **−2.808%**.
- **Sensitivity & Subgroup Tests**: Next-session mapping shifts primary mean to **−0.215%** ($N=31$); `[-120, -11]` estimation yields **+0.041%**; placebo $t-30$ yields **+0.283%**; winsorized 5%/95% yields **−0.063%**. Concrete (Cat 4–5, $n=2$) vs. General (Cat 1–2, $n=6$) Welch $p = 0.990$; IT ($n=28$) vs. Non-IT ($n=3$) Welch $p = 0.738$.
- **Nested Regressions (Exploratory/Underpowered)**: Across Models 1–5 ($n=31 < 50$), adjusted $R^2$ remains negative/near zero (`-0.1076` in Model 1, $F$ $p = 0.975$), confirming no statistically detectable linear association in this convenience pilot.

### 9.2 Retrieval, Ablation, Supervised & Challenge Benchmarks

| Method | Cases | Recall@1 | Recall@3 | MRR@8 |
|---|---:|---:|---:|---:|
| Unfiltered BM25 | 10 | 0.500 | 0.900 | 0.717 |
| As-of BM25 | 10 | 0.800 | 1.000 | 0.900 |
| As-of char TF–IDF | 10 | 0.800 | 1.000 | 0.900 |
| As-of dense LSA (RAG) | 10 | 0.800 | 1.000 | 0.900 |
| Temporal hybrid + rerank | 10 | 0.900 | 1.000 | 0.950 |
| As-of RRF fusion | 10 | **1.000** | **1.000** | **1.000** |

On leakage-resistant `GroupKFold` and chronological splits over the 53 machine-labeled claims, `TF-IDF + LogisticRegression` achieved `0.434` / `0.400` accuracy (`0.102` / `0.095` macro-F1), underscoring the sparsity of small-sample bag-of-words supervision across 8 claim types. On the 8 isolated synthetic challenge cases, all guards achieved **100% pass rate (8/8)**.

## 10. Discussion, 11. Limitations & 12. Conclusion

AI Reality Ledger demonstrates complete end-to-end integration of corporate disclosure parsing, temporal evidence verification, lifecycle/credibility tracking, and Indian equity event-study econometrics. However, because this convenience pilot relies on curated excerpts, date-only timestamps, unscreened concurrent corporate news, `0` independent human annotations, and an IT-heavy 13-issuer sample (`n = 31` events), it cannot establish causal announcement effects, realized AI revenue returns, or human-validated NLP precision/recall. See `limitations.md` and `reviewer_questions.md` for detailed confirmatory requirements.
