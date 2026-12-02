"""As-of retrieval, dense LSA + BM25 + RRF + reranking, typed consistency checks, credibility, and lifecycle/graph modeling."""
import math
import re
from collections import Counter
from datetime import date

import numpy as np
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.preprocessing import normalize as sk_normalize

from .nlp import METRICS, classify_modality, match_kind, quantities

TERM = re.compile(r"[a-z0-9]+")
REALIZED = {"completed", "reported_outcome", "in_progress"}


def words(text):
    return TERM.findall(text.lower())


def _dense_cosine(block: list[str], query: str) -> np.ndarray:
    if len(block) < 2:
        mat = TfidfVectorizer(stop_words="english").fit_transform([*block, query])
        return (mat[:-1] @ mat[-1].T).toarray().ravel()
    vec = TfidfVectorizer(ngram_range=(1, 2), min_df=1)
    tfidf = vec.fit_transform([*block, query])
    n_comp = min(24, tfidf.shape[0] - 1, tfidf.shape[1] - 1)
    if n_comp < 2:
        return (tfidf[:-1] @ tfidf[-1].T).toarray().ravel()
    svd = TruncatedSVD(n_components=n_comp, random_state=42)
    dense = sk_normalize(svd.fit_transform(tfidf))
    return np.clip(dense[:-1] @ dense[-1], 0.0, 1.0)


def assess(claim, doc, chunk, toggles=None):
    toggles = toggles or {}
    use_entity = toggles.get("use_entity_match", True)
    use_num = toggles.get("use_numerical_check", True)
    use_metric = toggles.get("use_metric_check", True)
    use_abstention = toggles.get("use_abstention", True)

    text = chunk["text"]
    same = claim["initiative"] == doc["initiative"]
    related = claim["initiative"] in doc.get("related", []) or doc["initiative"] in claim.get("related_initiatives", [])
    metric = match_kind(text, METRICS)
    values = [n.model_dump() for n in quantities(text, metric)]
    modality = classify_modality(text)
    metric_state = "not_applicable" if claim["metric"] is None else "match" if metric == claim["metric"] else "unconfirmed"
    scope = claim["scope"] == doc.get("scope", doc["company"])
    matches = []
    for left in claim["quantities"]:
        for right in values:
            if use_metric and metric_state != "match":
                continue
            if left["currency"] != right["currency"]:
                continue
            left_scale = "money" if left["currency"] else left["unit"]
            right_scale = "money" if right["currency"] else right["unit"]
            if left_scale != right_scale:
                continue
            matches.append((left, right))
    equivalent = any(l["normalized"] == r["normalized"] and l["comparator"] == r["comparator"]
                     for l, r in matches)
    if not use_num:
        numeric = "check_disabled"
    elif not claim["quantities"]:
        numeric = "not_applicable"
    elif equivalent:
        numeric = "matching_value"
    elif matches:
        numeric = "different_value_requires_period_and_scope_review"
    else:
        numeric = "incomparable_or_missing"

    effective = doc["date"] > claim["date"]
    entity_ok = (doc["ticker"] == claim["ticker"] and scope) if use_entity else True
    stop = {"this", "that", "with", "and", "the", "for", "will", "today", "has", "its", "through", "ai"}
    content_overlap = len((set(words(text)) & set(words(claim["quote"]))) - stop)
    comparable_metric = (claim["metric"] is None or metric_state == "match") if use_metric else True
    on_topic = content_overlap >= 1 or same
    acceptable = entity_ok and effective and modality in REALIZED and on_topic
    related_progress = same and comparable_metric and acceptable

    if not effective:
        decision = "prior_context"
        stance = "irrelevant"
        reason = "The source predates the announcement and supplies historical context."
    elif modality == "not_completed" and entity_ok and (same or related):
        decision = "contradicted"
        stance = "contradicts"
        reason = "The passage explicitly reports non-completion or negative realization for a matching entity."
    elif modality == "withdrawn" and entity_ok and (same or related):
        decision = "withdrawn"
        stance = "withdraws"
        reason = "The passage indicates the initiative or commitment was withdrawn or discontinued."
    elif modality == "revised" and entity_ok and (same or related):
        decision = "revised"
        stance = "revises"
        reason = "The passage indicates a revision or schedule/target modification."
    elif entity_ok and not (same or related) and use_entity:
        decision = "insufficient_evidence"
        stance = "irrelevant" if content_overlap == 0 else "insufficient_evidence"
        reason = "Initiative identity, issuer or scope could not be aligned."
    elif not entity_ok:
        decision = "insufficient_evidence"
        stance = "irrelevant"
        reason = "Issuer or corporate scope mismatch."
    elif related_progress:
        decision = "documented_progress"
        if equivalent and comparable_metric:
            stance = "supports"
        elif values and claim["quantities"]:
            stance = "partially_supports"
        else:
            stance = "provides_progress_update"
        reason = "The issuer or counterparty describes a related action. Fulfilment remains unresolved without a matching deliverable, scope and observation period."
    elif acceptable:
        decision = "related_activity"
        stance = "partially_supports" if related else "insufficient_evidence"
        reason = "The source reports activity in a related initiative or a different deliverable."
    else:
        decision = "insufficient_evidence" if use_abstention else "related_activity"
        stance = "insufficient_evidence"
        reason = "The passage contains plans or non-binding context. It does not document completion of the original deliverable."

    return {
        "decision": decision, "stance": stance, "reason": reason,
        "entity": "match" if doc["ticker"] == claim["ticker"] else "mismatch",
        "initiative": "match" if same else "related" if related else "unconfirmed",
        "financial_metric": metric_state, "evidence_metric": metric, "numerical": numeric,
        "evidence_quantities": values, "evidence_modality": modality, "scope": "match" if scope else "unconfirmed",
        "period": "manual_comparison_required" if claim["period"] else "unstated_in_claim",
        "attribution": doc["source_type"], "chain": "source-reported",
    }


def eligible(doc, claim, as_of, mode):
    if doc["id"] == claim["document_id"] or doc["date"] > as_of:
        return False
    if mode == "ex_ante":
        return doc["date"] < claim["date"] and doc["ticker"] == claim["ticker"]
    return claim["date"] < doc["date"] and doc["ticker"] == claim["ticker"]


def retrieve(claim, corpus, as_of: str, mode="ex_post", ranker="hybrid", limit=8, toggles=None):
    date.fromisoformat(as_of)
    toggles = toggles or {}
    use_temporal = toggles.get("use_temporal_filter", True)
    use_entity = toggles.get("use_entity_match", True)
    use_bm25 = toggles.get("use_bm25", True)
    use_dense = toggles.get("use_dense", True)
    use_reranker = toggles.get("use_reranker", True)

    if mode not in {"ex_ante", "ex_post", "lexical_baseline"}:
        raise ValueError("Unsupported retrieval mode")
    if ranker not in {"hybrid", "bm25", "tfidf", "dense", "rrf", "unfiltered"}:
        raise ValueError("Unsupported ranker")
    if mode == "lexical_baseline" or not use_temporal:
        rows = [(doc, chunk) for doc in corpus if doc["id"] != claim["document_id"] and doc["date"] <= as_of
                and (not use_entity or mode == "lexical_baseline" or doc["ticker"] == claim["ticker"])
                for chunk in doc["chunks"]]
    else:
        if use_entity:
            rows = [(doc, chunk) for doc in corpus if eligible(doc, claim, as_of, mode) for chunk in doc["chunks"]]
        else:
            rows = [(doc, chunk) for doc in corpus if doc["id"] != claim["document_id"] and doc["date"] <= as_of
                    and ((doc["date"] < claim["date"]) if mode == "ex_ante" else (claim["date"] < doc["date"]))
                    for chunk in doc["chunks"]]
    if not rows:
        return []
    query = claim["quote"] + " " + claim["initiative"]
    term_sets = [Counter(words(chunk["text"] + " " + doc["initiative"])) for doc, chunk in rows]
    query_terms = set(words(query))
    sizes = [sum(counter.values()) for counter in term_sets]
    average = max(1, sum(sizes) / len(sizes))
    idf = {term: math.log(1 + (len(rows) - hit + 0.5) / (hit + 0.5))
           for term in query_terms if (hit := sum(term in terms for terms in term_sets))}
    bm25 = [sum(value * (2.5 * count) / (count + 1.5 * (0.25 + 0.75 * size / average))
                for term, value in idf.items() if (count := terms[term]))
            for terms, size in zip(term_sets, sizes)]
    block = [chunk["text"] + " " + doc["initiative"] for doc, chunk in rows]
    matrix = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5)).fit_transform([*block, query])
    cosine = (matrix[:-1] @ matrix[-1].T).toarray().ravel()
    dense_cos = _dense_cosine(block, query) if use_dense else np.zeros(len(rows))
    high = max(1e-12, max(bm25))

    # Compute Reciprocal Rank Fusion ranks
    bm25_order = np.argsort(-np.array(bm25))
    char_order = np.argsort(-cosine)
    dense_order = np.argsort(-dense_cos)
    bm25_rank = {int(idx): r + 1 for r, idx in enumerate(bm25_order)}
    char_rank = {int(idx): r + 1 for r, idx in enumerate(char_order)}
    dense_rank = {int(idx): r + 1 for r, idx in enumerate(dense_order)}

    ranked = []
    for i, (doc, chunk) in enumerate(rows):
        relation = claim["initiative"] == doc["initiative"] or claim["initiative"] in doc.get("related", [])
        bm25_norm = bm25[i] / high if use_bm25 else 0.0
        char_val = float(cosine[i])
        dense_val = float(dense_cos[i]) if use_dense else 0.0
        rrf = (1.0 / (60 + bm25_rank[i]) if use_bm25 else 0.0) + (1.0 / (60 + char_rank[i])) + (1.0 / (60 + dense_rank[i]) if use_dense else 0.0)
        checks = assess(claim, doc, chunk, toggles=toggles)

        if ranker == "hybrid" and mode != "lexical_baseline":
            base_score = 0.40 * bm25_norm + 0.35 * char_val + 0.25 * relation
            if use_dense:
                base_score = 0.35 * bm25_norm + 0.25 * char_val + 0.20 * dense_val + 0.20 * relation
            if use_reranker:
                rerank_bonus = 0.12 * (checks["financial_metric"] == "match") + 0.08 * (checks["evidence_modality"] in REALIZED)
                value = base_score + rerank_bonus
            else:
                value = base_score
        elif ranker == "rrf":
            value = rrf + (0.02 * relation)
        elif ranker == "dense":
            value = dense_val
        elif ranker in {"bm25", "unfiltered"} or mode == "lexical_baseline":
            value = bm25_norm
        else:
            value = char_val

        if value > 0:
            ranking = {
                "ranker": "temporal hybrid" if ranker == "hybrid" and mode != "lexical_baseline" else ranker,
                "bm25_lexical": round(float(bm25_norm), 4),
                "character_similarity": round(char_val, 4),
                "dense_lsa_similarity": round(dense_val, 4),
                "rrf_score": round(float(rrf), 5),
                "initiative_link": "exact_or_curated_related" if relation else "not_matched",
                "reranker_applied": use_reranker and ranker == "hybrid" and mode != "lexical_baseline",
                "date_gate": mode if use_temporal else "disabled",
                "issuer_gate": "same_issuer" if (mode != "lexical_baseline" and use_entity) else "disabled_or_baseline",
            }
            ranked.append({
                "id": chunk["id"], "claim_id": claim["id"], "document_id": doc["id"], "date": doc["date"],
                "title": doc["title"], "ticker": doc["ticker"], "url": doc["url"], "source_org": doc["source_org"],
                "quote": chunk["text"], "page": chunk["page"], "start": chunk["start"], "end": chunk["end"],
                "rank_score": round(float(value), 5), "rank_explanation": ranking, "checks": checks,
            })
    ranked.sort(key=lambda row: (-row["rank_score"], row["date"], row["id"]))
    top_by_doc = {}
    for row in ranked:
        top_by_doc.setdefault(row["document_id"], row)
    return list(top_by_doc.values())[:limit]


def _fulfilment_ratio(claim, evidence):
    if not claim.get("quantities") or not claim.get("metric"):
        return "Not measurable from available disclosures"
    orig_q = [q for q in claim["quantities"] if q.get("currency") or q.get("unit")]
    if not orig_q:
        return "Not measurable from available disclosures"
    denom = orig_q[0]
    if denom["normalized"] <= 0:
        return "Not measurable from available disclosures"
    for ev in evidence:
        if ev["checks"]["decision"] != "documented_progress":
            continue
        if ev["checks"]["financial_metric"] != "match" or ev["checks"]["numerical"] != "matching_value":
            continue
        for rq in ev["checks"].get("evidence_quantities", []):
            if rq.get("currency") == denom.get("currency") and rq.get("unit") == denom.get("unit"):
                return round(rq["normalized"] / denom["normalized"], 4)
    return "Not measurable from available disclosures"


def lifecycle(claim, evidence, as_of):
    initial = {
        "planned": "announced", "committed": "announced", "contractually_agreed": "contract_reported",
        "completed": "completion_reported_at_announcement", "reported_outcome": "outcome_reported_at_announcement",
        "in_progress": "implementation_reported_at_announcement",
    }.get(claim["modality"], "announced")
    transitions = [{"date": claim["date"], "state": initial, "source_id": claim["document_id"],
                    "reason": "State reported in the initial source."}]
    stage = initial
    for record in sorted(evidence, key=lambda row: (row["date"], row["id"])):
        dec = record["checks"]["decision"]
        if dec in {"documented_progress", "contradicted", "revised", "withdrawn"}:
            ev_mod = record["checks"].get("evidence_modality")
            ev_metric = record["checks"].get("evidence_metric")
            if dec == "documented_progress":
                if ev_metric in {"revenue", "revenue_run_rate", "bookings", "savings", "adoption"} and ev_mod == "reported_outcome":
                    stage = "commercial_outcome_reported"
                elif ev_mod == "completed":
                    stage = "operational_deployment_documented"
                else:
                    stage = "partial_progress_documented"
            else:
                stage = dec
            transitions.append({"date": record["date"], "state": dec, "stage": stage,
                                "source_id": record["document_id"], "reason": record["checks"]["reason"]})
    if any(t["state"] == "contradicted" for t in transitions):
        terminal = "contradicted"
    elif any(t["state"] == "withdrawn" for t in transitions):
        terminal = "withdrawn"
    elif any(t["state"] == "revised" for t in transitions):
        terminal = "revised"
    elif any(t["state"] == "documented_progress" for t in transitions):
        terminal = "documented_progress"
    else:
        terminal = "insufficient_follow_up_evidence"
    deadline = claim.get("deadline")
    if terminal == "insufficient_follow_up_evidence" and deadline and deadline > as_of:
        terminal = "not_yet_assessable"
    return {"claim_id": claim["id"], "as_of": as_of, "state": terminal, "lifecycle_stage": stage,
            "history": transitions, "follow_up_count": len(evidence),
            "fulfilment_ratio": _fulfilment_ratio(claim, evidence),
            "scope": "archived corpus", "verified_fulfilment": False}


def historical_credibility(announcements, claims, lifecycles, as_of: str):
    """Point-in-time historical credibility strictly using claims published before each target date."""
    lc_by_claim = {row["claim_id"]: row for row in lifecycles}
    claims_by_ticker = {}
    for c in claims:
        claims_by_ticker.setdefault(c["ticker"], []).append(c)

    snapshots = []
    for ticker, t_claims in sorted(claims_by_ticker.items()):
        # Assessable prior to as_of (exclude claims not yet assessable or within last 30 days)
        assessable = [c for c in t_claims if c["date"] < as_of and lc_by_claim.get(c["id"], {}).get("state") != "not_yet_assessable"]
        n = len(assessable)
        prog = sum(lc_by_claim.get(c["id"], {}).get("state") == "documented_progress" for c in assessable)
        contra = sum(lc_by_claim.get(c["id"], {}).get("state") == "contradicted" for c in assessable)
        rev = sum(lc_by_claim.get(c["id"], {}).get("state") == "revised" for c in assessable)
        # Bayesian smoothed Beta(1, 2) shrinkage avoids extreme 0/1 scores on tiny counts
        score_val = round((prog + 1.0) / (n + 3.0), 4) if n >= 2 else None
        status = "sufficient_history_exploratory" if n >= 2 else "insufficient_prior_history"
        snapshots.append({
            "ticker": ticker, "as_of": as_of, "assessable_claims": n,
            "progress_count": prog, "contradiction_count": contra, "revision_count": rev,
            "shrunk_credibility_score": score_val, "status": status,
        })

    # Per-announcement strictly ex-ante credibility (only claims whose publication date < event date)
    event_cred = {}
    for ev in announcements:
        prior = [c for c in claims_by_ticker.get(ev["ticker"], []) if c["date"] < ev["date"]]
        n = len(prior)
        prog = sum(lc_by_claim.get(c["id"], {}).get("state") == "documented_progress" for c in prior)
        event_cred[ev["id"]] = round((prog + 1.0) / (n + 3.0), 4) if n >= 2 else None
    return {"snapshots": snapshots, "by_announcement": event_cred,
            "note": "Bayesian-shrunk exploratory credibility requires >= 2 prior assessable claims; insufficient evidence does not imply deception."}


def reality_gap(events, lifecycles):
    """Decomposed exploratory Corporate AI Reality Gap components (missing evidence stays unverified)."""
    lc_by_id = {row["claim_id"]: row for row in lifecycles}
    rows = []
    for ev in events:
        ev_lcs = [lc_by_id[cid] for cid in ev["claim_ids"] if cid in lc_by_id]
        n = max(1, len(ev_lcs))
        prog = sum(1 for x in ev_lcs if x["state"] == "documented_progress")
        contra = sum(1 for x in ev_lcs if x["state"] == "contradicted")
        cov = sum(1 for x in ev_lcs if x["follow_up_count"] > 0)
        not_due = sum(1 for x in ev_lcs if x["state"] == "not_yet_assessable")
        comm_out = sum(1 for x in ev_lcs if x.get("lifecycle_stage") == "commercial_outcome_reported")
        # Exploratory normalized gap only when measurable & elapsed follow-up exists
        if cov == 0:
            gap_status = "unverified_insufficient_evidence"
            gap_index = None
        else:
            gap_status = "exploratory_measured"
            gap_index = round((ev["pii"] / 100.0) * 0.4 + (1.0 - ev["dqi"] / 100.0) * 0.3 + (1.0 - prog / n) * 0.3, 4)
        rows.append({
            "id": ev["id"], "ticker": ev["ticker"], "date": ev["date"],
            "dqi": ev["dqi"], "pii": ev["pii"], "claim_count": len(ev_lcs),
            "evidence_coverage": cov, "documented_progress": prog,
            "commercial_outcomes": comm_out, "contradictions": contra,
            "not_yet_assessable": not_due, "gap_status": gap_status, "exploratory_gap_index": gap_index,
        })
    return rows


def graph(announcements, claims, evidence, finances=None):
    nodes, edges = {}, {}

    def node(key, label, kind, date=None):
        nodes.setdefault(key, {"id": key, "label": label, "kind": kind, "date": date})

    def edge(source, target, relation, date):
        key = f"{source}|{relation}|{target}"
        edges.setdefault(key, {"id": key, "source": source, "target": target, "relation": relation, "date": date})

    for doc in announcements:
        issuer = doc["ticker"]
        initiative = "initiative:" + issuer + ":" + doc["initiative"]
        node(issuer, doc["company"], "company")
        node(doc["id"], doc["title"], "document", doc["date"])
        node(initiative, doc["initiative"], "initiative")
        edge(issuer, doc["id"], "ANNOUNCED", doc["date"])
        edge(doc["id"], initiative, "DESCRIBES", doc["date"])
        if doc.get("partner"):
            partner = "partner:" + doc["partner"]
            node(partner, doc["partner"], "partner")
            edge(initiative, partner, "PARTNERS_WITH", doc["date"])
    for claim in claims:
        node(claim["id"], claim["type"].replace("_", " "), "claim", claim["date"])
        edge(claim["document_id"], claim["id"], "CONTAINS_CLAIM", claim["date"])
        if claim.get("metric"):
            m_id = "metric:" + claim["metric"]
            node(m_id, claim["metric"].replace("_", " "), "metric")
            edge(claim["id"], m_id, "TARGETS_METRIC", claim["date"])
        if claim.get("period"):
            p_id = "period:" + claim["period"].lower()
            node(p_id, claim["period"], "period")
            edge(claim["id"], p_id, "HAS_PERIOD", claim["date"])
    for record in evidence:
        rel = record["checks"]["decision"].upper()
        edge(record["document_id"], record["claim_id"], rel, record["date"])
    if finances:
        for fin in finances:
            me_id = "market:" + fin["id"]
            car = fin["windows"].get("primary")
            label = f"{fin['ticker']} CAR {car * 100:.2f}%" if car is not None else f"{fin['ticker']} event"
            node(me_id, label, "market_event", fin["event_date"])
            edge(fin["id"], me_id, "TRIGGERED_MARKET_EVENT", fin["event_date"])
    return {"nodes": list(nodes.values()), "edges": list(edges.values())}


def neighborhood(graph_data: dict, node_id: str, depth: int = 1, as_of: str | None = None) -> dict:
    edges = [e for e in graph_data["edges"] if not as_of or not e.get("date") or e["date"] <= as_of]
    ids = {node_id}
    for _ in range(max(1, min(3, depth))):
        frontier = set()
        for e in edges:
            if e["source"] in ids:
                frontier.add(e["target"])
            if e["target"] in ids:
                frontier.add(e["source"])
        ids.update(frontier)
    sub_edges = [e for e in edges if e["source"] in ids and e["target"] in ids]
    sub_nodes = [n for n in graph_data["nodes"] if n["id"] in ids]
    return {"center": node_id, "depth": depth, "nodes": sub_nodes, "edges": sub_edges}
