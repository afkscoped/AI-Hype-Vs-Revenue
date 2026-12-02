# AI Hype vs AI Revenue: project review, paper review and path to publication

Reviewed 1 Dec 2026. Covers the `ai-reality-ledger` code, the `pilot-v2` results and `AI Hype vs AI Revenue.docx`.

---

## 0. Done in this pass (1 Dec 2026)

**Code (`ai-reality-ledger/`): 28/28 tests pass, frontend builds**
- `backend/inference.py` (new) adds the robust event-study tests: Patell-standardised CARs, BMP, Kolari-Pynnönen adjusted BMP, the Corrado multi-day rank test, the Cowan generalised sign test, date-clustered t, a date-clustered sign-flip randomisation test and a power analysis.
- `backend/finance.py` adds a two-factor model: market plus a leave-one-out equal-weighted NIFTY IT peer factor (10 constituents; OFSS added to the price cache).
- `backend/pipeline.py` fixes the reproducibility bug. Market inputs are fingerprinted by their content up to the as-of date, and text inputs ignore CRLF. A fresh download now verifies the seal. The corpus path can be set in the config.
- New sealed snapshot **`pilot-v3`**, now the API default. Its base CARs are identical to `pilot-v2`, plus the robust tests. See `data/exports/pilot-v3/RESULTS.md`.
- `scripts/ingest_nse_announcements.py` (new) turns NSE announcement CSV exports (downloaded by hand, so within NSE's terms) into a timestamped, confound-screened corpus with PRISMA flow counts.
- `scripts/annotation.py` (new) exports blinded coding sheets and computes Cohen's κ and weighted κ, coder vs coder and adjudicated vs rule engine. Sheets for the 34 pilot claims are already in `data/annotations/coding/pilot-v3_A.csv` and `_B.csv`.
- `acquire_market.py --from-corpus`, plus README and Makefile updates.

**Pilot results with the new tests**

| | Market [−1,+1] | Peer [−1,+1] | Market [−5,+5] | Peer [−5,+5] |
|---|---|---|---|---|
| N | 22 | 19 | 22 | 19 |
| Mean CAR | −0.21% | −0.07% | 2.04% | 1.62% |
| BMP p / adjusted p | 0.73 / 0.92 | 0.97 / 0.98 | 0.07 / 0.61 | 0.027 / 0.097 |
| Date-clustered p | 0.70 | 0.89 | 0.06 | 0.045 |

- The peer factor cuts the residual cross-correlation from 0.36 to 0.05.
- Nothing survives correction for 15 tests (Bonferroni threshold 0.0033).
- Minimum detectable effect at N = 22 is 1.54%. About 210 events are needed for 0.5%, and about 53 for 1%.

**Paper:** [`AI Hype vs AI Revenue v2.docx`](AI%20Hype%20vs%20AI%20Revenue%20v2.docx). The original is untouched, and v2 passes Word schema validation (7 pages).
- New title and abstract, and an explicit three-contribution paragraph positioned against Kohli et al. [11].
- Excerpt length is now disclosed (388 words). The retrieval caveat (at most 3 candidates per query) is added.
- New Methods paragraphs on robust inference and the sector-peer model. New Table VI and its interpretation in Results. The power analysis appears in Results, Discussion, Limitations and Conclusion.
- All drafting notes are removed. The AI-use statement moved to Declarations. Competing interests, Funding and Author contributions are added.
- References [24] Patell and [25] Cowan are added, both checked in Crossref.
- **Yellow-highlighted placeholders** you must fill: repository URL, Zenodo DOI, licence, funding and author contributions.

**What the team must do (I can't do these for you)**
1. Push the code to GitHub, archive it on Zenodo, and fill in the highlighted fields.
2. Two people independently fill `pilot-v3_A.csv` and `pilot-v3_B.csv` following `research/codebook/v1.md`, then run `python scripts/annotation.py agree ...`. This gives the paper its first validation numbers.
3. Export NSE announcements month by month (2022-01 → 2026-09) into `data/raw/nse/` and run the ingestion script. This is the step that turns the pilot into a publishable study (sections 3–4 below).
4. Choose the venue. v2 is suitable *now* for a student or undergraduate track, a non-archival workshop, or an arXiv preprint. A journal or main conference still needs the scaled sample.

---

## 1. What I ran and what happened

| Step | Result |
|---|---|
| `pip install -r requirements.txt` (Python 3.11, in `.venv`) | OK |
| `pytest -q` | **19 passed** (1 Starlette deprecation warning) |
| `npm ci && npm run build` (Node 24) | OK, static build and type check passed |
| Every GET API endpoint (`/api/overview`, `/claims`, `/finance`, `/benchmarks`, …) | All return 200 |
| `scripts/run_research_pipeline.py` (verify sealed `pilot-v2`) | **Fails** on a fresh clone: `Snapshot already sealed with different inputs`. The raw market files are git-ignored, so the input hashes cannot match. Re-downloading gives files with new hashes. |
| `acquire_market.py` + `run_research_pipeline.py --snapshot pilot-reproduction` | Works. **Every CAR window reproduces exactly** (primary −0.212%, extended 2.039%, drift −1.056%, …) |

**Verdict on the software:** it is clean, small (about 2,300 lines), well tested and honest about its limits. The numbers in the paper match what the code produces. Fix the README so it says verification needs the original cache, or ship hashes of the processed price panel and verify those instead.

### How the project fits together (read in this order)

1. `ai-reality-ledger/configs/research.yaml`: study dates, estimation window [−130, −11], event windows.
2. `data/corpus/disclosures.json`: the 24 source records. **This is the whole dataset.**
3. `backend/corpus.py` → `backend/nlp.py`: segments the text, extracts claims with regular expressions and scores the six 0–4 rubric dimensions, giving the DQI and PII.
4. `backend/verification.py`: date-filtered BM25 / char TF-IDF / hybrid retrieval and rule-based evidence labels.
5. `backend/finance.py`: market model, AR/CAR/CAAR, sensitivity cuts, t-interval and sign test.
6. `backend/evaluation.py` + `data/annotations/retrieval_cases.json`: the 7-case retrieval probe.
7. `backend/pipeline.py`: runs everything and seals `data/exports/<snapshot>/` with SHA-256 manifests.
8. `backend/api.py` + `frontend/app/*.tsx`: FastAPI and the Next.js viewer.

To see one case end to end, start the API and UI and follow the Wipro ai360 example in `ai-reality-ledger/README.md`.

---

## 2. Honest assessment of the paper

The paper is well written, careful and unusually honest about its limits. **As it stands it is not publishable in a peer-reviewed venue**, and editing the text alone will not change that. The problem is the evidence, not the prose:

> Every empirical result in the paper is a null or a non-result. No significant CAR. PII is zero for all events. There are 0 clean events, 0 independent annotations and 0 verified fulfilments. Retrieval "ties". 8 hypotheses are proposed and none is tested.

A reviewer will summarise it as "a demo of a pipeline on 22 hand-picked press releases." Below are the specific problems, ordered by how badly they hurt.

### Fatal (must be fixed with new data or work)

1. **The corpus is tiny in text as well as in events.** I measured `disclosures.json`: the excerpts total **388 words across 24 documents** (7–24 words each, median 17.5). The paper only says "short normalized excerpts". That is why PII is 0 everywhere: a 17-word snippet almost never contains "groundbreaking" or "transformative". The DQI is then computed on single sentences. A reviewer who opens the data will reject on this alone.
2. **The sample is far too small for the event study.** The primary-window CAR has SD ≈ 2.58%. With 80% power at α = 0.05 you need about **210 events to detect a 0.5% mean CAR**, and about 52 for 1%. Twenty-two events can only detect effects of about 1.6% or more. The null is therefore expected, not informative.
3. **The retrieval evaluation is circular and close to trivial.** Candidates are filtered by issuer, and each issuer has only 1–4 documents, so each query ranks at most about 3 items. The 7 positives come from the same curation that built the `initiative` links, and that link makes up 25% of the hybrid score (L). MRR 0.929 versus 0.806 on 7 cases is one case of difference. This cannot appear as a result.
4. **No human validation.** The DQI/PII rubric, claim extraction and evidence labels are all rule outputs with zero inter-annotator agreement. Construct validity is unsupported.

### Serious (fixable with analysis work)

5. **Wrong or weak benchmark.** 19 of 22 events are IT services, but the market model uses NIFTY 50. IT-sector news (US tech, the rupee, deal cycles) ends up in the "abnormal" returns. Use **NIFTY IT** or a market-plus-sector model, and ideally IIMA's Indian Fama-French/Carhart factors.
6. **The tests you cite are not implemented.** The paper cites Kolari-Pynnönen, Boehmer-Musumeci-Poulsen and Corrado but reports only a naive t-interval and a sign test. Implement BMP (standardised), adjusted-BMP (Kolari-Pynnönen), the Corrado/GRANK rank test and date-clustered standard errors. All of these are a few dozen lines in `finance.py`.
7. **Event timing is date-only.** NSE corporate announcements (`nseindia.com/companies-listing/corporate-filings-announcements`) show a broadcast **date and time**. Use them to set day 0 correctly (before or after 15:30 IST). This also gives you the "clean event" cohort, which is currently 0.
8. **Unadjusted price returns** from a non-standard vendor ("TejHQ", "ChartMine"). Finance reviewers will question data quality. Prefer NSE bhavcopy with corporate-action adjustment, CMIE Prowess (RVCE may have access) or Refinitiv/Bloomberg from the library, and a total-return index.
9. **Hypotheses H1–H8 are listed and none is tested.** Reviewers read this as over-promising. Keep 2–3 hypotheses you actually test.
10. **Direct competitor.** Kohli et al. [11] already ran an Indian AI event study with 119 announcements from 62 firms. Your sample is 5× smaller than the closest prior work. You must have read it in full and show what you add (substance scoring, the evidence trail) with **more** events, not fewer.

### Text and housekeeping (fix before any submission)

11. **Remove drafting notes that read as unfinished or AI-generated:**
    - "The authors must independently review the claims, citations and declarations before submission."
    - "these checks were not independently repeated for this manuscript"
    - "authors should confirm institutional requirements before submission"
    - "A persistent repository link and licensing statement must be supplied before submission."
    Replace them with a real GitHub/Zenodo DOI, a licence and a standard AI-use disclosure, such as: *"Generative AI tools were used for language editing. All analyses, results and references were produced and verified by the authors."*
12. **References: checked.** Babina [15] *RCFS* 15(4) 967–1013, Dell'Acqua [16], Grebe [9], Kohli [11] and Anantharaman [13] all resolve in Crossref. v2 adds the missing volume and pages for [16] and the pages for [11].
13. **The title over-claims.** "AI Hype Versus Business Reality" promises a finding the paper explicitly does not deliver.
14. **Figures.** There is only one figure (CAAR path). Add a pipeline/architecture diagram, a worked claim → evidence → CAR example (Wipro ai360 is good) and a CAR distribution by category with CIs.
15. **Format.** It is already in IEEE style. Make sure the equations are real Word equations, not text such as "DQI = 5(F + I + C + K + V)(1)", and that tables use IEEE captions.

### What is genuinely good and worth keeping

- The **claim taxonomy** (strategy → partnership → product → investment → measured outcome) and the separation of **run-rate vs recognised revenue vs bookings vs savings** with units and currencies. This is the real intellectual contribution.
- **As-of / look-ahead-safe evidence retrieval.** Few finance-NLP papers handle this explicitly.
- **Reproducibility engineering:** sealed snapshots, hashes and provenance. Reviewers value this. Put it in a short section and the appendix.
- The careful, non-overclaiming tone.

---

## 3. Choose the paper you are writing

You currently have one paper trying to be three things: a finance event study, an NLP method and a software system. Pick one primary framing.

| Option | Core claim | What you need | Realistic venues |
|---|---|---|---|
| **A. Dataset + NLP paper (recommended for a CS team)** | "We release an annotated dataset of Indian corporate AI claims and benchmark extraction, substance scoring and temporal evidence linking." | 300–500 announcements, 1,000+ claims, double-annotated (κ reported), baselines: rules vs LLM (zero/few-shot) vs fine-tuned encoder, independent retrieval labels | FinNLP / ECONLP workshops (ACL/EMNLP/COLING), LREC-COLING, IEEE conferences, *Expert Systems with Applications* (if strong) |
| **B. Finance event-study paper** | "Concrete AI disclosures (investment/outcome) earn positive CARs in India; vague strategy announcements do not, or reverse." | ≥150–250 timestamped, confound-screened events across the NIFTY 500, proper tests, cross-sectional regression of CAR on DQI/category + controls | *Finance Research Letters*, *IIMB Management Review*, *Journal of Emerging Market Finance*, *Asia-Pacific Financial Markets*, *Journal of Behavioral and Experimental Finance* |
| **C. Combined (strongest, most work)** | A + B: validated NLP substance measure → does it price? | Both of the above | *Information & Management*, *Decision Support Systems*, *EJIS*-type IS journals |

**Recommendation:** go for **C, built as A first**. Build the annotated dataset (publishable at a FinNLP workshop on its own), then use the validated DQI as the explanatory variable in a ≥150-event study. That is a genuinely new contribution relative to Kohli et al. [11], who have no text-substance measure.

---

## 4. Upgrade roadmap (concrete, in order)

### Phase 1: Data (the bottleneck, about 3–4 weeks)
1. **Systematic enumeration.** Scrape or download NSE corporate announcements, 2022-01 to 2026-09, for the NIFTY 500 (or at least NIFTY 200). Filter on AI keywords (reuse the `AI` regex plus "GenAI", "copilot", "LLM", "agentic"). Log every inclusion and exclusion in a PRISMA-style flow figure.
2. **Store full documents** (PDF to text with `pypdf`, already a dependency), not excerpts. Keep the exchange **broadcast timestamp**.
3. **Confound screen.** Automatically flag results, dividend, board-meeting, M&A or rating announcements by the same issuer within ±2 days from the same NSE feed. This produces your clean cohort.
4. Target: **≥250 candidate announcements, so that about 150 clean events remain** across ≥40 firms and several sectors (IT, BFSI, telecom, pharma, manufacturing). This lets you test H7 (provider vs adopter).

### Phase 2: Measurement (about 2–3 weeks)
5. **Annotation.** All four authors double-code a stratified 150–200-document subset with `research/codebook/v1.md`, blind to returns. Report Cohen's κ (category, modality) and weighted κ / Krippendorff's α (0–4 dimensions). Adjudicate disagreements.
6. **Replace or augment the rules with an LLM extractor** (structured JSON output, schema = your `Claim` pydantic model). Compare rules vs LLM vs a fine-tuned FinBERT/DeBERTa on the gold set: span P/R/F1, category accuracy, DQI correlation. This becomes the NLP results table.
7. **Fix PII.** With full documents, expand the lexicon (Loughran-McDonald uncertainty words + hype terms), or have the LLM score promotional tone. Validate against the human labels. Report its variance.
8. **Retrieval.** Pool candidates across *all* issuers (not pre-filtered), use independently judged relevance for about 100 claims, add a dense retriever (e.g. `bge`/`e5`) and a reranker, and drop the curated initiative-link feature (or report an ablation without it).

### Phase 3: Finance (about 1–2 weeks, mostly code in `finance.py`)
9. Total-return or adjusted prices. Benchmarks: NIFTY 50, the sector index (NIFTY IT, etc.) and the IIMA 4-factor model as robustness checks.
10. Tests: BMP, Kolari-Pynnönen adjusted BMP, Corrado rank or GRANK, and the wild bootstrap. Cluster by event date.
11. Cross-section: `CAR[−1,+1] ~ DQI (or category) + sector + log size + B/M + prior momentum + post-ChatGPT dummy`, with date-clustered SE and VIF check. Pre-register the windows (a short OSF pre-registration is cheap and impresses reviewers).
12. Abnormal volume and turnover as the attention outcome (H8).

### Phase 4: Write-up (about 2 weeks)
13. Rewrite around 2–3 tested hypotheses. New title, for example *"Substance or Spin? Measuring the Concreteness of Corporate AI Disclosures and Its Pricing in Indian Equities"*.
14. Section plan: Intro (gap vs [6], [7], [11]) → Data & annotation → Measurement validation → Event-study results → Cross-sectional results → Robustness → Limitations → Release (Zenodo DOI, licence).
15. Move the software and reproducibility details to one paragraph plus an appendix. Reviewers care about the findings, not the 13 UI views.

### Small engineering fixes worth doing now
- README: explain that verifying `pilot-v2` needs the original private cache; otherwise use `--snapshot`.
- `.gitattributes`/hashing: normalise line endings before hashing scripts, so that Windows and Unix checkouts do not break the seal.
- Add the robust tests (item 10) with unit tests against a known textbook example.
- Move the hard-coded ticker list in the `Makefile` and README into the corpus, so new firms do not need edits in three places.

---

## 5. Bottom line

- **The software:** solid, reproducible, honest. Keep it.
- **The paper as written:** a well-written pilot report with no positive or validated finding, built on 388 words of text and 22 events. It is not publishable as a research article. At most it could go to a student or undergraduate track or a non-archival workshop as "work in progress".
- **To make it publishable:** scale to ≥150 clean, timestamped events with full texts, double-annotate a gold set, validate the substance measure (ideally rules vs LLM vs fine-tuned), and implement the robust event-study tests you already cite. The taxonomy and as-of evidence linking then become a real contribution instead of a demo.
