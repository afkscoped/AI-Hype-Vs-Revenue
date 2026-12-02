"""Reproducible diagnostics: retrieval benchmarks, grouped supervised baselines, ablations, and synthetic challenge cases."""
import json
import time

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GroupKFold

from .corpus import normalize
from .nlp import extract
from .verification import assess, retrieve


def _supervised_baseline(claims: list[dict]) -> dict:
    """Leakage-resistant issuer-grouped and chronological baselines on provisional machine labels."""
    if len(claims) < 12 or len({c["type"] for c in claims}) < 2:
        return {"status": "skipped", "reason": "Insufficient claim diversity for grouped supervised split."}
    texts = [c["quote"] for c in claims]
    labels = [c["type"] for c in claims]
    groups = [c["ticker"] for c in claims]

    # Issuer-grouped 3-fold CV (fit TF-IDF strictly inside each fold!)
    n_splits = min(3, len(set(groups)))
    if n_splits < 2:
        return {"status": "skipped", "reason": "Insufficient unique issuers for GroupKFold."}
    gkf = GroupKFold(n_splits=n_splits)
    y_true_grp, y_pred_grp = [], []
    for tr_idx, te_idx in gkf.split(texts, labels, groups):
        tr_labels = [labels[i] for i in tr_idx]
        if len(set(tr_labels)) < 2:
            continue
        vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
        X_tr = vec.fit_transform([texts[i] for i in tr_idx])
        X_te = vec.transform([texts[i] for i in te_idx])
        clf = LogisticRegression(max_iter=500, random_state=42)
        clf.fit(X_tr, tr_labels)
        preds = clf.predict(X_te)
        y_true_grp.extend([labels[i] for i in te_idx])
        y_pred_grp.extend(preds.tolist())

    # Chronological split: train < 2025-01-01, test >= 2025-01-01
    tr_chron = [i for i, c in enumerate(claims) if c["date"] < "2025-01-01"]
    te_chron = [i for i, c in enumerate(claims) if c["date"] >= "2025-01-01"]
    chron_metrics = {"status": "skipped"}
    if len(tr_chron) >= 6 and len(te_chron) >= 4 and len({labels[i] for i in tr_chron}) >= 2:
        vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
        X_tr = vec.fit_transform([texts[i] for i in tr_chron])
        X_te = vec.transform([texts[i] for i in te_chron])
        clf = LogisticRegression(max_iter=500, random_state=42)
        clf.fit(X_tr, [labels[i] for i in tr_chron])
        preds = clf.predict(X_te)
        yt = [labels[i] for i in te_chron]
        chron_metrics = {
            "status": "evaluated",
            "train_n": len(tr_chron), "test_n": len(te_chron),
            "accuracy": round(float(accuracy_score(yt, preds)), 4),
            "macro_f1": round(float(f1_score(yt, preds, average="macro", zero_division=0)), 4),
        }

    return {
        "status": "evaluated_on_provisional_machine_labels",
        "provenance": "machine_generated_provisional_splits",
        "note": "Evaluates how closely TF-IDF+LogReg reproduces rule-derived claim types under leakage-resistant splits; not independent human accuracy.",
        "issuer_grouped_cv": {
            "folds": n_splits, "n": len(y_true_grp),
            "accuracy": round(float(accuracy_score(y_true_grp, y_pred_grp)), 4) if y_true_grp else None,
            "macro_f1": round(float(f1_score(y_true_grp, y_pred_grp, average="macro", zero_division=0)), 4) if y_true_grp else None,
        },
        "chronological_split": chron_metrics,
    }


def _ablation_suite(cases: list[dict], by_source: dict, documents: list[dict], cutoff: str) -> list[dict]:
    variants = [
        ("Full proposed system", {}),
        ("Without temporal filtering", {"use_temporal_filter": False}),
        ("Without entity matching", {"use_entity_match": False}),
        ("Without numerical checking", {"use_numerical_check": False}),
        ("Without metric checking", {"use_metric_check": False}),
        ("Without BM25 lexical", {"use_bm25": False}),
        ("Without dense LSA semantic", {"use_dense": False}),
        ("Without cross-feature reranker", {"use_reranker": False}),
        ("Without abstention guard", {"use_abstention": False}),
    ]
    out = []
    for name, toggles in variants:
        t0 = time.perf_counter()
        ranks = []
        for case in cases:
            src = by_source.get(case["event"])
            if src is None or case["cutoff"] > cutoff:
                continue
            top = retrieve(src, documents, case["cutoff"], "ex_post", "hybrid", toggles=toggles)
            ranked = [r["document_id"] for r in top]
            ranks.append(ranked.index(case["positive"]) + 1 if case["positive"] in ranked else None)
        elapsed_ms = round((time.perf_counter() - t0) * 1000, 2)
        n = len(ranks)
        out.append({
            "variant": name, "n": n,
            "recall_at_1": round(sum(r == 1 for r in ranks) / n, 4) if n else 0.0,
            "recall_at_3": round(sum(r is not None and r <= 3 for r in ranks) / n, 4) if n else 0.0,
            "mrr_at_8": round(sum(1 / r for r in ranks if r is not None) / n, 4) if n else 0.0,
            "latency_ms": elapsed_ms,
        })
    return out


def _synthetic_challenge_cases() -> list[dict]:
    """Isolated synthetic challenge cases (never mixed into empirical corpus)."""
    cases = [
        {
            "id": "SYN_TCV_VS_REV",
            "category": "Revenue vs TCV",
            "claim_text": "We target ₹100 crore in AI platform revenue by 2026.",
            "evidence_text": "The company reported ₹120 crore in total contract value bookings for AI services.",
            "claim_date": "2024-01-10", "ev_date": "2025-01-10",
            "claim_ticker": "SYN", "ev_ticker": "SYN",
            "claim_init": "AlphaAI", "ev_init": "AlphaAI",
            "expected_not_progress": True,
        },
        {
            "id": "SYN_PLAN_VS_ACTUAL",
            "category": "Planned vs Completed Investment",
            "claim_text": "We committed to investing $100 million in AI capabilities over three years.",
            "evidence_text": "The company plans to invest $100 million in AI labs next year.",
            "claim_date": "2024-01-10", "ev_date": "2025-01-10",
            "claim_ticker": "SYN", "ev_ticker": "SYN",
            "claim_init": "AlphaAI", "ev_init": "AlphaAI",
            "expected_not_progress": True,
        },
        {
            "id": "SYN_WRONG_COMPANY",
            "category": "Wrong Entity / Subsidiary",
            "claim_text": "Company A launched AlphaAI platform for enterprise clients.",
            "evidence_text": "Company B launched AlphaAI platform and reported commercial adoption.",
            "claim_date": "2024-01-10", "ev_date": "2025-01-10",
            "claim_ticker": "COMPA", "ev_ticker": "COMPB",
            "claim_init": "AlphaAI", "ev_init": "AlphaAI",
            "expected_not_progress": True,
        },
        {
            "id": "SYN_NON_BINDING_MOU",
            "category": "Non-binding MoU",
            "claim_text": "Company A launched AlphaAI platform for cloud automation.",
            "evidence_text": "Company A signed a non-binding memorandum of understanding for AlphaAI cloud.",
            "claim_date": "2024-01-10", "ev_date": "2025-01-10",
            "claim_ticker": "COMPA", "ev_ticker": "COMPA",
            "claim_init": "AlphaAI", "ev_init": "AlphaAI",
            "expected_not_progress": True,
        },
        {
            "id": "SYN_NEGATED_PROGRESS",
            "category": "Negated Launch",
            "claim_text": "Company A plans to launch AlphaAI assistant.",
            "evidence_text": "Company A has not launched the AlphaAI assistant yet.",
            "claim_date": "2024-01-10", "ev_date": "2025-01-10",
            "claim_ticker": "COMPA", "ev_ticker": "COMPA",
            "claim_init": "AlphaAI", "ev_init": "AlphaAI",
            "expected_not_progress": True,
        },
        {
            "id": "SYN_REVISION",
            "category": "Project Revision",
            "claim_text": "Company A plans to launch AlphaAI assistant.",
            "evidence_text": "Company A revised and delayed the AlphaAI rollout timeline.",
            "claim_date": "2024-01-10", "ev_date": "2025-01-10",
            "claim_ticker": "COMPA", "ev_ticker": "COMPA",
            "claim_init": "AlphaAI", "ev_init": "AlphaAI",
            "expected_not_progress": True,
        },
        {
            "id": "SYN_CURRENCY_MISMATCH",
            "category": "Currency Unit Mismatch",
            "claim_text": "Company A committed to investing ₹500 crore in AlphaAI.",
            "evidence_text": "Company A invested $50 million in AlphaAI infrastructure.",
            "claim_date": "2024-01-10", "ev_date": "2025-01-10",
            "claim_ticker": "COMPA", "ev_ticker": "COMPA",
            "claim_init": "AlphaAI", "ev_init": "AlphaAI",
            "expected_numeric_incomparable": True,
        },
        {
            "id": "SYN_TRUE_PROGRESS",
            "category": "Valid Follow-up Progress",
            "claim_text": "Company A launched AlphaAI platform for enterprises.",
            "evidence_text": "AlphaAI platform delivered 200+ paid AI deployments for enterprise customers.",
            "claim_date": "2024-01-10", "ev_date": "2025-01-10",
            "claim_ticker": "COMPA", "ev_ticker": "COMPA",
            "claim_init": "AlphaAI", "ev_init": "AlphaAI",
            "expected_progress": True,
        },
    ]
    results = []
    for c in cases:
        c_doc = {
            "id": c["id"] + "_C", "ticker": c["claim_ticker"], "company": c["claim_ticker"],
            "initiative": c["claim_init"], "date": c["claim_date"], "ai_context": True,
            "body": normalize(c["claim_text"]),
            "chunks": [{"id": "c0", "text": normalize(c["claim_text"]), "start": 0, "end": len(c["claim_text"]), "page": None}],
        }
        e_doc = {
            "id": c["id"] + "_E", "ticker": c["ev_ticker"], "company": c["ev_ticker"],
            "initiative": c["ev_init"], "date": c["ev_date"], "source_type": "synthetic_test",
            "chunks": [{"id": "e0", "text": normalize(c["evidence_text"]), "start": 0, "end": len(c["evidence_text"]), "page": None}],
        }
        extracted = extract(c_doc)
        claim = extracted[0]
        res = assess(claim, e_doc, e_doc["chunks"][0])
        if c.get("expected_not_progress"):
            passed = res["decision"] != "documented_progress"
        elif c.get("expected_numeric_incomparable"):
            passed = res["numerical"] == "incomparable_or_missing"
        else:
            passed = res["decision"] == "documented_progress"
        results.append({
            "id": c["id"], "category": c["category"], "decision": res["decision"],
            "stance": res["stance"], "numerical": res["numerical"], "passed": passed,
            "provenance": "synthetic_challenge_case",
        })
    return results


def benchmark(cases_path, claims, documents, cutoff):
    cases = json.loads(cases_path.read_text(encoding="utf-8"))
    by_source = {}
    for claim in claims:
        by_source.setdefault(claim["document_id"], claim)
    variants = [
        ("Unfiltered BM25", "lexical_baseline", "bm25"),
        ("As-of BM25", "ex_post", "bm25"),
        ("As-of char TF-IDF", "ex_post", "tfidf"),
        ("As-of dense LSA (RAG)", "ex_post", "dense"),
        ("As-of RRF fusion", "ex_post", "rrf"),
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
    ablations = _ablation_suite(cases, by_source, documents, cutoff)
    challenges = _synthetic_challenge_cases()
    supervised = _supervised_baseline(claims)
    return {"status": "provisional case study", "independent_annotations": 0,
            "limitations": "Hand-selected source-link probes overlap the corpus curation and initiative mappings. "
                           "Metrics diagnose this implementation on these probes only.",
            "results": results, "cases": rows, "ablations": ablations,
            "challenge_cases": challenges,
            "challenge_pass_rate": round(sum(c["passed"] for c in challenges) / max(1, len(challenges)), 4),
            "supervised_baseline": supervised,
            "skipped": {"encoder": "No frozen FinBERT/transformer checkpoint downloaded in offline CPU runtime",
                        "human_eval": "Independent human annotations and adjudication remain 0"}}
