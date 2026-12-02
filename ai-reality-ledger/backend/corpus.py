"""Document ingestion, format parsing, deduplication, and normalized excerpt offsets."""
import csv
import hashlib
import io
import json
import re
import zipfile
import xml.etree.ElementTree as ET
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]

COMPANY_ALIASES = {
    "TCS": ("Tata Consultancy Services", "IT services"),
    "TATA CONSULTANCY SERVICES": ("Tata Consultancy Services", "IT services"),
    "INFY": ("Infosys", "IT services"),
    "INFOSYS": ("Infosys", "IT services"),
    "WIPRO": ("Wipro", "IT services"),
    "HCLTECH": ("HCLTech", "IT services"),
    "HCL": ("HCLTech", "IT services"),
    "TECHM": ("Tech Mahindra", "IT services"),
    "TECH MAHINDRA": ("Tech Mahindra", "IT services"),
    "LTIM": ("LTIMindtree", "IT services"),
    "LTIMINDTREE": ("LTIMindtree", "IT services"),
    "PERSISTENT": ("Persistent Systems", "IT services"),
    "PERSISTENT SYSTEMS": ("Persistent Systems", "IT services"),
    "COFORGE": ("Coforge", "IT services"),
    "MPHASIS": ("Mphasis", "IT services"),
    "RELIANCE": ("Reliance Industries", "Diversified"),
    "RELIANCE INDUSTRIES": ("Reliance Industries", "Diversified"),
    "BHARTIARTL": ("Bharti Airtel", "Telecommunications"),
    "AIRTEL": ("Bharti Airtel", "Telecommunications"),
    "TATACOMM": ("Tata Communications", "Telecommunications"),
    "TATA COMMUNICATIONS": ("Tata Communications", "Telecommunications"),
    "HDFCBANK": ("HDFC Bank", "Banking and financial services"),
    "HDFC BANK": ("HDFC Bank", "Banking and financial services"),
}


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def identifier(*parts: str) -> str:
    return digest("|".join(parts).encode())[:16]


def normalize(text: str) -> str:
    return " ".join(text.split())


def resolve_company(ticker_or_name: str) -> tuple[str, str]:
    key = normalize(ticker_or_name).upper()
    return COMPANY_ALIASES.get(key, (ticker_or_name, "Other"))


def _docx_text(raw: bytes) -> list[tuple[int | None, str]]:
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        xml_bytes = zf.read("word/document.xml")
    root = ET.fromstring(xml_bytes)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    paras = []
    for p in root.findall(".//w:p", ns):
        txt = "".join(t.text or "" for t in p.findall(".//w:t", ns))
        if txt.strip():
            paras.append(normalize(txt))
    return [(None, "\n".join(paras))] if paras else []


def document_text(file: bytes, filename: str) -> list[tuple[int | None, str]]:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        from pypdf import PdfReader
        return [(number, normalize(page.extract_text() or ""))
                for number, page in enumerate(PdfReader(io.BytesIO(file)).pages, 1)]
    if ext in (".html", ".htm"):
        soup = BeautifulSoup(file, "html.parser")
        for tag in soup(["script", "style", "nav", "header", "footer", "aside"]):
            tag.decompose()
        body = soup.find("article") or soup.find("main") or soup
        return [(None, normalize(body.get_text(" ", strip=True)))]
    if ext in (".txt", ".md"):
        return [(None, normalize(file.decode("utf-8-sig")))]
    if ext == ".csv":
        rows = list(csv.reader(io.StringIO(file.decode("utf-8-sig"))))
        return [(None, normalize(" ".join(" ".join(r) for r in rows)))]
    if ext == ".json":
        obj = json.loads(file.decode("utf-8-sig"))
        return [(None, normalize(json.dumps(obj, ensure_ascii=False)))]
    if ext == ".docx":
        return _docx_text(file)
    raise ValueError("Use a UTF-8 text, HTML, CSV, JSON, DOCX or text-layer PDF file")


def near_duplicates(documents: list[dict], threshold: float = 0.85) -> list[dict]:
    def grams(text: str) -> set[str]:
        s = re.sub(r"\W+", " ", text.lower()).strip()
        return {s[i:i + 5] for i in range(max(1, len(s) - 4))}

    issues = []
    sigs = [(doc["id"], doc["ticker"], grams(doc["body"])) for doc in documents]
    for i in range(len(sigs)):
        id_a, t_a, g_a = sigs[i]
        for j in range(i + 1, len(sigs)):
            id_b, t_b, g_b = sigs[j]
            if t_a != t_b or not g_a or not g_b:
                continue
            sim = len(g_a & g_b) / len(g_a | g_b)
            if sim >= threshold:
                issues.append({"id": f"{id_a}:{id_b}", "reason": "near_duplicate_detected", "similarity": round(sim, 4)})
    return issues


def load_corpus(path: Path, cutoff: date):
    rows = json.loads(path.read_text(encoding="utf-8-sig"))
    included, exclusions = [], []
    ids, urls, texts = set(), set(), set()
    for row in rows:
        if date.fromisoformat(row["date"]) > cutoff:
            exclusions.append({"id": row["id"], "reason": "after_cutoff"})
            continue
        passages = [normalize(text) for text in row["excerpts"] if text.strip()]
        body = "\n".join(passages)
        sha = digest(body.encode())
        text_key = (row["ticker"], sha)
        if row["id"] in ids or (row["ticker"], row["url"]) in urls or text_key in texts or not body:
            exclusions.append({"id": row["id"], "reason": "duplicate_or_empty"})
            continue
        if not row["url"].startswith("https://"):
            raise ValueError("Official HTTPS source required")
        ids.add(row["id"])
        urls.add((row["ticker"], row["url"]))
        texts.add(text_key)
        chunks, offset = [], 0
        for position, quote in enumerate(passages):
            page_numbers = row.get("pages", [])
            page = page_numbers[position] if position < len(page_numbers) else None
            chunks.append({"id": identifier(row["id"], str(position)), "document_id": row["id"],
                           "text": quote, "start": offset, "end": offset + len(quote), "page": page})
            offset += len(quote) + 1
        document = {k: v for k, v in row.items() if k not in ("excerpts", "pages")}
        included.append({**document, "body": body, "chunks": chunks, "sha256": sha,
                         "hash_scope": "normalized archived excerpts", "precision": "date",
                         "timezone": "Asia/Kolkata", "provenance": "official source, curated excerpt",
                         "retrieved_on": "2026-12-01", "text_status": "selected excerpts",
                         "usage": "brief attributed research quotations",
                         "confound_review": row.get("confound_review", "unreviewed"),
                         "filename": row["url"].rstrip("/").rsplit("/", 1)[-1]})
    return included, exclusions


def segments(text: str):
    """Split near sentence boundaries and independent coordinated actions."""
    expression = re.compile(r";\s+|(?<=[!?])\s+|(?<=[.])\s+(?=[A-Z][a-z])|"
                            r"(?:,\s+|,?\s+and\s+)(?=(?:launch|reduce|invest|train|deploy|develop|build|hire|increase)\b)", re.I)
    start = 0
    for match in expression.finditer(text):
        if text[start:match.start()].strip():
            yield start, match.start()
        start = match.end()
    if text[start:].strip():
        yield start, len(text)
