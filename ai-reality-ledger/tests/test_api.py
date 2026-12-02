from fastapi.testclient import TestClient

from backend.api import app


client = TestClient(app)


def test_snapshot_routes_and_filters():
    assert client.get("/health").json()["ready"]
    assert client.get("/api/overview").json()["companies"] > 0
    events = client.get("/api/announcements", params={"ticker": "WIPRO", "query": "ai360"}).json()
    assert len(events) == 1
    detail = client.get("/api/announcements/" + events[0]["id"]).json()
    assert detail["claims"]
    assert detail["market"]["windows"]["primary"] is not None
    claim = detail["claims"][0]
    route = "/api/claims/" + claim["id"] + "/evidence"
    assert client.get(route, params={"as_of": "2099-01-01"}).status_code == 422
    # Ex-ante evidence may exist in a larger corpus, but it must all predate the claim (no look-ahead).
    assert all(row["date"] < claim["date"] for row in client.get(route, params={"mode": "ex_ante"}).json()["evidence"])
    assert client.get("/api/announcements/missing").status_code == 404
    assert client.get("/api/graph", params={"ticker": "WIPRO"}).json()["edges"]
    observed = client.get("/api/observatory").json()
    assert len(observed) == client.get("/api/overview").json()["announcements"]
    assert any(item["progress_count"] > 0 for item in observed)
    assert client.get("/api/exports/announcements.csv").status_code == 200
    assert client.get("/api/exports/nifty50.csv").status_code == 404


def test_document_upload_and_empty_states():
    form = {"publication": "2026-01-01", "issuer": "Private Example", "ticker": "TEST",
            "initiative": "AI analytics"}
    response = client.post("/api/analyze", data=form, files={
        "file": ("disclosure.html", b"<article>We launched an AI product.</article>", "text/html")})
    assert response.status_code == 200
    claim = response.json()["claims"][0]
    assert claim["quote"] == "We launched an AI product."
    assert response.json()["text"][claim["start"]:claim["end"]] == claim["quote"]
    assert "session only" in response.json()["provenance"]
    response = client.post("/api/analyze", data=form | {"excerpt": "Quarterly meeting adjourned."})
    assert response.status_code == 200
    assert response.json()["claims"] == []
    assert client.post("/api/analyze", data=form).status_code == 422


def test_annotations_are_private_and_replace_same_reviewer(monkeypatch, tmp_path):
    monkeypatch.setenv("LEDGER_REVIEW_DB", str(tmp_path / "annotations.sqlite3"))
    claim_id = client.get("/api/claims").json()[0]["id"]
    body = {"claim_id": claim_id, "reviewer": "QA", "label": "needs_revision", "note": "Review version 1"}
    assert client.post("/api/annotations", json=body).status_code == 201
    assert client.post("/api/annotations", json=body | {"note": "Review version 2"}).status_code == 201
    saved = client.get("/api/annotations").json()
    assert len(saved) == 1
    assert saved[0]["note"] == "Review version 2"
    assert saved[0]["provenance"] == "user_submitted_unadjudicated"
    assert client.get("/api/overview").json()["independent_annotations"] == 0


def test_extended_research_routes_and_toggles():
    assert client.get("/api/health").json()["ready"]
    assert client.get("/api/companies/WIPRO").json()["ticker"] == "WIPRO"
    assert client.get("/api/documents").json()
    assert client.get("/api/disclosure-scores").json()
    assert client.get("/api/credibility").json()["snapshots"]
    assert client.get("/api/statistics/regression").json()["models"]
    assert client.get("/api/data-quality").json()["document_provenance"]
    assert client.get("/api/graph/neighborhood/WIPRO").json()["nodes"]
    claim_id = client.get("/api/claims").json()[0]["id"]
    ev_resp = client.get(f"/api/claims/{claim_id}/evidence", params={"ranker": "rrf", "use_dense": "false"})
    assert ev_resp.status_code == 200
    assert ev_resp.json()["ranker"] == "rrf"


def test_spec_aliases_verification_compare_and_event_windows(monkeypatch, tmp_path):
    monkeypatch.setenv("LEDGER_REVIEW_DB", str(tmp_path / "reviews.sqlite3"))
    claims = client.get("/api/claims").json()
    claim_id = next(c["id"] for c in claims if c["ticker"] == "HCLTECH")
    run = client.post("/api/verification/run", json={"claim_id": claim_id}).json()
    assert run["evidence"] == client.get(f"/api/claims/{claim_id}/evidence").json()["evidence"]
    assert client.post("/api/verification/run", json={"claim_id": claim_id, "toggles": {"bogus": False}}).status_code == 422
    compare = client.post("/api/verification/compare", json={"claim_id": claim_id}).json()
    assert len(compare["ablations"]) == 8
    no_time = next(v for v in compare["ablations"] if v["disabled"] == "use_temporal_filter")
    assert set(no_time["documents"]) >= set(compare["full"]["documents"]) - set(no_time["removed"])
    events = client.get("/api/event-study/results").json()["events"]
    event = next(e for e in events if e["windows"]["primary"] is not None)
    assert client.get("/api/event-study/results/" + event["id"]).json()["id"] == event["id"]
    window = client.post("/api/event-study/run", json={"event_id": event["id"], "start": -1, "end": 1}).json()
    assert abs(window["car"] - event["windows"]["primary"]) < 1e-12
    assert client.post("/api/event-study/run", json={"event_id": event["id"], "start": 2, "end": 1}).status_code == 422
    queue = client.get("/api/annotations/review-queue", params={"limit": 5}).json()
    assert queue["pending"] == len(claims) and len(queue["items"]) == 5
    assert client.get("/api/experiments/results").json()["results"]
