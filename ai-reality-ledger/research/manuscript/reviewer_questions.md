# Anticipated Reviewer Questions and Planned Responses

1. **Q: Why is the primary CAR (`+0.026%`) statistically indistinguishable from zero, and why does drift (`-2.019%`) turn negative?**
   - **A**: With `N = 31` convenience-sampled events and `3` shared event dates, cross-sectional variance is large (SD `2.94%`, 95% interval `[-1.05%, +1.10%]`). Next-session sensitivity shifts the primary mean to `-0.215%`, and unscreened concurrent news/sector drift can drive longer windows. We explicitly report null/inconclusive findings rather than claiming an effect.
2. **Q: How do you avoid circularity when reporting retrieval MRR@8 (`1.000` for RRF) on 10 probes?**
   - **A**: The 10 probes are explicitly labeled diagnostic source-link checks overlapping corpus curation, and supervised `GroupKFold` results (`0.434` accuracy) are reported candidly alongside 8 isolated synthetic challenge cases to separate engineering verification from held-out empirical accuracy.
3. **Q: Why use deterministic LSA + BM25 + RRF instead of FinBERT/GPT-4?**
   - **A**: The protocol mandates an offline, CPU-reproducible, zero-credential baseline (`Decision Gate 5 & 6`) with exact character-offset provenance and zero hallucinated quotations. Dense transformer encoders and NLI cross-encoders are modularly pluggable once independent human annotations exist.
4. **Q: Why does a company with `insufficient_follow_up_evidence` not receive a high "AI-washing" gap score?**
   - **A**: Absence of public follow-up in a selective archive is not evidence of non-fulfilment or deception. Our Reality Gap view keeps unverified/unelapsed claims distinctly labeled `unverified_insufficient_evidence`.
