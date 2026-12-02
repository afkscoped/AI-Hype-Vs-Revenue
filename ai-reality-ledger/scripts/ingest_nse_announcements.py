"""Turn NSE corporate-announcement CSV exports into a screened, timestamped event corpus.

Why: the pilot corpus is 24 hand-picked excerpts. A publishable study needs a systematically
enumerated sample with exchange dissemination times and a confound screen. This script does that
from CSV files exported by a person from the NSE website, which keeps collection within NSE's terms
(no automated scraping here).

How to get the input
1. Open https://www.nseindia.com/companies-listing/corporate-filings-announcements
2. Choose "Equity", set a date range (NSE limits each export, so export month by month) and leave the
   company field empty to cover every listed issuer. Do NOT filter by keyword on the site: the confound
   screen needs every announcement by the same issuer around each AI event.
3. Click "Download (.csv)" and save every file into one folder, for example data/raw/nse/.

Run
    python scripts/ingest_nse_announcements.py data/raw/nse --universe data/raw/nifty500.csv \
        --out data/candidates/nse-2022-2026

Outputs (in --out)
- candidates.csv  : every AI-keyword announcement with timestamp, confound flags and the exclusion reason
- disclosures.json: included events in the corpus format used by backend/corpus.py
- flow.json       : PRISMA-style counts for the sample-construction figure

Attachments (PDFs) are not downloaded. If a person saves an attachment as <attachment file name> in
--attachments, its text layer replaces the short NSE summary as the analysed text.
"""
import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from backend.corpus import document_text, identifier, normalize  # noqa: E402

AI = re.compile(r"\b(?:artificial intelligence|A\.?I\.?(?=[\s,.;:)-])|Gen ?AI|generative AI|machine learning|"
                r"LLMs?|large language models?|agentic|AI[- ](?:first|powered|led|driven|native|platform|lab|"
                r"centre|center|studio|agents?)|copilot)\b")
# Announcements that move prices for reasons unrelated to AI. Same issuer, within the screen window.
CONFOUNDS = re.compile(r"financial results|outcome of board meeting|dividend|bonus|split|buy ?back|"
                       r"acquisition|amalgamation|merger|demerger|scheme of arrangement|credit rating|"
                       r"fund ?rais|qualified institutions placement|\bQIP\b|preferential issue|rights issue|"
                       r"change in (?:director|management|key managerial)|resignation|appointment of (?:md|ceo)|"
                       r"order (?:win|received|inflow)|bag(?:s|ged)? (?:an? )?(?:order|contract)|receipt of (?:an? )?order|"
                       r"award of (?:a )?contract|contract win", re.I)
ALIASES = {
    "symbol": ["symbol"],
    "company": ["company name", "company"],
    "subject": ["subject", "purpose"],
    "details": ["details", "description", "desc"],
    "broadcast": ["broadcast date/time", "broadcast date", "an_dt", "dissemination", "exchdisstime"],
    "attachment": ["attachment", "attchmntfile", "attachment file"],
}


def load_exports(folder: Path) -> pd.DataFrame:
    frames = []
    for path in sorted(folder.glob("*.csv")):
        frame = pd.read_csv(path, dtype=str, encoding="utf-8-sig").fillna("")
        lookup = {c.strip().lower(): c for c in frame.columns}
        renamed = {}
        for target, names in ALIASES.items():
            source = next((lookup[n] for n in names if n in lookup), None)
            if source is None and target in ("symbol", "subject", "broadcast"):
                raise SystemExit(f"{path.name}: missing a '{target}' column. Columns: {list(frame.columns)}")
            if source:
                renamed[source] = target
        frame = frame.rename(columns=renamed)[list(renamed.values())]
        frame["source_file"] = path.name
        frames.append(frame)
    if not frames:
        raise SystemExit(f"No CSV exports in {folder}")
    data = pd.concat(frames, ignore_index=True)
    for column in ALIASES:
        if column not in data:
            data[column] = ""
    stamp = pd.to_datetime(data["broadcast"].str.strip(), format="mixed", dayfirst=True, errors="coerce")
    data["timestamp"] = stamp.dt.tz_localize("Asia/Kolkata", nonexistent="NaT", ambiguous="NaT")
    data["symbol"] = data["symbol"].str.strip().str.upper()
    data = data.drop_duplicates(subset=["symbol", "subject", "details", "broadcast"])
    return data.sort_values(["symbol", "timestamp"]).reset_index(drop=True)


def screen(data: pd.DataFrame, window_days: int, universe: set[str] | None, start: str, end: str):
    text = (data["subject"] + " " + data["details"]).map(normalize)
    data = data.assign(text=text, ai=text.str.contains(AI))
    flow = Counter(exported=len(data), ai_keyword=int(data["ai"].sum()))
    rows = []
    by_symbol = {symbol: frame for symbol, frame in data.groupby("symbol")}
    seen_text = set()
    for index, row in data[data["ai"]].iterrows():
        reason = None
        if pd.isna(row["timestamp"]):
            reason = "unparseable_timestamp"
        elif not start <= row["timestamp"].date().isoformat() <= end:
            reason = "outside_study_period"
        elif universe is not None and row["symbol"] not in universe:
            reason = "outside_issuer_universe"
        elif (row["symbol"], row["text"].lower()) in seen_text:
            reason = "duplicate_release"
        seen_text.add((row["symbol"], row["text"].lower()))
        others = by_symbol[row["symbol"]].drop(index)
        if not pd.isna(row["timestamp"]):
            near = others[(others["timestamp"] - row["timestamp"]).abs() <= pd.Timedelta(days=window_days)]
        else:
            near = others.iloc[0:0]
        confounds = [f"{r.timestamp:%Y-%m-%d %H:%M} {r.subject}" for r in near.itertuples()
                     if CONFOUNDS.search(f"{r.subject} {r.details}") and not AI.search(f"{r.subject} {r.details}")]
        ai_cluster = int(near["ai"].sum())
        rows.append({"id": identifier(row["symbol"], str(row["timestamp"]), row["subject"])[:12],
                     "symbol": row["symbol"], "company": row["company"],
                     "published_at": None if pd.isna(row["timestamp"]) else row["timestamp"].isoformat(),
                     "after_close": None if pd.isna(row["timestamp"]) else row["timestamp"].strftime("%H:%M:%S") >= "15:30:00",
                     "subject": row["subject"], "details": row["details"], "attachment": row["attachment"],
                     "confounds": " | ".join(confounds), "same_issuer_ai_releases_nearby": ai_cluster,
                     "confound_review": "screened_confounded" if confounds else "screened_clear",
                     "exclusion": reason, "source_file": row["source_file"]})
    for row in rows:
        flow[row["exclusion"] or "included"] += 1
    included = [r for r in rows if not r["exclusion"]]
    flow["included_clean"] = sum(r["confound_review"] == "screened_clear" for r in included)
    flow["included_confounded"] = len(included) - flow["included_clean"]
    flow["issuers_included"] = len({r["symbol"] for r in included})
    return rows, dict(flow)


def to_corpus(rows, attachments: Path | None, sectors: dict[str, str]):
    records = []
    for row in rows:
        if row["exclusion"]:
            continue
        excerpts, source, pages = [row["details"] or row["subject"]], "NSE announcement summary", []
        name = Path(row["attachment"]).name if row["attachment"] else ""
        local = attachments / name if attachments and name else None
        if local and local.exists():
            parts = [(page, text) for page, text in document_text(local.read_bytes(), local.name) if text]
            if parts:
                excerpts, pages, source = [t for _, t in parts], [p for p, _ in parts], "exchange filing full text"
        url = row["attachment"] if str(row["attachment"]).startswith("https://") else \
            f"https://www.nseindia.com/companies-listing/corporate-filings-announcements#{row['symbol']}-{row['id']}"
        records.append({"id": f"{row['symbol'].lower()}-{row['id']}", "ticker": row["symbol"],
                        "company": row["company"] or row["symbol"], "sector": sectors.get(row["symbol"], "unclassified"),
                        "date": row["published_at"][:10], "published_at": row["published_at"],
                        "title": row["subject"], "initiative": "Exchange announcement", "url": url,
                        "excerpts": excerpts, **({"pages": pages} if pages else {}), "role": "announcement",
                        "source_org": "NSE", "source_type": source, "ai_context": True,
                        "confound_review": row["confound_review"]})
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("exports", type=Path, help="folder of NSE announcement CSV exports")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--universe", type=Path, help="CSV with a Symbol column (e.g. the NIFTY 500 list)")
    parser.add_argument("--sectors", type=Path, help="CSV with Symbol and Industry columns (NSE index lists have both)")
    parser.add_argument("--attachments", type=Path, help="folder of manually saved filing PDFs")
    parser.add_argument("--start", default="2022-01-01")
    parser.add_argument("--end", default="2026-09-30")
    parser.add_argument("--window-days", type=int, default=3, help="calendar days either side for the confound screen")
    args = parser.parse_args()
    universe, sectors = None, {}
    for path in (args.universe, args.sectors):
        if path:
            table = pd.read_csv(path, dtype=str)
            table.columns = [c.strip().lower() for c in table.columns]
            if path == args.universe:
                universe = set(table["symbol"].str.strip().str.upper())
            if "industry" in table:
                sectors |= dict(zip(table["symbol"].str.strip().str.upper(), table["industry"].str.strip()))
    rows, flow = screen(load_exports(args.exports), args.window_days, universe, args.start, args.end)
    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "candidates.csv").open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]) if rows else ["id"])
        writer.writeheader()
        writer.writerows(rows)
    corpus = to_corpus(rows, args.attachments, sectors)
    (args.out / "disclosures.json").write_text(json.dumps(corpus, indent=2, ensure_ascii=False), encoding="utf-8")
    (args.out / "flow.json").write_text(json.dumps(flow, indent=2), encoding="utf-8")
    print(json.dumps(flow, indent=2))


if __name__ == "__main__":
    main()
