"""Create an auditable snapshot, populate relational SQLite tables, and keep annotation features outcome-blind."""
import csv
import json
import re
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import date
from pathlib import Path

import pandas as pd
import yaml

from .corpus import ROOT, digest, load_corpus, near_duplicates
from .evaluation import benchmark
from .finance import analyze, summarize
from .nlp import VERSION, classify_relevance, extract, score
from .reporting import figures, summary_text
from .verification import graph, historical_credibility, lifecycle, reality_gap, retrieve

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


def _populate_sqlite(db_path: Path, snapshot: str, documents, events, claims, scores,
                     evidence, lifecycles, finances, credibility, graph_data, exclusions, experiment):
    if db_path.exists():
        db_path.unlink()
    schema = (Path(__file__).with_name("schema.sql")).read_text(encoding="utf-8")
    with closing(sqlite3.connect(db_path)) as db, db:
        db.executescript(schema)
        companies = {d["ticker"]: (d["ticker"], d["company"], d["sector"]) for d in documents}
        db.executemany("INSERT OR IGNORE INTO companies(ticker, company_name, sector) VALUES (?,?,?)",
                       companies.values())
        for d in documents:
            db.execute(
                "INSERT INTO documents(id,snapshot,ticker,title,initiative,publication_date,published_at,source_org,source_type,url,role,relevance_class,sha256,provenance,body) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (d["id"], snapshot, d["ticker"], d["title"], d["initiative"], d["date"], d.get("published_at"),
                 d["source_org"], d["source_type"], d["url"], d["role"], d.get("relevance_class", "material_ai_announcement"),
                 d["sha256"], d["provenance"], d["body"]),
            )
            for idx, ch in enumerate(d["chunks"]):
                db.execute("INSERT INTO document_chunks(id,document_id,chunk_index,start_offset,end_offset,page,text) VALUES (?,?,?,?,?,?,?)",
                           (ch["id"], d["id"], idx, ch["start"], ch["end"], ch.get("page"), ch["text"]))
        for ev in events:
            db.execute(
                "INSERT INTO announcements(id,snapshot,ticker,publication_date,category,dqi,pii,relevance_class,confound_review) VALUES (?,?,?,?,?,?,?,?,?)",
                (ev["id"], snapshot, ev["ticker"], ev["date"], ev["category"], ev["dqi"], ev["pii"],
                 ev.get("relevance_class", "material_ai_announcement"), ev.get("confound_review", "unreviewed")),
            )
        for c in claims:
            db.execute(
                "INSERT INTO claims(id,document_id,ticker,initiative,publication_date,claim_type,modality,binding_strength,metric,period,deadline,subject,action,object,quote,start_offset,end_offset,page,category,extraction_confidence,model_version) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (c["id"], c["document_id"], c["ticker"], c["initiative"], c["date"], c["type"], c["modality"],
                 c.get("binding_strength", "unspecified"), c["metric"], c["period"], c.get("deadline"),
                 c.get("subject"), c.get("action"), c.get("object"), c["quote"], c["start"], c["end"], c.get("page"),
                 c["category"], str(c.get("extraction_confidence", "")), c["model"]),
            )
        for s in scores:
            d = s["dimensions"]
            alt = s.get("alternative_indices", {})
            db.execute(
                "INSERT INTO disclosure_scores(claim_id,financial_specificity,implementation_maturity,commercial_evidence,commitment_clarity,verifiability,promotional_intensity,dqi,pii,dqi_financial_commercial,dqi_maturity_only,missing_flags_json,explanations_json,provenance) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (s["id"], d["financial_specificity"], d["implementation_maturity"], d["commercial_evidence"],
                 d["commitment_clarity"], d["verifiability"], d["promotional_intensity"], s["dqi"], s["pii"],
                 alt.get("financial_commercial", 0), alt.get("maturity_only", 0),
                 json.dumps(s["missing"]), json.dumps(s["explanations"]), s["provenance"]),
            )
        seen_ev = set()
        for e in evidence:
            if e["id"] not in seen_ev:
                db.execute("INSERT OR IGNORE INTO evidence(id,document_id,publication_date,ticker,quote,start_offset,end_offset,page,url) VALUES (?,?,?,?,?,?,?,?,?)",
                           (e["id"], e["document_id"], e["date"], e["ticker"], e["quote"], e["start"], e["end"], e.get("page"), e["url"]))
                seen_ev.add(e["id"])
            chk = e["checks"]
            db.execute(
                "INSERT OR IGNORE INTO claim_evidence_relationships(claim_id,evidence_id,rank_score,decision,stance,entity_check,initiative_check,metric_check,numerical_check,temporal_check,attribution_check,reason) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
                (e["claim_id"], e["id"], e["rank_score"], chk["decision"], chk.get("stance", "insufficient_evidence"),
                 chk["entity"], chk["initiative"], chk["financial_metric"], chk["numerical"],
                 chk["period"], chk["attribution"], chk["reason"]),
            )
        for lc in lifecycles:
            prev = None
            for tr in lc["history"]:
                db.execute("INSERT INTO claim_state_transitions(claim_id,transition_date,previous_state,new_state,source_id,reason) VALUES (?,?,?,?,?,?)",
                           (lc["claim_id"], tr["date"], prev, tr["state"], tr["source_id"], tr["reason"]))
                prev = tr["state"]
        for snap in credibility["snapshots"]:
            db.execute(
                "INSERT INTO company_credibility_snapshots(snapshot,ticker,as_of_date,assessable_claims,progress_count,contradiction_count,revision_count,shrunk_credibility_score,status) VALUES (?,?,?,?,?,?,?,?,?)",
                (snapshot, snap["ticker"], snap["as_of"], snap["assessable_claims"], snap["progress_count"],
                 snap["contradiction_count"], snap["revision_count"], snap["shrunk_credibility_score"], snap["status"]),
            )
        for fin in finances:
            db.execute(
                "INSERT INTO event_study_results(announcement_id,ticker,event_date,timing,alpha,beta,estimation_n,primary_car,alternate_primary_car,drift_car,volume_ratio_day_zero,overlap,same_day_count,clean_event,windows_json) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (fin["id"], fin["ticker"], fin["event_date"], fin["timing"], fin["alpha"], fin["beta"],
                 fin["estimation_n"], fin["windows"].get("primary"), fin.get("alternate_primary"),
                 fin["windows"].get("drift"), fin.get("volume_ratio_day_zero"), int(fin["overlap"]),
                 fin["same_day_count"], int(fin["clean_event"]), json.dumps(fin["windows"])),
            )
        for n in graph_data["nodes"]:
            db.execute("INSERT OR IGNORE INTO knowledge_graph_nodes(id,label,kind,node_date) VALUES (?,?,?,?)",
                       (n["id"], n["label"], n["kind"], n.get("date")))
        for ed in graph_data["edges"]:
            db.execute("INSERT OR IGNORE INTO knowledge_graph_edges(id,source_id,target_id,relation,edge_date) VALUES (?,?,?,?,?)",
                       (ed["id"], ed["source"], ed["target"], ed["relation"], ed.get("date")))
        for ex in exclusions:
            db.execute("INSERT INTO data_quality_issues(snapshot,record_id,issue_type,detail_json) VALUES (?,?,?,?)",
                       (snapshot, str(ex.get("id", "unknown")), str(ex.get("reason", "issue")), json.dumps(ex)))
        for res in experiment["results"]:
            db.execute("INSERT INTO model_experiments(snapshot,experiment_name,model_name,split_type,metrics_json,provenance) VALUES (?,?,?,?,?,?)",
                       (snapshot, "retrieval_probe", res["model"], "curated_probes", json.dumps(res), "provisional_curated"))


def market_fingerprint(path, as_of):
    """Hash the market content the analysis can use, independent of download formatting."""
    if path.name == "nifty50.csv":
        frame = pd.read_csv(path, usecols=["Date", "Close"], dtype={"Date": str})
        return digest(frame[frame["Date"] <= as_of].sort_values("Date").to_csv(index=False).encode())
    data = json.loads(path.read_bytes())["data"]
    if path.name.endswith(".ohlcv.json"):
        keep = ("date", "close", "prev_close", "volume")
        rows = sorted(tuple(r.get(k) for k in keep) for r in data if r["date"] <= as_of)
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
    tickers |= {new for old, new in config.get("symbol_successors", {}).items() if old in tickers}
    market_manifest = market / "manifest.csv"
    raw_files = sorted(p for p in market.glob("*") if p.name == "nifty50.csv" or
                       (p.name.split(".")[0] in tickers and p.name.endswith((".ohlcv.json", ".actions.json"))))
    scripts = [Path(__file__).with_name(name) for name in
               ("corpus.py", "nlp.py", "verification.py", "finance.py", "inference.py", "evaluation.py",
                "reporting.py", "pipeline.py")]
    # Text inputs are hashed after line-ending normalisation so Windows and Unix checkouts agree.
    # Market files are hashed as canonical content up to the as-of date, so a fresh download of the
    # same history verifies even when the provider appends later rows or reformats the file.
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
        exclusions.extend(near_duplicates(documents))
        claims, scores, events = [], [], []
        for document in documents:
            rel = classify_relevance(document["body"], document.get("role"))
            document["relevance_class"] = rel["label"]
            document["relevance_confidence"] = rel["confidence"]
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
        credibility = historical_credibility(events, claims, lifecycles, config["as_of"])
        gap_rows = reality_gap(events, lifecycles)
        graph_data = graph(documents, claims, evidence, finances)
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
        gen_figs = figures(output, events, finances, financial_summary, experiment, lifecycles)
        summary = {"snapshot": snapshot, "as_of": config["as_of"], "companies": len({d["ticker"] for d in documents}),
                   "documents": len(documents), "announcements": len(events), "claims": len(claims),
                   "candidate_evidence": len(evidence), "documented_progress": progress["documented_progress"],
                   "states": dict(progress), "independent_annotations": 0, "finance": financial_summary,
                   "benchmark": experiment, "credibility": credibility, "reality_gap": gap_rows,
                   "generated_figures": gen_figs, "synthetic_in_empirical_corpus": 0}
        payloads = {"summary": summary, "documents": documents, "announcements": events, "claims": claims,
                    "scores": scores, "evidence": evidence, "lifecycles": lifecycles,
                    "financial_events": finances, "exclusions": exclusions, "market_provenance": references,
                    "document_provenance": provenance, "graph": graph_data,
                    "credibility": credibility["snapshots"], "reality_gap": gap_rows}
        for name, value in payloads.items():
            write_json(output / (name + ".json"), value)
        for name in ("announcements", "claims", "scores", "evidence", "lifecycles", "exclusions",
                     "market_provenance", "document_provenance", "credibility", "reality_gap"):
            write_table(output / name, payloads[name])
        write_table(output / "event_returns", [row for event in finances for row in event["path"]])
        write_table(output / "event_aar", financial_summary["aar_path"])
        write_table(output / "event_cars", [{k: v for k, v in e.items() if k != "path"} for e in finances])
        write_table(output / "benchmark_cases", experiment["cases"])
        write_table(output / "benchmark_results", experiment["results"])
        write_table(output / "benchmark_ablations", experiment["ablations"])
        write_table(output / "challenge_cases", experiment["challenge_cases"])
        _populate_sqlite(output / "ledger.sqlite3", snapshot, documents, events, claims, scores,
                         evidence, lifecycles, finances, credibility, graph_data, exclusions, experiment)
        (output / "RESULTS.md").write_text(summary_text(summary), encoding="utf-8")
        outputs = {p.name: digest(p.read_bytes()) for p in sorted(output.iterdir())
                   if p.is_file() and p != lock and p.name != "ledger.sqlite3"}
        write_json(manifest, {"snapshot": snapshot, "as_of": config["as_of"], "model": VERSION,
                              "study_settings": config, "input_sha256": inputs, "output_sha256": outputs,
                              "raw_prices": "External local-use data. Reproduction links in market_provenance.csv."})
        return summary
    finally:
        lock.unlink()
