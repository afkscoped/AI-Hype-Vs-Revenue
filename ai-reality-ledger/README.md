# AI Reality Ledger

A local research platform for extracting corporate AI claims, tracing dated evidence and running announcement-level event studies on Indian equities. The sealed pilot contains 22 announcements across 12 issuers, two additional context documents and real historical daily prices.

## Start the application

### Windows one-click start

From the parent folder, double-click `Launch_AI_Reality_Ledger.bat`. It creates the local Python environment on the first run, installs the backend and frontend dependencies, starts both services, and opens the browser at `http://127.0.0.1:3000`. Keep the two PowerShell windows open while using the application. Close them to stop it.

For a noninteractive readiness check, run `Launch_AI_Reality_Ledger.bat --check`. It verifies the Python environment, the sealed snapshot and the production frontend build without starting service windows.

To verify or reproduce the sealed pilot after setup, double-click `Run_AI_Reality_Ledger_Pipeline.bat`.

Use Python 3.11 or newer and Node.js 22 or newer. The Windows pilot was verified on Python 3.14 and Node.js 24. On that Python version, use requirements-lock.txt to match the tested top-level dependency versions. Run these commands from the repository root in PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.txt
.\.venv\Scripts\python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000
```

In a second terminal from the same repository:

```powershell
cd frontend
npm ci
npm run build
npm run start -- --hostname 127.0.0.1 --port 3000
```

Open [AI Reality Ledger](http://127.0.0.1:3000/) and [FastAPI OpenAPI docs](http://127.0.0.1:8000/docs). The included pilot snapshot serves offline. Live prices and a paid API are unnecessary. On macOS or Linux, use `.venv/bin/python` in place of the Windows virtual environment executable.

## Reproduce the pilot

```powershell
.\.venv\Scripts\python scripts/run_research_pipeline.py
.\.venv\Scripts\python -m pytest -q
```

The first command verifies the existing snapshot against retained inputs. To rebuild and compare the numeric results, choose a new snapshot name, then compare its exports to `pilot-v2`.

```powershell
.\.venv\Scripts\python scripts/run_research_pipeline.py --snapshot pilot-reproduction
```

If you need the raw inputs, run `python scripts/acquire_market.py --refresh INFY WIPRO TCS RELIANCE TATACOMM HCLTECH TECHM BHARTIARTL LTIM COFORGE PERSISTENT MPHASIS` with outbound access. `--refresh` deliberately bypasses the local cache and uses the current local date as the end date. The script keeps source files in `data/market/private`. A newer provider response can yield different hashes, so build a fresh snapshot when that occurs. Set `LEDGER_SNAPSHOT` before starting FastAPI to browse a different sealed snapshot. Set `NEXT_PUBLIC_LEDGER_API` before building Next.js for a custom API URL. The API allows the standard two localhost frontend origins on port 3000. SQLite creates `data/reviews.sqlite3` on the first annotation request. Set `LEDGER_REVIEW_DB` to a writable path if needed.

To discover recent AI-related corporate URLs from official company sitemaps without contaminating the verified corpus, run `python scripts/discover_corporate_sources.py`. It writes candidates to `data/corpus/discovery_candidates.json`. Each candidate needs manual source, date and relevance review before it can become a research record.

An optional container configuration serves the same checked-in snapshot via `docker compose up --build`. Start with the native commands for local data acquisition and research reruns.

## Work through an example

1. Search for Wipro ai360 in **Announcement explorer** and inspect the investment quotation and its 0–4 rubric scores.
2. Open **Evidence verification**, select the investment claim and compare ex-ante with later evidence. The Lab45 launch is a related activity. The investment amount remains unresolved in this archive.
3. Open **Event study lab** for the same announcement to see the fitted market model, actual returns, expected returns, daily abnormal returns and alternative timing.
4. Open **Research & publication** to download the protocol, derived datasets and figures.

## Research deliverables

- [Research status and scope](RESEARCH_STATUS.md)
- [Pilot results](data/exports/pilot-v2/RESULTS.md)
- [Academic manuscript draft](research/manuscript/pilot.md)
- [Protocol](research/protocol/v1.md) and [annotation codebook](research/codebook/v1.md)
- [Literature review](research/literature_review.md), [comparison matrix](research/literature_matrix.csv) and [bibliography](research/references.bib)
- [Data provenance](DATA_PROVENANCE.md), [data dictionary](research/data_dictionary.md) and [architecture](research/architecture.md)
- [Execution checklist](EXECUTION_CHECKLIST.md) and [reproduction notebook](research/notebooks/pilot_event_study.ipynb)
