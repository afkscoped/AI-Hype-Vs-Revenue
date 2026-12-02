"""Blinded double annotation: export coding sheets and measure agreement.

Export one sheet per coder. Sheets hold the claim text and its full document only: no returns, no
machine labels. That keeps the gold set outcome-blind, as the codebook requires.

    python scripts/annotation.py export --snapshot pilot-v3 --coders A B --sample 200
    # coders fill data/annotations/coding/<snapshot>_A.csv and _B.csv following research/codebook/v1.md

Agreement between the two coders, and between the adjudicated labels and the rule engine:

    python scripts/annotation.py agree data/annotations/coding/pilot-v3_A.csv data/annotations/coding/pilot-v3_B.csv
    python scripts/annotation.py agree ADJUDICATED.csv --machine pilot-v3

Reports Cohen's kappa for categorical fields and quadratic-weighted kappa plus exact agreement for the
0-4 rubric dimensions. Writes a Markdown table you can paste into the paper.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import cohen_kappa_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

CATEGORICAL = ["is_ai_claim", "category", "type", "modality", "metric"]
ORDINAL = ["financial_specificity", "implementation_maturity", "commercial_evidence",
           "commitment_clarity", "verifiability", "promotional_intensity"]
OUT = ROOT / "data/annotations/coding"


def export(snapshot: str, coders: list[str], sample: int, seed: int):
    folder = ROOT / "data/exports" / snapshot
    claims = json.loads((folder / "claims.json").read_text(encoding="utf-8"))
    documents = {d["id"]: d for d in json.loads((folder / "documents.json").read_text(encoding="utf-8"))}
    frame = pd.DataFrame([{"claim_id": c["id"], "document_id": c["document_id"], "company": c["company"],
                           "date": c["date"], "claim_text": c["quote"],
                           "document_text": documents[c["document_id"]]["body"]} for c in claims])
    if sample and sample < len(frame):
        # Stratify by issuer so large issuers do not dominate the gold set.
        frame = (frame.groupby("company", group_keys=False)
                 .apply(lambda g: g.sample(max(1, round(sample * len(g) / len(frame))), random_state=seed)))
    frame = frame.sample(frac=1, random_state=seed).reset_index(drop=True)
    for column in CATEGORICAL + ORDINAL + ["notes"]:
        frame[column] = ""
    OUT.mkdir(parents=True, exist_ok=True)
    for coder in coders:
        path = OUT / f"{snapshot}_{coder}.csv"
        if path.exists():
            raise SystemExit(f"{path} exists; refusing to overwrite a coder's work")
        frame.assign(coder=coder).to_csv(path, index=False, encoding="utf-8-sig")
        print("Wrote", path, len(frame), "rows")


def agreement(left: pd.DataFrame, right: pd.DataFrame, label_right="B"):
    merged = left.merge(right, on="claim_id", suffixes=("_A", "_" + label_right))
    rows = []
    for field in CATEGORICAL + ORDINAL:
        a, b = f"{field}_A", f"{field}_{label_right}"
        if a not in merged or b not in merged:
            continue
        pair = merged[[a, b]].replace("", np.nan).dropna().astype(str)
        if len(pair) < 2:
            continue
        exact = float((pair[a] == pair[b]).mean())
        if field in ORDINAL:
            x, y = pair[a].astype(float).astype(int), pair[b].astype(float).astype(int)
            kappa = cohen_kappa_score(x, y, weights="quadratic", labels=[0, 1, 2, 3, 4])
            kind = "quadratic-weighted kappa"
        else:
            kappa = cohen_kappa_score(pair[a], pair[b])
            kind = "Cohen's kappa"
        rows.append({"field": field, "n": len(pair), "exact_agreement": round(exact, 3),
                     "kappa": None if np.isnan(kappa) else round(float(kappa), 3), "statistic": kind})
    return pd.DataFrame(rows)


def markdown(table: pd.DataFrame) -> str:
    head = "| " + " | ".join(table.columns) + " |\n|" + "---|" * len(table.columns) + "\n"
    return head + "".join("| " + " | ".join(str(v) for v in row) + " |\n" for row in table.itertuples(index=False))


def machine_labels(snapshot: str) -> pd.DataFrame:
    folder = ROOT / "data/exports" / snapshot
    claims = {c["id"]: c for c in json.loads((folder / "claims.json").read_text(encoding="utf-8"))}
    scores = json.loads((folder / "scores.json").read_text(encoding="utf-8"))
    return pd.DataFrame([{"claim_id": s["id"], "is_ai_claim": "1", "category": str(claims[s["id"]]["category"]),
                          "type": claims[s["id"]]["type"], "modality": claims[s["id"]]["modality"],
                          "metric": claims[s["id"]]["metric"] or "none",
                          **{k: str(v) for k, v in s["dimensions"].items()}} for s in scores])


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    ex = sub.add_parser("export")
    ex.add_argument("--snapshot", default="pilot-v3")
    ex.add_argument("--coders", nargs="+", default=["A", "B"])
    ex.add_argument("--sample", type=int, default=0, help="0 = every claim")
    ex.add_argument("--seed", type=int, default=271828)
    ag = sub.add_parser("agree")
    ag.add_argument("first", type=Path)
    ag.add_argument("second", type=Path, nargs="?")
    ag.add_argument("--machine", help="compare FIRST (adjudicated) against this snapshot's rule labels")
    ag.add_argument("--report", type=Path)
    args = parser.parse_args()
    if args.command == "export":
        export(args.snapshot, args.coders, args.sample, args.seed)
        return
    first = pd.read_csv(args.first, dtype=str).fillna("")
    if args.machine:
        table, title = agreement(first, machine_labels(args.machine), "M"), f"Adjudicated labels vs rule engine ({args.machine})"
    elif args.second:
        table, title = agreement(first, pd.read_csv(args.second, dtype=str).fillna("")), "Inter-coder agreement"
    else:
        raise SystemExit("Give a second coder file or --machine SNAPSHOT")
    text = f"## {title}\n\n" + markdown(table) + "\n"
    print(text)
    report = args.report or args.first.with_name(args.first.stem + ("_vs_machine" if args.machine else "_agreement") + ".md")
    report.write_text(text, encoding="utf-8")
    print("Wrote", report)


if __name__ == "__main__":
    main()
