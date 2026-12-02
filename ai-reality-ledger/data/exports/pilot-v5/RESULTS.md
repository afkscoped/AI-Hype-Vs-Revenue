# Pilot results

Snapshot **pilot-v5**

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
