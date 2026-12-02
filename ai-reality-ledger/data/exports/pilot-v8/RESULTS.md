# Pilot results

Snapshot **pilot-v8**

The corpus contains **184 disclosures** across **13 issuers** and **500 machine-extracted claims**. The archived later sources yielded **10 claims with a progress signal**.

The primary [-1,+1] window includes **176 events** across **12 issuers** and **154 trading dates**. Mean CAR is **0.165%** and median CAR is **0.191%**. The sign count is **95 positive out of 176**.

For the 176 paired events with both date mappings, the mean was 0.165% on the base mapping and 0.042% on the next-session mapping.

The strict clean-event cohort contains 0 events. Regression status is exploratory underpowered. Repeated issuers, shared dates and incomplete confound review limit inference.

## Retrieval probes

| Model | Cases | Recall@1 | Recall@3 | MRR@8 |
|---|---:|---:|---:|---:|
| Unfiltered BM25 | 10 | 0.600 | 0.900 | 0.733 |
| As-of BM25 | 10 | 0.900 | 0.900 | 0.900 |
| As-of char TF-IDF | 10 | 0.800 | 0.900 | 0.864 |
| As-of dense LSA (RAG) | 10 | 0.800 | 1.000 | 0.900 |
| As-of RRF fusion | 10 | 1.000 | 1.000 | 1.000 |
| Temporal hybrid | 10 | 0.900 | 1.000 | 0.950 |

## Ablation study

| Variant | Cases | Recall@1 | Recall@3 | MRR@8 |
|---|---:|---:|---:|---:|
| Full proposed system | 10 | 0.900 | 1.000 | 0.950 |
| Without temporal filtering | 10 | 1.000 | 1.000 | 1.000 |
| Without entity matching | 10 | 1.000 | 1.000 | 1.000 |
| Without numerical checking | 10 | 0.900 | 1.000 | 0.950 |
| Without metric checking | 10 | 0.900 | 1.000 | 0.950 |
| Without BM25 lexical | 10 | 1.000 | 1.000 | 1.000 |
| Without dense LSA semantic | 10 | 1.000 | 1.000 | 1.000 |
| Without cross-feature reranker | 10 | 0.900 | 1.000 | 0.933 |
| Without abstention guard | 10 | 0.900 | 1.000 | 0.950 |

Hand-selected source-link probes overlap the corpus curation and initiative mappings. Metrics diagnose this implementation on these probes only.

## Robust event-study tests

Two-sided p-values. BMP = Boehmer-Musumeci-Poulsen; adj. BMP = Kolari-Pynnönen correction with measured residual correlation; rank = Corrado; g-sign = Cowan generalised sign; cluster = date-clustered t and sign-flip randomisation.

| Model | Window | N | Mean SCAR | BMP p | adj. BMP p | r̄ | Rank p | g-sign p | Cluster p | Rand. p |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Market (NIFTY 50) | primary [-1, 1] | 176 | 0.05 | 0.484 | 0.946 | 0.38 | 0.216 | 0.135 | 0.437 | 0.440 |
| Market (NIFTY 50) | day_zero [0, 0] | 176 | 0.07 | 0.396 | 0.935 | 0.38 | 0.377 | 0.460 | 0.357 | 0.361 |
| Market (NIFTY 50) | immediate [0, 1] | 176 | 0.03 | 0.709 | 0.971 | 0.38 | 0.274 | 0.233 | 0.587 | 0.590 |
| Market (NIFTY 50) | extended [-5, 5] | 174 | -0.03 | 0.757 | 0.976 | 0.38 | 0.990 | 0.371 | 0.787 | 0.787 |
| Market (NIFTY 50) | drift [2, 20] | 173 | -0.02 | 0.854 | 0.986 | 0.38 | 0.738 | 0.116 | 0.848 | 0.848 |
| Market, next-session day 0 | primary [-1, 1] | 176 | 0.01 | 0.886 | 0.989 | 0.38 | 0.443 | 0.301 | 0.856 | 0.855 |
| Market, next-session day 0 | day_zero [0, 0] | 176 | -0.02 | 0.860 | 0.986 | 0.38 | 0.449 | 0.464 | 0.958 | 0.959 |
| Market, next-session day 0 | immediate [0, 1] | 176 | -0.01 | 0.910 | 0.991 | 0.38 | 0.463 | 0.301 | 0.972 | 0.970 |
| Market, next-session day 0 | extended [-5, 5] | 174 | -0.05 | 0.557 | 0.954 | 0.38 | 0.817 | 0.981 | 0.589 | 0.587 |
| Market, next-session day 0 | drift [2, 20] | 173 | -0.03 | 0.757 | 0.976 | 0.38 | 0.919 | 0.118 | 0.885 | 0.883 |
| Market + IT peer factor | primary [-1, 1] | 162 | 0.01 | 0.862 | 0.862 | -0.05 | 0.741 | 0.491 | 0.769 | 0.775 |
| Market + IT peer factor | day_zero [0, 0] | 162 | 0.15 | 0.150 | 0.150 | -0.05 | 0.124 | 0.140 | 0.106 | 0.106 |
| Market + IT peer factor | immediate [0, 1] | 162 | 0.02 | 0.802 | 0.802 | -0.05 | 0.484 | 0.397 | 0.643 | 0.649 |
| Market + IT peer factor | extended [-5, 5] | 160 | -0.05 | 0.567 | 0.567 | -0.05 | 0.252 | 0.951 | 0.574 | 0.586 |
| Market + IT peer factor | drift [2, 20] | 159 | -0.06 | 0.521 | 0.521 | -0.05 | 0.491 | 0.449 | 0.506 | 0.514 |

Power (two-sided α = 0.05, 80%): with SD 2.56% and N = 176, the minimum detectable mean CAR[-1,+1] is 0.54%. Required N: 0.25% → 822, 0.50% → 206, 1.00% → 52, 2.00% → 13.
