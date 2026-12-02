"""Audit the cached market inputs before they enter an event study.

Checks every equity file against the NIFTY 50 trading calendar and reports, per symbol:
coverage (first and last session, staleness against the benchmark), duplicate or non-positive
prices, sessions missing from the equity file, prices that do not chain (prev_close differs from
the previous close, which signals an unflagged corporate action), implausible daily moves, runs of
unchanged closes and zero-volume days. It also checks that every corporate-action discontinuity has
a matching action record.

Run:  python scripts/audit_market_data.py [--cache data/market/private] [--out data/market/quality_report.json]
Exit code 1 when a blocking problem is found (duplicates, non-positive prices, stale or missing files).
"""
import argparse
import json
import sys
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_benchmark(path: Path) -> pd.Series:
    frame = pd.read_csv(path, usecols=["Date", "Close"], dtype={"Date": str})
    frame["Close"] = pd.to_numeric(frame["Close"], errors="coerce")
    return frame.set_index("Date")["Close"].sort_index()


def audit_benchmark(index: pd.Series, start: str) -> dict:
    window = index[index.index >= start]
    return {"first": window.index.min(), "last": window.index.max(), "sessions": int(len(window)),
            "duplicates": int(window.index.duplicated().sum()), "missing_close": int(window.isna().sum()),
            "missing_close_dates": list(window.index[window.isna()][:10]),
            "non_positive": int((window <= 0).sum()),
            "largest_abs_return": float(window.pct_change(fill_method=None).abs().max())}


def audit_equity(rows: pd.DataFrame, sessions: list, actions: list, stale_days: int = 3,
                 jump: float = 0.20, run: int = 5) -> dict:
    rows = rows.sort_values("date")
    dates = rows["date"].tolist()
    window = [s for s in sessions if dates[0] <= s <= sessions[-1]]
    present = set(dates)
    missing = [s for s in window if s not in present]
    close = rows.set_index("date")["close"]
    chained = (rows["prev_close"].to_numpy()[1:] / rows["close"].to_numpy()[:-1] - 1)
    breaks = [dates[i + 1] for i, gap in enumerate(chained) if abs(gap) > 0.01]
    returns = close.pct_change(fill_method=None)
    moves = [d for d, r in returns.items() if pd.notna(r) and abs(r) > jump]
    action_days = {a.get("ex_date") for a in actions if a.get("exchange") == "NSE"
                   and a.get("type") not in (None, "dividend")}
    unexplained = [d for d in sorted(set(breaks) | set(moves)) if d not in action_days]
    unchanged = (close.diff() == 0).astype(int)
    longest = int(unchanged.groupby((unchanged == 0).cumsum()).sum().max() or 0)
    lag = sessions.index(sessions[-1]) - sessions.index(dates[-1]) if dates[-1] in sessions else None
    return {"first": dates[0], "last": dates[-1], "rows": len(rows),
            "sessions_behind_benchmark": lag, "stale": lag is None or lag > stale_days,
            "duplicates": int(rows["date"].duplicated().sum()), "non_positive_close": int((rows["close"] <= 0).sum()),
            "missing_sessions": len(missing), "missing_session_dates": missing[:10],
            "extra_sessions_not_in_benchmark": len([d for d in dates if d not in set(sessions)]),
            "prev_close_breaks": breaks, "moves_over_threshold": moves,
            "unexplained_discontinuities": unexplained, "longest_unchanged_close_run": longest,
            "unchanged_run_flag": longest >= run, "zero_volume_days": int((rows["volume"] <= 0).sum()),
            "corporate_actions_nse": len([a for a in actions if a.get("exchange") == "NSE"])}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=ROOT / "data/market/private")
    parser.add_argument("--out", type=Path, default=ROOT / "data/market/quality_report.json")
    parser.add_argument("--start", default="2022-10-01")
    args = parser.parse_args()
    index = load_benchmark(args.cache / "nifty50.csv")
    benchmark = audit_benchmark(index, args.start)
    sessions = [d for d in index.index if d >= args.start and pd.notna(index[d])]
    successors = yaml.safe_load((ROOT / "configs/research.yaml").read_text(encoding="utf-8")).get("symbol_successors", {})
    equities, blocking = {}, []

    def load(symbol):
        rows = pd.DataFrame(json.loads((args.cache / f"{symbol}.ohlcv.json").read_bytes())["data"])
        action_path = args.cache / f"{symbol}.actions.json"
        return rows, json.loads(action_path.read_bytes())["data"] if action_path.exists() else []

    for path in sorted(args.cache.glob("*.ohlcv.json")):
        symbol = path.name.split(".")[0]
        if symbol in successors.values():
            continue  # audited as part of its predecessor's stitched series
        rows, actions = load(symbol)
        if rows.empty:
            blocking.append(f"{symbol}: empty file")
            continue
        if symbol in successors and (args.cache / f"{successors[symbol]}.ohlcv.json").exists():
            later, later_actions = load(successors[symbol])
            rows = pd.concat([rows, later[later["date"] > rows["date"].max()]], ignore_index=True)
            actions = actions + later_actions
            symbol = f"{symbol}+{successors[symbol]}"
        report = audit_equity(rows, sessions, actions)
        equities[symbol] = report
        if report["duplicates"] or report["non_positive_close"]:
            blocking.append(f"{symbol}: duplicate or non-positive prices")
        if report["stale"]:
            blocking.append(f"{symbol}: last row {report['last']} is stale against NIFTY {sessions[-1]}")
    if benchmark["duplicates"] or benchmark["non_positive"]:
        blocking.append("NIFTY 50: duplicate or non-positive values")
    result = {"cache": str(args.cache.relative_to(ROOT)) if args.cache.is_relative_to(ROOT) else str(args.cache),
              "benchmark": benchmark, "equities": equities, "blocking": blocking}
    args.out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"NIFTY 50 {benchmark['first']}..{benchmark['last']} ({benchmark['sessions']} sessions, "
          f"{benchmark['missing_close']} missing closes)")
    for symbol, r in equities.items():
        print(f"{symbol:11} {r['first']}..{r['last']} rows={r['rows']} behind={r['sessions_behind_benchmark']} "
              f"missing={r['missing_sessions']} breaks={len(r['prev_close_breaks'])} "
              f"unexplained={r['unexplained_discontinuities'][:4]} unchanged_run={r['longest_unchanged_close_run']} "
              f"zero_vol={r['zero_volume_days']}")
    print("Blocking:", blocking or "none")
    sys.exit(1 if blocking else 0)


if __name__ == "__main__":
    main()
