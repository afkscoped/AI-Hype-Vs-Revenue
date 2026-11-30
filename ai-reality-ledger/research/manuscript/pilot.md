# Beyond AI Hype

## An Evidence-Grounded Temporal NLP Framework for Tracking Corporate AI Commitments and Market Reactions in Indian Equities

**Working manuscript · pilot-v2 · 29 November 2026**

### Abstract

Corporate AI news mixes strategy, commitments, reported implementation and commercial outcomes. We describe a reproducible pipeline that converts official disclosures into traceable claims, assesses their announcement-time specificity, follows dated evidence and links each announcement to stock-market outcomes. The convenience pilot includes 22 announcements and two contextual disclosures across 12 Indian listed issuers. The rules extracted 34 candidate claims and surfaced a follow-up progress signal for seven. The mean cumulative abnormal return (CAR) over trading days [−1,+1] was −0.212% under the base day mapping and −0.476% under an alternative next-session mapping. Across seven hand-selected retrieval probes, as-of BM25 and the temporal hybrid both attained a mean reciprocal rank of 0.929. The pilot demonstrates the end-to-end method. Independent labels, complete timestamp evidence and a broader sample are required for confirmatory inference.

### 1. Introduction

An AI platform launch, a planned investment and a run-rate revenue disclosure communicate different economic information. Positive language occurs in all three. This study asks how specific claims can be represented and tracked over time, and whether the resulting representations can support analysis of announcement-period market reactions. The observation unit is one issuer announcement in the financial stage and one candidate claim in the language stage.

### 2. Related research and contribution

Huang and Lee study market valuation around AI implementation announcements. Nishant and colleagues examine substantive and rhetorical signals. Kohli and colleagues directly address AI investment announcements in Indian equities. FinDVer addresses evidence-backed financial claim verification, and MRAG studies retrieval with temporal constraints. The candidate contribution is the workflow that connects these elements through a single record of initiative, publication timing, evidence scope and financial events. [Huang and Lee](https://doi.org/10.1145/3595863.3595866) · [Nishant et al.](https://doi.org/10.1080/0960085X.2023.2243892) · [Kohli et al.](https://doi.org/10.1109/WorldSUAS66815.2025.11198944) · [FinDVer](https://aclanthology.org/2024.emnlp-main.818/) · [MRAG](https://aclanthology.org/2025.findings-emnlp.167/)

### 3. Research questions and hypotheses

The protocol specifies H1 as a two-sided short-horizon announcement effect. H2 concerns disclosure substance. H3–H8 cover promotion and drift, retrospective evidence progress, incremental NLP value, historical credibility, sector heterogeneity and volume. This convenience sample supports descriptive evaluation of the protocol and exploratory robustness checks. [Research protocol](../protocol/v1.md)

### 4. Corpus and attribution

The target study frame was January 2022 through September 2026. The retained announcement records comprise eight from 2023, thirteen from 2024 and one from 2026. Nineteen are IT services, two telecommunications and one diversified. The two contextual records consist of an annual report and an earnings release. An NVIDIA release provides separate passages about TCS training and Tata Communications infrastructure. Those issuer observations share a publication date with a separate Reliance announcement. All 24 records have official issuer or named counterparty references. Each excerpt retains its original normalized text and source identity. [Data provenance](../../DATA_PROVENANCE.md) · [Announcement cohort](../../data/exports/pilot-v2/announcements.csv)

### 5. Claim extraction and disclosure features

The CPU pipeline selects AI-related passages and divides candidate text into propositions. Patterns identify claim types, modalities and quantities. Numeric extraction normalizes Indian and international scale words and retains currencies and inequality markers. Financial checks distinguish reporting concepts such as orders, investments and revenue run rate. A six-dimension rubric records financial specificity, implementation maturity, commercial evidence, commitment clarity, verifiability and promotional intensity. DQI scales the first five 0–4 scores to 0–100. PII independently scales the promotional dimension. Event-level values average claims, and the five-tier taxonomy takes the highest supported category. [Codebook](../codebook/v1.md) · [Claim records](../../data/exports/pilot-v2/claims.csv)

### 6. Temporal verification

The verifier limits candidates by issuer and public date. Ex-ante mode excludes same-day date-only records and any later material. Ex-post mode restricts retrieval to later public records up to the cutoff. The hybrid combines BM25, character n-gram TF–IDF and an initiative relevance feature. The evidence view compares issuer, initiative, scope, financial metric, units, modality and numerical comparability. An available related milestone may advance the evidence history while spending, realized benefits, or fulfilment remain unresolved.

For Wipro ai360, the 2024 Lab45 platform release is related activity. It cannot substantiate the full $1 billion investment commitment. For Airtel, the FY25 annual report supplies later issuer-reported counts for the spam system. A daily detection rate and a six-month total describe different periods. [Wipro investment](https://www.wipro.com/newsroom/press-releases/2023/wipro-launches-wipro-ai360-commits-to-investing-1-billion-in-ai-over-the-next-three-years/) · [Wipro Lab45](https://www.wipro.com/newsroom/press-releases/2024/wipro-introduces-the-lab45-ai-platform-designed-to-increase-efficiencies-and-transform-business-functions/) · [Airtel FY25 report](https://assets.airtel.in/static-assets/cms/investor/docs/annual_results_2024_25/Integrated_Report_and_Annual_Financial_Statements.pdf)

### 7. Event study

For each issuer announcement, estimate stock return against contemporaneous NIFTY 50 return with an intercept using 100 or more paired observations from relative sessions [−130,−11]. The analysis uses unadjusted simple price returns, logs potential corporate action discontinuities and excludes affected missing returns from their windows. Abnormal return is the observed stock return less its fitted expected return. CAR sums abnormal returns over a complete window, and CAAR takes their cross-event mean. The date-only base maps to the first trading session on or after publication, and the alternative maps strictly after it. Relative volume divides a day's observed equity volume by the estimation-window mean. [MacKinlay](https://www.bu.edu/econ/files/2011/01/MacKinlay-1996-Event-Studies-in-Economics-and-Finance.pdf) · [Market export](../../data/exports/pilot-v2/event_cars.csv)

### 8. Experiments

The retrieval pilot evaluates a simple unfiltered BM25 reference, a filtered BM25 variant, filtered character TF–IDF and the temporal hybrid. Seven probes specify one manually selected relevant follow-up document each. This tests traceability and case-level ranking. Human reliability, supervised accuracy, generalized retrieval superiority and predictive uplift remain open. The hybrid has access to initiative mappings documented during corpus curation.

### 9. Results

| Window or sensitivity | Events | Mean CAR |
|---|---:|---:|
| Primary [−1,+1] | 22 | −0.212% |
| Day zero [0,0] | 22 | +0.106% |
| Extended [−5,+5] | 22 | +2.039% |
| Pre-event [−10,−2] | 22 | +1.449% |
| Drift [+2,+20] | 21 | −1.056% |
| Full path [−10,+30] | 21 | −0.467% |
| Next-session mapping [−1,+1] | 22 | −0.476% |
| Excluding shared-date events [−1,+1] | 19 | −0.212% |

The median primary CAR was −0.549%. Nine of 22 primary CARs were positive. The conventional independence-reference 95% interval was [−1.356%, +0.933%]. There were 20 unique modeled event dates. The strict clean cohort contained zero events because session timing and confound review were incomplete. These statistics describe the retained observations. [Window table and statistics](../../data/exports/pilot-v2/summary.json) · [Primary CAR plot](../../data/exports/pilot-v2/primary_event_cars.svg) · [Balanced event path](../../data/exports/pilot-v2/market_path.svg)

Of 34 claims, seven had a documented-progress signal and 27 had insufficient follow-up evidence in the archive. There were 31 ranked candidate passages. Their assessments comprise nine progress, three related activity and 19 insufficient evidence. Multiple evidence passages can refer to one claim. The progress signals are source-reported and unadjudicated. [Evidence export](../../data/exports/pilot-v2/evidence.csv)

| Method | Recall@1 | Recall@3 | MRR@8 |
|---|---:|---:|---:|
| Unfiltered BM25 | 0.714 | 0.857 | 0.806 |
| As-of BM25 | 0.857 | 1.000 | 0.929 |
| As-of character TF–IDF | 0.714 | 1.000 | 0.857 |
| Temporal hybrid | 0.857 | 1.000 | 0.929 |

The HCLTech Gemini integration ranked second for both the hybrid and as-of BM25. The unfiltered comparison ranked it seventh and placed Wipro's Lab45 release second for ai360. The hybrid and filtered BM25 tied on these curated probes. [Case-level audit](../../data/exports/pilot-v2/benchmark_cases.csv)

### 10. Discussion

The corporate and price pipelines can link a specific commitment to source-text evidence and corresponding market observations. Date mapping changes the primary mean, and window choice changes its direction in the sample. The drift mean is descriptive. A claim-level causal interpretation would require independent identification of announcement timing and a design that accounts for concurrent information and correlated returns. Comparable verification coverage is a further prerequisite for interpreting differences by eventual progress.

### 11. Limitations

The sample is small, IT-heavy and selected for accessible disclosures, with limited scope and date coverage. All 22 event-level PII values were zero. Short selected excerpts and the narrow matching lexicon provide no variation for an empirical test of promotion in this pilot. Declared partnerships and issuer-reported deployment can differ from independently established commercial outcomes. Evidence links and test probes share the same corpus construction process. Scoring and outcomes lack independent double annotation. Price returns exclude distributions through the price-only convention and the action screen is incomplete for general corporate news. Repeated firm observations, clustered dates and timestamp uncertainty make conventional intervals reference statistics. Multivariable regression, credibility scoring, validated NLI, attribution of fulfilled commitments and publication-grade inference remain future work.

### 12. Conclusion

AI Reality Ledger demonstrates a reproducible way to combine an announcement corpus, segmented claims, dated evidence and benchmark-adjusted returns. A confirmatory study requires a systematic source frame, independent annotation, verified publication times, validated reference baselines and stronger treatment of overlapping disclosures.

### References and reproducibility

The bibliography and matrix record 25 methodological and corporate research items with verification scope. The archived snapshot contains derived data, source references, figure data and code hashes. [Bibliography](../references.bib) · [Literature matrix](../literature_matrix.csv) · [Snapshot manifest](../../data/exports/pilot-v2/manifest.json) · [Installation and reproduction](../../README.md)
