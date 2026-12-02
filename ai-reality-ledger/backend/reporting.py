"""Publication figures and generated numerical results."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def figures(output: Path, events, finances, finance, benchmark):
    with plt.rc_context({"font.family": "DejaVu Sans", "axes.spines.top": False,
                         "axes.spines.right": False, "svg.hashsalt": "ledger-v1",
                         "axes.labelcolor": "#183245", "text.color": "#183245"}):
        def save(fig, name):
            fig.tight_layout()
            fig.savefig(output / (name + ".svg"), metadata={"Date": None}, bbox_inches="tight")
            fig.savefig(output / (name + ".png"), dpi=220, bbox_inches="tight")
            plt.close(fig)

        if events:
            fig, ax = plt.subplots(figsize=(7, 4))
            ax.scatter([e["dqi"] for e in events], [e["pii"] for e in events],
                       color="#09746a", alpha=.68, s=43)
            ax.set(xlim=(-4, 104), ylim=(-4, 104), xlabel="Disclosure quality score",
                   ylabel="Promotional intensity score", title="Rule-based scores on archived excerpts")
            save(fig, "disclosure_scores")
        if finance["path"]:
            fig, ax = plt.subplots(figsize=(8, 4))
            days = [r["day"] for r in finance["path"]]
            means = np.array([r["mean"] for r in finance["path"]], dtype=float) * 100
            ax.axhline(0, c="#b3c3ca", lw=1)
            ax.axvline(0, c="#64748b", linestyle="--", lw=1)
            ax.plot(days, means, color="#126c65", lw=2.2)
            n = finance["path"][0]["n"]
            ax.set(xlabel="Trading days relative to date-mapped event", ylabel="CAAR (%)",
                   title=f"Balanced event path for the convenience pilot (n = {n})")
            save(fig, "market_path")
        complete = [r for r in finances if r["windows"]["primary"] is not None]
        if complete:
            fig, ax = plt.subplots(figsize=(8, 5.5))
            complete = sorted(complete, key=lambda r: r["windows"]["primary"])
            values = [100 * r["windows"]["primary"] for r in complete]
            labels = [f"{r['ticker']}  {r['publication_date']}" for r in complete]
            ax.barh(labels, values, color=["#126c65" if value >= 0 else "#a35943" for value in values])
            ax.axvline(0, c="#536978", lw=.8)
            ax.set(xlabel="CAR [-1,+1] (%)", title="Individual announcement-window abnormal returns")
            save(fig, "primary_event_cars")
        if benchmark["results"]:
            fig, ax = plt.subplots(figsize=(7, 3.8))
            items = benchmark["results"]
            ax.barh([r["model"] for r in items], [r["mrr_at_8"] for r in items], color="#126c65")
            ax.set(xlim=(0, 1), xlabel="Mean reciprocal rank @8",
                   title=f"Provisional retrieval probes (n = {items[0]['n']})")
            save(fig, "retrieval_probe")


def summary_text(summary):
    finance, benchmark = summary["finance"], summary["benchmark"]
    primary = finance["windows"]["primary"]
    base = finance["sensitivity"]["alternate_paired_base"]
    alt = finance["sensitivity"]["alternate_paired_next_session"]

    def pct(value):
        return f"{value * 100:.3f}%" if value is not None else "unavailable"

    rows = ["# Pilot results", "", f"Snapshot **{summary['snapshot']}**", "",
            f"The corpus contains **{summary['documents']} disclosures** across **{summary['companies']} issuers** "
            f"and **{summary['claims']} machine-extracted claims**. "
            f"The archived later sources yielded **{summary['documented_progress']} claims with a progress signal**.",
            "", f"The primary [-1,+1] window includes **{primary['n']} events** across **{finance['firms']} issuers** "
            f"and **{finance['dates']} trading dates**. Mean CAR is **{pct(primary['mean'])}** and median CAR is "
            f"**{pct(primary['median'])}**. The sign count is **{primary['wins']} positive out of {primary['n']}**.",
            "", f"For the {alt['n']} paired events with both date mappings, the mean was {pct(base['mean'])} on the "
            f"base mapping and {pct(alt['mean'])} on the next-session mapping.", "",
            f"The strict clean-event cohort contains {finance['clean_n']} events. "
            f"Regression status is {finance['regression']['status'].replace('_', ' ')}. "
            "Repeated issuers, shared dates and incomplete confound review limit inference.", "",
            "## Retrieval probes", "", "| Model | Cases | Recall@1 | Recall@3 | MRR@8 |", "|---|---:|---:|---:|---:|"]
    rows += [f"| {r['model']} | {r['n']} | {r['recall_at_1']:.3f} | {r['recall_at_3']:.3f} | {r['mrr_at_8']:.3f} |"
             for r in benchmark["results"]]
    rows += ["", benchmark["limitations"], ""]
    robust = finance.get("robust")
    if robust:
        def f(value, digits=3):
            return "–" if value is None else f"{value:.{digits}f}"
        rows += ["## Robust event-study tests", "",
                 "Two-sided p-values. BMP = Boehmer-Musumeci-Poulsen; adj. BMP = Kolari-Pynnönen correction; "
                 "rank = Corrado; g-sign = Cowan generalised sign; cluster = date-clustered t and sign-flip "
                 "randomisation.", "",
                 "| Model | Window | N | Mean SCAR | BMP p | adj. BMP p | r̄ | Rank p | g-sign p | Cluster p | Rand. p |",
                 "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        labels = {"market_model": "Market (NIFTY 50)", "next_session_mapping": "Market, next-session day 0",
                  "sector_peer_model": "Market + IT peer factor"}
        for model, label in labels.items():
            for window, test in robust[model].items():
                b, d = test["bmp"], test["date_clustered"]
                rows.append(f"| {label} | {window} {test['window']} | {test['n']} | "
                            f"{f(b.get('mean_scar'), 2)} | {f(b['p'])} | {f(b.get('adjusted_p'))} | "
                            f"{f(b.get('mean_residual_correlation'), 2)} | {f(test['corrado_rank']['p'])} | "
                            f"{f(test['generalized_sign']['p'])} | {f(d['p'])} | {f(d['randomization_p'])} |")
        power = robust["power_primary"]
        rows += ["", f"Power (two-sided α = 0.05, 80%): with SD {power['sd'] * 100:.2f}% and N = {power['n']}, the "
                 f"minimum detectable mean CAR[-1,+1] is {power['minimum_detectable_mean_car'] * 100:.2f}%. "
                 "Required N: " + ", ".join(f"{float(k) * 100:.2f}% → {v}" for k, v in power["required_n"].items())
                 + ".", ""]
    return "\n".join(rows)
