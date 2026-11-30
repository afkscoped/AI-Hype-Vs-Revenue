"""Local FastAPI interface for sealed research artifacts and review submissions."""
import json
import os
import re
import sqlite3
from contextlib import closing
from datetime import date, datetime, timezone
from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from typing import Literal

from .corpus import ROOT, digest, document_text, identifier
from .nlp import extract, score
from .pipeline import snapshot_path
from .verification import lifecycle, retrieve

app = FastAPI(title="AI Reality Ledger", version="1.0", description="Local research snapshot and human review API.")
app.add_middleware(
    CORSMiddleware, allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["GET", "POST"], allow_headers=["content-type"],
)
EXPORTS = {
    "announcements.csv", "announcements.parquet", "claims.csv", "claims.parquet",
    "evidence.csv", "evidence.parquet", "scores.csv", "scores.parquet", "event_cars.csv",
    "event_cars.parquet", "event_returns.csv", "event_returns.parquet", "lifecycles.csv",
    "document_provenance.csv", "market_provenance.csv", "exclusions.csv", "benchmark_cases.csv",
    "benchmark_results.csv", "manifest.json", "market_path.svg", "primary_event_cars.svg",
    "retrieval_probe.svg", "disclosure_scores.svg", "RESULTS.md",
}
RESEARCH = {
    "protocol": "research/protocol/v1.md", "codebook": "research/codebook/v1.md",
    "manuscript": "research/manuscript/pilot.md", "literature": "research/literature_review.md",
    "references": "research/references.bib", "matrix": "research/literature_matrix.csv",
    "status": "RESEARCH_STATUS.md", "provenance": "DATA_PROVENANCE.md",
}
MAX_UPLOAD = 5 * 1024 * 1024


def active_snapshot() -> str:
    return os.environ.get("LEDGER_SNAPSHOT", "pilot-v2")


@lru_cache
def artifact(snapshot, name):
    directory = snapshot_path(snapshot)
    if not (directory / "manifest.json").is_file():
        raise HTTPException(503, "Build a sealed research snapshot first.")
    path = directory / (name + ".json")
    if not path.is_file():
        raise HTTPException(503, "Snapshot artifact is missing.")
    return json.loads(path.read_text(encoding="utf-8"))


def read(name):
    return artifact(active_snapshot(), name)


def find(rows, key):
    for row in rows:
        if row["id"] == key:
            return row
    raise HTTPException(404, "Record not found.")


@app.get("/health")
def health():
    return {"status": "ok", "snapshot": active_snapshot(),
            "ready": (snapshot_path(active_snapshot()) / "manifest.json").is_file()}


@app.get("/api/overview")
def overview():
    return read("summary")


@app.get("/api/companies")
def companies():
    rows = {}
    for event in read("announcements"):
        rows[event["ticker"]] = {k: event[k] for k in ("ticker", "company", "sector")}
    return [rows[key] for key in sorted(rows)]


@app.get("/api/announcements")
def announcements(query: str = "", ticker: str = "", category: int | None = Query(None, ge=1, le=5)):
    query = query.casefold()
    return [event for event in reversed(read("announcements"))
            if (not ticker or ticker.upper() == event["ticker"]) and
            (category is None or category == event["category"]) and
            (not query or query in " ".join(event[key] for key in ("title", "ticker", "initiative", "company")).casefold())]


@app.get("/api/announcements/{event_id}")
def announcement(event_id: str):
    event = find(read("announcements"), event_id)
    claim_set = set(event["claim_ids"])
    return {
        "event": event, "claims": [c for c in read("claims") if c["id"] in claim_set],
        "scores": [s for s in read("scores") if s["id"] in claim_set],
        "lifecycles": [l for l in read("lifecycles") if l["claim_id"] in claim_set],
        "market": next((x for x in read("financial_events") if x["id"] == event_id), None),
    }


@app.get("/api/claims")
def claims():
    return read("claims")


@app.get("/api/claims/{claim_id}/evidence")
def claim_evidence(claim_id: str, as_of: date | None = None, mode: Literal["ex_ante", "ex_post"] = "ex_post"):
    claim = find(read("claims"), claim_id)
    cutoff = read("summary")["as_of"]
    selected = as_of.isoformat() if as_of else claim["date"] if mode == "ex_ante" else cutoff
    if selected > cutoff or (mode == "ex_post" and selected < claim["date"]):
        raise HTTPException(422, f"Choose a cutoff from {claim['date']} through {cutoff} for ex-post mode.")
    rows = retrieve(claim, read("documents"), selected, mode)
    return {"claim": claim, "as_of": selected, "mode": mode, "evidence": rows,
            "lifecycle": lifecycle(claim, rows, selected) if mode == "ex_post" else None}


@app.get("/api/graph")
def knowledge_graph(ticker: str = "", as_of: date | None = None):
    data = read("graph")
    edges = [edge for edge in data["edges"] if not as_of or edge["date"] <= as_of.isoformat()]
    if ticker:
        ids = {ticker.upper()}
        for _ in range(2):
            ids.update({edge["target"] for edge in edges if edge["source"] in ids})
        edges = [edge for edge in edges if edge["source"] in ids and edge["target"] in ids]
    ids = {edge[key] for edge in edges for key in ("source", "target")}
    return {"nodes": [node for node in data["nodes"] if node["id"] in ids], "edges": edges}


@app.get("/api/finance")
def finance():
    return {"summary": read("summary")["finance"], "events": read("financial_events")}


@app.get("/api/observatory")
def observatory():
    states = {row["claim_id"]: row for row in read("lifecycles")}
    market = {row["id"]: row for row in read("financial_events")}
    rows = []
    for event in read("announcements"):
        event_states = [states[claim_id] for claim_id in event["claim_ids"]]
        returns = market.get(event["id"], {}).get("windows", {})
        rows.append({
            "id": event["id"], "title": event["title"], "dqi": event["dqi"], "pii": event["pii"],
            "claim_count": len(event_states),
            "progress_count": sum(item["state"] == "documented_progress" for item in event_states),
            "evidence_coverage_count": sum(item["follow_up_count"] > 0 for item in event_states),
            "elapsed_follow_up_months": event["elapsed_follow_up_months"],
            "primary_car": returns.get("primary"), "drift_car": returns.get("drift"),
        })
    return rows


@app.get("/api/benchmarks")
def benchmarks():
    return read("summary")["benchmark"]


@app.post("/api/analyze")
def analyze_upload(
    publication: date = Form(...), issuer: str = Form(...), initiative: str = Form("Imported disclosure"),
    ticker: str = Form("LOCAL"), excerpt: str = Form(""), file: UploadFile | None = File(None),
):
    ticker = ticker.strip().upper()
    issuer, initiative = issuer.strip(), initiative.strip() or "Imported disclosure"
    if not re.fullmatch(r"[A-Z0-9&.-]{1,20}", ticker) or not issuer or len(issuer) > 160 or len(initiative) > 160:
        raise HTTPException(422, "Supply a valid issuer, ticker and initiative.")
    if file:
        raw = file.file.read(MAX_UPLOAD + 1)
        filename = Path(file.filename or "").name
    else:
        raw, filename = excerpt.encode(), "pasted.txt"
    if not raw or len(raw) > MAX_UPLOAD:
        raise HTTPException(413 if raw else 422, "Upload a nonempty file of up to 5 MiB or paste text.")
    try:
        pages = document_text(raw, filename)
    except Exception as error:
        raise HTTPException(422, "The file could not be parsed as text, HTML or a text-layer PDF.") from error
    if not any(page for _, page in pages):
        raise HTTPException(422, "No text layer was found in this document.")
    if sum(len(page) for _, page in pages) > 400_000:
        raise HTTPException(413, "The extracted text exceeds 400,000 characters.")
    sha = digest(raw)
    doc = {"id": identifier(sha, ticker, issuer, initiative, publication.isoformat()), "ticker": ticker,
           "company": issuer, "initiative": initiative, "date": publication.isoformat(), "chunks": [],
           "body": "\n".join(page for _, page in pages)}
    offset = 0
    for page, text in pages:
        start = 0
        while start < len(text):
            end = min(len(text), start + 1800)
            if end < len(text):
                space = text.rfind(" ", start, end)
                if space > start:
                    end = space
            chunk = text[start:end]
            absolute = offset + start
            doc["chunks"].append({"id": identifier(doc["id"], str(absolute)), "text": chunk,
                                  "start": absolute, "end": absolute + len(chunk), "page": page})
            start = end + int(end < len(text) and text[end] == " ")
        offset += len(text) + 1
    items = extract(doc)
    return {"claims": items, "scores": [score(item) for item in items], "sha256": sha,
            "filename": filename, "text": doc["body"], "provenance": "user supplied, session only"}


class Annotation(BaseModel):
    claim_id: str
    reviewer: str = Field(min_length=1, max_length=100)
    label: Literal["accurate", "needs_revision", "insufficient_context"]
    note: str = Field(default="", max_length=2400)


def review_db():
    requested = os.environ.get("LEDGER_REVIEW_DB")
    db_path = Path(requested) if requested else ROOT / "data/reviews.sqlite3"
    connection = sqlite3.connect(db_path, timeout=5)
    connection.row_factory = sqlite3.Row
    connection.executescript((Path(__file__).with_name("schema.sql")).read_text(encoding="utf-8"))
    return connection


@app.get("/api/annotations")
def annotations():
    with closing(review_db()) as db:
        return [dict(row) for row in db.execute(
            "SELECT * FROM annotation WHERE snapshot = ? ORDER BY submitted_at DESC", (active_snapshot(),)
        )]


@app.post("/api/annotations", status_code=201)
def add_annotation(item: Annotation):
    find(read("claims"), item.claim_id)
    reviewer = item.reviewer.strip()
    if not reviewer:
        raise HTTPException(422, "Reviewer identifier is required.")
    snapshot = active_snapshot()
    annotation_id = identifier(snapshot, item.claim_id, reviewer)
    with closing(review_db()) as db, db:
        db.execute(
            "INSERT INTO annotation(id,snapshot,claim_id,reviewer,label,note,submitted_at) VALUES (?,?,?,?,?,?,?) "
            "ON CONFLICT(snapshot,claim_id,reviewer) DO UPDATE SET label=excluded.label, "
            "note=excluded.note, submitted_at=excluded.submitted_at",
            (annotation_id, snapshot, item.claim_id, reviewer, item.label, item.note,
             datetime.now(timezone.utc).isoformat()),
        )
    return {"id": annotation_id, "provenance": "user_submitted_unadjudicated"}


@app.get("/api/exports")
def exports():
    output = snapshot_path(active_snapshot())
    return [name for name in sorted(EXPORTS) if (output / name).is_file()]


@app.get("/api/exports/{name}")
def export(name: str):
    path = snapshot_path(active_snapshot()) / name
    if name not in EXPORTS or not path.is_file():
        raise HTTPException(404, "Export not found.")
    return FileResponse(path, filename=name)


@app.get("/api/research")
def research():
    return [name for name, file in RESEARCH.items() if (ROOT / file).is_file()]


@app.get("/api/research/{name}")
def research_file(name: str):
    if name not in RESEARCH or not (path := ROOT / RESEARCH[name]).is_file():
        raise HTTPException(404, "Research file not found.")
    return FileResponse(path, filename=path.name)
