"""Price-return event study on observed trading sessions."""
import json
from bisect import bisect_left, bisect_right
from collections import Counter
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from scipy import stats

from .inference import power, window_tests


def calendar_day(sessions, publication, published_at=None, next_day=False, close="15:30:00"):
    if published_at:
        local = datetime.fromisoformat(published_at)
        if not local.tzinfo:
            raise ValueError("Publication timestamps require an offset")
        local = local.astimezone(ZoneInfo("Asia/Kolkata"))
        if local.date().isoformat() != publication:
            raise ValueError("Timestamp and local publication date disagree")
        next_day = local.time() >= time.fromisoformat(close)
    search = bisect_right if next_day else bisect_left
    pos = search(sessions, publication)
    return pos if pos < len(sessions) else None


def market_model(stock, benchmark, minimum, factor=None):
    """OLS market model; ``factor`` adds a second regressor (for example a sector peer index)."""
    stock, benchmark = np.asarray(stock, dtype=float), np.asarray(benchmark, dtype=float)
    mask = np.isfinite(stock) & np.isfinite(benchmark)
    if factor is not None:
        factor = np.asarray(factor, dtype=float)
        mask &= np.isfinite(factor)
    if mask.sum() < minimum or np.std(benchmark[mask]) < 1e-12:
        return None
    columns = [np.ones(mask.sum()), benchmark[mask]] + ([factor[mask]] if factor is not None else [])
    coefficients = np.linalg.lstsq(np.column_stack(columns), stock[mask], rcond=None)[0]
    alpha, beta = coefficients[0], coefficients[1]
    fitted = np.column_stack(columns) @ coefficients
    residuals = stock[mask] - fitted
    extra = {"beta_peer": float(coefficients[2])} if factor is not None else {}
    return {"alpha": float(alpha), "beta": float(beta), **extra, "estimation_n": int(mask.sum()),
            "_mask": mask, "_residuals": residuals,
            "residual_sigma": float(np.std(residuals, ddof=len(columns))),
            "stock_volatility": float(np.std(stock[mask], ddof=1)),
            "zero_return_fraction": float(np.mean(stock[mask] == 0))}


def complete_car(abnormal, first, last):
    if first < 0 or last >= len(abnormal):
        return None
    window = abnormal[first:last + 1]
    return float(np.sum(window)) if len(window) and np.isfinite(window).all() else None


def paired_prices(frame, benchmark, actions, sessions):
    frame = frame.set_index("date").reindex(sessions)
    benchmark = benchmark.reindex(sessions)
    close = frame["close"].where(frame["close"] > 0)
    stock = close.pct_change(fill_method=None)
    index = benchmark.where(benchmark > 0).pct_change(fill_method=None)
    volume = frame["volume"].where(frame["volume"] > 0)
    action_types = {"split", "bonus", "demerger", "merger", "rights", "rights_issue", "buyback"}
    flagged = {}
    venue_rows = [a for a in actions if a.get("exchange") == "NSE"]
    for action in venue_rows:
        day, kind = action.get("ex_date"), action.get("type")
        if day in stock.index and kind:
            flagged.setdefault(day, set()).add(kind)
    # A discrepancy between vendor previous close and the preceding raw close can
    # flag a price basis change that the action feed did not classify.
    ratio = (frame["prev_close"] / close.shift(1) - 1).abs()
    suspect = (ratio > 0.01) | (stock.abs() > 0.30)
    for day in stock.index[suspect]:
        flagged.setdefault(day, set()).add("price_discontinuity")
    for day, kinds in flagged.items():
        if kinds & action_types or "price_discontinuity" in kinds:
            stock.loc[day] = np.nan
    return stock.to_numpy(), index.to_numpy(), volume.to_numpy(), flagged


def event_fit(event, event_pos, sessions, stock, index, volume, config, flags, peer=None):
    start, end = config["estimation"]
    left, right = max(0, event_pos + start), event_pos + end + 1
    if right <= left:
        return None
    model = market_model(stock[left:right], index[left:right], config["min_estimation"],
                         None if peer is None else peer[left:right])
    if model is None:
        return None
    mask, residuals = model.pop("_mask"), model.pop("_residuals")
    expected = model["alpha"] + model["beta"] * index
    if peer is not None:
        expected = expected + model["beta_peer"] * peer
    abnormal = stock - expected
    vols = volume[left:right]
    valid_volumes = vols[np.isfinite(vols)]
    vol_mean = float(valid_volumes.mean()) if len(valid_volumes) >= config["min_estimation"] else None
    windows = {key: complete_car(abnormal, event_pos + a, event_pos + b)
               for key, (a, b) in config["windows"].items()}
    path = []
    path_first, path_last = config["windows"]["path"]

    def value(number):
        return float(number) if np.isfinite(number) else None

    for offset in range(path_first, path_last + 1):
        i = event_pos + offset
        if 0 <= i < len(sessions):
            row = {"event_id": event["id"], "day": offset, "date": sessions[i],
                   "stock_return": value(stock[i]), "benchmark_return": value(index[i]),
                   "expected": value(expected[i]), "ar": value(abnormal[i]),
                   "car": complete_car(abnormal, event_pos + path_first, i),
                   "relative_volume": value(volume[i] / vol_mean) if vol_mean else None}
            path.append(row)
    near = sessions[max(0, event_pos - 5):event_pos + 6]
    estimation_dates = [sessions[left + i] for i in np.flatnonzero(mask)]
    series = [{"offset": i - event_pos, "date": sessions[i], "ar": value(abnormal[i]), "rm": value(index[i])}
              for i in range(left, min(len(sessions), event_pos + path_last + 1))]
    inference = {"event_date": sessions[event_pos], "sigma": model["residual_sigma"], "series": series,
                 "estimation": {"dates": estimation_dates, "residuals": residuals.tolist(),
                                "rm": index[left:right][mask].tolist()}}
    return {"event_date": sessions[event_pos], **model, "windows": windows, "path": path, "_inference": inference,
            "corporate_flags": [{"date": day, "types": sorted(flags[day])} for day in near if day in flags],
            "volume_ratio_day_zero": value(volume[event_pos] / vol_mean) if vol_mean else None}


def load_prices(path: Path, selected=None):
    index_file = path / "nifty50.csv"
    if not index_file.exists():
        return None, {}, {}, []
    index = pd.read_csv(index_file, usecols=["Date", "Close"], dtype={"Date": str})
    index["Date"] = pd.to_datetime(index["Date"], format="%Y-%m-%d", errors="raise").dt.strftime("%Y-%m-%d")
    index = index.set_index("Date")["Close"].sort_index()
    if index.index.has_duplicates or (index <= 0).any() or index.isna().any():
        raise ValueError("Invalid NIFTY 50 data")
    equities, actions, issues = {}, {}, []
    for local in sorted(path.glob("*.ohlcv.json")):
        symbol = local.name.split(".")[0]
        if selected is not None and symbol not in selected:
            continue
        rows = pd.DataFrame(json.loads(local.read_bytes())["data"])
        if rows.empty:
            issues.append({"id": symbol, "reason": "empty_equity_prices"})
            continue
        rows["date"] = pd.to_datetime(rows["date"], format="%Y-%m-%d", errors="raise").dt.strftime("%Y-%m-%d")
        if rows["date"].duplicated().any() or not rows["close"].gt(0).all():
            issues.append({"id": symbol, "reason": "invalid_or_duplicate_equity_prices"})
            continue
        equities[symbol] = rows
        action_file = path / f"{symbol}.actions.json"
        if action_file.exists():
            actions[symbol] = json.loads(action_file.read_bytes())["data"]
        else:
            issues.append({"id": symbol, "reason": "corporate_action_feed_unavailable"})
    return index, equities, actions, issues


def analyze(events, prices, config):
    selected = {event["ticker"] for event in events}
    peer_groups = config.get("sector_peers", {})
    peer_tickers = {t for group in peer_groups.values() for t in group}
    benchmark, equities, actions, exclusions = load_prices(prices, selected | peer_tickers)
    if benchmark is None:
        return [], [{"id": event["id"], "reason": "market_data_unavailable"} for event in events]
    days = {day for symbol, frame in equities.items() if symbol in selected for day in frame["date"]}
    sessions = sorted(day for day in days.union(benchmark.index) if day <= config["as_of"])
    prepared = {symbol: paired_prices(rows, benchmark, actions.get(symbol, []), sessions)
                for symbol, rows in equities.items() if symbol in selected | peer_tickers}

    def peer_index(sector, symbol):
        """Equal-weighted leave-one-out return of the issuer's sector peers."""
        members = [t for t in peer_groups.get(sector, []) if t != symbol and t in prepared]
        if len(members) < 3:
            return None, []
        matrix = np.vstack([prepared[t][0] for t in members])
        counts = np.isfinite(matrix).sum(axis=0)
        with np.errstate(invalid="ignore"):
            mean = np.where(counts >= 3, np.nansum(matrix, axis=0) / np.maximum(counts, 1), np.nan)
        return mean, members
    missing_benchmark = sorted(days - set(benchmark.index))
    if missing_benchmark:
        exclusions.append({"id": "NIFTY 50", "reason": "benchmark_missing_on_stock_session",
                           "dates": missing_benchmark})
    results = []
    for event in events:
        symbol = event["ticker"]
        if symbol not in prepared:
            exclusions.append({"id": event["id"], "reason": "equity_price_unavailable"})
            continue
        stock, index, volume, flags = prepared[symbol]
        position = calendar_day(sessions, event["date"], event.get("published_at"), close=config["regular_close"])
        if position is None:
            exclusions.append({"id": event["id"], "reason": "no_session_at_or_after_event"})
            continue
        base = event_fit(event, position, sessions, stock, index, volume, config, flags)
        if not base:
            exclusions.append({"id": event["id"], "reason": "insufficient_estimation_observations"})
            continue
        alt_position = calendar_day(sessions, event["date"], next_day=True)
        alternate = (event_fit(event, alt_position, sessions, stock, index, volume, config, flags)
                     if not event.get("published_at") and alt_position is not None else None)
        peer, members = peer_index(event["sector"], symbol)
        peer_fit = event_fit(event, position, sessions, stock, index, volume, config, flags, peer)             if peer is not None else None
        missing = [key for key, val in base["windows"].items() if val is None]
        if missing:
            exclusions.append({"id": event["id"], "reason": "incomplete_return_windows", "windows": missing})
        results.append({"id": event["id"], "ticker": symbol, "company": event["company"], "sector": event["sector"],
                        "category": event["category"], "dqi": event["dqi"], "pii": event["pii"],
                        "publication_date": event["date"], **base, "_position": position,
                        "timing": "timestamp" if event.get("published_at") else "date_only",
                        "confounds": event["confound_review"],
                        "corporate_action_feed": "available" if symbol in actions else "unavailable",
                        "alternate_date": alternate["event_date"] if alternate else None,
                        "alternate_primary": alternate["windows"]["primary"] if alternate else None,
                        "_alternate_inference": alternate["_inference"] if alternate else None,
                        "peer_model": None if peer_fit is None else {
                            "peers": members, "beta_market": peer_fit["beta"], "beta_peer": peer_fit["beta_peer"],
                            "residual_sigma": peer_fit["residual_sigma"], "windows": peer_fit["windows"]},
                        "_peer_inference": peer_fit["_inference"] if peer_fit else None})
    shared = Counter(row["event_date"] for row in results)
    for row in results:
        position = row["_position"]
        row["same_day_count"] = shared[row["event_date"]]
        row["overlap"] = any(other["ticker"] == row["ticker"] and other["id"] != row["id"] and
                             abs(other["_position"] - position) <= 2 for other in results)
        row["clean_event"] = (row["timing"] == "timestamp" and row["confounds"] == "screened_clear" and
                              not row["overlap"] and not row["corporate_flags"])
    for row in results:
        row.pop("_position")
    return results, exclusions


def summarize(results, config):
    def distribution(values):
        values = [float(value) for value in values if value is not None and np.isfinite(value)]
        result = {"n": len(values), "mean": float(np.mean(values)) if values else None,
                  "median": float(np.median(values)) if values else None, "sd": None, "reference_interval": None,
                  "reference_sign_p": None, "wins": sum(v > 0 for v in values)}
        if len(values) > 1:
            result["sd"] = float(np.std(values, ddof=1))
            half = float(stats.t.ppf(0.975, len(values) - 1) * result["sd"] / np.sqrt(len(values)))
            result["reference_interval"] = [result["mean"] - half, result["mean"] + half]
        n_signed = sum(value != 0 for value in values)
        if n_signed:
            result["reference_sign_p"] = float(stats.binomtest(result["wins"], n_signed).pvalue)
        return result

    windows = {key: distribution([row["windows"][key] for row in results]) for key in config["windows"]}
    primary_rows = [row for row in results if row["windows"]["primary"] is not None]
    balanced = [row for row in results if row["windows"]["path"] is not None]
    path = [{"day": offset, **distribution([item["car"] for row in balanced for item in row["path"]
                                           if item["day"] == offset])}
            for offset in range(config["windows"]["path"][0], config["windows"]["path"][1] + 1)] if balanced else []
    group_rows = {}
    for key in ("category", "sector"):
        group_rows[key] = [{"group": str(group), **distribution(
            [row["windows"]["primary"] for row in primary_rows if row[key] == group])}
            for group in sorted({r[key] for r in primary_rows})]
    firms = len({row["ticker"] for row in primary_rows})
    dates = len({row["event_date"] for row in primary_rows})
    alternative = [row for row in primary_rows if row["alternate_primary"] is not None]
    sensitivity = {
        "alternate_paired_base": distribution([r["windows"]["primary"] for r in alternative]),
        "alternate_paired_next_session": distribution([r["alternate_primary"] for r in alternative]),
        "exclude_same_day": distribution([r["windows"]["primary"] for r in primary_rows if r["same_day_count"] == 1]),
        "exclude_overlap": distribution([r["windows"]["primary"] for r in primary_rows if not r["overlap"]]),
        "clean_event": distribution([r["windows"]["primary"] for r in primary_rows if r["clean_event"]]),
        "leave_one_company_out": [{"ticker": ticker, **distribution(
            [r["windows"]["primary"] for r in primary_rows if r["ticker"] != ticker])}
            for ticker in sorted({r["ticker"] for r in primary_rows})],
    }
    robust_windows = config.get("robust_windows", ["primary"])
    base_inference = [r["_inference"] for r in primary_rows]
    peer_inference = [r["_peer_inference"] for r in primary_rows if r.get("_peer_inference")]
    next_inference = [r["_alternate_inference"] for r in primary_rows if r.get("_alternate_inference")]
    robust = {
        "market_model": {key: window_tests(base_inference, *config["windows"][key]) for key in robust_windows},
        "next_session_mapping": {key: window_tests(next_inference, *config["windows"][key]) for key in robust_windows},
        "sector_peer_model": {key: window_tests(peer_inference, *config["windows"][key]) for key in robust_windows},
        "sector_peer_descriptive": {key: distribution([r["peer_model"]["windows"][key] for r in primary_rows
                                                       if r.get("peer_model")]) for key in robust_windows},
        "power_primary": power(windows["primary"]["sd"], windows["primary"]["n"]),
        "notes": "BMP with Patell prediction-error standardisation; adjusted BMP uses the Kolari-Pynnonen mean "
                 "residual correlation on shared estimation dates; Corrado multi-day rank test; Cowan generalised "
                 "sign test; date-clustered SE with G-1 df and a cluster sign-flip randomisation p-value. Sector "
                 "peer model adds an equal-weighted leave-one-out NIFTY IT constituent return as a second factor.",
    }
    return {"market_model": "OLS with intercept", "benchmark": config["benchmark"], "robust": robust,
            "return_convention": "unadjusted close-to-close simple price returns, action discontinuities excluded",
            "estimation": config["estimation"], "windows": windows, "path": path,
            "groups": group_rows, "sensitivity": sensitivity, "eligible_n": len(primary_rows), "firms": firms,
            "dates": dates, "clean_n": sum(r["clean_event"] for r in primary_rows),
            "estimand": "descriptive average over eligible convenience-sampled events",
            "inference": "independence-reference summaries only; repeated firms and dates limit interpretation",
            "regression": {"status": "not_run" if len(primary_rows) < config["regression_min_events"] or
                           firms < config["regression_min_firms"] else "requires_design_review",
                           "reason": f"Protocol gate: {config['regression_min_events']} eligible events and {config['regression_min_firms']} firms, then dependence diagnostics."}}
