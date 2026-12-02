# Pilot results

Snapshot **pilot-v7**

The corpus contains **34 disclosures** across **13 issuers** and **53 machine-extracted claims**. The archived later sources yielded **10 claims with a progress signal**.

The primary [-1,+1] window includes **31 events** across **12 issuers** and **29 trading dates**. Mean CAR is **0.026%** and median CAR is **-0.220%**. The sign count is **15 positive out of 31**.

For the 31 paired events with both date mappings, the mean was 0.026% on the base mapping and -0.215% on the next-session mapping.

The strict clean-event cohort contains 0 events. Regression status is exploratory underpowered. Repeated issuers, shared dates and incomplete confound review limit inference.

## Retrieval probes

| Model | Cases | Recall@1 | Recall@3 | MRR@8 |
|---|---:|---:|---:|---:|
| Unfiltered BM25 | 10 | 0.500 | 0.900 | 0.717 |
| As-of BM25 | 10 | 0.800 | 1.000 | 0.900 |
| As-of char TF-IDF | 10 | 0.800 | 1.000 | 0.900 |
| As-of dense LSA (RAG) | 10 | 0.800 | 1.000 | 0.900 |
| As-of RRF fusion | 10 | 1.000 | 1.000 | 1.000 |
| Temporal hybrid | 10 | 0.900 | 1.000 | 0.950 |

## Ablation study

| Variant | Cases | Recall@1 | Recall@3 | MRR@8 |
|---|---:|---:|---:|---:|
| Full proposed system | 10 | 0.900 | 1.000 | 0.950 |
| Without temporal filtering | 10 | 0.900 | 1.000 | 0.950 |
| Without entity matching | 10 | 1.000 | 1.000 | 1.000 |
| Without numerical checking | 10 | 0.900 | 1.000 | 0.950 |
| Without metric checking | 10 | 0.900 | 1.000 | 0.950 |
| Without BM25 lexical | 10 | 1.000 | 1.000 | 1.000 |
| Without dense LSA semantic | 10 | 0.900 | 1.000 | 0.950 |
| Without cross-feature reranker | 10 | 0.900 | 1.000 | 0.950 |
| Without abstention guard | 10 | 0.900 | 1.000 | 0.950 |

Hand-selected source-link probes overlap the corpus curation and initiative mappings. Metrics diagnose this implementation on these probes only.

## Robust event-study tests

Two-sided p-values. BMP = Boehmer-Musumeci-Poulsen; adj. BMP = Kolari-Pynnönen correction with measured residual correlation; rank = Corrado; g-sign = Cowan generalised sign; cluster = date-clustered t and sign-flip randomisation.

| Model | Window | N | Mean SCAR | BMP p | adj. BMP p | r̄ | Rank p | g-sign p | Cluster p | Rand. p |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Market (NIFTY 50) | primary [-1, 1] | 31 | -0.00 | 0.998 | 0.999 | 0.39 | 0.634 | 0.975 | 0.962 | 0.961 |
| Market (NIFTY 50) | day_zero [0, 0] | 31 | 0.01 | 0.961 | 0.992 | 0.39 | 0.347 | 0.160 | 0.830 | 0.915 |
| Market (NIFTY 50) | immediate [0, 1] | 31 | 0.04 | 0.841 | 0.965 | 0.39 | 0.723 | 0.453 | 0.816 | 0.819 |
| Market (NIFTY 50) | extended [-5, 5] | 30 | 0.20 | 0.366 | 0.838 | 0.38 | 0.472 | 0.190 | 0.362 | 0.356 |
| Market (NIFTY 50) | drift [2, 20] | 29 | -0.27 | 0.237 | 0.784 | 0.38 | 0.272 | 0.716 | 0.175 | 0.179 |
| Market, next-session day 0 | primary [-1, 1] | 31 | -0.05 | 0.807 | 0.957 | 0.39 | 0.442 | 0.968 | 0.652 | 0.652 |
| Market, next-session day 0 | day_zero [0, 0] | 31 | 0.06 | 0.751 | 0.944 | 0.39 | 0.656 | 0.968 | 0.883 | 0.882 |
| Market, next-session day 0 | immediate [0, 1] | 31 | -0.03 | 0.895 | 0.977 | 0.39 | 0.986 | 0.968 | 0.626 | 0.620 |
| Market, next-session day 0 | extended [-5, 5] | 30 | 0.12 | 0.546 | 0.891 | 0.38 | 0.743 | 0.556 | 0.618 | 0.612 |
| Market, next-session day 0 | drift [2, 20] | 29 | -0.23 | 0.286 | 0.804 | 0.38 | 0.366 | 0.723 | 0.263 | 0.268 |
| Market + IT peer factor | primary [-1, 1] | 28 | -0.05 | 0.757 | 0.850 | 0.06 | 0.364 | 0.327 | 0.767 | 0.773 |
| Market + IT peer factor | day_zero [0, 0] | 28 | 0.18 | 0.532 | 0.703 | 0.06 | 0.919 | 0.877 | 0.440 | 0.570 |
| Market + IT peer factor | immediate [0, 1] | 28 | 0.15 | 0.459 | 0.651 | 0.06 | 0.793 | 0.362 | 0.479 | 0.515 |
| Market + IT peer factor | extended [-5, 5] | 27 | 0.13 | 0.561 | 0.704 | 0.05 | 0.870 | 0.136 | 0.689 | 0.686 |
| Market + IT peer factor | drift [2, 20] | 26 | -0.49 | 0.113 | 0.343 | 0.07 | 0.107 | 0.794 | 0.083 | 0.080 |

Power (two-sided α = 0.05, 80%): with SD 2.94% and N = 31, the minimum detectable mean CAR[-1,+1] is 1.48%. Required N: 0.25% → 1085, 0.50% → 272, 1.00% → 68, 2.00% → 17.
