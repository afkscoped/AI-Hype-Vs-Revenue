"""Document ingestion and normalized, traceable excerpt offsets."""
import hashlib
import io
import json
import re
from datetime import date
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def identifier(*parts: str) -> str:
    return digest("|".join(parts).encode())[:16]


def normalize(text: str) -> str:
    return " ".join(text.split())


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
    raise ValueError("Use a UTF-8 text, HTML or text-layer PDF file")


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
                         "retrieved_on": "2026-11-29", "text_status": "selected excerpts",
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
