"""Reproducible diagnostics for explicitly provisional relevance cases."""
import json

from .verification import retrieve


def benchmark(cases_path, claims, documents, cutoff):
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    by_source = {}
    for claim in claims:
        by_source.setdefault(claim["document_id"], claim)
    variants = [
        ("Unfiltered BM25", "lexical_baseline", "bm25"),
        ("As-of BM25", "ex_post", "bm25"),
        ("As-of char TF-IDF", "ex_post", "tfidf"),
        ("Temporal hybrid", "ex_post", "hybrid"),
    ]
    rows = []
    for title, mode, ranker in variants:
        for case in cases:
            source = by_source.get(case["event"])
            row = {"model": title, **case, "rank": None, "results": [], "status": "evaluated"}
            if source is None or case["cutoff"] > cutoff:
                rows.append({**row, "status": "case_unavailable"})
                continue
            top = retrieve(source, documents, case["cutoff"], mode, ranker)
            ranked = [result["document_id"] for result in top]
            row["results"] = ranked
            row["rank"] = ranked.index(case["positive"]) + 1 if case["positive"] in ranked else None
            rows.append(row)
    results = []
    for title, _, _ in variants:
        cases_done = [x for x in rows if x["model"] == title and x["status"] == "evaluated"]
        n = len(cases_done)
        if n:
            ranks = [case["rank"] for case in cases_done]
            results.append({"model": title, "n": n, "recall_at_1": sum(r == 1 for r in ranks) / n,
                            "recall_at_3": sum(r is not None and r <= 3 for r in ranks) / n,
                            "mrr_at_8": sum(1 / r for r in ranks if r is not None) / n})
    return {"status": "provisional case study", "independent_annotations": 0,
            "limitations": "Hand-selected source-link probes overlap the corpus curation and initiative mappings. "
                           "Metrics diagnose this implementation on these probes only.",
            "results": results, "cases": rows,
            "skipped": {"supervised": "No independent labels or adequate group holdouts",
                        "encoder": "No frozen transformer model evaluation",
                        "standard_rag": "No independently annotated verification corpus"}}
