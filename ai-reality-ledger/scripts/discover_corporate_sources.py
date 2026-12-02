"""Discover recent AI-related URLs from configured corporate XML sitemaps.

Candidates are never added to the empirical corpus automatically. Review the source,
publication date and text before promoting a candidate to disclosures.json.
"""
import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse
from xml.etree import ElementTree

import requests

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_CONFIG = ROOT / "configs/source_discovery.json"
DEFAULT_OUTPUT = ROOT / "data/corpus/discovery_candidates.json"
KEYWORDS = re.compile(r"(?:artificial[-_/ ]intelligence|generative[-_/ ]ai|\bgenai\b|\bai\b)", re.I)


def parse_sitemap(payload: bytes):
    root = ElementTree.fromstring(payload)
    tag = root.tag.rsplit("}", 1)[-1]
    locations = [node.text.strip() for node in root.iter() if node.tag.rsplit("}", 1)[-1] == "loc" and node.text]
    return tag, locations


def allowed(url, source):
    candidate, domain = urlparse(url), urlparse(source)
    return candidate.scheme == "https" and candidate.netloc == domain.netloc


def fetch(session, url):
    response = session.get(url, timeout=30, headers={"User-Agent": "AI-Reality-Ledger/1.0 research discovery"})
    response.raise_for_status()
    return response.content


def discover(source, session, limit):
    queue, seen, urls, failures = [source["sitemap"]], set(), [], []
    while queue and len(seen) < limit:
        sitemap = queue.pop(0)
        if sitemap in seen:
            continue
        seen.add(sitemap)
        try:
            kind, locations = parse_sitemap(fetch(session, sitemap))
        except (requests.RequestException, ElementTree.ParseError) as error:
            failures.append({"sitemap": sitemap, "error": str(error)})
            continue
        if kind == "sitemapindex":
            queue.extend(url for url in locations if allowed(url, source["sitemap"]))
        else:
            urls.extend(url for url in locations if allowed(url, source["sitemap"]) and KEYWORDS.search(url))
    retrieved = datetime.now(timezone.utc).isoformat()
    records = [{"ticker": source["ticker"], "company": source["company"], "url": url,
                "source_sitemap": source["sitemap"], "retrieved_at": retrieved,
                "status": "unreviewed_candidate", "reason": "AI keyword in official sitemap URL"}
               for url in sorted(set(urls))]
    return records, failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--max-sitemaps", type=int, default=20)
    args = parser.parse_args()
    sources = json.loads(args.config.read_text(encoding="utf-8"))
    session, records, failures = requests.Session(), [], []
    for source in sources:
        found, unavailable = discover(source, session, args.max_sitemaps)
        records.extend(found)
        failures.extend({"ticker": source["ticker"], **row} for row in unavailable)
    payload = {"retrieved_at": datetime.now(timezone.utc).isoformat(), "candidates": records,
               "failures": failures, "policy": "Candidates require manual provenance and date review before corpus promotion."}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"candidates": len(records), "source_failures": len(failures), "output": str(args.output)}, indent=2))


if __name__ == "__main__":
    main()
