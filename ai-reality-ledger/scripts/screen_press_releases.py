"""Screen official press releases found by discover_corporate_sources.py into corpus records.

Why: the pilot corpus was hand-picked. This script applies one documented rule set to every
official press release that the issuers' own sitemaps list with an AI keyword, so inclusion does
not depend on the analyst (and never on returns, which are not loaded here).

Steps
1. Keep candidate URLs on each issuer's press-release path (PRESS_PATH).
2. Fetch each page once (cached under data/raw/press/ with URL, retrieval time and SHA-256).
3. Read the title and the publication date from the page's own metadata (JSON-LD datePublished,
   article:published_time, <time datetime>) or, failing that, the first dateline in the text.
4. Apply the inclusion rules below in order; the first failing rule is the recorded reason.
5. Quote up to three verbatim sentences that mention AI as the archived excerpts.

Inclusion rules
- dated: a publication date could be read from the page; pages whose metadata date and printed
  dateline disagree are excluded rather than guessed.
- in_window: study_start <= date <= study_end (configs/research.yaml).
- ai_in_lead: an AI term appears in the title or the first two body paragraphs.
- company_action: the title states an action by the issuer (launch, partner, invest, open, ...).
- not_non_material: the title is not an award, ranking, analyst report, survey, event appearance or
  leadership appointment.
- excerpt: at least one verbatim sentence with an AI term exists in the body.
- new_event: not already in the corpus (same URL) and not a second release by the same issuer on the
  same date (the first release by URL order is kept; same-day releases share one stock reaction).

Outputs
- data/corpus/screening/press_release_screen.csv : every candidate with its decision and reason
- data/corpus/screening/flow.json                 : counts for the sample-selection figure
- data/corpus/disclosures_screened.json           : the existing corpus plus included releases
Included records are marked curation = "rule_screened"; they are machine-screened, not human-reviewed.
"""
import argparse
import csv
import hashlib
import json
import re
import sys
import time
from collections import Counter
from datetime import date, datetime, timezone
from pathlib import Path

import requests
import yaml
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.corpus import normalize  # noqa: E402

PRESS_PATH = re.compile(r"wipro\.com/newsroom/press-releases/|techmahindra\.com/insights/press-releases/|"
                        r"hcltech\.com/press-releases/|tatacommunications\.com/(?:newsroom|press-release)|"
                        r"coforge\.com/(?:news|press)")
AI = re.compile(r"\b(?:AI|GenAI|Gen AI|artificial intelligence|generative AI|agentic|machine learning|LLMs?|"
                r"large language models?)\b", re.I)
ACTION = re.compile(r"(?<![-\w])(?:launch|unveil|introduc|partner|collaborat|alliance|tie[s -]?up|invest|acquir|"
                    r"open|set[s]? up|establish|sign|deploy|expand|extend|select|chose|choose|agreement|joint|"
                    r"build|integrat|announc|debut|roll[s]? out|join|bring|boost|infuse|drive|power[s]?\b|to power|"
                    r"provid|enabl|strengthen|complet|advanc|deliver|transform|pave|explore|revolutioni|accelerat|"
                    r"moderni[sz]|forge|team[s]? (?:up|with)|create|develop|offer|support|help)", re.I)
NON_MATERIAL = re.compile(r"\b(?:award|wins?|won|recogni[sz]|named|ranked|ranking|leader in|positioned|"
                          r"reports?\b(?! revenue)|survey|study|research (?:finds|shows|reveals)|research, supported|"
                          r"insights|reveals|webinar|summit|showcase|hackathon|conference|keynote|exhibit|"
                          r"at (?:MWC|WEF|CES|Davos|NAB|SEMICON)|dialogues|conversations|trends|welcomes|member|"
                          r"according to|crisis|challenges|appoint|joins as|elevat|chief .* officer|revenue up|"
                          r"quarter|results|gartner|forrester|idc|everest|isg|hfs|quadrant|wave)\b", re.I)
MONTHS = {m[:3].lower(): i for i, m in enumerate(
    "January February March April May June July August September October November December".split(), 1)}
MONTH = r"(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?"
DATELINE = re.compile(rf"\b(?:{MONTH}\s+(\d{{1,2}}),?\s+(20\d\d)|(\d{{1,2}})\s+{MONTH},?\s+(20\d\d))\b")
SECTORS = {"WIPRO": "IT services", "HCLTECH": "IT services", "TECHM": "IT services", "COFORGE": "IT services",
           "TATACOMM": "Telecommunications", "INFY": "IT services", "TCS": "IT services"}
COMPANY = {"WIPRO": "Wipro", "HCLTECH": "HCLTech", "TECHM": "Tech Mahindra", "COFORGE": "Coforge",
           "TATACOMM": "Tata Communications"}
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; academic research; AI Reality Ledger)"}


def fetch(session, url, cache: Path, delay: float):
    key = hashlib.sha256(url.encode()).hexdigest()[:24]
    page, meta = cache / f"{key}.html", cache / f"{key}.meta.json"
    if page.exists() and meta.exists():
        return page.read_bytes(), json.loads(meta.read_text(encoding="utf-8"))
    time.sleep(delay)
    response = session.get(url, headers=HEADERS, timeout=30)
    response.raise_for_status()
    record = {"url": url, "final_url": response.url, "status": response.status_code,
              "retrieved_at": datetime.now(timezone.utc).isoformat(),
              "sha256": hashlib.sha256(response.content).hexdigest(), "bytes": len(response.content)}
    page.write_bytes(response.content)
    meta.write_text(json.dumps(record, indent=2), encoding="utf-8")
    return response.content, record


def iso(text):
    match = re.match(r"(20\d\d)-(\d\d)-(\d\d)", text.strip())
    return f"{match[1]}-{match[2]}-{match[3]}" if match else None


def parse(html: bytes):
    soup = BeautifulSoup(html, "html.parser")
    published, source = None, None
    for script in soup.find_all("script", type="application/ld+json"):
        found = re.search(r'"datePublished"\s*:\s*"([^"]+)"', script.string or "")
        if found and iso(found[1]):
            published, source = iso(found[1]), "json_ld"
            break
    if not published:
        for attrs in ({"property": "article:published_time"}, {"name": "publish-date"}, {"name": "date"},
                      {"itemprop": "datePublished"}):
            tag = soup.find("meta", attrs=attrs)
            if tag and tag.get("content") and iso(tag["content"]):
                published, source = iso(tag["content"]), "meta:" + next(iter(attrs.values()))
                break
    if not published:
        tag = soup.find("time", attrs={"datetime": True})
        if tag and iso(tag["datetime"]):
            published, source = iso(tag["datetime"]), "time_tag"
    og = soup.find("meta", attrs={"property": "og:title"})
    title = normalize(og["content"]) if og and og.get("content") else normalize(
        (soup.find("h1") or soup.find("title") or soup).get_text(" ", strip=True))[:300]
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form", "noscript"]):
        tag.decompose()
    body = soup.find("article") or soup.find("main") or soup.body or soup
    paragraphs = [normalize(p.get_text(" ", strip=True)) for p in body.find_all("p")]
    paragraphs = [p for p in paragraphs if len(p) > 60]
    def first_date(text):
        found = DATELINE.search(text)
        if not found:
            return None
        month, day, year = (found[1], found[2], found[3]) if found[1] else (found[5], found[4], found[6])
        try:
            return date(int(year), MONTHS[month[:3].lower()], int(day)).isoformat()
        except ValueError:
            return None

    # The printed dateline opens the release ("NEW YORK and NOIDA, India, May 6, 2024 —"); compare
    # structured dates with the dateline in the opening paragraphs, not with dates elsewhere on the page.
    opening = first_date(" ".join(paragraphs[:2]))
    dateline = opening or first_date(normalize(body.get_text(" ", strip=True))[:3000])
    if published and opening and published != opening:
        return title, None, f"conflict:{source}={published};dateline={opening}", paragraphs
    if not published and dateline:
        published, source = dateline, "dateline"
    return title, published, source, paragraphs


def sentences(paragraphs):
    for paragraph in paragraphs:
        for sentence in re.split(r"(?<=[.!?])\s+(?=[A-Z“\"])", paragraph):
            if 40 <= len(sentence) <= 600:
                yield sentence


def slug(url):
    return re.sub(r"[^a-z0-9]+", "-", url.rstrip("/").rsplit("/", 1)[-1].lower()).strip("-")[:48]


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--candidates", type=Path, default=ROOT / "data/corpus/discovery_candidates.json")
    parser.add_argument("--corpus", type=Path, default=ROOT / "data/corpus/disclosures.json")
    parser.add_argument("--out", type=Path, default=ROOT / "data/corpus/disclosures_screened.json")
    parser.add_argument("--cache", type=Path, default=ROOT / "data/raw/press")
    parser.add_argument("--delay", type=float, default=1.5)
    args = parser.parse_args()
    config = yaml.safe_load((ROOT / "configs/research.yaml").read_text(encoding="utf-8"))
    start, end = date.fromisoformat(config["study_start"]), date.fromisoformat(config["study_end"])
    corpus = json.loads(args.corpus.read_text(encoding="utf-8-sig"))
    known_urls = {row["url"].rstrip("/") for row in corpus}
    taken = {(row["ticker"], row["date"]) for row in corpus if row["role"] == "announcement"}
    used_ids = {row["id"] for row in corpus}
    candidates = json.loads(args.candidates.read_text(encoding="utf-8"))["candidates"]
    pool = sorted({c["url"]: c for c in candidates if PRESS_PATH.search(c["url"])}.values(), key=lambda c: c["url"])
    args.cache.mkdir(parents=True, exist_ok=True)
    session, decisions, included = requests.Session(), [], []
    for candidate in pool:
        url, ticker = candidate["url"], candidate["ticker"]
        row = {"ticker": ticker, "url": url, "title": "", "date": "", "date_source": "", "decision": "excluded",
               "reason": "", "excerpts": 0}
        decisions.append(row)
        if url.rstrip("/") in known_urls:
            row["reason"] = "already_in_corpus"
            continue
        try:
            html, meta = fetch(session, url, args.cache, args.delay)
        except requests.RequestException as exc:
            row["reason"] = f"fetch_failed: {exc.__class__.__name__}"
            continue
        title, published, source, paragraphs = parse(html)
        row.update(title=title, date=published or "", date_source=source or "")
        lead = " ".join([title, *paragraphs[:2]])
        quotes = [s for s in sentences(paragraphs) if AI.search(s)][:3]
        row["excerpts"] = len(quotes)
        checks = [("undated_or_date_conflict", published is not None),
                  ("outside_study_window", published is not None and start <= date.fromisoformat(published) <= end),
                  ("no_ai_in_title_or_lead", bool(AI.search(lead))),
                  ("no_company_action_in_title", bool(ACTION.search(title))),
                  ("non_material_type", not NON_MATERIAL.search(title)),
                  ("no_verbatim_ai_sentence", bool(quotes)),
                  ("same_issuer_same_day", (ticker, published) not in taken)]
        failed = next((reason for reason, ok in checks if not ok), None)
        if failed:
            row["reason"] = failed
            continue
        taken.add((ticker, published))
        row.update(decision="included", reason="all_rules_passed")
        record_id = f"{ticker.lower()}-{slug(url)}"
        if record_id in used_ids:
            record_id = f"{record_id}-{published}"
        used_ids.add(record_id)
        included.append({
            "id": record_id, "ticker": ticker, "company": COMPANY.get(ticker, ticker),
            "sector": SECTORS.get(ticker, "Unclassified"), "date": published, "title": title,
            "initiative": title, "url": url, "excerpts": quotes, "role": "announcement",
            "source_org": COMPANY.get(ticker, ticker), "source_type": "issuer release", "ai_context": True,
            "curation": "rule_screened", "date_source": source, "retrieved_at": meta["retrieved_at"],
            "raw_sha256": meta["sha256"]})
    out_dir = ROOT / "data/corpus/screening"
    out_dir.mkdir(parents=True, exist_ok=True)
    with (out_dir / "press_release_screen.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(decisions[0]))
        writer.writeheader()
        writer.writerows(decisions)
    flow = {"sitemap_candidates": len(candidates), "press_release_urls": len(pool),
            "reasons": dict(Counter(d["reason"] for d in decisions)), "included": len(included),
            "by_issuer": dict(Counter(r["ticker"] for r in included)),
            "by_year": dict(sorted(Counter(r["date"][:4] for r in included).items()))}
    (out_dir / "flow.json").write_text(json.dumps(flow, indent=2), encoding="utf-8")
    args.out.write_text(json.dumps(corpus + included, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(flow, indent=2))


if __name__ == "__main__":
    main()
