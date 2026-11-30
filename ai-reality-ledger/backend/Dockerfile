FROM python:3.12-slim
WORKDIR /ledger
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY backend backend
COPY research research
COPY data/exports/pilot-v2 data/exports/pilot-v2
COPY DATA_PROVENANCE.md RESEARCH_STATUS.md ./
RUN mkdir reviews
CMD ["python", "-m", "uvicorn", "backend.api:app", "--host", "0.0.0.0", "--port", "8000"]
