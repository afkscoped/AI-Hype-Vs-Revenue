# Data provenance

## Project foundation

The supplied PowerPoint and PDF were inspected in full. The workspace copies matched the Downloads copies by SHA-256. The analysis preserves the five-category announcement baseline and tests the worked return example from slide 15 as a synthetic fixture. The original deck's hypothetical figures are excluded from empirical outputs. The source record dates Wipro's launch and investment commitment to July 12, 2023. [Wipro issuer release](https://www.wipro.com/newsroom/press-releases/2023/wipro-launches-wipro-ai360-commits-to-investing-1-billion-in-ai-over-the-next-three-years/)

| Foundation file | SHA-256 |
|---|---|
| AI_Hype_vs_AI_Revenue_Event_Study.pptx | 1f310be0163e17c0720faa9f300e9204cfe64f2c88ab06efb00c116087e522e0 |
| AI_Hype_vs_AI_Revenue_Top_10_Papers.pdf | 44304089ee3580919211632e073f8cb490286dbfb1b6908d06179b271bf1f38e |

## Disclosure corpus

The frozen corpus is a purposive collection of 24 dated, official records, including 22 announcements and two contextual records. Each row identifies the issuer, ticker, initiative, source organization, official URL, publication date, and the verbatim excerpt from which the model extracted claims. Two distinct listed issuers are represented by distinct attributed passages from one Tata–NVIDIA release. Document rows therefore number 24 across 23 official source URLs. Publication time precision is date-only. Metadata distinguishes issuer, issuer filing or earnings material, and named counterparty disclosure.

`data/corpus/disclosures.json` preserves source snippets. `document_provenance.csv` in the frozen snapshot includes SHA-256 for the normalized snippets assembled for analysis. Character offsets are zero-based Unicode indices into the archived normalized excerpt body and end exclusively. Page numbers are included where established. The snapshot excludes full publisher pages, PDFs and raw corporate HTML. The excerpts are deliberately short. Follow links for context.

The 2024–25 Bharti Airtel annual report is dated by the publicly available filing correspondence. TCS's January 2026 press release is an earnings-context disclosure and its annualized AI services revenue is classified as a run-rate measure. [Airtel filing](https://nsearchives.nseindia.com/corporate/BHARTIARTL_16072025224751_AirtelAnnualReportandNotice2025.pdf) · [TCS Q3 release](https://www.tcs.com/who-we-are/newsroom/press-release/tcs-financial-results-q3-fy-2026)

## Market data

- Equity daily OHLCV and corporate actions come from TejHQ's documented keyless research-access service, which compiles NSE cash-market files. The acquisition uses specified tickers, a bounded date range for prices, and rate-limited requests. The action endpoint may return its full historic catalog. The analysis filters exchange and relevant sessions. [TejHQ API](https://tejhq.dev/docs) · [TejHQ data terms](https://tejhq.dev/data-terms)
- NIFTY 50 daily close comes from **Source: NSE, compiled by ChartMine**. Use the available price index with unadjusted equity close-to-close price returns and explicit action checks. [ChartMine daily data and attribution](https://chartmine.ai/open-data/)
- The NSE website terms prohibit automated bulk collection. The package uses the vendor's published download interfaces and keeps raw market data local. The vendor identifies its academic-use terms and notes that exchange rights remain relevant. Raw data is excluded from source control and public sharing. [NSE website terms](https://www.nse.in/static/nse-terms-of-use)
- Download URL, retrieval timestamp, bytes and SHA-256 are listed in `market_provenance.csv`. Preserve the local market cache to replay the exact run. Store a changed download under a new experiment snapshot.

## Scope and exclusions

The study frame is January 2022 through September 2026, with evidence through November 29, 2026. This pilot selected identifiable official records and skews toward IT services. The date-only assignment of day zero is tested against the following trading session. An action-related price discontinuity made the Persistent SASVA drift and full path windows incomplete, so the complete-path cohort has 21 events. The earnings release and annual report are evidence/context only. Unknown confounds are retained in the broad sample and preclude clean-event claims. The export manifest commits to the corpus, configuration, source prices, code and output bytes.
