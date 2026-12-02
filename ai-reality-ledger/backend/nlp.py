"""Conservative CPU claim extraction, relevance classification, and six rubric dimensions."""
import re
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel

from .corpus import identifier, segments

VERSION = "rules-2.0"
AI = re.compile(r"\b(?:AI|GenAI|Gen AI|generative artificial intelligence|artificial intelligence|"
                r"machine learning|ML|LLMs?|large language models?|agentic AI)\b")
METRICS = [
    ("revenue_run_rate", r"\bannualized\b.{0,30}\brevenue\b"),
    ("revenue", r"\b(?:recogni[sz]ed|reported|generated|AI[- ]related|AI)\s+(?:[\w-]+\s+){0,2}revenue\b"),
    ("bookings", r"\b(?:bookings|order book|order intake|deal wins|contract value|TCV)\b"),
    ("savings", r"\b(?:sav(?:e|ed|ings)|reduc(?:e|ed|tion).*?\bcosts?|cost reduc(?:e|tion))\b"),
    ("investment", r"\b(?:invest(?:s|ed|ing|ment)?|capital expenditure|capex)\b"),
    ("training", r"\b(?:upskill|train|empower|reskilling)(?:s|ed|ing)?\b"),
    ("usage", r"\b(?:use cases|agents|applications|solutions)\b"),
    ("adoption", r"\b(?:users|paying customers|paid AI deployments|adopted|customers using|deployments)\b"),
    ("spam_detection", r"\b(?:spam calls|spam SMS|spam messages)\b"),
]
TYPES = [
    ("commercial_results", r"\b(?:revenue|bookings|savings|contract value|spam calls|paid AI deployments)\b"),
    ("investment", r"\b(?:invest(?:s|ed|ing|ment)?|capital expenditure|capex)\b"),
    ("training", r"\b(?:upskill|train|reskilling|empower)(?:s|ed|ing)?\b"),
    ("partnership", r"\b(?:partnership|partners?|partnering|collaborat(?:e|es|ing|ion)|(?:MoU|memorandum))\b"),
    ("product_launch", r"\b(?:launch(?:ed|es|ing)?|introduc(?:ed|es|ing)|unveil(?:ed|s|ing)?)\b"),
    ("deployment", r"\b(?:deploy(?:ed|s|ment)?|is using|integrat(?:ed|es|ion)|available|in use|has identified|has flagged|delivering)\b"),
    ("infrastructure", r"\b(?:build|develop|establish|supercomputer|computing infrastructure|data lake)\b"),
]
PROMOTION = re.compile(r"\b(?:industry[- ]first|industry[- ]leading|world[- ]class|world[- ]leading|"
                       r"transformative|groundbreaking|unprecedented|unparalleled|revolutioni[sz]\w*|"
                       r"state[- ]of[- ]the[- ]art|best[- ]in[- ]class|market[- ]leading|"
                       r"game[- ]changing|cutting[- ]edge|next[- ]generation|next[- ]gen|first[- ]of[- ]its[- ]kind)\b", re.I)
PERIOD = re.compile(r"\b(?:over the next \w+ years?|over the last \w+ years?|within \w+ (?:months?|years?)|"
                    r"within just \w+ months|every day|by the end of FY[’']?\d{2,4}|fiscal year \d{4}|"
                    r"FY\s*[’']?\d{2,4}|Q[1-4](?:\s+\d{4})?|by \d{4}|since \w+ \d{4}|in \d{4})\b", re.I)
NUMBER = re.compile(
    r"(?<![\w.])(?P<sign>[-−])?\s*(?:(?P<currency>US\$|USD|INR|Rs\.?|₹|\$|€|EUR|GBP|£)\s*)?"
    r"(?P<value>\d+(?:,\d+)*(?:\.\d+)?)(?P<plus>\+)?"
    r"(?:\s*(?P<unit>crores?|lakhs?|millions?|billions?|trillions?|%|percent|"
    r"use cases|agents|applications|customers|employees|specialists|FDEs|deployments|solutions|partnerships|MW))?(?!\w|\.\d)", re.I,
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
    comparator: Literal["greater_than", "at_least", "at_most", "less_than", "exact_as_reported"]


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
    binding_strength: str = "unspecified"
    metric: str | None
    period: str | None
    deadline: str | None = None
    subject: str | None = None
    action: str | None = None
    object: str | None = None
    quantities: list[Quantity]
    category: int
    scope: str
    partner: str | None
    model: str = VERSION
    confidence: str = "rule match, unvalidated"
    extraction_confidence: float = 0.75


def match_kind(text, patterns, default=None):
    choices = [(m.start(), index, label) for index, (label, regex) in enumerate(patterns)
               if (m := re.search(regex, text, re.I))]
    return min(choices)[2] if choices else default


def normalize_deadline(period_text: str | None, pub_date: str) -> str | None:
    if not period_text:
        return None
    low = period_text.lower()
    if m := re.search(r"fy[’']?\s*(\d{2,4})", low):
        yr = int(m.group(1))
        yr = 2000 + yr if yr < 100 else yr
        return f"{yr}-03-31"
    if m := re.search(r"by\s+(\d{4})", low):
        return f"{m.group(1)}-12-31"
    if m := re.search(r"next\s+(two|three|four|five|\d+)\s+years?", low):
        words = {"two": 2, "three": 3, "four": 4, "five": 5}
        yrs = words.get(m.group(1), int(m.group(1)) if m.group(1).isdigit() else 1)
        year = int(pub_date[:4]) + yrs
        return f"{year}{pub_date[4:]}"
    return None


def classify_relevance(text: str, role: str | None = None) -> dict:
    has_ai = bool(AI.search(text))
    if not has_ai:
        return {"label": "unrelated_document", "confidence": 0.90, "rationale": "No AI terminology matched."}
    if role == "follow_up" or re.search(r"\b(?:since its launch|within just|annual report|has witnessed)\b", text, re.I):
        return {"label": "ai_follow_up_disclosure", "confidence": 0.85, "rationale": "AI disclosure referencing retrospective progress or follow-up."}
    if role == "context" or re.search(r"\b(?:annualized|financial results|q[1-4]\s+fy)\b", text, re.I):
        return {"label": "ai_follow_up_disclosure", "confidence": 0.82, "rationale": "AI contextual earnings or operational disclosure."}
    if match_kind(text, TYPES) or match_kind(text, METRICS):
        return {"label": "material_ai_announcement", "confidence": 0.88, "rationale": "Specific AI initiative, launch, partnership, investment, or metric detected."}
    if len(text.split()) >= 12:
        return {"label": "general_ai_discussion", "confidence": 0.65, "rationale": "AI mentioned without a concrete initiative or metric."}
    return {"label": "incidental_ai_mention", "confidence": 0.60, "rationale": "Brief incidental AI reference."}


def quantities(text: str, metric: str | None = None) -> list[Quantity]:
    extracted = []
    for match in NUMBER.finditer(text):
        unit = match["unit"].lower() if match["unit"] else None
        currency = match["currency"].lower().rstrip(".") if match["currency"] else None
        if not currency and not unit:
            count = metric in {"training", "usage", "adoption", "spam_detection"}
            if not count or "," not in match["value"]:
                continue
        tail = unit[:-1] if unit and unit.endswith("s") and unit not in {"fdes"} else unit
        value = Decimal(match["value"].replace(",", ""))
        if match["sign"]:
            value = -value
        preceding = text[:match.start()]
        over = re.search(r"(?:\bover|\bmore than|>)\s*$", preceding, re.I)
        at_least = re.search(r"\bat least\s*$", preceding, re.I)
        at_most = re.search(r"(?:\bup to|\bat most|\bno more than|\bnot (?:to )?exceed(?:ing)?|\bmaximum of)\s*$", preceding, re.I)
        less_than = re.search(r"(?:\bunder|\bless than|<)\s*$", preceding, re.I)
        extracted.append(Quantity(
            literal=match[0], amount=float(value), normalized=float(value * MULTIPLIERS.get(tail, 1)),
            unit=tail, currency=CURRENCIES.get(currency, currency.upper()) if currency else None,
            comparator="greater_than" if over else "at_least" if at_least or match["plus"] else
            "at_most" if at_most else "less_than" if less_than else "exact_as_reported",
        ))
    return extracted


def classify_modality(text):
    if re.search(r"\b(?:not|has not|have not|not yet|never)\s+(?:been\s+)?(?:launched|deployed|completed|released|introduced)\b", text, re.I):
        return "not_completed"
    if re.search(r"\b(?:withdrawn|cancelled|canceled|discontinued|abandoned|terminated)\b", text, re.I):
        return "withdrawn"
    if re.search(r"\b(?:revised|scaled back|delayed|postponed|modified target)\b", text, re.I):
        return "revised"
    if re.search(r"\b(?:non[- ]binding|memorandum of understanding|\bMOU\b)\b", text, re.I):
        return "non_binding_agreement"
    if re.search(r"\b(?:committed to|commits to|pledged)\b", text, re.I):
        return "committed"
    if re.search(r"\b(?:will|plans? to|aims? to|aiming to|intends? to|to launch|to build|targets?)\b", text, re.I):
        return "planned"
    if re.search(r"\b(?:signed|entered into)\b", text, re.I):
        return "contractually_agreed"
    if re.search(r"\b(?:has identified|has flagged|reported|processed|generated|saved|successfully trained|successfully identify|flagged|has reduced|annualized|has witnessed|delivered|established)\b", text, re.I):
        return "reported_outcome"
    if re.search(r"\b(?:launched|announces the launch|announced the launch|launches|introduced|"
                 r"available|deployed|integrated|introduces|unveils|unveiled|delivering)\b", text, re.I):
        return "completed"
    if re.search(r"\b(?:using|working|rollout|piloting|collaborates|collaborating|partnering|underway|was chosen|expanded its collaboration|scaling)\b", text, re.I):
        return "in_progress"
    return "unspecified"


def binding_strength(modality: str) -> str:
    return {
        "non_binding_agreement": "non_binding",
        "planned": "aspirational_or_planned",
        "committed": "committed",
        "contractually_agreed": "contractual",
        "completed": "realized",
        "reported_outcome": "realized",
        "in_progress": "in_progress",
        "not_completed": "negated",
        "revised": "revised",
        "withdrawn": "withdrawn",
    }.get(modality, "unspecified")


def _sao(quote: str, company: str, kind: str, initiative: str) -> tuple[str, str, str]:
    action_m = re.search(r"\b(launched|announced|unveiled|committed|signed|collaborates|partnering|will\s+\w+|aiming\s+to\s+\w+|delivered|witnessed|identified|flagged|reduced)\b", quote, re.I)
    action = action_m.group(1).lower() if action_m else kind.replace("_", " ")
    return company, action, initiative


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
            period_str = period_match[0] if period_match else None
            deadline = normalize_deadline(period_str, document["date"])
            category = BASELINE[kind]
            if category == 4 and not any(value.currency for value in values):
                category = 1
            if category == 5 and modality not in {"completed", "reported_outcome", "contractually_agreed"}:
                category = 1
            subj, act, obj = _sao(quote, document["company"], kind, document["initiative"])
            conf = round(min(0.95, 0.55 + 0.12 * int(kind != "strategic_intent") + 0.12 * int(bool(values)) + 0.1 * int(modality != "unspecified")), 2)
            claims.append(Claim(
                id=identifier(chunk["id"], str(ix)), document_id=document["id"], ticker=document["ticker"],
                company=document["company"], initiative=document["initiative"],
                related_initiatives=document.get("related", []), date=document["date"], quote=quote,
                start=absolute_start, end=absolute_end, page=chunk["page"], type=kind, modality=modality,
                binding_strength=binding_strength(modality), metric=metric, period=period_str, deadline=deadline,
                subject=subj, action=act, object=obj, quantities=values,
                category=category, scope=document.get("scope", document["company"]), partner=document.get("partner"),
                extraction_confidence=conf,
            ).model_dump())
    return claims


def score(claim):
    q, kind, modality = claim["quote"], claim["type"], claim["modality"]
    quantity = bool(claim["quantities"])
    commercial_metric = claim["metric"] in {"revenue", "revenue_run_rate", "bookings", "investment", "savings", "adoption", "spam_detection", "usage"}
    named = bool(claim.get("initiative") and claim["initiative"] != "Imported disclosure")
    period = bool(claim["period"])
    outcome = modality == "reported_outcome"
    launch = kind in {"product_launch", "deployment"} and modality == "completed"
    pilot = bool(re.search(r"\b(?:pilot|prototype|proof of concept)\b", q, re.I))
    commercial = 0
    if outcome and quantity and claim["metric"] in {"revenue", "savings", "adoption"}:
        commercial = 4
    elif (modality == "contractually_agreed" and claim["metric"] == "bookings") or (outcome and claim["metric"] == "revenue_run_rate"):
        commercial = 3
    elif pilot or (outcome and claim["metric"] in {"adoption", "spam_detection", "usage"}):
        commercial = 2
    elif bool(re.search(r"\b(?:clients?|customers?|commercial|paid)\b", q, re.I)):
        commercial = 1
    values = {
        "financial_specificity": (4 if period else 3) if quantity and commercial_metric else
                                 2 if commercial_metric else 1 if commercial else 0,
        "implementation_maturity": 4 if outcome and quantity else 3 if launch else 2 if pilot or modality == "in_progress"
                                   else 1 if modality in {"planned", "committed", "contractually_agreed"} else 0,
        "commercial_evidence": commercial,
        "commitment_clarity": min(4, int(kind != "strategic_intent") + int(named) +
                                  int(modality in {"committed", "planned", "contractually_agreed", "completed", "reported_outcome"}) + int(period or quantity)),
        "verifiability": min(4, int(named) + int(quantity) + int(period) +
                              int(claim.get("partner") is not None or claim.get("metric") is not None)),
        "promotional_intensity": min(4, len(PROMOTION.findall(q))),
    }
    flags = [label for label, exists in (("quantity", quantity), ("period", period), ("initiative", named)) if not exists]
    explanations = {
        "financial_specificity": f"Commercial/operational metric: {claim['metric'] or 'unstated'}. Quantity present: {quantity}. Period present: {period}.",
        "implementation_maturity": f"Modality: {modality}. Launch or deployment: {launch}. Pilot language: {pilot}.",
        "commercial_evidence": f"Metric: {claim['metric'] or 'unstated'}. Outcome language: {outcome}. Customer benefit, pilot and realised-value criteria are evaluated separately.",
        "commitment_clarity": f"Specific action: {kind != 'strategic_intent'}. Named initiative: {named}. Binding or outcome language: {modality in {'committed', 'planned', 'contractually_agreed', 'completed', 'reported_outcome'}}. A period or quantity is present: {period or quantity}.",
        "verifiability": f"Checkable fields: named initiative={named}, quantity={quantity}, period={period}, named partner or metric={claim.get('partner') is not None or claim.get('metric') is not None}.",
        "promotional_intensity": "Matched language: " + (", ".join(PROMOTION.findall(q)) or "none") + ".",
    }
    dqi = 5 * sum(v for key, v in values.items() if key != "promotional_intensity")
    alt_fc = round(12.5 * (values["financial_specificity"] + values["commercial_evidence"]), 2)
    alt_mat = round(25.0 * values["implementation_maturity"], 2)
    alt_vw = round(25.0 * (0.25 * values["financial_specificity"] + 0.20 * values["implementation_maturity"] +
                           0.25 * values["commercial_evidence"] + 0.15 * values["commitment_clarity"] +
                           0.15 * values["verifiability"]), 2)
    return {
        "id": claim["id"], "dqi": dqi, "pii": 25 * values["promotional_intensity"],
        "alternative_indices": {"financial_commercial": alt_fc, "maturity_only": alt_mat, "verifiability_weighted": alt_vw},
        "dimensions": values, "explanations": explanations, "quote": q, "missing": flags,
        "provenance": "machine_generated", "model": VERSION,
    }
