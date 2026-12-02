# Pilot results

Snapshot **pilot-v3**

The corpus contains **24 disclosures** across **12 issuers** and **34 machine-extracted claims**. The archived later sources yielded **7 claims with a progress signal**.

The primary [-1,+1] window includes **22 events** across **12 issuers** and **20 trading dates**. Mean CAR is **-0.212%** and median CAR is **-0.549%**. The sign count is **9 positive out of 22**.

For the 22 paired events with both date mappings, the mean was -0.212% on the base mapping and -0.476% on the next-session mapping.

The strict clean-event cohort contains 0 events. Regression status is not run. Repeated issuers, shared dates and incomplete confound review limit inference.

## Retrieval probes

| Model | Cases | Recall@1 | Recall@3 | MRR@8 |
|---|---:|---:|---:|---:|
| Unfiltered BM25 | 7 | 0.714 | 0.857 | 0.806 |
| As-of BM25 | 7 | 0.857 | 1.000 | 0.929 |
| As-of char TF-IDF | 7 | 0.714 | 1.000 | 0.857 |
| Temporal hybrid | 7 | 0.857 | 1.000 | 0.929 |

Hand-selected source-link probes overlap the corpus curation and initiative mappings. Metrics diagnose this implementation on these probes only.

## Robust event-study tests

Two-sided p-values. BMP = Boehmer-Musumeci-Poulsen; adj. BMP = Kolari-Pynnönen correction; rank = Corrado; g-sign = Cowan generalised sign; cluster = date-clustered t and sign-flip randomisation.

| Model | Window | N | Mean SCAR | BMP p | adj. BMP p | r̄ | Rank p | g-sign p | Cluster p | Rand. p |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Market (NIFTY 50) | primary [-1, 1] | 22 | -0.07 | 0.728 | 0.924 | 0.36 | 0.414 | 0.529 | 0.704 | 0.705 |
| Market (NIFTY 50) | day_zero [0, 0] | 22 | 0.03 | 0.923 | 0.979 | 0.36 | 0.239 | 0.138 | 0.837 | 0.982 |
| Market (NIFTY 50) | immediate [0, 1] | 22 | -0.06 | 0.801 | 0.945 | 0.36 | 0.292 | 0.839 | 0.805 | 0.810 |
| Market (NIFTY 50) | extended [-5, 5] | 22 | 0.40 | 0.070 | 0.606 | 0.36 | 0.170 | 0.053 | 0.063 | 0.053 |
| Market (NIFTY 50) | drift [2, 20] | 21 | -0.15 | 0.559 | 0.869 | 0.35 | 0.657 | 0.986 | 0.490 | 0.500 |
| Market, next-session day 0 | primary [-1, 1] | 22 | -0.12 | 0.611 | 0.888 | 0.36 | 0.243 | 0.529 | 0.400 | 0.405 |
| Market, next-session day 0 | day_zero [0, 0] | 22 | -0.12 | 0.599 | 0.885 | 0.36 | 0.750 | 0.839 | 0.471 | 0.472 |
| Market, next-session day 0 | immediate [0, 1] | 22 | -0.18 | 0.482 | 0.846 | 0.36 | 0.542 | 0.839 | 0.184 | 0.182 |
| Market, next-session day 0 | extended [-5, 5] | 22 | 0.26 | 0.216 | 0.729 | 0.36 | 0.428 | 0.281 | 0.249 | 0.235 |
| Market, next-session day 0 | drift [2, 20] | 21 | -0.16 | 0.513 | 0.852 | 0.35 | 0.651 | 0.986 | 0.527 | 0.529 |
| Market + IT peer factor | primary [-1, 1] | 19 | -0.01 | 0.970 | 0.978 | 0.05 | 0.472 | 0.580 | 0.887 | 0.889 |
| Market + IT peer factor | day_zero [0, 0] | 19 | 0.25 | 0.534 | 0.651 | 0.05 | 0.992 | 0.925 | 0.490 | 0.716 |
| Market + IT peer factor | immediate [0, 1] | 19 | 0.21 | 0.420 | 0.557 | 0.05 | 0.776 | 0.410 | 0.538 | 0.607 |
| Market + IT peer factor | extended [-5, 5] | 19 | 0.43 | 0.027 | 0.097 | 0.05 | 0.369 | 0.028 | 0.045 | 0.046 |
| Market + IT peer factor | drift [2, 20] | 18 | -0.35 | 0.374 | 0.561 | 0.07 | 0.442 | 0.904 | 0.368 | 0.378 |

Power (two-sided α = 0.05, 80%): with SD 2.58% and N = 22, the minimum detectable mean CAR[-1,+1] is 1.54%. Required N: 0.25% → 837, 0.50% → 210, 1.00% → 53, 2.00% → 14.
