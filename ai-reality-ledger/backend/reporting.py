"""Publication figures (SVG, PNG, PDF) and generated numerical summary."""
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def figures(output: Path, events, finances, finance, benchmark, lifecycles=None):
    generated = []
    with plt.rc_context({"font.family": "DejaVu Sans", "axes.spines.top": False,
                         "axes.spines.right": False, "svg.hashsalt": "ledger-v1",
                         "axes.labelcolor": "#183245", "text.color": "#183245"}):
        def save(fig, name):
            fig.tight_layout()
            fig.savefig(output / (name + ".svg"), metadata={"Date": None}, bbox_inches="tight")
            fig.savefig(output / (name + ".png"), dpi=220, bbox_inches="tight")
            fig.savefig(output / (name + ".pdf"), bbox_inches="tight")
            plt.close(fig)
            generated.append(name)

        # 1. DQI vs PII scatter
        if events:
            fig, ax = plt.subplots(figsize=(7, 4))
            ax.scatter([e["dqi"] for e in events], [e["pii"] for e in events],
                       color="#09746a", alpha=.72, s=46)
            ax.set(xlim=(-4, 104), ylim=(-4, 104), xlabel="Disclosure Quality Index (DQI)",
                   ylabel="Promotional Intensity Index (PII)", title="Announcement disclosure quality vs promotional intensity")
            save(fig, "disclosure_scores")

        # 2. Balanced CAAR path with 95% reference band
        if finance["path"]:
            fig, ax = plt.subplots(figsize=(8, 4))
            days = [r["day"] for r in finance["path"]]
            means = np.array([r["mean"] for r in finance["path"]], dtype=float) * 100
            lows = np.array([r["reference_interval"][0] if r.get("reference_interval") else r["mean"] for r in finance["path"]], dtype=float) * 100
            highs = np.array([r["reference_interval"][1] if r.get("reference_interval") else r["mean"] for r in finance["path"]], dtype=float) * 100
            ax.fill_between(days, lows, highs, color="#087d70", alpha=0.12, label="95% reference band")
            ax.axhline(0, c="#b3c3ca", lw=1)
            ax.axvline(0, c="#64748b", linestyle="--", lw=1)
            ax.plot(days, means, color="#126c65", lw=2.2, label="CAAR (%)")
            n = finance["path"][0]["n"]
            ax.set(xlabel="Trading days relative to date-mapped event", ylabel="CAAR (%)",
                   title=f"Balanced cumulative average abnormal return path (n = {n})")
            ax.legend(frameon=False, fontsize=8)
            save(fig, "market_path")

        # 3. Aggregate daily AAR bar plot
        if finance.get("aar_path"):
            fig, ax = plt.subplots(figsize=(8, 3.8))
            days = [r["day"] for r in finance["aar_path"]]
            aars = np.array([r["mean"] or 0.0 for r in finance["aar_path"]], dtype=float) * 100
            ax.axhline(0, c="#64748b", lw=0.9)
            ax.axvline(0, c="#183245", linestyle="--", lw=0.9)
            ax.bar(days, aars, color=["#126c65" if v >= 0 else "#a35943" for v in aars], width=0.75)
            ax.set(xlabel="Trading days relative to event", ylabel="Daily AAR (%)",
                   title="Aggregate daily average abnormal returns (AAR)")
            save(fig, "aar_daily")

        # 4. Individual event primary CARs
        complete = [r for r in finances if r["windows"]["primary"] is not None]
        if complete:
            fig, ax = plt.subplots(figsize=(8, max(4.8, len(complete) * 0.24)))
            complete = sorted(complete, key=lambda r: r["windows"]["primary"])
            values = [100 * r["windows"]["primary"] for r in complete]
            labels = [f"{r['ticker']}  {r['publication_date']}" for r in complete]
            ax.barh(labels, values, color=["#126c65" if value >= 0 else "#a35943" for value in values])
            ax.axvline(0, c="#536978", lw=.8)
            ax.set(xlabel="CAR [-1,+1] (%)", title="Individual announcement-window abnormal returns")
            save(fig, "primary_event_cars")

        # 5. Retrieval benchmark comparison
        if benchmark["results"]:
            fig, ax = plt.subplots(figsize=(7, 3.8))
            items = benchmark["results"]
            ax.barh([r["model"] for r in items], [r["mrr_at_8"] for r in items], color="#126c65")
            ax.set(xlim=(0, 1.05), xlabel="Mean reciprocal rank @8",
                   title=f"Provisional retrieval probes (n = {items[0]['n']})")
            save(fig, "retrieval_probe")

        # 6. Ablation study MRR@8
        if benchmark.get("ablations"):
            fig, ax = plt.subplots(figsize=(7.5, 4.2))
            ab = benchmark["ablations"]
            ax.barh([r["variant"] for r in reversed(ab)], [r["mrr_at_8"] for r in reversed(ab)], color="#5272a4")
            ax.set(xlim=(0, 1.05), xlabel="MRR@8", title="Component ablation study on provisional retrieval probes")
            save(fig, "ablation_study")

        # 7. Announcement taxonomy & sector/year distributions
        if events:
            cat_names = {1: "1: Strategy", 2: "2: Partnership", 3: "3: Product/Deploy", 4: "4: Investment", 5: "5: Measured Outcome"}
            counts = Counter(e["category"] for e in events)
            fig, ax = plt.subplots(figsize=(6.8, 3.6))
            xs = [cat_names[k] for k in sorted(cat_names)]
            ys = [counts.get(k, 0) for k in sorted(cat_names)]
            ax.bar(xs, ys, color="#126c65")
            ax.set(ylabel="Announcements", title="Announcement taxonomy distribution")
            plt.xticks(rotation=15, ha="right")
            save(fig, "announcement_categories")

            sec_counts = Counter(e["sector"] for e in events)
            fig, ax = plt.subplots(figsize=(6.5, 3.5))
            ax.barh(list(sec_counts.keys()), list(sec_counts.values()), color="#5272a4")
            ax.set(xlabel="Announcements", title="Sector coverage of archived announcements")
            save(fig, "sector_coverage")

            yr_counts = Counter(e["date"][:4] for e in events)
            yrs = sorted(yr_counts)
            fig, ax = plt.subplots(figsize=(6, 3.4))
            ax.bar(yrs, [yr_counts[y] for y in yrs], color="#0a7165")
            ax.set(ylabel="Announcements", title="Annual AI announcement frequency")
            save(fig, "annual_frequency")

        # 8. CAAR by category
        if finance.get("groups", {}).get("category"):
            cats = finance["groups"]["category"]
            fig, ax = plt.subplots(figsize=(6.5, 3.5))
            ax.bar(["Cat " + g["group"] for g in cats], [(g["mean"] or 0) * 100 for g in cats],
                   color=["#126c65" if (g["mean"] or 0) >= 0 else "#a35943" for g in cats])
            ax.axhline(0, c="#64748b", lw=0.8)
            ax.set(ylabel="Mean primary CAR (%)", title="Primary CAR [-1,+1] by baseline category")
            save(fig, "caar_by_category")

        # 9. Evidence coverage & lifecycle states
        if lifecycles:
            st_counts = Counter(row["state"] for row in lifecycles)
            fig, ax = plt.subplots(figsize=(7, 3.5))
            labels = [k.replace("_", " ") for k in st_counts]
            ax.barh(labels, list(st_counts.values()), color="#be7c3a")
            ax.set(xlabel="Claims", title="Claim lifecycle state distribution")
            save(fig, "evidence_coverage")

    return generated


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
    rows += ["", "## Ablation study", "", "| Variant | Cases | Recall@1 | Recall@3 | MRR@8 |", "|---|---:|---:|---:|---:|"]
    rows += [f"| {r['variant']} | {r['n']} | {r['recall_at_1']:.3f} | {r['recall_at_3']:.3f} | {r['mrr_at_8']:.3f} |"
             for r in benchmark.get("ablations", [])]
    rows += ["", benchmark["limitations"], ""]
    robust = finance.get("robust")
    if robust:
        def f(value, digits=3):
            return "–" if value is None else f"{value:.{digits}f}"
        rows += ["## Robust event-study tests", "",
                 "Two-sided p-values. BMP = Boehmer-Musumeci-Poulsen; adj. BMP = Kolari-Pynnönen correction with "
                 "measured residual correlation; rank = Corrado; g-sign = Cowan generalised sign; cluster = "
                 "date-clustered t and sign-flip randomisation.", "",
                 "| Model | Window | N | Mean SCAR | BMP p | adj. BMP p | r̄ | Rank p | g-sign p | Cluster p | Rand. p |",
                 "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
        labels = {"market_model": "Market (NIFTY 50)", "next_session_mapping": "Market, next-session day 0",
                  "sector_peer_model": "Market + IT peer factor"}
        for model, label in labels.items():
            for window, test in robust[model].items():
                b, d = test["bmp"], test["date_clustered"]
                rows.append(f"| {label} | {window} {test['window']} | {test['n']} | "
                            f"{f(b.get('mean_scar'), 2)} | {f(b.get('p'))} | {f(b.get('adjusted_p'))} | "
                            f"{f(b.get('mean_residual_correlation'), 2)} | {f(test['corrado_rank']['p'])} | "
                            f"{f(test['generalized_sign']['p'])} | {f(d['p'])} | {f(d['randomization_p'])} |")
        power = robust["power_primary"]
        if power:
            rows += ["", f"Power (two-sided α = 0.05, 80%): with SD {power['sd'] * 100:.2f}% and N = {power['n']}, "
                     f"the minimum detectable mean CAR[-1,+1] is {power['minimum_detectable_mean_car'] * 100:.2f}%. "
                     "Required N: " + ", ".join(f"{float(k) * 100:.2f}% → {v}" for k, v in power["required_n"].items())
                     + ".", ""]
    return "\n".join(rows)
