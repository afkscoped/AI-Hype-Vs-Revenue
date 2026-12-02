"""Generate a plain-language technical guide for the current AI Reality Ledger snapshot."""
from __future__ import annotations

import csv
import json
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
EXPORT = ROOT / "data" / "exports" / "pilot-v6"
OUT = ROOT / "research" / "paper_package" / "AI Reality Ledger Complete Project Guide.docx"

NAVY = "17324D"
BLUE = "2E6F95"
TEAL = "0F766E"
GOLD = "B7791F"
PALE_BLUE = "EAF3F8"
PALE_TEAL = "E8F5F2"
PALE_GOLD = "FFF5E1"
PALE_GREY = "F4F6F8"
MID_GREY = "6B7280"
DARK = "1F2937"
WHITE = "FFFFFF"


def read_json(name):
    return json.loads((EXPORT / name).read_text(encoding="utf-8"))


summary = read_json("summary.json")
manifest = read_json("manifest.json")
announcements = list(csv.DictReader((EXPORT / "announcements.csv").open(encoding="utf-8")))
literature = list(csv.DictReader((ROOT / "research" / "literature_matrix.csv").open(encoding="utf-8")))
tickers = sorted({row["ticker"] for row in announcements})
primary = summary["finance"]["windows"]["primary"]
drift = summary["finance"]["windows"]["drift"]


def pct(value, digits=3):
    return f"{value * 100:.{digits}f}%"


def shade(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def border(cell, color="D8DEE6", size="3"):
    tc_pr = cell._tc.get_or_add_tcPr()
    edges = tc_pr.first_child_found_in("w:tcBorders")
    if edges is None:
        edges = OxmlElement("w:tcBorders")
        tc_pr.append(edges)
    for edge in ("top", "left", "bottom", "right"):
        el = edges.find(qn("w:" + edge))
        if el is None:
            el = OxmlElement("w:" + edge)
            edges.append(el)
        el.set(qn("w:val"), "single")
        el.set(qn("w:sz"), size)
        el.set(qn("w:color"), color)


def cell_text(cell, text, bold=False, color=DARK, size=9):
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run(str(text))
    r.font.name = "Times New Roman"
    r.font.size = Pt(size)
    r.font.color.rgb = RGBColor.from_string(color)
    r.bold = bold
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    mark = OxmlElement("w:tblHeader")
    mark.set(qn("w:val"), "true")
    tr_pr.append(mark)


def make_table(rows, headers=None, widths=None, fill=NAVY, size=9):
    cols = len(headers or rows[0])
    tab = document.add_table(rows=1 if headers else 0, cols=cols)
    tab.alignment = WD_TABLE_ALIGNMENT.CENTER
    tab.style = "Table Grid"
    if headers:
        for i, value in enumerate(headers):
            cell_text(tab.rows[0].cells[i], value, True, WHITE, size)
            shade(tab.rows[0].cells[i], fill)
        repeat_header(tab.rows[0])
    for row in rows:
        cells = tab.add_row().cells
        for i, value in enumerate(row):
            cell_text(cells[i], value, False, DARK, size)
            shade(cells[i], PALE_GREY if len(tab.rows) % 2 == 0 else WHITE)
            border(cells[i])
    if widths:
        for row in tab.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Inches(width)
    document.add_paragraph().paragraph_format.space_after = Pt(0)
    return tab


def paragraph(text="", bold_prefix=None):
    p = document.add_paragraph()
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.08
    if bold_prefix and text.startswith(bold_prefix):
        first = p.add_run(bold_prefix)
        first.bold = True
        rest = p.add_run(text[len(bold_prefix):])
        runs = (first, rest)
    else:
        runs = (p.add_run(text),)
    for run in runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor.from_string(DARK)
    return p


def bullet(text, level=0):
    style = "List Bullet" if level == 0 else "List Bullet 2"
    p = document.add_paragraph(style=style)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor.from_string(DARK)
    return p


def numbered(text):
    p = document.add_paragraph(style="List Number")
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor.from_string(DARK)
    return p


def heading(text, level=1):
    p = document.add_heading(text, level=level)
    p.paragraph_format.keep_with_next = True
    return p


def callout(title, text, fill=PALE_BLUE, accent=BLUE):
    tab = document.add_table(rows=1, cols=1)
    tab.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tab.cell(0, 0)
    shade(cell, fill)
    border(cell, accent, "8")
    cell.text = ""
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(title)
    r.bold = True
    r.font.name = "Times New Roman"
    r.font.size = Pt(12)
    r.font.color.rgb = RGBColor.from_string(accent)
    p2 = cell.add_paragraph(text)
    for run in p2.runs:
        run.font.name = "Times New Roman"
        run.font.size = Pt(11)
        run.font.color.rgb = RGBColor.from_string(DARK)
    document.add_paragraph().paragraph_format.space_after = Pt(0)


def field(paragraph_obj, instruction):
    run = paragraph_obj.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instr, separate, text, end])


document = Document()
section = document.sections[0]
section.top_margin = Inches(0.78)
section.bottom_margin = Inches(0.75)
section.left_margin = Inches(0.85)
section.right_margin = Inches(0.85)
section.header_distance = Inches(0.35)
section.footer_distance = Inches(0.35)
styles = document.styles
styles["Normal"].font.name = "Times New Roman"
styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
styles["Normal"].font.size = Pt(11)
for name, size, color in [("Title", 24, NAVY), ("Heading 1", 17, NAVY), ("Heading 2", 14, BLUE), ("Heading 3", 12, TEAL)]:
    st = styles[name]
    st.font.name = "Times New Roman"
    st._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    st.font.size = Pt(size)
    st.font.bold = True
    st.font.color.rgb = RGBColor.from_string(color)

header = section.header.paragraphs[0]
header.alignment = WD_ALIGN_PARAGRAPH.RIGHT
hr = header.add_run("AI Reality Ledger  |  Complete Project Guide")
hr.font.name = "Times New Roman"
hr.font.size = Pt(8)
hr.font.color.rgb = RGBColor.from_string(MID_GREY)
footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
fr = footer.add_run("Local research edition  •  pilot-v6  •  Page ")
fr.font.name = "Times New Roman"
fr.font.size = Pt(8)
fr.font.color.rgb = RGBColor.from_string(MID_GREY)
field(footer, "PAGE")

# Cover page.
p = document.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(70)
r = p.add_run("AI REALITY LEDGER")
r.bold = True
r.font.name = "Times New Roman"
r.font.size = Pt(30)
r.font.color.rgb = RGBColor.from_string(NAVY)
p = document.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run("Complete Project Guide")
r.bold = True
r.font.name = "Times New Roman"
r.font.size = Pt(20)
r.font.color.rgb = RGBColor.from_string(BLUE)
p = document.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(16)
r = p.add_run("From AI promises to public evidence")
r.italic = True
r.font.name = "Times New Roman"
r.font.size = Pt(16)
r.font.color.rgb = RGBColor.from_string(TEAL)
p = document.add_paragraph()
p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(32)
r = p.add_run("A simple, detailed explanation of the system, methodology, dashboard, demo, paper contribution, and limits")
r.font.name = "Times New Roman"
r.font.size = Pt(13)
r.font.color.rgb = RGBColor.from_string(DARK)
make_table([
    ["Current sealed snapshot", summary.get("snapshot", "pilot-v6")],
    ["Data cut-off", summary.get("as_of", "2026-12-01")],
    ["Generated", "2 December 2026"],
    ["Audience", "Project demonstration, viva, paper writing, and reproducibility"],
], headers=["Item", "Value"], widths=[2.1, 4.7], fill=TEAL, size=10)
callout("Important reading rule", "This guide describes what the current local pilot actually does. A result marked exploratory is not a causal or publication-grade claim. Missing follow-up evidence is not the same thing as deception.", PALE_GOLD, GOLD)
document.add_page_break()

# Contents and quick orientation.
heading("How to use this guide", 1)
paragraph("Read Sections 1–5 to understand the idea and methodology. Use Section 6 while clicking through the dashboard. Use Section 7 as the exact classroom demonstration script. Sections 8–12 are the practical run instructions, paper checklist, dataset inventory, implementation audit, and glossary.")
make_table([
    ["1", "The project in one minute"],
    ["2", "What is novel and what is not being claimed"],
    ["3", "The complete system, end to end"],
    ["4", "Methodology explained like I am five"],
    ["5", "Datasets, snapshot, outputs, and figures"],
    ["6", "Every dashboard tab"],
    ["7", "Teacher demo script"],
    ["8", "How to run it and refresh data"],
    ["9", "Paper-ready content and recommended figures"],
    ["10", "What is implemented and what is still limited"],
    ["11", "Likely viva questions and easy answers"],
    ["12", "Glossary and project file map"],
], headers=["Section", "Purpose"], widths=[0.85, 5.95], fill=NAVY, size=10)
callout("The one-sentence explanation", "A company makes a public AI promise; the Ledger stores the exact words, scores how specific they are, looks for later dated evidence without using the future too early, follows the claim through a lifecycle, and shows the separate stock-market reaction.", PALE_BLUE, BLUE)
heading("Quick facts from the current snapshot", 2)
make_table([
    ["Issuers", str(summary["companies"]), "Indian listed companies represented in the retained corpus"],
    ["Official disclosure records", str(summary["documents"]), "Curated official-source records"],
    ["Announcements", str(summary["announcements"]), "Event records used by the dashboard"],
    ["Atomic claims", str(summary["claims"]), "Machine-extracted claim units"],
    ["Evidence candidates", str(summary["candidate_evidence"]), "Ranked passages checked against claims"],
    ["Documented progress", str(summary["documented_progress"]), "Claims with a source-reported follow-up signal"],
    ["Eligible market events", "31", "Events with a complete primary [-1,+1] CAR window"],
    ["Independent human labels", str(summary["independent_annotations"]), "No independent labels yet; review hooks are present"],
], headers=["Measure", "Value", "Plain meaning"], widths=[1.9, 0.8, 4.1], fill=TEAL, size=9)
document.add_page_break()

# Section 1.
heading("1. The project in one minute", 1)
heading("The problem", 2)
paragraph("Companies often announce exciting AI plans: a new platform, a partnership, a large investment, or a promise to improve revenue, productivity, or customer service. A headline tells us what was promised, but it does not automatically tell us what happened later.")
paragraph("The project asks a careful question: how far is the public AI promise from the later public evidence, and how did investors react around the announcement?")
heading("The ELI5 version", 2)
paragraph("Imagine a notebook kept by a very careful teacher. On page one, the teacher writes exactly what a company said. On later pages, the teacher adds only evidence that was already public by that date. The teacher never silently upgrades a plan into a completed result. A separate page records what the share price did around the announcement. AI Reality Ledger is that notebook, made searchable and reproducible.")
heading("What comes out", 2)
for item in [
    "A source-backed announcement record, with the original link and archived excerpt.",
    "Small, auditable claim cards rather than one vague paragraph label.",
    "Disclosure Quality Index (DQI) and Promotional Intensity Index (PII), with reasons for every score.",
    "Ex-ante and ex-post evidence retrieval, so future documents cannot leak into a past decision.",
    "A commitment lifecycle: initial promise, later evidence, and current state such as documented progress or insufficient follow-up evidence.",
    "A temporal corporate graph connecting issuers, initiatives, partners, claims, documents, and dated relationships.",
    "A stock-market event study using NIFTY 50 as the benchmark, with warnings about timing, overlap, corporate actions, and confounds.",
    "A research snapshot containing JSON, CSV, Parquet, SQLite, figures, a manifest, and hashes so another person can reproduce the run.",
]:
    bullet(item)

# Section 3.
heading("3. The complete system, end to end", 1)
heading("The pipeline in one picture", 2)
make_table([
    ["1. Collect", "Official disclosures, exchange/filing links, follow-up records, OHLCV, corporate actions, and NIFTY 50."],
    ["2. Preserve", "Normalize text, store source dates and offsets, save URLs and SHA-256 hashes, and keep provenance."],
    ["3. Understand", "Detect AI relevance, extract atomic claims, quantities, dates, modalities, partners, metrics, and scope."],
    ["4. Score", "Apply six 0–4 rubric dimensions; calculate DQI and PII; retain explanations and missing-field flags."],
    ["5. Retrieve", "Rank later or prior evidence with BM25, character TF–IDF, dense LSA, RRF, initiative links, and checks."],
    ["6. Verify", "Check issuer/entity, initiative, metric, number, scope, date, and modality; abstain when evidence is not sufficient."],
    ["7. Track", "Create lifecycle states, credibility snapshots, reality-gap rows, and temporal graph nodes/edges."],
    ["8. Measure markets", "Map dates to trading sessions, fit OLS to NIFTY 50, compute abnormal returns, CAR, volume, and diagnostics."],
    ["9. Publish", "Write JSON/CSV/Parquet/SQLite outputs, figures, manifest, and API responses consumed by the Next.js dashboard."],
], headers=["Stage", "What happens"], widths=[1.45, 5.35], fill=NAVY, size=9)
heading("Main software pieces", 2)
make_table([
    ["Frontend", "Next.js + React + TypeScript; ECharts for charts; Cytoscape for the corporate graph."],
    ["Backend", "Python + FastAPI + Pydantic REST/OpenAPI service reading an immutable snapshot."],
    ["NLP", "Rule-based extraction, BM25, character TF–IDF, CPU TruncatedSVD/LSA, RRF, hybrid reranking, typed checks."],
    ["Finance", "pandas, NumPy, SciPy, statsmodels; OLS market model, abnormal returns, CAR/CAAR, volume and sensitivity."],
    ["Storage", "JSON, CSV, Parquet, SQLite review database, YAML configuration, and a SHA-256 manifest."],
    ["Quality", "pytest research/API tests, TypeScript check, Next production build, and launcher preflight."],
    ["Packaging", "Windows launcher BAT, Docker Compose configuration, local API docs, and publication exports."],
], headers=["Layer", "Implemented choice"], widths=[1.35, 5.45], fill=TEAL, size=9)
heading("The API idea", 2)
paragraph("The dashboard does not contain a second copy of the research logic. It asks the local FastAPI service for a named snapshot. Important routes include health, companies, announcements, announcement detail, claim evidence, graph, finance, observatory, benchmarks, document analysis, annotations, exports, and research files. OpenAPI documentation is available at /docs when the API is running.")

# Section 4.
heading("4. Methodology explained like I am five", 1)
heading("4.1 Define the unit of analysis", 2)
paragraph("The basic unit is not the whole press release. It is an atomic claim: one checkable promise or statement. For example, “Wipro will invest 1 billion dollars over three years” is separated from “Wipro will launch a platform” because the two statements have different evidence requirements.")
make_table([
    ["Announcement", "A dated public event attached to an issuer and an AI initiative."],
    ["Claim", "One proposition extracted from a source excerpt, with character offsets back to the quote."],
    ["Evidence", "A later or prior public passage that may support, contradict, or fail to resolve the claim."],
    ["Lifecycle", "The state of a claim at a chosen public-information cut-off."],
    ["Market event", "The stock/benchmark observation window associated with the announcement date."],
], headers=["Object", "Simple meaning"], widths=[1.45, 5.35], fill=BLUE, size=9)
heading("4.2 Make the text traceable", 2)
paragraph("Every retained record keeps an official source URL, source organization, publication date, excerpt body, normalized text, character offsets, and checksum where available. The app can therefore show the exact sentence that produced a claim instead of showing a mysterious label.")
heading("4.3 Extract claims with transparent rules", 2)
paragraph("The CPU path looks for AI terms, actions, modalities, quantities, currencies, scales, periods, metrics, partners, and implementation signals. Common modalities include strategic intent, planned, committed, contractually agreed, in progress, completed, and reported outcome. A rule can be wrong, so the system stores the quote, missing fields, and model version and keeps the claim reviewable.")
heading("4.4 Score disclosure quality", 2)
paragraph("Five substance dimensions are scored from 0 to 4: financial specificity, implementation maturity, commercial evidence, commitment clarity, and verifiability. A sixth dimension measures promotional intensity. The baseline DQI is 5 × the sum of the first five dimensions, so it runs from 0 to 100. PII is 25 × the promotion-language count, also 0 to 100.")
make_table([
    ["Financial specificity", "Does the source give a metric, number, unit, currency, and period?"],
    ["Implementation maturity", "Is it an intention, a plan, a pilot, an in-progress deployment, or a reported outcome?"],
    ["Commercial evidence", "Is there customer, revenue, savings, adoption, bookings, or other outcome language?"],
    ["Commitment clarity", "Is the action, initiative, modality, amount, or deadline explicit?"],
    ["Verifiability", "Could a later reviewer check the named initiative, partner, metric, amount, and period?"],
    ["Promotional intensity", "How much matched hype or promotion language is present?"],
], headers=["Dimension", "Question the rule asks"], widths=[1.8, 5.0], fill=TEAL, size=9)
callout("How to explain a score", "A score is not an opinion pulled from thin air. It is a visible sum of small rule outputs. If a claim has no period, the financial-specificity explanation says so. If it has a named partner and metric, the verifiability explanation says so.", PALE_TEAL, TEAL)
heading("4.5 Retrieve evidence without cheating", 2)
paragraph("For a claim, the retriever creates a query from the claim and compares it with eligible corpus passages. Eligibility uses the issuer, initiative links, source date, and selected temporal mode. The system can show BM25, character TF–IDF, dense LSA, RRF fusion, or the temporal hybrid. A reranker can add small bonuses for a matching financial metric or realized modality. The UI exposes these components so the user can see why a passage ranked highly.")
heading("4.6 Run typed verification checks", 2)
paragraph("Evidence is checked for issuer/entity, initiative, metric, numeric quantity, scope, period, source date, and evidence modality. A passage can be relevant but still fail a number or timing check. When the evidence is missing or too weak, the system reports insufficient follow-up evidence rather than inventing completion.")
heading("4.7 Build the lifecycle", 2)
paragraph("The initial claim is fixed at its publication date. Later public records are attached only if they are eligible under the cutoff. The lifecycle can show documented progress or insufficient follow-up evidence; unresolved does not mean false. A separate point-in-time credibility score uses only claims that were assessable before each target event and applies shrinkage when there are few prior observations.")
heading("4.8 Measure the market reaction", 2)
paragraph("The financial path is deliberately separate from the evidence verdict. It maps a date-only announcement to a trading session, fits an OLS market model using NIFTY 50 over days −130 to −11, computes expected return, abnormal return, and cumulative abnormal return, and reports several windows. A volume ratio compares event-day volume with the estimation-period baseline.")
make_table([
    ["Actual return", "The stock's close-to-close return on a trading day."],
    ["Expected return", "α + β × NIFTY 50 return, estimated before the event."],
    ["Abnormal return (AR)", "Actual return − expected return."],
    ["CAR", "The sum of AR across the selected event window."],
    ["CAAR", "The average of event CAR values or the daily cumulative average path."],
    ["Volume ratio", "Event-day volume divided by the issuer's estimation-period average."],
], headers=["Term", "ELI5 definition"], widths=[1.7, 5.1], fill=BLUE, size=9)
heading("4.9 Interpret statistics cautiously", 2)
paragraph(f"For the current pilot, the primary [-1,+1] window has N = {primary['n']} events, mean CAR = {pct(primary['mean'])}, median = {pct(primary['median'])}, and {primary['wins']} positive events. The 95% reference interval is {pct(primary['reference_interval'][0])} to {pct(primary['reference_interval'][1])}; the deterministic bootstrap mean interval is {pct(primary['bootstrap_mean_interval'][0])} to {pct(primary['bootstrap_mean_interval'][1])}. The post-announcement [+2,+20] drift mean is {pct(drift['mean'])}.")
callout("Why the result is exploratory", "The sample has repeated issuers, shared dates, date-only public timing, incomplete confound review, and zero strict clean events. The app shows t, BMP, Kolari–Pynnönen, Corrado, sign, Wilcoxon, Holm, bootstrap, subgroup, and nested HC3 outputs as reference diagnostics, not as permission to claim causality.", PALE_GOLD, GOLD)
heading("4.10 Seal the snapshot", 2)
paragraph("The pipeline writes a named snapshot such as pilot-v6. The manifest records configuration, input hashes, model version, settings, and output hashes. The API serves that snapshot read-only, while local annotation submissions are kept separately in SQLite. This makes a demo stable and a paper run reproducible.")

# Section 5.
heading("5. Datasets, snapshot, outputs, and figures", 1)
heading("5.1 Empirical inputs", 2)
make_table([
    ["Official corporate disclosures", "34 records; 32 announcement events; 13 issuers", "Issuer releases, named counterparty releases, exchange/filing links, and official follow-up excerpts", "Text extraction, scoring, retrieval, lifecycle, graph"],
    ["NSE equity OHLCV", "13 issuer ticker histories in the retained market manifest", "TejHQ OHLCV endpoint; raw files and SHA-256 provenance are retained in the local market cache/manifest", "Returns, OLS market model, CAR, volume"],
    ["Corporate actions", "Action feeds paired with the issuer histories", "TejHQ corporate-action endpoint", "Discontinuity and interpretation flags"],
    ["NIFTY 50 benchmark", "Daily index history used as the benchmark", "ChartMine historical NIFTY 50 CSV", "Expected return and abnormal-return model"],
    ["Retrieval probes", "10 curated query/source cases", "data/annotations/retrieval_cases.json", "Ranker comparison and ablation diagnostics"],
    ["Supplied presentation and reading guide", "Background methods and worked examples", "User-provided project materials", "Protocol, event-study explanation, literature framing; not empirical rows"],
    ["Literature metadata", f"{len(literature)} comparison-matrix entries and DOI/source log", "research/literature_matrix.csv and research/source_verification_log.csv", "Related work, methods, gap statement"],
    ["Synthetic test fixtures", "8 isolated challenge cases; zero synthetic records in empirical corpus", "pytest/API fixtures and analyzer demo", "Regression tests and safe classroom demonstration"],
], headers=["Dataset", "Size / coverage", "Source", "Use"], widths=[1.35, 1.55, 2.2, 1.7], fill=NAVY, size=8)
heading("5.2 Issuers in the current retained corpus", 2)
paragraph("The current ticker set is: " + ", ".join(tickers) + ". The corpus includes 13 issuers, while the primary market-event cohort has 12 issuers because not every disclosure has a complete fitted event window.")
heading("5.3 Frozen derived datasets", 2)
make_table([
    ["documents", "JSON + provenance CSV/JSON/Parquet", "Source metadata, excerpts, offsets, dates, checksums"],
    ["announcements", "CSV, JSON, Parquet", "Event IDs, issuer, taxonomy, DQI/PII, cohort eligibility"],
    ["claims", "CSV, JSON, Parquet", "Atomic claim text, type, modality, metric, quantity, period, quote offsets"],
    ["scores", "CSV, JSON, Parquet", "Six dimensions, DQI, PII, explanations, missing flags"],
    ["evidence", "CSV, JSON, Parquet", "Ranked candidates, similarity, checks, dates, decision reasons"],
    ["lifecycles", "CSV, JSON, Parquet", "Initial state, dated evidence links, terminal/cut-off state"],
    ["event_cars / event_returns / event_aar", "CSV + Parquet", "Event windows, daily AR/CAR path, aggregate AAR/CAAR and diagnostics"],
    ["graph", "JSON", "Nodes, dated relationships, and neighborhood structure"],
    ["credibility / reality_gap", "CSV, JSON, Parquet", "Point-in-time company summaries and gap rows"],
    ["benchmark files", "CSV + Parquet", "Probe cases, ranker results, ablation variants"],
    ["ledger.sqlite3", "SQLite", "Local annotation/reviewer records and credibility snapshots"],
    ["manifest + summary", "JSON", "Snapshot configuration, hashes, headline results, and experiment metadata"],
], headers=["Dataset", "Formats", "What it contains"], widths=[1.65, 1.55, 3.6], fill=TEAL, size=8)
heading("5.4 Key generated figures", 2)
make_table([
    ["disclosure_scores", "Disclosure dimensions and quality profile"],
    ["market_path", "Balanced CAAR path across event time"],
    ["aar_daily", "Daily average abnormal return / cumulative path"],
    ["primary_event_cars", "Event-level primary CAR comparison"],
    ["retrieval_probe", "Ranker performance on curated probes"],
    ["ablation_study", "Retrieval component ablation"],
    ["announcement_categories", "Announcement category distribution"],
    ["sector_coverage", "Issuer/sector coverage"],
    ["annual_frequency", "Announcement frequency by year"],
    ["caar_by_category", "CAR summary by category"],
    ["evidence_coverage", "Evidence and follow-up coverage"],
], headers=["Export stem", "Suggested paper/demo use"], widths=[2.0, 4.8], fill=BLUE, size=9)
paragraph("Each generated figure is available in SVG, PNG, and PDF under data/exports/pilot-v6/. The dashboard also renders interactive versions where appropriate.")

# Section 6: dashboard tabs.
heading("6. Every dashboard tab", 1)
paragraph("The navigation is grouped into Workspace, Evidence, Experiments, and Research. Each tab has an interpretation note in the UI. The default guided route is the Wipro ai360 announcement: source → score → evidence → market.")
tabs = [
    ("6.1 Research overview", "Workspace", "The landing page gives the project question, snapshot tag, issuer/disclosure/claim/progress counts, market curve, annual coverage, sector breakdown, and recent disclosures.", "Click Start the guided Wipro demo. Begin with one event rather than trying to explain every chart.", "The overview is a map, not a verdict. It answers: what is in this snapshot and where should I click next?"),
    ("6.2 Announcement explorer", "Workspace", "Search and filter announcements by issuer, sector, category, year, minimum DQI, or minimum PII. Selecting a row opens the source link, exchange filing if available, claim cards, DQI/PII, and event CAR.", "Use the Wipro ai360 row. Click the official source, then show that every claim card keeps its quote and explanation.", "A high DQI means the wording is more checkable under the rubric; it does not mean the promise came true."),
    ("6.3 Document analyzer", "Workspace", "Upload or paste a PDF text layer, HTML, CSV, JSON, DOCX, or plain text. The session-only analyzer extracts demo claims, relevance class, rubric scores, and exact character highlights.", "Keep the preloaded synthetic example. It says it is fictional, uses a local ticker, and shows extraction without contaminating the empirical snapshot.", "The analyzer is a sandbox. Its synthetic record is not included in the 53 empirical claims."),
    ("6.4 Disclosure quality lab", "Workspace", "Shows the six-dimensional radar, frozen DQI, PII, alternative index formulations, and an exploratory financial-specificity weight slider.", "Select Wipro ai360 and move the weight slider. Explain that this changes an exploratory view while the frozen snapshot DQI remains stable.", "Scores are rule-based, unitless, and provisional. The rationale text is more important than the single number."),
    ("6.5 Commitment lifecycle", "Evidence", "Shows what was publicly observable at an as-of date. Ex ante uses only sources available by the claim/event time; ex post allows later follow-up evidence and elapsed cohorts.", "Choose Wipro ai360, switch cutoff/mode, and show how later evidence can appear retrospectively but not in the original as-of view.", "Insufficient follow-up evidence means the archive did not resolve the claim by the cutoff. It is not a deception label."),
    ("6.6 Evidence verification", "Evidence", "The verification laboratory exposes rankers (hybrid, RRF, BM25, TF–IDF, dense LSA), temporal mode, guard toggles, evidence rank components, and structured checks.", "Toggle temporal filtering, entity matching, metric/numeric checks, or reranking and read the Why passage retrieved explanation.", "A relevant passage can still fail a number, metric, scope, period, or modality check. Verification is conservative and inspectable."),
    ("6.7 Corporate knowledge graph", "Evidence", "Cytoscape displays issuer, release, initiative, partner, claim, metric/period, and dated relationship links. Ticker and as-of filters keep the graph temporal.", "Pick WIPRO or another issuer, click a node, and explain that the graph is a visual index of evidence relationships, not a causal network.", "The graph is useful for tracing provenance and neighborhoods; it is not a claim that every edge is independently proven."),
    ("6.8 Event study lab", "Experiments", "Shows an announcement's stock path, OLS equation, active CAR window, expected return, abnormal return, relative volume, event mapping, and warnings.", "Select Wipro ai360, read the primary CAR, switch to day-zero or drift, and open the CSV export.", "Positive CAR means outperformance relative to the fitted benchmark model over the selected window; it does not establish that the announcement caused it."),
    ("6.9 Hype vs reality", "Experiments", "Combines DQI/PII, evidence coverage, follow-up cohorts, reality-gap status, and point-in-time Bayesian-shrunk credibility summaries.", "Show one event with progress and one with insufficient evidence. Explain that the table preserves uncertainty instead of forcing a binary true/false result.", "Credibility is exploratory and requires enough prior assessable claims; the UI warns about shrinkage and insufficiency."),
    ("6.10 NLP benchmarks", "Experiments", "Compares retrieval rankers, component ablations, leakage-resistant supervised baselines, and eight isolated synthetic challenge cases.", "Show the rank table and the difference between unfiltered BM25 and as-of/RRF or temporal hybrid. Then show that synthetic challenge cases are isolated.", "These are diagnostic probes, not a gold-standard independent benchmark. The hand-selected probes overlap corpus curation."),
    ("6.11 Econometrics & statistics", "Experiments", "Shows multi-window tests, bootstrap intervals, rank/correlation-adjusted diagnostics, subgroup comparisons, nested HC3 OLS outputs, volume summaries, and dependence warnings.", "Read the sample gate and clean-event count first. Then show the primary CAR, bootstrap interval, and why the result remains exploratory.", "A small p-value would not solve date-only timing or confounds. The correct demo interpretation is descriptive."),
    ("6.12 Annotation studio", "Research", "Stores local human-review submissions separately from frozen machine labels. The preloaded reviewer ID and note make a demo easy, and the default claim is a Wipro claim when available.", "Leave the default demo reviewer, inspect the quote, submit a review note, and explain that this creates a local review record, not a new empirical label in the sealed export.", "Independent annotation and adjudication are still outstanding; do not present a demo submission as independent validation."),
    ("6.13 Research & publication", "Research", "Provides links to the protocol, codebook, manuscript, literature matrix, provenance files, figures, derived datasets, and manifest.", "Download the protocol, codebook, one figure, and the claims/evidence CSV. This makes the move from demo to paper tangible.", "The publication tab is a hand-off hub. It does not automatically turn an exploratory pilot into a confirmatory paper."),
]
for title, group, what, demo, caution in tabs:
    heading(title, 2)
    make_table([["Group", group], ["What it does", what], ["Best demo move", demo], ["How to interpret", caution]], headers=["Field", "Explanation"], widths=[1.25, 5.55], fill=TEAL, size=9)

# Section 7.
heading("7. Teacher demo script", 1)
heading("Before the teacher arrives", 2)
for item in [
    "Run the launcher once and confirm the browser opens at http://127.0.0.1:3000/.",
    "Keep the API docs available at http://127.0.0.1:8000/docs if the teacher asks how the UI and backend communicate.",
    "Use the sealed pilot-v6 snapshot. Do not refresh market data during the live explanation unless you intend to create and document a new snapshot.",
    "Have the Wipro ai360 source page, the protocol, and one exported figure ready as backup evidence.",
]:
    bullet(item)
heading("A polished 8–10 minute walkthrough", 2)
make_table([
    ["0:00–0:45", "Start with the problem", "Say: “Companies make AI promises, but a headline is not proof. This tool tracks the exact claim, later public evidence, and the separate market response.”"],
    ["0:45–1:30", "Show the overview", "Point to the snapshot tag, issuer count, 53 claims, follow-up progress count, and the guided route. Explain that this is a sealed local research snapshot."],
    ["1:30–2:30", "Show one source", "Open Wipro ai360 in Announcement explorer. Click the official source link. Show the claim quote, date, issuer, category, DQI, PII, and CAR link."],
    ["2:30–3:30", "Explain the score", "Open Disclosure quality lab. Point to the six dimensions and reason text. Move the exploratory financial-specificity slider and say the frozen score does not change."],
    ["3:30–4:45", "Explain time", "Open Commitment lifecycle and Evidence verification. Switch ex ante/ex post or cutoff, show ranked passages, and read the metric/date/entity checks. Emphasize no future leakage."],
    ["4:45–5:45", "Explain the lifecycle", "Compare a claim with documented progress to one with insufficient follow-up evidence. Say: “Not found is not the same as false.”"],
    ["5:45–7:00", "Explain the market model", "Open Event study lab. Read the OLS equation, estimation period, primary window, AR/CAR definitions, and warnings. Switch to drift and volume."],
    ["7:00–8:00", "Show safeguards", "Open Econometrics & statistics. Point to repeated issuers, shared dates, zero strict clean events, sample gate, bootstrap interval, and exploratory label."],
    ["8:00–9:00", "Show graph/publication", "Open the graph briefly, then Research & publication. Download protocol/codebook/claims or a figure to show the project is paper-ready in structure."],
    ["9:00–10:00", "Close with novelty and limits", "Use the novelty sentence from Section 2. Finish with: “Independent labels, richer source coverage, precise intraday timing, confound review, and a larger sample are the next research steps.”"],
], headers=["Time", "Move", "What to say/show"], widths=[1.0, 1.45, 4.35], fill=NAVY, size=8)
heading("A 60-second backup demo", 2)
for item in [
    "Open Overview and click the Wipro guided route.",
    "Show one claim quote and its DQI explanation.",
    "Show an as-of evidence result and say why the passage did or did not pass.",
    "Show primary CAR and the warning banner.",
    "End with the novelty: one time-aware, explainable ledger connecting text, evidence, lifecycle, and market data.",
]:
    numbered(item)
callout("If asked “Did the company lie?”", "Answer: “The system does not make that moral or legal judgment. It reports the claim, the evidence available by a date, and whether the evidence is sufficient, progress, contradiction, or unresolved under the rule set.”", PALE_GOLD, GOLD)

# Section 8.
heading("8. How to run it and refresh data", 1)
heading("8.1 Normal demo run", 2)
paragraph("From the project folder, double-click the root launcher:")
callout("Windows launcher", str(ROOT.parent / "Launch_AI_Reality_Ledger.bat"), PALE_BLUE, BLUE)
paragraph("The launcher reuses the local Python virtual environment and frontend node_modules when they already exist, checks the backend snapshot, builds the frontend, starts the API on port 8000, starts the frontend on port 3000, waits for health, and opens the browser.")
heading("8.2 Safe preflight check", 2)
paragraph("Use this when you want to verify the installation without opening service windows:")
callout("Preflight", "Launch_AI_Reality_Ledger.bat --check", PALE_TEAL, TEAL)
paragraph("A successful preflight confirms dependencies, snapshot readiness, TypeScript, and the production frontend build.")
heading("8.3 Manual commands", 2)
make_table([
    ["Create environment (first time)", "python -m venv .venv"],
    ["Install Python packages (first time)", ".\\.venv\\Scripts\\python -m pip install -r requirements.txt"],
    ["Start API", ".\\.venv\\Scripts\\python -m uvicorn backend.api:app --host 127.0.0.1 --port 8000"],
    ["Install/build frontend", "cd frontend  |  npm ci  |  npm run build"],
    ["Start frontend", "npm run start -- --hostname 127.0.0.1 --port 3000"],
    ["Run research tests", ".\\.venv\\Scripts\\python -m pytest tests/test_research.py --basetemp=tmp/pytest -q"],
], headers=["Action", "PowerShell command"], widths=[2.55, 4.25], fill=BLUE, size=9)
heading("8.4 Refreshing current market data", 2)
paragraph("Data refresh is an explicit research action. It should not be hidden inside a dashboard page load. Run the acquisition script, then create a new named snapshot so the old result remains reproducible:")
callout("Refresh and seal", ".\\.venv\\Scripts\\python scripts/acquire_market.py --refresh\n.\\.venv\\Scripts\\python scripts/run_research_pipeline.py --snapshot pilot-refresh-YYYYMMDD", PALE_TEAL, TEAL)
paragraph("The source configuration uses the TejHQ OHLCV/action feeds and ChartMine NIFTY 50. If a source is unavailable, the acquisition code preserves the prior validated cache rather than silently replacing it with partial data. A new snapshot should be labelled with its actual as-of date.")
heading("8.5 What is done once and what is repeated", 2)
make_table([
    ["One-time setup", "Install Python/Node dependencies, create the virtual environment, and allow the first frontend build."],
    ["Every demo", "Run the launcher or preflight; the app reuses the environment and sealed snapshot."],
    ["When code changes", "Run the preflight; the launcher rebuilds the frontend if needed."],
    ["When data changes", "Refresh sources, run the pipeline, inspect outputs, and use a new snapshot name."],
    ["When writing the paper", "Use the sealed snapshot, manifest, figures, protocol, codebook, and exact export files."],
], headers=["When", "Do this"], widths=[1.55, 5.25], fill=TEAL, size=9)

# Section 9.
heading("9. Paper-ready content and recommended figures", 1)
heading("Recommended paper structure", 2)
make_table([
    ["Abstract", "Problem, integrated ledger contribution, pilot corpus, descriptive market result, and limitations."],
    ["Introduction", "Why AI promises need temporal evidence; candidate gap; contributions; research questions."],
    ["Related work", "AI announcement event studies, AI disclosure/washing, financial NLP, temporal retrieval, claim verification, event-study methods."],
    ["Research design", "Unit of analysis, source inclusion, protocol freeze, as-of rule, event mapping, hypotheses H1–H8."],
    ["System architecture", "Ingestion, provenance, extraction, scoring, retrieval, verification, lifecycle, graph, finance, API/UI."],
    ["Data", "13 issuers, 34 disclosure records, 32 announcements, 53 claims, 79 candidates, market sources, provenance, exclusions."],
    ["Methods", "DQI/PII formulas, hybrid retrieval, structured checks, lifecycle state logic, OLS market model, CAR windows, statistics."],
    ["Results", "Corpus coverage, retrieval probes/ablations, disclosure profiles, evidence states, CAR and volume diagnostics."],
    ["Robustness and error analysis", "Date mapping, next-session sensitivity, bootstrap, dependence, modality/numeric errors, strict clean cohort."],
    ["Discussion", "Integrated workflow value, interpretation boundaries, practical use for investor/researcher review."],
    ["Limitations", "Independent labels, source coverage, timing, confounds, sample size, causal inference, model scope."],
    ["Conclusion", "What is demonstrated now and what the full study would add."],
], headers=["Paper section", "Include"], widths=[1.65, 5.15], fill=NAVY, size=9)
heading("Figures to include", 2)
for item in [
    "System architecture: official source → claims → scores → as-of evidence → lifecycle/graph → event study → snapshot/API/dashboard.",
    "Sample construction: retained disclosure records → announcement events → eligible market events → follow-up evidence states.",
    "DQI/PII and category/sector coverage figures from the snapshot.",
    "Retrieval benchmark and ablation figure, with the probe-overlap caveat in the caption.",
    "Lifecycle example: one real claim with initial wording, dated evidence, and cut-off state.",
    "CAAR/AAR path with a clearly labelled reference or bootstrap interval and a descriptive-pilot caption.",
    "Event-level CAR plot and market-warning table (date-only timing, shared dates, same-issuer overlap, corporate actions).",
    "Evidence coverage/reality-gap figure, making insufficient distinct from contradicted.",
]:
    bullet(item)
heading("Tables to include", 2)
for item in [
    "Data dictionary and provenance table.",
    "Rubric dimensions and formulas.",
    "Retrieval and verification checks.",
    "Primary event-study summary and window sensitivity.",
    "Error analysis: negation, non-binding modality, numeric bounds, and period alignment.",
    "Hypothesis status table H1–H8: implemented descriptive output versus confirmatory evidence still required.",
]:
    bullet(item)
heading("Literature already prepared in the repository", 2)
paragraph(f"The literature matrix contains {len(literature)} entries spanning AI announcement returns, AI disclosure, AI investment and firm value, financial claim verification, time-sensitive retrieval, event-study inference, attention, signalling, financial NLP, and productivity. The exact matrix is the authoritative bibliography for the paper package; the entries are shown below.")
make_table([[r.get("year", ""), r.get("title", ""), r.get("venue", ""), r.get("verification_status", "")] for r in literature[:25]], headers=["Year", "Title", "Venue", "Verification status"], widths=[0.55, 3.35, 1.35, 1.55], fill=TEAL, size=7)
paragraph("Use the DOI and URL fields from research/literature_matrix.csv or the supplied .bib file when formatting the final paper. Several sources have verified metadata but not verified full-text empirical details; write those claims conservatively.")

# Section 10.
heading("10. What is implemented and what is still limited", 1)
heading("Implemented in the current v6 pilot", 2)
for item in [
    "A working local Next.js/React dashboard with 13 tabs and interpretation guidance.",
    "FastAPI/OpenAPI backend with health, corpus, evidence, graph, finance, benchmark, analysis, annotation, export, and research routes.",
    "A sealed pilot-v6 dataset with 13 issuers, 34 official disclosure records, 32 announcements, 53 claims, 79 evidence candidates, 10 progress signals, and 31 eligible primary market events.",
    "Source excerpts, offsets, dates, URLs, provenance, hashes, and machine-generated explanations.",
    "Rule-based claim extraction with quantities, metrics, modalities, periods, partners, and scope fields.",
    "Six-dimensional DQI/PII scoring with alternative indices and an exploratory weighting control.",
    "As-of evidence retrieval with BM25, character TF–IDF, dense LSA, RRF, hybrid ranking, reranking, and structured guards.",
    "Lifecycle, reality-gap, historical credibility, and temporal graph outputs.",
    "OLS NIFTY 50 event study with CAR windows, daily AR/CAAR, volume, bootstrap, rank and dependence diagnostics, and nested HC3 outputs marked exploratory underpowered.",
    "Retrieval probes, ablation suite, isolated synthetic challenge cases, API/research tests, TypeScript checks, production frontend build, and executable launcher preflight.",
    "Publication assets in SVG/PNG/PDF plus JSON/CSV/Parquet/SQLite and a manifest.",
]:
    bullet(item)
heading("Known limitations to say out loud", 2)
for item in [
    "Independent human annotation and adjudication: 0 labels in the current snapshot. The annotation studio is a review hook, not validation evidence.",
    "All empirical announcement timings are date-only. Strict clean events = 0 because precise receipt timing and full confound review are not available.",
    "The corpus is curated and convenience-sized. It is not a population screen of every Indian company or every AI release.",
    "The retrieval benchmark uses 10 curated probes whose expected sources overlap corpus curation; results are diagnostic, not a generalization guarantee.",
    "Some linguistic and numeric edge cases still need review, including negation/modality, amount bounds, and reporting-period alignment.",
    "A positive or negative CAR is an association relative to a model, not proof of causality or of an AI promise being commercially real.",
    "Optional FinBERT/NLI/paid LLM model weights are not bundled; the verified default is offline CPU operation.",
]:
    bullet(item)
callout("The strongest honest conclusion", "The project demonstrates a reproducible, explainable integration pilot and a clear route to a larger study. It does not yet demonstrate a universal causal effect, a validated deception detector, or independently adjudicated ground truth.", PALE_GOLD, GOLD)

# Section 11.
heading("11. Likely viva questions and easy answers", 1)
make_table([
    ["Why call it a Ledger?", "Every claim is recorded with provenance, dates, evidence links, state changes, and an audit trail instead of one opaque label."],
    ["What is the main research question?", "How far are public AI promises from later public evidence, and how do announcement characteristics relate to the market reaction?"],
    ["What is the novelty?", "The transparent time-aware integration of claims, disclosure quality, as-of evidence, lifecycle, graph, and event study in one reproducible workflow."],
    ["Is this generative AI?", "The core verified path is explainable machine-assisted NLP: rules, lexical/dense retrieval, structured checks, and explicit abstention. It is not dependent on a black-box LLM."],
    ["Why split text into claims?", "Different parts of one release can have different metrics, dates, modalities, and evidence. Claim-level units make checking possible."],
    ["Why need an as-of date?", "Without it, later evidence can leak backward and make an old decision look smarter than it really was."],
    ["Does insufficient evidence mean the company lied?", "No. It means the retained public corpus did not provide enough qualifying evidence by the selected cut-off."],
    ["How do you calculate CAR?", "Fit the stock's return to NIFTY 50 before the event, subtract expected return from actual return to get AR, and sum AR over the chosen window."],
    ["Why is the market result exploratory?", "The cohort is small, repeated issuers and shared dates exist, timings are date-only, confounds are incomplete, and strict clean events are zero."],
    ["Why use NIFTY 50?", "It is a clear, reproducible broad-market benchmark for the current Indian-equities pilot. Alternative benchmarks are a future extension."],
    ["What is real and what is synthetic?", "The empirical corpus contains zero synthetic records. Synthetic examples are isolated to tests and the document-analyzer demo."],
    ["How current is the data?", "The sealed pilot-v6 snapshot is as of 1 December 2026. Refresh is explicit and should create a new snapshot with its own manifest."],
    ["Why not scrape everything automatically?", "A reproducible study needs source inclusion rules, provenance, deduplication, timing, and review. The current corpus is curated to keep decisions inspectable."],
    ["What would make this publication-grade?", "Independent annotation/adjudication, broader population coverage, precise release times, systematic confound screening, larger event/firms sample, and confirmatory preregistered analysis."],
    ["What is the most important demo moment?", "Show one source, one claim, one evidence decision, and one market result, then explain the limits. The guided Wipro path is designed for this."],
], headers=["Question", "Simple answer"], widths=[2.15, 4.65], fill=NAVY, size=8)

# Section 12.
heading("12. Glossary and project file map", 1)
heading("ELI5 glossary", 2)
make_table([
    ["As-of", "Only information public by a selected date."],
    ["Atomic claim", "One small, checkable statement extracted from a source."],
    ["Abnormal return (AR)", "The stock return left after subtracting the model's expected return."],
    ["CAR", "The sum of abnormal returns across an event window."],
    ["CAAR", "The average abnormal-return path across events."],
    ["Corpus", "The collection of documents/passages used for retrieval and analysis."],
    ["DQI", "Disclosure Quality Index; a 0–100 rule-based substance score."],
    ["PII", "Promotional Intensity Index; a 0–100 matched-language score."],
    ["Ex ante", "The evidence view available at the original claim/event time."],
    ["Ex post", "The retrospective view that may include later public evidence."],
    ["Modality", "The strength or status of a statement: planned, committed, completed, etc."],
    ["Provenance", "Where a record came from and how it was preserved."],
    ["RRF", "Reciprocal Rank Fusion; combines multiple ranking lists."],
    ["OLS", "Ordinary Least Squares; the fitted market-return equation."],
    ["Temporal leakage", "Accidentally using future information to judge the past."],
    ["Confound", "Another event that could explain a market move."],
    ["Abstention", "The system declines to call evidence sufficient when checks do not pass."],
], headers=["Term", "Plain meaning"], widths=[1.65, 5.15], fill=TEAL, size=9)
heading("Project file map", 2)
make_table([
    ["frontend/app/ledger.tsx", "Dashboard tabs, navigation, default demo path, and page guidance."],
    ["frontend/app/forms.tsx", "Document analyzer and annotation form defaults."],
    ["frontend/app/market.tsx", "Event-study cards, equations, window selector, and statistics tables."],
    ["backend/api.py", "FastAPI routes and snapshot-serving API."],
    ["backend/nlp.py", "Extraction, modalities, scoring, DQI/PII, and explanations."],
    ["backend/verification.py", "As-of retrieval, ranking components, checks, lifecycles, credibility, graph helpers."],
    ["backend/finance.py", "Calendar mapping, OLS market model, AR/CAR, volume, tests, and regressions."],
    ["backend/pipeline.py", "Snapshot orchestration, exports, SQLite writes, manifest and hashes."],
    ["scripts/acquire_market.py", "Market and corporate-action acquisition/refresh."],
    ["scripts/run_research_pipeline.py", "Research snapshot runner."],
    ["data/corpus/", "Curated source corpus and disclosure excerpts."],
    ["data/exports/pilot-v6/", "Current frozen tables, figures, summary, manifest, and SQLite artifact."],
    ["research/protocol/v1.md", "Frozen research design, hypotheses, timing, windows, and sample gates."],
    ["research/codebook/v1.md", "Annotation and variable definitions."],
    ["research/data_dictionary.md", "Dataset units and important fields."],
    ["research/manuscript/", "Paper draft, pilot results, limitations, and reviewer questions."],
    ["IMPLEMENTATION_AUDIT.md", "Original plan crosswalk and known gaps; baseline audit."],
    ["RESEARCH_STATUS.md", "Current v6 status, headline results, limitations, and startup commands."],
    ["Launch_AI_Reality_Ledger.bat", "One-click Windows launcher and --check preflight."],
], headers=["File / folder", "Why it matters"], widths=[2.35, 4.45], fill=BLUE, size=8)
heading("Final hand-off checklist", 2)
for item in [
    "Run Launch_AI_Reality_Ledger.bat --check before the demo.",
    "Use the Wipro guided route and keep the synthetic analyzer clearly labelled.",
    "Show one source, one claim, one evidence explanation, one lifecycle, and one market result.",
    "Say “exploratory” whenever discussing the event-study statistics.",
    "Do not call insufficient evidence deception or claim causality from CAR.",
    "For the paper, cite the protocol, codebook, manifest, data dictionary, literature matrix, and the exact pilot-v6 exports.",
    "When new data are acquired, create a new snapshot and update this guide's numbers before presenting it as current.",
]:
    bullet(item)
callout("End with this sentence", "AI Reality Ledger turns a corporate AI announcement into a traceable research object: words first, evidence second, market reaction third, and an honest uncertainty label throughout.", PALE_BLUE, BLUE)

document.core_properties.title = "AI Reality Ledger — Complete Project Guide"
document.core_properties.subject = "Simple technical documentation, methodology, dashboard guide, demo script, and paper preparation"
document.core_properties.author = "AI Reality Ledger project"
document.core_properties.keywords = "AI, corporate disclosures, explainable AI, temporal evidence, event study, dashboard"
document.core_properties.comments = "Generated from sealed pilot-v6 local research snapshot."
OUT.parent.mkdir(parents=True, exist_ok=True)
document.save(OUT)
print(OUT)
callout("Safe interpretation", "The Ledger measures public evidence and market association. It does not decide that a company lied, and it does not prove that an announcement caused a stock-price move.", PALE_GOLD, GOLD)

# Section 2.
heading("2. What is novel and what is not being claimed", 1)
heading("The defensible novelty", 2)
paragraph("The novelty is an integrated, time-aware, explainable workflow rather than a brand-new black-box language model. Existing work often studies one piece at a time: AI announcement returns, financial text extraction, retrieval, or claim verification. This project connects those pieces in one auditable ledger for Indian listed equities.")
make_table([
    ["One record across time", "Announcement → claim → evidence → lifecycle → market event, joined by event and claim IDs."],
    ["No future leakage by design", "As-of retrieval filters documents by their public date. Ex-ante and ex-post modes are visibly different."],
    ["Explainable by default", "Scores show their rubric inputs; retrieval shows rank components; market panels show the equation and warnings."],
    ["Reproducible snapshot", "Inputs, configuration, model version, output files, and hashes are sealed into a named snapshot."],
    ["Research plus demo product", "The same results appear as downloadable research artefacts and as a guided classroom dashboard."],
], headers=["Contribution", "What it means"], widths=[1.75, 5.05], fill=TEAL, size=9)
heading("A 30-second novelty answer for a teacher", 2)
callout("Suggested answer", "Our contribution is a transparent AI Reality Ledger for corporate AI announcements. It does not only classify a headline or compute a return. It preserves the source, breaks the announcement into atomic claims, scores disclosure quality, retrieves only time-valid evidence, tracks each commitment, links it to a temporal graph, and then reports the market reaction with explicit statistical and data-quality warnings. The workflow is reproducible and explainable, while the current results remain a convenience pilot rather than a causal claim.", PALE_BLUE, BLUE)
heading("What this project is not", 2)
for item in [
    "It is not a claim that the dashboard has discovered a universal AI-washing detector.",
    "It is not a fully independent human-labelled benchmark; independent annotation count is currently zero.",
    "It is not a causal event-study result. Every empirical event uses date-only timing, repeated issuers exist, and the strict clean cohort is zero.",
    "It is not a live web crawler that silently updates every time the page opens. The reproducible pattern is refresh → seal a new snapshot → serve that snapshot.",
    "It is not a generative chatbot. The primary path is deterministic rules, lexical retrieval, dense LSA, structured checks, and explicit abstention or insufficiency states.",
]:
    bullet(item)
