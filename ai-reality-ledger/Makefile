PYTHON ?= python

.PHONY: setup market-data pipeline test dev frontend build
setup:
	$(PYTHON) -m pip install -r requirements.txt
	npm --prefix frontend ci

market-data:
	$(PYTHON) scripts/acquire_market.py INFY WIPRO TCS RELIANCE TATACOMM HCLTECH TECHM BHARTIARTL LTIM COFORGE PERSISTENT MPHASIS OFSS

pipeline:
	$(PYTHON) scripts/run_research_pipeline.py

test:
	$(PYTHON) -m pytest -q

dev:
	$(PYTHON) -m uvicorn backend.api:app --host 127.0.0.1 --port 8000

frontend:
	npm --prefix frontend run dev -- --hostname 127.0.0.1 --port 3000

build:
	npm --prefix frontend run build
