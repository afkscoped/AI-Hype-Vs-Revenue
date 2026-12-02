# Pilot results

Snapshot **pilot-v6**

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
