"""Download rate-limited, keyless research inputs for private local analysis."""
import argparse
import csv
import hashlib
import json
import shutil
import time
from datetime import date, datetime, timezone
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data/market/private"
INDEX = "https://chartmine.ai/nifty-50/nifty-50-historical-data.csv"
BASE = "https://api.tejhq.dev/v1"


def fetch(session, name, url, params=None, refresh=False, write_to=None):
    path = CACHE / name
    metadata = path.with_suffix(path.suffix + ".meta.json")
    if not refresh and path.exists() and metadata.exists():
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
    destination = write_to or CACHE
    destination.mkdir(parents=True, exist_ok=True)
    target = destination / name
    target.write_bytes(raw)
    target.with_suffix(target.suffix + ".meta.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--from-date", default="2022-10-01")
    parser.add_argument("--to-date", default=date.today().isoformat(), help="Inclusive end date. Defaults to today in the local system timezone.")
    parser.add_argument("--refresh", action="store_true", help="Re-download every source instead of accepting a matching local cache entry.")
    parser.add_argument("--repair-manifest", action="store_true", help="Rebuild manifest.csv from retained metadata sidecars without downloading data.")
    parser.add_argument("symbols", nargs="*", default=["INFY", "WIPRO", "TCS", "RELIANCE", "TATACOMM", "HCLTECH", "TECHM", "BHARTIARTL", "LTIM", "PERSISTENT", "MPHASIS", "COFORGE", "HDFCBANK", "OFSS", "LTM"])
    parser.add_argument("--from-corpus", type=Path, help="add every announcement ticker in this disclosures.json")
    args = parser.parse_args()
    if args.from_corpus:
        rows = json.loads(args.from_corpus.read_text(encoding="utf-8"))
        args.symbols = sorted(set(args.symbols) | {r["ticker"] for r in rows if r.get("role") == "announcement"})
    CACHE.mkdir(parents=True, exist_ok=True)
    if args.repair_manifest:
        records = []
        for metadata in sorted(CACHE.glob("*.meta.json")):
            path = metadata.with_name(metadata.name.removesuffix(".meta.json"))
            if not path.exists():
                continue
            record = json.loads(metadata.read_text(encoding="utf-8"))
            if hashlib.sha256(path.read_bytes()).hexdigest() == record.get("sha256"):
                records.append({key: record[key] for key in ("file", "url", "retrieved_at", "sha256", "bytes")})
        with (CACHE / "manifest.csv").open("w", newline="", encoding="utf-8") as output:
            writer = csv.DictWriter(output, fieldnames=["file", "url", "retrieved_at", "sha256", "bytes"])
            writer.writeheader()
            writer.writerows(records)
        print("Rebuilt manifest from", len(records), "validated retained files.")
        return
    records, failures = [], []
    session = requests.Session()
    staging = CACHE / (".market-refresh-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ"))
    tasks = [("nifty50.csv", INDEX, None)]
    for symbol in args.symbols:
        parameters = {"from": args.from_date, "to": args.to_date}
        tasks.append((f"{symbol}.ohlcv.json", f"{BASE}/ohlcv/nse/{symbol}", parameters))
        tasks.append((f"{symbol}.actions.json", f"{BASE}/actions/{symbol}", parameters))
    for name, url, params in tasks:
        try:
            records.append(fetch(session, name, url, params, refresh=args.refresh, write_to=staging))
            print("Cached", name, flush=True)
        except (requests.RequestException, ValueError) as exc:
            failures.append({"file": name, "url": url, "error": str(exc)})
            print("Unavailable", name, str(exc), flush=True)
            if getattr(getattr(exc, "response", None), "status_code", None) == 429:
                break
        if params:
            time.sleep(2.2)
    if failures:
        if staging.exists():
            shutil.rmtree(staging)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        (CACHE / f"refresh-failures-{stamp}.json").write_text(json.dumps(failures, indent=2), encoding="utf-8")
        print("Refresh failed. Existing manifest and cached inputs were preserved.")
        raise SystemExit(1)
    if staging.exists():
        for staged in staging.iterdir():
            staged.replace(CACHE / staged.name)
        staging.rmdir()
    with (CACHE / "manifest.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.DictWriter(output, fieldnames=["file", "url", "retrieved_at", "sha256", "bytes"])
        writer.writeheader()
        writer.writerows(records)


if __name__ == "__main__":
    main()
