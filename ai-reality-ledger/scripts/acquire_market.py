"""Download rate-limited, keyless research inputs for private local analysis."""
import argparse
import csv
import hashlib
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/market/private"
INDEX = "https://chartmine.ai/nifty-50/nifty-50-historical-data.csv"
BASE = "https://api.tejhq.dev/v1"


def fetch(session, name, url, params=None):
    path = CACHE / name
    metadata = path.with_suffix(path.suffix + ".meta.json")
    if path.exists() and metadata.exists():
        record = json.loads(metadata.read_text(encoding="utf-8"))
        if hashlib.sha256(path.read_bytes()).hexdigest() == record["sha256"] and record["url"] == requests.Request("GET", url, params=params).prepare().url:
            return record
    response = session.get(url, params=params, timeout=30)
    response.raise_for_status()
    if name.endswith(".json"):
        response.json()
    raw = response.content
    record = {"file": name, "url": response.url, "retrieved_at": datetime.now(timezone.utc).isoformat(),
              "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
    path.write_bytes(raw)
    metadata.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-date", default="2022-10-01")
    parser.add_argument("--to-date", default="2026-11-27")
    parser.add_argument("symbols", nargs="*", default=["INFY", "WIPRO", "TCS", "RELIANCE", "TATACOMM", "HCLTECH", "TECHM", "BHARTIARTL", "LTIM", "PERSISTENT", "MPHASIS", "COFORGE", "HDFCBANK"])
    parser.add_argument("--from-corpus", type=Path, help="add every announcement ticker in this disclosures.json")
    args = parser.parse_args()
    if args.from_corpus:
        rows = json.loads(args.from_corpus.read_text(encoding="utf-8"))
        args.symbols = sorted(set(args.symbols) | {r["ticker"] for r in rows if r.get("role") == "announcement"})
    CACHE.mkdir(parents=True, exist_ok=True)
    records, failures = [], []
    session = requests.Session()
    tasks = [("nifty50.csv", INDEX, None)]
    for symbol in args.symbols:
        parameters = {"from": args.from_date, "to": args.to_date}
        tasks.append((f"{symbol}.ohlcv.json", f"{BASE}/ohlcv/nse/{symbol}", parameters))
        tasks.append((f"{symbol}.actions.json", f"{BASE}/actions/{symbol}", parameters))
    for name, url, params in tasks:
        try:
            records.append(fetch(session, name, url, params))
            print("Cached", name, flush=True)
        except (requests.RequestException, ValueError) as exc:
            failures.append({"file": name, "url": url, "error": str(exc)})
            print("Unavailable", name, str(exc), flush=True)
            if getattr(getattr(exc, "response", None), "status_code", None) == 429:
                break
        if params:
            time.sleep(2.2)
    with (CACHE / "manifest.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=["file", "url", "retrieved_at", "sha256", "bytes"])
        writer.writeheader()
        writer.writerows(records)
    (CACHE / "failures.json").write_text(json.dumps(failures, indent=2), encoding="utf-8")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
