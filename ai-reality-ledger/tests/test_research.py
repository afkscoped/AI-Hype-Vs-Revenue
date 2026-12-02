import json
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from backend.corpus import ROOT, digest, document_text, load_corpus
from backend.finance import calendar_day, complete_car, load_prices, market_model, paired_prices, summarize
from backend.nlp import classify_modality, extract, quantities, score
from backend.pipeline import CORPUS, snapshot_path
from backend.verification import assess, lifecycle, retrieve


@pytest.fixture(scope="module")
def corpus():
    return load_corpus(CORPUS, date(2026, 11, 29))[0]


def test_pdf_fixture_is_reproduced_from_presentation_arithmetic():
    market = np.array([-.20, .30, .10, .50, -.40, .20, .10]) / 100
    stock = np.array([-.10, .60, .90, 3.20, .40, -.30, .20]) / 100
    abnormal = stock - (.0002 + 1.10 * market)
    np.testing.assert_allclose(abnormal * 100, [.10, .25, .77, 2.63, .82, -.54, .07])
    assert complete_car(abnormal, 0, 6) == pytest.approx(.0410)
    assert complete_car(abnormal, 2, 4) == pytest.approx(.0422)


@pytest.mark.parametrize("literal,amount,currency", [
    ("₹500 crore", 5_000_000_000, "INR"),
    ("Rs. 3 lakh", 300_000, "INR"),
    ("USD 1.5 million", 1_500_000, "USD"),
    ("$1 billion", 1_000_000_000, "USD"),
    ("30%", 30, None),
])
def test_number_normalization(literal, amount, currency):
    parsed = quantities(literal)
    assert len(parsed) == 1
    assert parsed[0].normalized == amount
    assert parsed[0].currency == currency


def test_at_least_and_over_are_preserved():
    assert quantities("at least USD 2 million")[0].comparator == "at_least"
    assert quantities("over 10 customers")[0].comparator == "greater_than"


def test_upper_bounds_negative_amounts_and_nonbinding_language_are_not_overstated():
    upper = quantities("up to USD 2 million")[0]
    negative = quantities("−₹500 crore")[0]
    assert upper.comparator == "at_most"
    assert negative.normalized == -5_000_000_000
    assert classify_modality("The company has not launched the platform.") == "not_completed"
    assert classify_modality("The parties signed a non-binding memorandum of understanding.") == "non_binding_agreement"


def test_corpus_ids_and_offsets(corpus):
    assert len(corpus) == len({row["id"] for row in corpus})
    for doc in corpus:
        assert digest(doc["body"].encode()) == doc["sha256"]
        for chunk in doc["chunks"]:
            assert doc["body"][chunk["start"]:chunk["end"]] == chunk["text"]
        for claim in extract(doc):
            assert doc["body"][claim["start"]:claim["end"]] == claim["quote"]
            rubric = score(claim)
            assert 0 <= rubric["dqi"] <= 100
            assert max(rubric["dimensions"].values()) <= 4


def test_source_import_types_and_duplicates(corpus, tmp_path):
    assert document_text(b"<main><p>AI launch</p><script>ignored</script></main>", "input.html") == [(None, "AI launch")]
    assert document_text(b"AI \n launch", "input.txt") == [(None, "AI launch")]
    with pytest.raises(ValueError):
        document_text(b"unknown", "input.bmp")
    sample = json.loads(CORPUS.read_text(encoding="utf-8"))[0]
    local = tmp_path / "dupes.json"
    local.write_text(json.dumps([sample, sample]), encoding="utf-8")
    accepted, issues = load_corpus(local, date(2026, 11, 29))
    assert len(accepted) == 1
    assert issues[0]["reason"] == "duplicate_or_empty"


def test_claim_decomposition_isolated_fixture():
    quote = "We plan to invest ₹500 crore in AI, launch an AI banking platform and reduce processing costs by 30%."
    doc = {"id": "synthetic", "body": quote, "company": "Fixture", "ticker": "FIXTURE",
           "date": "2024-01-01", "initiative": "Fixture AI", "ai_context": True,
           "chunks": [{"id": "00", "text": quote, "start": 0, "page": None}]}
    items = extract(doc)
    assert len(items) == 3
    assert items[0]["type"] == "investment"
    assert items[0]["modality"] == "planned"
    assert items[-1]["quantities"][0]["normalized"] == 30


def test_annualized_revenue_and_investment_are_distinct(corpus):
    by_id = {d["id"]: d for d in corpus}
    capex = extract(by_id["wipro-ai360"])[1]
    annualized = extract(by_id["tcs-q3-fy26"])[0]
    assert capex["metric"] == "investment" and capex["modality"] == "committed"
    assert annualized["metric"] == "revenue_run_rate"
    unrelated = assess(capex, by_id["tcs-q3-fy26"], by_id["tcs-q3-fy26"]["chunks"][0])
    assert unrelated["entity"] == "mismatch"
    assert unrelated["decision"] == "insufficient_evidence"


def test_temporal_retrieval_and_related_activity(corpus):
    by_id = {d["id"]: d for d in corpus}
    launch = extract(by_id["hcl-force"])[0]
    assert retrieve(launch, corpus, "2024-03-05", "ex_ante") == []
    assert retrieve(launch, corpus, "2024-05-29", "ex_post") == []
    evidence = retrieve(launch, corpus, "2024-06-01")
    assert [row["document_id"] for row in evidence] == ["hcl-gemini"]
    assert lifecycle(launch, evidence, "2024-06-01")["state"] == "documented_progress"
    capex = extract(by_id["wipro-ai360"])[1]
    records = retrieve(capex, corpus, "2026-11-29")
    lab = next(row for row in records if row["document_id"] == "wipro-lab45")
    assert lab["checks"]["decision"] == "related_activity"
    assert lifecycle(capex, records, "2026-11-29")["state"] == "insufficient_follow_up_evidence"


def test_same_date_ex_ante_has_no_unknown_time_leakage(corpus):
    launch = extract(corpus[0])[0]
    assert not retrieve(launch, corpus, launch["date"], "ex_ante")


def test_market_math_timing_and_missing_windows():
    index = np.linspace(-.03, .04, 120)
    stock = .0002 + 1.2 * index
    fit = market_model(stock, index, 100)
    assert fit["alpha"] == pytest.approx(.0002)
    assert fit["beta"] == pytest.approx(1.2)
    assert market_model(stock[:99], index[:99], 100) is None
    assert complete_car([0, .1, np.nan, .04], 1, 2) is None
    assert complete_car([0, .1, .02, .04], 1, 2) == pytest.approx(.12)
    days = ["2024-05-17", "2024-05-21", "2024-05-22"]
    assert calendar_day(days, "2024-05-17", "2024-05-17T09:58:00+00:00") == 0
    assert calendar_day(days, "2024-05-17", "2024-05-17T10:00:00+00:00") == 1
    assert calendar_day(days, "2024-05-18") == 1
    assert calendar_day(days, "2024-05-21", next_day=True) == 2
    with pytest.raises(ValueError):
        calendar_day(days, "2024-05-21", "2024-05-21T10:00:00")


def test_corporate_action_does_not_become_abnormal_return():
    days = ["2024-01-01", "2024-01-02", "2024-01-03"]
    rows = pd.DataFrame({"date": days, "close": [100, 50, 52], "prev_close": [99, 50, 50], "volume": [5, 5, 5]})
    index = pd.Series([100, 102, 103], index=days)
    stock, market, vol, flags = paired_prices(rows, index, [{"exchange": "NSE", "ex_date": days[1], "type": "split"}], days)
    assert np.isnan(stock[1])
    assert stock[2] == pytest.approx(.04)
    assert "split" in flags[days[1]]


@pytest.mark.parametrize("snapshot", ["pilot-v2", "pilot-v3", "pilot-v7", "pilot-v8"])
def test_sealed_outputs_and_aggregate(snapshot):
    root = snapshot_path(snapshot)
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    summary = json.loads((root / "summary.json").read_text(encoding="utf-8"))
    assert summary["synthetic_in_empirical_corpus"] == 0
    assert summary["independent_annotations"] == 0
    for filename, expected in manifest["output_sha256"].items():
        if filename.endswith(".sqlite3") and not (root / filename).exists():
            continue  # *.sqlite3 is git-ignored, so a fresh clone does not have it
        assert digest((root / filename).read_bytes()) == expected
    frame = pd.read_csv(root / "event_cars.csv")
    results = json.loads((root / "financial_events.json").read_text(encoding="utf-8"))
    cars = [result["windows"]["primary"] for result in results if result["windows"]["primary"] is not None]
    assert len(cars) == summary["finance"]["eligible_n"]
    assert np.mean(cars) == pytest.approx(summary["finance"]["windows"]["primary"]["mean"])
    assert frame["id"].is_unique
    assert set(frame["ticker"]) == {event["ticker"] for event in results}


def test_pilot_v5_exports_daily_aggregate_and_reference_diagnostics():
    root = snapshot_path("pilot-v5")
    summary = json.loads((root / "summary.json").read_text(encoding="utf-8"))
    finance = summary["finance"]
    assert (root / "event_aar.csv").is_file()
    assert len(finance["aar_path"]) == 41
    assert finance["aar_path"][0]["day"] == -10
    assert finance["aar_path"][-1]["day"] == 30
    primary = finance["windows"]["primary"]
    assert primary["bootstrap_mean_interval"] is not None
    assert primary["reference_wilcoxon_p"] is not None
    assert finance["volume"]["day_zero_ratio"]["n"] > 0
    assert finance["dependence"]["unique_firms"] == finance["firms"]


def test_pilot_v7_robust_inference_matches_v6_cars():
    v6 = json.loads((snapshot_path("pilot-v6") / "summary.json").read_text(encoding="utf-8"))["finance"]
    v7 = json.loads((snapshot_path("pilot-v7") / "summary.json").read_text(encoding="utf-8"))["finance"]
    # Same events and market model: CARs unchanged, only the inference is corrected.
    assert v7["windows"]["primary"]["mean"] == pytest.approx(v6["windows"]["primary"]["mean"])
    robust = v7["robust"]
    assert 0 < robust["mean_residual_correlation"] < 1 and robust["correlation_pairs"] > 0
    assert robust["sector_peer_model"]["primary"]["n"] > 0
    assert robust["power_primary"]["required_n"]["0.0050"] > robust["power_primary"]["n"]


def test_pilot_v6_full_pipeline_artifacts_and_integrity():
    import sqlite3
    root = snapshot_path("pilot-v6")
    summary = json.loads((root / "summary.json").read_text(encoding="utf-8"))
    assert summary["companies"] == 13
    assert summary["announcements"] == 32
    assert summary["claims"] >= 50
    assert summary["synthetic_in_empirical_corpus"] == 0
    assert summary["independent_annotations"] == 0
    assert summary["benchmark"]["challenge_pass_rate"] == 1.0
    assert len(summary["benchmark"]["ablations"]) >= 8
    assert summary["finance"]["regression"]["models"]
    assert summary["finance"]["windows"]["primary"]["bmp_p"] is not None
    assert summary["finance"]["windows"]["primary"]["holm_adjusted_p"] is not None
    # *.sqlite3 is git-ignored: the database exists only where the pipeline ran, not in a fresh clone.
    if (root / "ledger.sqlite3").is_file():
        with sqlite3.connect(root / "ledger.sqlite3") as db:
            tables = {r[0] for r in db.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            assert {"companies", "documents", "claims", "disclosure_scores", "company_credibility_snapshots", "event_study_results"}.issubset(tables)
            assert db.execute("SELECT COUNT(*) FROM claims").fetchone()[0] == summary["claims"]
    assert document_text(b'{"a": "AI platform"}', "sample.json") == [(None, '{"a": "AI platform"}')]
    assert document_text(b"col1,col2\nAI,launch\n", "sample.csv") == [(None, "col1 col2 AI launch")]


def test_renamed_listing_is_stitched_only_when_prices_chain(tmp_path):
    from backend.finance import stitch_successors
    old = pd.DataFrame({"date": ["2026-02-25", "2026-02-26"], "close": [4500.0, 4504.0],
                        "prev_close": [4490.0, 4500.0], "volume": [1, 1]})
    good = {"data": [{"date": "2026-02-26", "close": 1, "prev_close": 1, "volume": 1},
                     {"date": "2026-02-27", "close": 4462.0, "prev_close": 4504.0, "volume": 1}]}
    (tmp_path / "LTM.ohlcv.json").write_text(json.dumps(good), encoding="utf-8")
    equities, _, issues = stitch_successors(tmp_path, {"LTIM": old}, {}, [], {"LTIM": "LTM"})
    assert equities["LTIM"]["date"].tolist() == ["2026-02-25", "2026-02-26", "2026-02-27"] and not issues
    good["data"][1]["prev_close"] = 3000.0
    (tmp_path / "LTM.ohlcv.json").write_text(json.dumps(good), encoding="utf-8")
    equities, _, issues = stitch_successors(tmp_path, {"LTIM": old}, {}, [], {"LTIM": "LTM"})
    assert len(equities["LTIM"]) == 2 and issues[0]["reason"] == "successor_LTM_does_not_chain"


def test_pilot_v8_rule_screened_corpus_and_inference():
    root = snapshot_path("pilot-v8")
    summary = json.loads((root / "summary.json").read_text(encoding="utf-8"))
    documents = json.loads((root / "documents.json").read_text(encoding="utf-8"))
    screened = [d for d in documents if d.get("curation") == "rule_screened"]
    assert len(screened) >= 100 and summary["synthetic_in_empirical_corpus"] == 0
    for doc in screened:
        assert doc["url"].startswith("https://") and doc["date_source"] and len(doc["raw_sha256"]) == 64
        assert summary["as_of"] >= doc["date"] >= "2022-01-01"
    by_day = {(d["ticker"], d["date"]) for d in documents if d["role"] == "announcement"}
    assert len(by_day) == summary["announcements"]  # one announcement per issuer per day
    finance = summary["finance"]
    assert 0 < finance["robust"]["mean_residual_correlation"] < 0.5  # cross-firm pairs only
    assert finance["robust"]["power_primary"]["n"] == finance["eligible_n"] > 100
    for test in finance["robust"]["sector_peer_model"].values():
        assert test["bmp"]["adjusted_p"] is not None
