"""As-of retrieval, typed consistency checks, and evidence-backed lifecycle states."""
import math
import re
from collections import Counter
from datetime import date

from sklearn.feature_extraction.text import TfidfVectorizer

from .nlp import METRICS, classify_modality, match_kind, quantities

TERM = re.compile(r"[a-z0-9]+")
REALIZED = {"completed", "reported_outcome", "in_progress", "contractually_agreed"}


def words(text):
    return TERM.findall(text.lower())


def assess(claim, doc, chunk):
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
            if metric_state != "match" or left["currency"] != right["currency"]:
                continue
            left_scale = "money" if left["currency"] else left["unit"]
            right_scale = "money" if right["currency"] else right["unit"]
            if left_scale != right_scale:
                continue
            matches.append((left, right))
    equivalent = any(l["normalized"] == r["normalized"] and l["comparator"] == r["comparator"]
                     for l, r in matches)
    if not claim["quantities"]:
        numeric = "not_applicable"
    elif equivalent:
        numeric = "matching_value"
    elif matches:
        numeric = "different_value_requires_period_and_scope_review"
    else:
        numeric = "incomparable_or_missing"
    effective = doc["date"] > claim["date"]
    restored_scope = doc["ticker"] == claim["ticker"] and scope
    stop = {"this", "that", "with", "and", "the", "for", "will", "today", "has", "its", "through", "ai"}
    content_overlap = len((set(words(text)) & set(words(claim["quote"]))) - stop)
    comparable_metric = claim["metric"] is None or metric_state == "match"
    on_topic = content_overlap >= 1 or same
    acceptable = restored_scope and effective and modality in REALIZED and on_topic
    related_progress = same and comparable_metric and acceptable
    if not effective:
        decision = "prior_context"
        reason = "The source predates the announcement and supplies historical context."
    elif not restored_scope or not (same or related):
        decision = "insufficient_evidence"
        reason = "Initiative identity, issuer or scope could not be aligned."
    elif related_progress:
        decision = "documented_progress"
        reason = "The issuer or counterparty describes a related action. Fulfilment remains unresolved without a matching deliverable, scope and observation period."
    elif acceptable:
        decision = "related_activity"
        reason = "The source reports activity in a related initiative or a different deliverable."
    else:
        decision = "insufficient_evidence"
        reason = "The passage contains plans or context. It does not document completion of the original deliverable."
    return {
        "decision": decision, "reason": reason, "entity": "match" if doc["ticker"] == claim["ticker"] else "mismatch",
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
        # Date-only records on the same day cannot be ordered.
        return doc["date"] < claim["date"] and doc["ticker"] == claim["ticker"]
    return claim["date"] < doc["date"] and doc["ticker"] == claim["ticker"]


def retrieve(claim, corpus, as_of: str, mode="ex_post", ranker="hybrid", limit=8):
    date.fromisoformat(as_of)
    if mode not in {"ex_ante", "ex_post", "lexical_baseline"}:
        raise ValueError("Unsupported retrieval mode")
    if ranker not in {"hybrid", "bm25", "tfidf", "unfiltered"}:
        raise ValueError("Unsupported ranker")
    if mode == "lexical_baseline":
        # Research evaluation only. Allow future relative to the event but still respect the snapshot cutoff.
        rows = [(doc, chunk) for doc in corpus if doc["id"] != claim["document_id"] and doc["date"] <= as_of
                for chunk in doc["chunks"]]
    else:
        rows = [(doc, chunk) for doc in corpus if eligible(doc, claim, as_of, mode) for chunk in doc["chunks"]]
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
    high = max(1e-12, max(bm25))
    ranked = []
    for i, (doc, chunk) in enumerate(rows):
        relation = claim["initiative"] == doc["initiative"] or claim["initiative"] in doc.get("related", [])
        if ranker == "hybrid" and mode != "lexical_baseline":
            value = 0.40 * bm25[i] / high + 0.35 * cosine[i] + 0.25 * relation
        elif ranker in {"bm25", "unfiltered"} or mode == "lexical_baseline":
            value = bm25[i] / high
        else:
            value = cosine[i]
        if value > 0:
            ranked.append({
                "id": chunk["id"], "claim_id": claim["id"], "document_id": doc["id"], "date": doc["date"],
                "title": doc["title"], "ticker": doc["ticker"], "url": doc["url"], "source_org": doc["source_org"],
                "quote": chunk["text"], "page": chunk["page"], "start": chunk["start"], "end": chunk["end"],
                "rank_score": round(float(value), 5), "checks": assess(claim, doc, chunk),
            })
    ranked.sort(key=lambda row: (-row["rank_score"], row["date"], row["id"]))
    top_by_doc = {}
    for row in ranked:
        top_by_doc.setdefault(row["document_id"], row)
    return list(top_by_doc.values())[:limit]


def lifecycle(claim, evidence, as_of):
    initial = {
        "planned": "announced", "committed": "announced", "contractually_agreed": "contract_reported",
        "completed": "completion_reported_at_announcement", "reported_outcome": "outcome_reported_at_announcement",
        "in_progress": "implementation_reported_at_announcement",
    }.get(claim["modality"], "announced")
    transitions = [{"date": claim["date"], "state": initial, "source_id": claim["document_id"],
                    "reason": "State reported in the initial source."}]
    for record in sorted(evidence, key=lambda row: (row["date"], row["id"])):
        if record["checks"]["decision"] == "documented_progress":
            transitions.append({"date": record["date"], "state": "documented_progress",
                                "source_id": record["document_id"], "reason": record["checks"]["reason"]})
    terminal = "documented_progress" if len(transitions) > 1 else "insufficient_follow_up_evidence"
    deadline = claim.get("deadline")
    if terminal == "insufficient_follow_up_evidence" and deadline and deadline > as_of:
        terminal = "not_yet_assessable"
    return {"claim_id": claim["id"], "as_of": as_of, "state": terminal, "history": transitions,
            "follow_up_count": len(evidence), "scope": "archived corpus", "verified_fulfilment": False}


def graph(announcements, claims, evidence):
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
        edge(issuer, doc["id"], "disclosed", doc["date"])
        edge(doc["id"], initiative, "describes", doc["date"])
        if doc.get("partner"):
            partner = "partner:" + doc["partner"]
            node(partner, doc["partner"], "partner")
            edge(initiative, partner, "names_partner", doc["date"])
    for claim in claims:
        node(claim["id"], claim["type"].replace("_", " "), "claim", claim["date"])
        edge(claim["document_id"], claim["id"], "states", claim["date"])
    for record in evidence:
        edge(record["document_id"], record["claim_id"], record["checks"]["decision"], record["date"])
    return {"nodes": list(nodes.values()), "edges": list(edges.values())}
