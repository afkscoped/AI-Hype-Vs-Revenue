import importlib.util
import json
from pathlib import Path

import pandas as pd

from backend.corpus import load_corpus
from backend.finance import calendar_day

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_nse_ingestion_screens_ai_confounds_and_timestamps(tmp_path):
    ingest = load("ingest_nse_announcements")
    exports = tmp_path / "nse"
    exports.mkdir()
    pd.DataFrame({
        "SYMBOL": ["ABC", "ABC", "XYZ", "XYZ", "ABC"],
        "COMPANY NAME": ["Abc Ltd"] * 2 + ["Xyz Ltd"] * 2 + ["Abc Ltd"],
        "SUBJECT": ["Press Release", "Financial Results", "Press Release", "Press Release", "Press Release"],
        "DETAILS": ["Abc launches generative AI platform for banks", "Results for Q2",
                    "Xyz partners on artificial intelligence lab", "Xyz opens new plant",
                    "Abc launches generative AI platform for banks"],
        "BROADCAST DATE/TIME": ["14-May-2024 16:05:10", "15-May-2024 18:00:00", "02-Jan-2023 11:00:00",
                                "20-Jan-2023 11:00:00", "14-May-2024 16:05:10"],
        "ATTACHMENT": [""] * 5,
    }).to_csv(exports / "a.csv", index=False)
    rows, flow = ingest.screen(ingest.load_exports(exports), 3, None, "2022-01-01", "2026-09-30")
    assert flow["ai_keyword"] == 2 and flow["included"] == 2  # exact duplicate row dropped on load
    abc = next(r for r in rows if r["symbol"] == "ABC")
    xyz = next(r for r in rows if r["symbol"] == "XYZ")
    assert abc["confound_review"] == "screened_confounded" and "Financial Results" in abc["confounds"]
    assert xyz["confound_review"] == "screened_clear"
    assert abc["after_close"] is True and abc["published_at"].endswith("+05:30")
    corpus = ingest.to_corpus(rows, None, {"ABC": "Financial Services"})
    path = tmp_path / "disclosures.json"
    path.write_text(json.dumps(corpus), encoding="utf-8")
    documents, _ = load_corpus(path, pd.Timestamp("2026-11-29").date())
    assert len(documents) == 2
    doc = next(d for d in documents if d["ticker"] == "ABC")
    # 16:05 IST is after the close, so day 0 is the next session.
    assert calendar_day(["2024-05-14", "2024-05-15"], doc["date"], doc["published_at"]) == 1


def test_annotation_agreement(tmp_path):
    annotation = load("annotation")
    a = pd.DataFrame({"claim_id": list("abcdef"), "category": list("123455"),
                      "financial_specificity": list("012344")})
    b = pd.DataFrame({"claim_id": list("abcdef"), "category": list("123445"),
                      "financial_specificity": list("012334")})
    table = annotation.agreement(a.astype(str), b.astype(str)).set_index("field")
    assert table.loc["category", "exact_agreement"] == round(5 / 6, 3)
    assert 0.8 < table.loc["financial_specificity", "kappa"] <= 1
    assert "| field |" in annotation.markdown(table.reset_index())
