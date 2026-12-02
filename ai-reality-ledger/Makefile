PYTHON ?= python

.PHONY: setup market-data pipeline ingest preprocess extract score index verify graph event-study benchmark robustness report test dev frontend build

setup:
	$(PYTHON) -m pip install -r requirements.txt
	npm --prefix frontend ci

market-data:
	$(PYTHON) scripts/acquire_market.py --refresh

pipeline:
	$(PYTHON) scripts/run_research_pipeline.py

ingest preprocess extract score index verify graph event-study benchmark robustness report:
	$(PYTHON) scripts/run_research_pipeline.py

test:
	$(PYTHON) -m pytest tests/test_research.py --basetemp=tmp/pytest -q

dev:
	$(PYTHON) -m uvicorn backend.api:app --host 127.0.0.1 --port 8000

frontend:
	npm --prefix frontend run dev -- --hostname 127.0.0.1 --port 3000

build:
	npm --prefix frontend run build
