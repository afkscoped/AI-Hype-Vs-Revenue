"""Conservative CPU claim extraction and six announcement-day rubric dimensions."""
import re
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from .corpus import identifier, segments

VERSION = "rules-1.1"
AI = re.compile(r"\b(?:AI|GenAI|Gen AI|generative artificial intelligence|artificial intelligence|"
                r"machine learning|LLMs?|large language models?|agentic AI)\b")
METRICS = [
    ("revenue_run_rate", r"\bannualized\b.{0,30}\brevenue\b"),
    ("revenue", r"\b(?:recogni[sz]ed|reported|generated|AI[- ]related|AI)\s+(?:[\w-]+\s+){0,2}revenue\b"),
    ("bookings", r"\b(?:bookings|order book|order intake|deal wins|contract value|TCV)\b"),
    ("savings", r"\b(?:sav(?:e|ed|ings)|reduc(?:e|ed|tion).*?\bcosts?|cost reduc(?:e|tion))\b"),
    ("investment", r"\b(?:invest(?:s|ed|ing|ment)?|capital expenditure|capex)\b"),
    ("training", r"\b(?:upskill|train)(?:s|ed|ing)?\b"),
    ("usage", r"\b(?:use cases|agents|applications)\b"),
    ("adoption", r"\b(?:users|paying customers|adopted|customers using)\b"),
    ("spam_detection", r"\b(?:spam calls|spam SMS|spam messages)\b"),
]
TYPES = [
    ("commercial_results", r"\b(?:revenue|bookings|savings|contract value|spam calls)\b"),
    ("investment", r"\b(?:invest(?:s|ed|ing|ment)?|capital expenditure|capex)\b"),
    ("training", r"\b(?:upskill|train)(?:s|ed|ing)?\b"),
    ("partnership", r"\b(?:partnership|partners?|collaborat(?:e|es|ing|ion)|(?:MoU|memorandum))\b"),
    ("product_launch", r"\b(?:launch(?:ed|es|ing)?|introduc(?:ed|es|ing)|unveil(?:ed|s|ing)?)\b"),
    ("deployment", r"\b(?:deploy(?:ed|s|ment)?|is using|integrat(?:ed|es|ion)|available|in use|has identified|has flagged)\b"),
    ("infrastructure", r"\b(?:build|develop|establish|supercomputer|computing infrastructure)\b"),
]
PROMOTION = re.compile(r"\b(?:industry[- ]first|world[- ]class|transformative|groundbreaking|"
                       r"unprecedented|revolutioni[sz]\w*|state[- ]of[- ]the[- ]art|best[- ]in[- ]class|"
                       r"leading|game[- ]changing|cutting[- ]edge|next[- ]generation)\b", re.I)
PERIOD = re.compile(r"\b(?:over the next \w+ years?|within \w+ (?:months?|years?)|"
                    r"within just \w+ months|every day|fiscal year \d{4}|FY\s*\d{2,4}|Q[1-4](?:\s+\d{4})?|"
                    r"by \d{4}|since \w+ \d{4}|in \d{4})\b", re.I)
NUMBER = re.compile(
    r"(?<![\w.])(?:(?P<currency>US\$|USD|INR|Rs\.?|₹|\$|€|EUR|GBP|£)\s*)?"
    r"(?P<value>\d+(?:,\d+)*(?:\.\d+)?)(?P<plus>\+)?"
    r"(?:\s*(?P<unit>crores?|lakhs?|millions?|billions?|trillions?|%|percent|"
    r"use cases|agents|applications|customers|employees|MW))?(?!\w|\.\d)", re.I,
)
CURRENCIES = {"rs": "INR", "₹": "INR", "$": "USD", "us$": "USD", "€": "EUR", "£": "GBP"}
MULTIPLIERS = {"crore": 10**7, "lakh": 10**5, "million": 10**6, "billion": 10**9, "trillion": 10**12}
BASELINE = {"strategic_intent": 1, "training": 1, "partnership": 2, "product_launch": 3,
            "deployment": 3, "infrastructure": 1, "investment": 4, "commercial_results": 5}


class Quantity(BaseModel):
    literal: str
    amount: float
    normalized: float
    unit: str | None
    currency: str | None
    comparator: Literal["greater_than", "at_least", "exact_as_reported"]


class Claim(BaseModel):
    id: str
    document_id: str
    ticker: str
    company: str
    initiative: str
    related_initiatives: list[str]
    date: str
    quote: str
    start: int
    end: int
    page: int | None
    type: str
    modality: str
    metric: str | None
    period: str | None
    deadline: str | None = None
    quantities: list[Quantity]
    category: int
    scope: str
    partner: str | None
    model: str = VERSION
    confidence: str = "rule match, unvalidated"


def match_kind(text, patterns, default=None):
    choices = [(m.start(), index, label) for index, (label, regex) in enumerate(patterns)
               if (m := re.search(regex, text, re.I))]
    return min(choices)[2] if choices else default


def quantities(text: str, metric: str | None = None) -> list[Quantity]:
    extracted = []
    for match in NUMBER.finditer(text):
        unit = match["unit"].lower() if match["unit"] else None
        currency = match["currency"].lower().rstrip(".") if match["currency"] else None
        if not currency and not unit:
            count = metric in {"training", "usage", "adoption", "spam_detection"}
            if not count or "," not in match["value"]:
                continue
        tail = unit[:-1] if unit and unit.endswith("s") else unit
        value = Decimal(match["value"].replace(",", ""))
        preceding = text[:match.start()]
        over = re.search(r"(?:\bover|\bmore than|>)\s*$", preceding, re.I)
        at_least = re.search(r"\bat least\s*$", preceding, re.I)
        extracted.append(Quantity(
            literal=match[0], amount=float(value), normalized=float(value * MULTIPLIERS.get(tail, 1)),
            unit=tail, currency=CURRENCIES.get(currency, currency.upper()) if currency else None,
            comparator="greater_than" if over else "at_least" if at_least or match["plus"] else "exact_as_reported",
        ))
    return extracted


def classify_modality(text):
    if re.search(r"\b(?:committed to|commits to|pledged)\b", text, re.I):
        return "committed"
    if re.search(r"\b(?:will|plans? to|aims? to|intends? to|to launch|to build|targets?)\b", text, re.I):
        return "planned"
    if re.search(r"\b(?:signed|entered into)\b", text, re.I):
        return "contractually_agreed"
    if re.search(r"\b(?:has identified|has flagged|reported|processed|generated|saved|successfully trained|successfully identify|flagged|has reduced|annualized)\b", text, re.I):
        return "reported_outcome"
    if re.search(r"\b(?:launched|announces the launch|announced the launch|launches|introduced|"
                 r"available|deployed|integrated|introduces|unveils)\b", text, re.I):
        return "completed"
    if re.search(r"\b(?:using|working|rollout|piloting|collaborates|collaborating|underway|was chosen|expanded its collaboration)\b", text, re.I):
        return "in_progress"
    return "unspecified"


def extract(document):
    claims = []
    for chunk in document["chunks"]:
        if not (AI.search(chunk["text"]) or document.get("ai_context")):
            continue
        for ix, (start, end) in enumerate(segments(chunk["text"])):
            quote = chunk["text"][start:end]
            kind = match_kind(quote, TYPES)
            metric = match_kind(quote, METRICS)
            values = quantities(quote, metric)
            if not kind and not metric:
                if not AI.search(quote) or len(quote.split()) < 4:
                    continue
                kind = "strategic_intent"
            kind = kind or ("commercial_results" if metric in ("revenue", "bookings", "savings") else "strategic_intent")
            modality = classify_modality(quote)
            absolute_start = chunk["start"] + start
            absolute_end = chunk["start"] + end
            if document["body"][absolute_start:absolute_end] != quote:
                raise ValueError("Quote offset integrity error")
            period_match = PERIOD.search(quote)
            category = BASELINE[kind]
            if category == 4 and not any(value.currency for value in values):
                category = 1
            if category == 5 and modality not in {"completed", "reported_outcome", "contractually_agreed"}:
                category = 1
            claims.append(Claim(
                id=identifier(chunk["id"], str(ix)), document_id=document["id"], ticker=document["ticker"],
                company=document["company"], initiative=document["initiative"],
                related_initiatives=document.get("related", []), date=document["date"], quote=quote,
                start=absolute_start, end=absolute_end, page=chunk["page"], type=kind, modality=modality,
                metric=metric, period=period_match[0] if period_match else None, quantities=values,
                category=category, scope=document.get("scope", document["company"]), partner=document.get("partner"),
            ).model_dump())
    return claims


def score(claim):
    q, kind, modality = claim["quote"], claim["type"], claim["modality"]
    quantity = bool(claim["quantities"])
    commercial_metric = claim["metric"] in {"revenue", "revenue_run_rate", "bookings", "investment", "savings", "adoption", "spam_detection"}
    named = bool(claim.get("initiative") and claim["initiative"] != "Imported disclosure")
    period = bool(claim["period"])
    outcome = modality == "reported_outcome"
    launch = kind in {"product_launch", "deployment"} and modality == "completed"
    pilot = bool(re.search(r"\b(?:pilot|prototype|proof of concept)\b", q, re.I))
    commercial = 0
    if outcome and quantity and claim["metric"] in {"revenue", "savings"}:
        commercial = 4
    elif modality == "contractually_agreed" and claim["metric"] == "bookings":
        commercial = 3
    elif pilot or (outcome and claim["metric"] == "adoption"):
        commercial = 2
    elif bool(re.search(r"\b(?:clients?|customers?|commercial)\b", q, re.I)):
        commercial = 1
    values = {
        "financial_specificity": (4 if period else 3) if quantity and commercial_metric else
                                 2 if commercial_metric else 1 if commercial else 0,
        "implementation_maturity": 4 if outcome and quantity else 3 if launch else 2 if pilot or modality == "in_progress"
                                   else 1 if modality in {"planned", "committed", "contractually_agreed"} else 0,
        "commercial_evidence": commercial,
        "commitment_clarity": min(4, int(kind != "strategic_intent") + int(named) + int(period) + int(quantity)),
        "verifiability": min(4, int(named) + int(kind != "strategic_intent") + int(quantity) + int(period)),
        "promotional_intensity": min(4, len(PROMOTION.findall(q))),
    }
    flags = [label for label, exists in (("quantity", quantity), ("period", period), ("initiative", named)) if not exists]
    explanations = {
        "financial_specificity": f"Commercial/operational metric: {claim['metric'] or 'unstated'}. Quantity present: {quantity}. Period present: {period}.",
        "implementation_maturity": f"Modality: {modality}. Launch or deployment: {launch}. Pilot language: {pilot}.",
        "commercial_evidence": f"Metric: {claim['metric'] or 'unstated'}. Outcome language: {outcome}. Customer benefit, pilot and realised-value criteria are evaluated separately.",
        "commitment_clarity": f"An action, named initiative, quantity and period each contribute one point when present.",
        "verifiability": f"The source supplies {4 - len(flags) if kind != 'strategic_intent' else 3 - len(flags)} of four checkable fields: initiative, action, quantity and period.",
        "promotional_intensity": "Matched language: " + (", ".join(PROMOTION.findall(q)) or "none") + ".",
    }
    return {"id": claim["id"], "dqi": 5 * sum(v for key, v in values.items() if key != "promotional_intensity"),
            "pii": 25 * values["promotional_intensity"], "dimensions": values,
            "explanations": explanations, "quote": q, "missing": flags,
            "provenance": "machine_generated", "model": VERSION}
