# Study Limitations (`pilot-v6`)

1. **Sample Size & Composition**: 34 disclosures across 13 NSE issuers skew heavily toward IT services (10 of 13 issuers; 28 of 31 financial events). Statistical power is below the protocol gate (`50` events, `15` issuers), rendering all regressions exploratory (`exploratory_underpowered`).
2. **Date-Only Publication Timing**: Official press-release timestamps are date-only; intraday IST session boundaries (15:30 IST close) are unverified. Base vs. next-session mapping shifts mean primary CAR from `+0.026%` to `-0.215%`.
3. **Unscreened Market Confounds**: Strict clean-event count is `0` because concurrent earnings, dividend, M&A, and macro news screening across `[-5, +5]` has not been completed systematically.
4. **Price-Only Returns**: Daily close-to-close returns exclude dividend distributions; corporate-action flags rely on TejHQ's NSE action feed and a 1% previous-close discontinuity filter.
5. **Absence of Independent Human Labels**: `independent_annotations = 0`. All 53 claim extractions, 10 retrieval probes, and supervised baseline splits rely on deterministic rules or corpus-curation links; independent double-coding with Cohen's kappa is required before confirmatory publication.
6. **Sparse Follow-Up Coverage & PII Variation**: 43 of 53 claims have insufficient archived follow-up evidence, and only 2 of 32 announcements have non-zero PII (`12.5`), limiting statistical tests of H3 and H4.
7. **Offline CPU NLP Scope**: Dense semantic similarity uses deterministic TruncatedSVD LSA over TF–IDF rather than fine-tuned FinBERT or GPU cross-encoder NLI checkpoints.
