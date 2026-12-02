# AI Hype vs. AI Revenue: Event Study & Reality Ledger

An empirical research project and reproducible event-study platform investigating the gap between corporate AI announcements ("AI Hype") and actual financial/operational realization ("AI Revenue") across Indian equity markets (NSE/NIFTY 50).

---

## Repository Structure

```
├── AI_Hype_vs_AI_Revenue_Event_Study.pptx   # Research presentation deck
├── AI_Hype_vs_AI_Revenue_Top_10_Papers.pdf  # Curated literature foundation & top papers review
└── ai-reality-ledger/                       # Full research platform and reproducible pilot
    ├── backend/                             # FastAPI application, NLP extraction, & financial event models
    ├── frontend/                            # Next.js interactive exploration UI
    ├── data/                                # Curated disclosures, annotations, and sealed pilot-v2 exports
    ├── research/                            # Literature matrix, research protocols, codebooks, & paper package
    │   └── paper_package/                   # Research companion, bibtex references, & bundled assets
    ├── scripts/                             # Pipelines for market data acquisition & verification
    └── tests/                               # Test suite for backend models and data integrity
```

---

## Core Artifacts

1. **Presentation Deck**: [`AI_Hype_vs_AI_Revenue_Event_Study.pptx`](AI_Hype_vs_AI_Revenue_Event_Study.pptx) — Comprehensive presentation outlining research hypotheses, methodology, and empirical findings.
2. **Top 10 Papers Review**: [`AI_Hype_vs_AI_Revenue_Top_10_Papers.pdf`](AI_Hype_vs_AI_Revenue_Top_10_Papers.pdf) — Academic foundation synthesizing key literature in event study methodology, disclosure credibility, and technology hype cycles.
3. **AI Reality Ledger Platform**: Located in [`ai-reality-ledger/`](ai-reality-ledger/) — An offline-capable research workbench for extracting corporate AI claims, tracing evidence, and computing cumulative abnormal returns (CARs).

---

## Getting Started with AI Reality Ledger

Refer to [`ai-reality-ledger/README.md`](ai-reality-ledger/README.md) for full setup instructions.

### Quick Start (PowerShell)

On Windows, the simplest option is to double-click [`Launch_AI_Reality_Ledger.bat`](Launch_AI_Reality_Ledger.bat). It creates the environment, installs dependencies, starts the API and web UI, and opens the browser. Use [`Run_AI_Reality_Ledger_Pipeline.bat`](Run_AI_Reality_Ledger_Pipeline.bat) afterward to verify the sealed pilot.

**Backend (FastAPI):**
```powershell
cd ai-reality-ledger
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

**Frontend (Next.js):**
```powershell
cd ai-reality-ledger/frontend
npm ci
npm run build
npm run start -- --hostname 127.0.0.1 --port 3000
```

Access the UI at [http://127.0.0.1:3000/](http://127.0.0.1:3000/) and API documentation at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).
