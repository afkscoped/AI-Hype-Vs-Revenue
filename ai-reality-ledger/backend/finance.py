"""Price-return event study, parametric/nonparametric tests, regressions, and robustness diagnostics."""
import json
from bisect import bisect_left, bisect_right
from collections import Counter
from datetime import datetime, time
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats
from statsmodels.stats.outliers_influence import variance_inflation_factor

from .inference import average_residual_correlation, corrado_rank, power, standardized_car, window_tests

IT_SECTORS = {"IT services"}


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
    design = np.column_stack(columns)
    coefficients = np.linalg.lstsq(design, stock[mask], rcond=None)[0]
    alpha, beta = coefficients[0], coefficients[1]
    residuals = stock[mask] - design @ coefficients
    extra = {"beta_peer": float(coefficients[2])} if factor is not None else {}
    return {"alpha": float(alpha), "beta": float(beta), **extra, "estimation_n": int(mask.sum()),
            "residual_sigma": float(np.std(residuals, ddof=len(columns))),
            "stock_volatility": float(np.std(stock[mask], ddof=1)),
            "zero_return_fraction": float(np.mean(stock[mask] == 0)),
            "estimation_residuals": residuals, "estimation_mask": mask}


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
    ratio = (frame["prev_close"] / close.shift(1) - 1).abs()
    suspect = (ratio > 0.01) | (stock.abs() > 0.30)
    for day in stock.index[suspect]:
        flagged.setdefault(day, set()).add("price_discontinuity")
    for day, kinds in flagged.items():
        if kinds & action_types or "price_discontinuity" in kinds:
            stock.loc[day] = np.nan
    return stock.to_numpy(), index.to_numpy(), volume.to_numpy(), flagged


def event_fit(event, event_pos, sessions, stock, index, volume, config, flags, est_override=None, peer=None):
    start, end = est_override or config["estimation"]
    left, right = max(0, event_pos + start), event_pos + end + 1
    if right <= left:
        return None
    model = market_model(stock[left:right], index[left:right], config["min_estimation"],
                         None if peer is None else peer[left:right])
    if model is None:
        return None
    est_residuals = model.pop("estimation_residuals")
    est_mask = model.pop("estimation_mask")
    expected = model["alpha"] + model["beta"] * index
    if peer is not None:
        expected = expected + model["beta_peer"] * peer
    abnormal = stock - expected
    vols = volume[left:right]
    valid_volumes = vols[np.isfinite(vols)]
    vol_mean = float(valid_volumes.mean()) if len(valid_volumes) >= config["min_estimation"] else None
    log_vols = np.log1p(valid_volumes) if len(valid_volumes) >= config["min_estimation"] else np.array([])
    log_vol_mean = float(log_vols.mean()) if len(log_vols) else None
    log_vol_sd = float(log_vols.std(ddof=1)) if len(log_vols) > 1 and log_vols.std(ddof=1) > 1e-12 else None

    windows = {key: complete_car(abnormal, event_pos + a, event_pos + b)
               for key, (a, b) in config["windows"].items()}

    path = []
    path_first, path_last = config["windows"]["path"]

    def value(number):
        return float(number) if np.isfinite(number) else None

    # Per-event abnormal-return series and estimation residuals for backend/inference.py. The Patell
    # standardisation uses the full multi-day forecast-error variance
    # sigma^2 [L + L^2/T + (sum_w (Rm - mean Rm))^2 / Sxx], including the cross-day terms.
    estimation_dates = [sessions[left + i] for i in np.flatnonzero(est_mask)]
    series = [{"offset": i - event_pos, "date": sessions[i], "ar": value(abnormal[i]), "rm": value(index[i])}
              for i in range(left, min(len(sessions), event_pos + path_last + 1))]
    inference = {"firm": event.get("ticker"), "event_date": sessions[event_pos], "sigma": model["residual_sigma"], "series": series,
                 "estimation": {"dates": estimation_dates, "residuals": est_residuals.tolist(),
                                "rm": index[left:right][est_mask].tolist()}}
    scar = {key: standardized_car(inference, a, b) if windows[key] is not None and model["residual_sigma"] > 1e-12
            else None for key, (a, b) in config["windows"].items()}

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
    std_log_vol = (float((np.log1p(volume[event_pos]) - log_vol_mean) / log_vol_sd)
                   if log_vol_mean is not None and log_vol_sd is not None and np.isfinite(volume[event_pos]) else None)
    return {"event_date": sessions[event_pos], **model, "windows": windows, "scar": scar,
            "path": path, "_inference": inference,
            "corporate_flags": [{"date": day, "types": sorted(flags[day])} for day in near if day in flags],
            "volume_ratio_day_zero": value(volume[event_pos] / vol_mean) if vol_mean else None,
            "std_log_volume_day_zero": std_log_vol,
            "_est_residuals": est_residuals}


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


def stitch_successors(path: Path, equities, actions, issues, successors):
    """Append a renamed listing's prices to its predecessor (e.g. LTIM -> LTM on 27 Feb 2026).

    The join is accepted only when the successor's first prev_close matches the predecessor's last
    close within 1%, so a genuine price discontinuity is never hidden.
    """
    for old, new in (successors or {}).items():
        file = path / f"{new}.ohlcv.json"
        if old not in equities or not file.exists():
            continue
        later = pd.DataFrame(json.loads(file.read_bytes())["data"])
        if later.empty:
            continue
        later["date"] = pd.to_datetime(later["date"], format="%Y-%m-%d", errors="raise").dt.strftime("%Y-%m-%d")
        base = equities[old]
        later = later[later["date"] > base["date"].max()].sort_values("date")
        if later.empty:
            continue
        if abs(later["prev_close"].iloc[0] / base.sort_values("date")["close"].iloc[-1] - 1) > 0.01:
            issues.append({"id": old, "reason": f"successor_{new}_does_not_chain"})
            continue
        equities[old] = pd.concat([base, later], ignore_index=True)
        action_file = path / f"{new}.actions.json"
        if action_file.exists():
            actions[old] = actions.get(old, []) + json.loads(action_file.read_bytes())["data"]
    return equities, actions, issues


def analyze(events, prices, config):
    selected = {event["ticker"] for event in events}
    peer_groups = config.get("sector_peers", {})
    peer_tickers = {t for group in peer_groups.values() for t in group}
    benchmark, equities, actions, exclusions = load_prices(prices, selected | peer_tickers)
    if benchmark is not None:
        equities, actions, exclusions = stitch_successors(prices, equities, actions, exclusions,
                                                          config.get("symbol_successors"))
    if benchmark is None:
        return [], [{"id": event["id"], "reason": "market_data_unavailable"} for event in events]
    days = {day for symbol, frame in equities.items() if symbol in selected for day in frame["date"]}
    sessions = sorted(day for day in days.union(benchmark.index) if day <= config["as_of"])
    prepared = {symbol: paired_prices(rows, benchmark, actions.get(symbol, []), sessions)
                for symbol, rows in equities.items() if symbol in selected | peer_tickers}

    def peer_index(sector, symbol):
        """Equal-weighted leave-one-out return of the issuer's sector peers (None below three peers)."""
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
        base.pop("_est_residuals", None)
        alt_position = calendar_day(sessions, event["date"], next_day=True)
        alternate = (event_fit(event, alt_position, sessions, stock, index, volume, config, flags)
                     if not event.get("published_at") and alt_position is not None else None)
        if alternate:
            alternate.pop("_est_residuals", None)
        peer, members = peer_index(event["sector"], symbol)
        peer_fit = event_fit(event, position, sessions, stock, index, volume, config, flags, peer=peer) \
            if peer is not None else None
        # Robustness: shorter estimation window [-120, -11] and placebo event at -30 trading days
        alt_est = event_fit(event, position, sessions, stock, index, volume, config, flags, est_override=[-120, -11])
        placebo_pos = max(0, position - 30) if position >= 165 else None
        placebo = event_fit(event, placebo_pos, sessions, stock, index, volume, config, flags) if placebo_pos else None

        missing = [key for key, val in base["windows"].items() if val is None]
        if missing:
            exclusions.append({"id": event["id"], "reason": "incomplete_return_windows", "windows": missing})
        results.append({"id": event["id"], "ticker": symbol, "company": event["company"], "sector": event["sector"],
                        "category": event["category"], "dqi": event["dqi"], "pii": event["pii"],
                        "dimensions": event.get("dimensions", {}),
                        "publication_date": event["date"], **base, "_position": position,
                        "timing": "timestamp" if event.get("published_at") else "date_only",
                        "confounds": event["confound_review"],
                        "corporate_action_feed": "available" if symbol in actions else "unavailable",
                        "alternate_date": alternate["event_date"] if alternate else None,
                        "alternate_primary": alternate["windows"]["primary"] if alternate else None,
                        "alt_est_primary": alt_est["windows"]["primary"] if alt_est else None,
                        "placebo_primary": placebo["windows"]["primary"] if placebo else None,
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


def _holm_adjust(p_values: list[float | None]) -> list[float | None]:
    indexed = [(i, p) for i, p in enumerate(p_values) if p is not None]
    out = [None] * len(p_values)
    m = len(indexed)
    if not m:
        return out
    indexed.sort(key=lambda x: x[1])
    running_max = 0.0
    for k, (idx, p) in enumerate(indexed):
        adj = min(1.0, (m - k) * p)
        running_max = max(running_max, adj)
        out[idx] = round(running_max, 4)
    return out


def _group_test(a_vals: list[float], b_vals: list[float], label: str) -> dict:
    a = [v for v in a_vals if v is not None and np.isfinite(v)]
    b = [v for v in b_vals if v is not None and np.isfinite(v)]
    if len(a) < 2 or len(b) < 2:
        return {"comparison": label, "n_a": len(a), "n_b": len(b), "status": "insufficient_sample"}
    t_stat, welch_p = stats.ttest_ind(a, b, equal_var=False)
    u_stat, mw_p = stats.mannwhitneyu(a, b, alternative="two-sided")
    return {
        "comparison": label, "n_a": len(a), "n_b": len(b),
        "mean_a": float(np.mean(a)), "mean_b": float(np.mean(b)),
        "diff": float(np.mean(a) - np.mean(b)),
        "welch_t": float(t_stat), "welch_p": float(welch_p),
        "mann_whitney_u": float(u_stat), "mann_whitney_p": float(mw_p),
        "status": "exploratory_reference",
    }


def _fit_ols_spec(df: pd.DataFrame, predictors: list[str], name: str, min_events: int, firms: int, min_firms: int) -> dict:
    cols = ["primary_car", *predictors]
    sub = df[cols].dropna()
    if len(sub) <= len(predictors) + 2 or sub[predictors].nunique().min() <= 1:
        return {"model": name, "status": "insufficient_variation_or_df", "n": int(len(sub)), "predictors": predictors}
    X = sm.add_constant(sub[predictors].astype(float))
    y = sub["primary_car"].astype(float)
    fit = sm.OLS(y, X).fit(cov_type="HC3")
    vifs = {}
    if len(predictors) >= 2:
        for i, col in enumerate(X.columns):
            if col != "const":
                try:
                    vifs[col] = round(float(variance_inflation_factor(X.values, i)), 3)
                except Exception:
                    vifs[col] = None
    coefs = []
    ci = fit.conf_int()
    for term in fit.params.index:
        coefs.append({
            "term": term, "estimate": round(float(fit.params[term]), 5),
            "se_hc3": round(float(fit.bse[term]), 5),
            "t": round(float(fit.tvalues[term]), 3),
            "p": round(float(fit.pvalues[term]), 4),
            "ci_low": round(float(ci.loc[term, 0]), 5),
            "ci_high": round(float(ci.loc[term, 1]), 5),
            "vif": vifs.get(term),
        })
    gated = len(sub) >= min_events and firms >= min_firms
    return {
        "model": name,
        "status": "fitted_confirmatory_eligible" if gated else "exploratory_underpowered",
        "n": int(len(sub)), "r2": round(float(fit.rsquared), 4),
        "adj_r2": round(float(fit.rsquared_adj), 4),
        "f_p": round(float(fit.f_pvalue), 4) if fit.f_pvalue is not None else None,
        "coefficients": coefs,
    }


def summarize(results, config):
    base_inference = [r["_inference"] for r in results if r.get("_inference")]
    rbar, rbar_pairs = average_residual_correlation(base_inference)

    def distribution(values, stream=0, scar_values=None):
        values = [float(value) for value in values if value is not None and np.isfinite(value)]
        result = {"n": len(values), "mean": float(np.mean(values)) if values else None,
                  "median": float(np.median(values)) if values else None, "sd": None, "reference_interval": None,
                  "bootstrap_mean_interval": None, "reference_t_p": None, "reference_sign_p": None,
                  "reference_wilcoxon_p": None, "bmp_p": None, "kp_adjusted_p": None,
                  "holm_adjusted_p": None, "wins": sum(v > 0 for v in values)}
        if len(values) > 1:
            result["sd"] = float(np.std(values, ddof=1))
            se = result["sd"] / np.sqrt(len(values))
            half = float(stats.t.ppf(0.975, len(values) - 1) * se)
            result["reference_interval"] = [result["mean"] - half, result["mean"] + half]
            if se > 1e-12:
                t_stat = result["mean"] / se
                result["reference_t_p"] = float(2 * stats.t.sf(abs(t_stat), df=len(values) - 1))
            generator = np.random.default_rng(config["seed"] + stream)
            draw = generator.choice(values, size=(10_000, len(values)), replace=True).mean(axis=1)
            result["bootstrap_mean_interval"] = [float(np.quantile(draw, .025)), float(np.quantile(draw, .975))]
        if scar_values:
            scars = [float(v) for v in scar_values if v is not None and np.isfinite(v)]
            if len(scars) > 2 and np.std(scars, ddof=1) > 1e-12:
                bmp_z = float(np.mean(scars) / (np.std(scars, ddof=1) / np.sqrt(len(scars))))
                result["bmp_p"] = float(2 * stats.t.sf(abs(bmp_z), df=len(scars) - 1))
                # Kolari-Pynnonen (2010): r_bar is the measured mean pairwise correlation of
                # estimation-period residuals on shared calendar dates.
                n_s = len(scars)
                r_kp = min(max(rbar, 0.0), 0.999)  # no KP deflation for non-positive dependence
                kp_z = bmp_z * np.sqrt((1 - r_kp) / (1 + (n_s - 1) * r_kp))
                result["kp_adjusted_p"] = float(2 * stats.t.sf(abs(kp_z), df=n_s - 1))
        n_signed = sum(value != 0 for value in values)
        if n_signed:
            result["reference_sign_p"] = float(stats.binomtest(result["wins"], n_signed).pvalue)
        nonzero = [value for value in values if value != 0]
        if len(nonzero) >= 2:
            try:
                result["reference_wilcoxon_p"] = float(stats.wilcoxon(nonzero, alternative="two-sided").pvalue)
            except ValueError:
                pass
        return result

    windows = {key: distribution([row["windows"][key] for row in results], index,
                               [row.get("scar", {}).get(key) for row in results])
               for index, key in enumerate(config["windows"])}
    win_keys = list(windows.keys())
    holm_p = _holm_adjust([windows[k]["reference_t_p"] for k in win_keys])
    for k, hp in zip(win_keys, holm_p):
        windows[k]["holm_adjusted_p"] = hp

    primary_rows = [row for row in results if row["windows"]["primary"] is not None]
    balanced = [row for row in results if row["windows"]["path"] is not None]
    path = [{"day": offset, **distribution([item["car"] for row in balanced for item in row["path"]
                                           if item["day"] == offset], 100 + offset)}
            for offset in range(config["windows"]["path"][0], config["windows"]["path"][1] + 1)] if balanced else []
    aar_path, caar = [], 0.0
    for offset in range(config["windows"]["path"][0], config["windows"]["path"][1] + 1):
        row = {"day": offset, **distribution([item["ar"] for event in balanced for item in event["path"]
                                               if item["day"] == offset], 200 + offset)}
        caar = caar + row["mean"] if caar is not None and row["mean"] is not None else None
        row["caar_from_daily_means"] = caar
        aar_path.append(row)

    group_rows = {}
    for key in ("category", "sector"):
        group_rows[key] = [{"group": str(group), **distribution(
            [row["windows"]["primary"] for row in primary_rows if row[key] == group], 300 + index)}
            for index, group in enumerate(sorted({r[key] for r in primary_rows}))]

    # Corrado (1989) rank test on primary [-1, +1], multi-day form: the window sum of cross-sectional
    # mean ranks scaled by the time-series SD of mean ranks over the combined estimation+event period.
    pa, pb = config["windows"]["primary"]
    corrado_p = corrado_rank([r["_inference"] for r in primary_rows], pa, pb)["p"]

    robust_windows = config.get("robust_windows", ["primary"])
    peer_inference = [r["_peer_inference"] for r in primary_rows if r.get("_peer_inference")]
    next_inference = [r["_alternate_inference"] for r in primary_rows if r.get("_alternate_inference")]
    robust = {
        "market_model": {k: window_tests([r["_inference"] for r in primary_rows], *config["windows"][k])
                         for k in robust_windows},
        "next_session_mapping": {k: window_tests(next_inference, *config["windows"][k]) for k in robust_windows},
        "sector_peer_model": {k: window_tests(peer_inference, *config["windows"][k]) for k in robust_windows},
        "sector_peer_descriptive": {k: distribution([r["peer_model"]["windows"][k] for r in primary_rows
                                                     if r.get("peer_model")], 700 + i)
                                    for i, k in enumerate(robust_windows)},
        "mean_residual_correlation": rbar, "correlation_pairs": rbar_pairs,
        "power_primary": power(windows["primary"]["sd"], windows["primary"]["n"]),
        "notes": "BMP with full multi-day Patell standardisation; Kolari-Pynnonen with measured mean residual "
                 "correlation; Corrado multi-day rank test; Cowan generalised sign test; date-clustered t (G-1 df) "
                 "and date-clustered sign-flip randomisation. Sector peer model adds an equal-weighted "
                 "leave-one-out NIFTY IT constituent return as a second factor.",
    }

    # Group comparison tests
    concrete = [r["windows"]["primary"] for r in primary_rows if r["category"] >= 4]
    general = [r["windows"]["primary"] for r in primary_rows if r["category"] <= 2]
    it_cars = [r["windows"]["primary"] for r in primary_rows if r["sector"] in IT_SECTORS]
    non_it_cars = [r["windows"]["primary"] for r in primary_rows if r["sector"] not in IT_SECTORS]
    group_tests = [
        _group_test(concrete, general, "Concrete (Cat 4-5) vs General (Cat 1-2)"),
        _group_test(it_cars, non_it_cars, "IT services vs Non-IT sectors"),
    ]

    firms = len({row["ticker"] for row in primary_rows})
    dates = len({row["event_date"] for row in primary_rows})
    alternative = [row for row in primary_rows if row["alternate_primary"] is not None]
    primary_vals = [r["windows"]["primary"] for r in primary_rows]
    winsor_low, winsor_high = (np.quantile(primary_vals, 0.05), np.quantile(primary_vals, 0.95)) if len(primary_vals) >= 4 else (-1, 1)
    winsorized = [float(np.clip(v, winsor_low, winsor_high)) for v in primary_vals]

    sensitivity = {
        "alternate_paired_base": distribution([r["windows"]["primary"] for r in alternative], 400),
        "alternate_paired_next_session": distribution([r["alternate_primary"] for r in alternative], 401),
        "shorter_estimation_120_11": distribution([r.get("alt_est_primary") for r in primary_rows], 406),
        "placebo_t_minus_30": distribution([r.get("placebo_primary") for r in primary_rows], 407),
        "winsorized_5_95": distribution(winsorized, 408),
        "exclude_same_day": distribution([r["windows"]["primary"] for r in primary_rows if r["same_day_count"] == 1], 402),
        "exclude_overlap": distribution([r["windows"]["primary"] for r in primary_rows if not r["overlap"]], 403),
        "exclude_flagged_actions": distribution([r["windows"]["primary"] for r in primary_rows if not r["corporate_flags"]], 404),
        "clean_event": distribution([r["windows"]["primary"] for r in primary_rows if r["clean_event"]], 405),
        "leave_one_company_out": [{"ticker": ticker, **distribution(
            [r["windows"]["primary"] for r in primary_rows if r["ticker"] != ticker], 500 + index)}
            for index, ticker in enumerate(sorted({r["ticker"] for r in primary_rows}))],
    }

    # Nested OLS Regression Specifications (Models 1-6)
    reg_df = pd.DataFrame([{
        "primary_car": r["windows"]["primary"],
        "is_it": 1.0 if r["sector"] in IT_SECTORS else 0.0,
        "beta": r["beta"],
        "volatility": r["stock_volatility"],
        "category": float(r["category"]),
        "dqi": float(r["dqi"]),
        "pii": float(r["pii"]),
        "dqi_x_pii": float(r["dqi"] * r["pii"]) / 100.0,
        "fin_spec": float(r.get("dimensions", {}).get("financial_specificity", 0)),
        "impl_mat": float(r.get("dimensions", {}).get("implementation_maturity", 0)),
    } for r in primary_rows])
    min_ev, min_fm = config["regression_min_events"], config["regression_min_firms"]
    reg_models = []
    if not reg_df.empty:
        reg_models = [
            _fit_ols_spec(reg_df, ["is_it", "beta", "volatility"], "Model 1: Firm & market controls", min_ev, firms, min_fm),
            _fit_ols_spec(reg_df, ["is_it", "beta", "volatility", "category"], "Model 2: + Baseline category", min_ev, firms, min_fm),
            _fit_ols_spec(reg_df, ["is_it", "beta", "volatility", "dqi"], "Model 3: + Composite DQI", min_ev, firms, min_fm),
            _fit_ols_spec(reg_df, ["is_it", "beta", "volatility", "fin_spec", "impl_mat"], "Model 4: + Quality dimensions", min_ev, firms, min_fm),
            _fit_ols_spec(reg_df, ["is_it", "beta", "volatility", "dqi", "pii"], "Model 5: + DQI & PII", min_ev, firms, min_fm),
        ]

    volume = distribution([row["volume_ratio_day_zero"] for row in primary_rows], 600)
    std_volume = distribution([row.get("std_log_volume_day_zero") for row in primary_rows], 602)
    return_volume = distribution([item["relative_volume"] for row in primary_rows for item in row["path"] if item["day"] == 0], 601)
    reg_gated = len(primary_rows) >= min_ev and firms >= min_fm
    return {"market_model": "OLS with intercept", "benchmark": config["benchmark"],
            "return_convention": "unadjusted close-to-close simple price returns, action discontinuities excluded",
            "estimation": config["estimation"], "windows": windows, "path": path, "aar_path": aar_path,
            "groups": group_rows, "group_tests": group_tests, "corrado_primary_p": corrado_p, "robust": robust,
            "sensitivity": sensitivity, "eligible_n": len(primary_rows), "firms": firms,
            "dates": dates, "clean_n": sum(r["clean_event"] for r in primary_rows),
            "estimand": "descriptive average over eligible convenience-sampled events",
            "inference": "t, BMP, Kolari-Pynnonen, Corrado, Holm, sign, Wilcoxon and bootstrap summaries are descriptive reference diagnostics; repeated firms and dates limit interpretation",
            "volume": {"day_zero_ratio": volume, "day_zero_std_log": std_volume, "event_day_relative_volume": return_volume},
            "dependence": {"unique_firms": firms, "unique_event_dates": dates,
                           "shared_date_events": sum(row["same_day_count"] > 1 for row in primary_rows),
                           "same_issuer_overlaps": sum(row["overlap"] for row in primary_rows),
                           "clean_events": sum(row["clean_event"] for row in primary_rows)},
            "regression": {"status": "fitted_confirmatory_eligible" if reg_gated else "exploratory_underpowered",
                           "models": reg_models,
                           "reason": f"Protocol gate: {min_ev} eligible events and {min_fm} firms, then dependence diagnostics."}}
