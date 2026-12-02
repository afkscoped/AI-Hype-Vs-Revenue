"""Create an auditable snapshot and keep annotation features outcome-blind."""
import csv
import json
import re
from collections import Counter
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

from .corpus import ROOT, digest, load_corpus
from .evaluation import benchmark
from .finance import analyze, summarize
from .nlp import VERSION, extract, score
from .reporting import figures, summary_text
from .verification import graph, lifecycle, retrieve

CORPUS = ROOT / "data/corpus/disclosures.json"
CASES = ROOT / "data/annotations/retrieval_cases.json"
DEFAULT_CONFIG = ROOT / "configs/research.yaml"
DEFAULT_MARKET = ROOT / "data/market/private"


def snapshot_path(snapshot):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,49}", snapshot):
        raise ValueError("Snapshot names use lowercase letters, digits and internal hyphens.")
    return ROOT / "data/exports" / snapshot


def write_json(path, value):
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")
    temp.replace(path)


def write_table(path, records):
    frame = pd.DataFrame(records)
    for key in frame:
        frame[key] = frame[key].map(lambda x: json.dumps(x, ensure_ascii=False, sort_keys=True)
                                   if isinstance(x, (list, dict)) else x)
    frame.to_csv(path.with_suffix(".csv"), index=False, encoding="utf-8")
    frame.to_parquet(path.with_suffix(".parquet"), index=False)


def market_fingerprint(path, as_of):
    """Hash the market content the analysis can use, independent of download formatting."""
    if path.name == "nifty50.csv":
        frame = pd.read_csv(path, usecols=["Date", "Close"], dtype={"Date": str})
        rows = frame[frame["Date"] <= as_of].sort_values("Date").to_csv(index=False)
        return digest(rows.encode())
    data = json.loads(path.read_bytes())["data"]
    if path.name.endswith(".ohlcv.json"):
        keep = ("date", "close", "prev_close", "volume")
        rows = sorted((tuple(r.get(k) for k in keep) for r in data if r["date"] <= as_of))
    else:
        keep = ("exchange", "ex_date", "type")
        rows = sorted({tuple(str(r.get(k)) for k in keep) for r in data
                       if r.get("exchange") == "NSE" and r.get("ex_date") and r["ex_date"] <= as_of})
    return digest(json.dumps(rows, separators=(",", ":")).encode())


def run(path=DEFAULT_CONFIG, market=DEFAULT_MARKET, snapshot=None):
    config = yaml.safe_load(path.read_text(encoding="utf-8"))
    snapshot = snapshot or config["snapshot"]
    output = snapshot_path(snapshot)
    output.mkdir(parents=True, exist_ok=True)
    corpus_path = ROOT / config["corpus"] if config.get("corpus") else CORPUS
    source_rows = json.loads(corpus_path.read_text(encoding="utf-8-sig"))
    tickers = {row["ticker"] for row in source_rows if row["role"] == "announcement"}
    tickers |= {t for group in config.get("sector_peers", {}).values() for t in group}
    market_manifest = market / "manifest.csv"
    raw_files = sorted(p for p in market.glob("*") if p.name == "nifty50.csv" or
                       (p.name.split(".")[0] in tickers and p.name.endswith((".ohlcv.json", ".actions.json"))))
    scripts = [Path(__file__).with_name(name) for name in ("corpus.py", "nlp.py", "verification.py", "finance.py",
               "inference.py", "evaluation.py", "reporting.py", "pipeline.py")]
    # Text inputs are hashed after line-ending normalisation so Windows and Unix checkouts agree.
    # Market files are hashed as canonical content up to the as-of date, so a fresh download of
    # the same history verifies even when the provider appends later rows or reorders fields.
    inputs = {p.name: digest(p.read_bytes().replace(b"\r\n", b"\n")) for p in [path, corpus_path, CASES, *scripts]}
    inputs |= {p.name: market_fingerprint(p, config["as_of"]) for p in raw_files}
    manifest = output / "manifest.json"
    if manifest.exists():
        sealed = json.loads(manifest.read_text(encoding="utf-8"))
        if sealed["input_sha256"] != inputs:
            raise ValueError("Snapshot already sealed with different inputs. Provide a new --snapshot name.")
        for name, checksum in sealed.get("output_sha256", {}).items():
            if not (output / name).exists() or digest((output / name).read_bytes()) != checksum:
                raise ValueError(f"Sealed output requires repair from a clean rerun: {name}")
        return json.loads((output / "summary.json").read_text(encoding="utf-8"))
    lock = output / ".running"
    with lock.open("x"):
        pass
    try:
        cutoff = date.fromisoformat(config["as_of"])
        documents, exclusions = load_corpus(corpus_path, cutoff)
        claims, scores, events = [], [], []
        for document in documents:
            extracted = extract(document)
            scored = [score(claim) for claim in extracted]
            claims.extend(extracted)
            scores.extend(scored)
            if document["role"] != "announcement" or not config["study_start"] <= document["date"] <= config["study_end"]:
                continue
            if not extracted:
                exclusions.append({"id": document["id"], "reason": "no_ai_claim_extracted"})
                continue
            dimensions = {k: round(sum(s["dimensions"][k] for s in scored) / len(scored), 3)
                          for k in scored[0]["dimensions"]}
            events.append({**{k: v for k, v in document.items() if k not in ("body", "chunks")},
                           "claim_ids": [claim["id"] for claim in extracted],
                           "dqi": round(sum(s["dqi"] for s in scored) / len(scored), 2),
                           "pii": round(sum(s["pii"] for s in scored) / len(scored), 2),
                           "category": max(claim["category"] for claim in extracted),
                           "elapsed_follow_up_months": [months for months in (3, 6, 12)
                               if pd.Timestamp(document["date"]) + pd.DateOffset(months=months) <= pd.Timestamp(cutoff)],
                           "dimensions": dimensions})
        evidence, lifecycles = [], []
        for claim in claims:
            records = retrieve(claim, documents, config["as_of"])
            evidence.extend(records)
            lifecycles.append(lifecycle(claim, records, config["as_of"]))
        experiment = benchmark(CASES, claims, documents, config["as_of"])
        finances, finance_exclusions = analyze(events, market, config)
        exclusions.extend(finance_exclusions)
        financial_summary = summarize(finances, config)
        finances = [{k: v for k, v in row.items() if not k.startswith("_")} for row in finances]
        provenance = [{k: v for k, v in doc.items() if k not in ("body", "chunks")} for doc in documents]
        references = []
        if market_manifest.exists():
            with market_manifest.open(encoding="utf-8", newline="") as stream:
                references = [r for r in csv.DictReader(stream) if r["file"] in inputs]
        for record in references:
            if digest((market / record["file"]).read_bytes()) != record["sha256"]:
                raise ValueError(f"Market manifest hash mismatch for {record['file']}")
            record["content_sha256"] = inputs[record["file"]]
        progress = Counter(row["state"] for row in lifecycles)
        summary = {"snapshot": snapshot, "as_of": config["as_of"], "companies": len({d["ticker"] for d in documents}),
                   "documents": len(documents), "announcements": len(events), "claims": len(claims),
                   "candidate_evidence": len(evidence), "documented_progress": progress["documented_progress"],
                   "states": dict(progress), "independent_annotations": 0, "finance": financial_summary,
                   "benchmark": experiment, "synthetic_in_empirical_corpus": 0}
        payloads = {"summary": summary, "documents": documents, "announcements": events, "claims": claims,
                    "scores": scores, "evidence": evidence, "lifecycles": lifecycles,
                    "financial_events": finances, "exclusions": exclusions, "market_provenance": references,
                    "document_provenance": provenance, "graph": graph(documents, claims, evidence)}
        for name, value in payloads.items():
            write_json(output / (name + ".json"), value)
        for name in ("announcements", "claims", "scores", "evidence", "lifecycles", "exclusions",
                     "market_provenance", "document_provenance"):
            write_table(output / name, payloads[name])
        write_table(output / "event_returns", [row for event in finances for row in event["path"]])
        write_table(output / "event_cars", [{k: v for k, v in e.items() if k != "path"} for e in finances])
        write_table(output / "benchmark_cases", experiment["cases"])
        write_table(output / "benchmark_results", experiment["results"])
        figures(output, events, finances, financial_summary, experiment)
        (output / "RESULTS.md").write_text(summary_text(summary), encoding="utf-8")
        outputs = {p.name: digest(p.read_bytes()) for p in sorted(output.iterdir()) if p.is_file() and p != lock}
        write_json(manifest, {"snapshot": snapshot, "as_of": config["as_of"], "model": VERSION,
                              "study_settings": config, "input_sha256": inputs, "output_sha256": outputs,
                              "raw_prices": "External local-use data. Reproduction links in market_provenance.csv."})
        return summary
    finally:
        lock.unlink()
