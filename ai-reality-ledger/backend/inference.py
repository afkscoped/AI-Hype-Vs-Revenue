"""Event-study test statistics that go beyond the independence-reference t interval.

Implemented (all two-sided, for one CAR window [a, b]):
- Patell-standardised CARs with the market-model prediction-error correction.
- BMP: Boehmer, Musumeci and Poulsen (1991) cross-sectional test of standardised CARs.
- Adjusted BMP: Kolari and Pynnoenen (2010) correction for the average pairwise
  correlation of estimation-period abnormal returns.
- Rank test: Corrado (1989), multi-day form (Campbell and Wasley 1993).
- Generalised sign test: Cowan (1992), using the estimation-period share of positive ARs.
- Date-clustered standard error of the mean CAR and a date-clustered sign-flip
  randomisation test.
- Power: minimum detectable mean CAR at the current N and the N required for chosen effects.
"""
from collections import defaultdict
from itertools import combinations

import numpy as np
from scipy import stats

SEED = 271828


def _p(z, df=None):
    if z is None or not np.isfinite(z):
        return None
    return float(2 * (stats.t.sf(abs(z), df) if df else stats.norm.sf(abs(z))))


def standardized_car(event, a, b):
    """Patell SCAR with the out-of-sample prediction-error correction for an OLS market model.

    Uses the first regressor (the market) for the correction; with a second factor the
    correction is approximate, which is standard practice in applied work."""
    est = event["estimation"]
    rm_est = np.asarray(est["rm"], dtype=float)
    sigma, T = event["sigma"], len(rm_est)
    window = [row for row in event["series"] if a <= row["offset"] <= b]
    if len(window) != b - a + 1 or any(row["ar"] is None for row in window):
        return None
    L = len(window)
    rm_win = np.array([row["rm"] for row in window], dtype=float)
    centred = rm_est - rm_est.mean()
    sxx = float(np.sum(centred ** 2))
    variance = sigma ** 2 * (L + L ** 2 / T + (np.sum(rm_win - rm_est.mean())) ** 2 / sxx)
    car = sum(row["ar"] for row in window)
    return float(car / np.sqrt(variance))


def average_residual_correlation(events, minimum_overlap=30):
    """Mean pairwise correlation of estimation-period residuals on shared calendar dates.

    Pairs of events from the same firm are skipped: their estimation windows hold the same stock's
    residuals, so they correlate almost perfectly by construction even when the event windows fall on
    different dates, which would overstate cross-sectional dependence.
    """
    series = [(e.get("firm"), dict(zip(e["estimation"]["dates"], e["estimation"]["residuals"]))) for e in events]
    values = []
    for (left_firm, left), (right_firm, right) in combinations(series, 2):
        if left_firm is not None and left_firm == right_firm:
            continue
        shared = sorted(set(left) & set(right))
        if len(shared) >= minimum_overlap:
            x = np.array([left[d] for d in shared])
            y = np.array([right[d] for d in shared])
            if x.std() > 0 and y.std() > 0:
                values.append(float(np.corrcoef(x, y)[0, 1]))
    return (float(np.mean(values)) if values else 0.0), len(values)


def bmp(events, a, b):
    scars = np.array([s for s in (standardized_car(e, a, b) for e in events) if s is not None])
    n = len(scars)
    if n < 3:
        return {"n": n, "t": None, "p": None}
    t = float(scars.mean() / (scars.std(ddof=1) / np.sqrt(n)))
    rbar, pairs = average_residual_correlation(events)
    # Kolari-Pynnonen deflates t only for positive dependence; r <= 0 leaves the BMP statistic unchanged.
    r = min(max(rbar, 0.0), 0.999)
    adjusted = t * np.sqrt((1 - r) / (1 + (n - 1) * r))
    return {"n": n, "mean_scar": float(scars.mean()), "t": t, "p": _p(t, n - 1),
            "mean_residual_correlation": rbar, "correlation_pairs": pairs,
            "adjusted_t": None if adjusted is None else float(adjusted),
            "adjusted_p": _p(adjusted, n - 1) if adjusted is not None else None}


def corrado_rank(events, a, b):
    """Multi-day Corrado rank test over the combined estimation and event period."""
    by_offset = defaultdict(list)
    for e in events:
        rows = [r for r in e["series"] if r["ar"] is not None]
        if not any(a <= r["offset"] <= b for r in rows):
            continue
        ranks = stats.rankdata([r["ar"] for r in rows])
        for row, rank in zip(rows, ranks):
            by_offset[row["offset"]].append(rank / (len(rows) + 1) - 0.5)
    if not by_offset:
        return {"t": None, "p": None}
    mean_u = {offset: float(np.mean(v)) for offset, v in by_offset.items()}
    s = np.sqrt(np.mean([u ** 2 for u in mean_u.values()]))
    window = [mean_u[o] for o in range(a, b + 1) if o in mean_u]
    if not window or s == 0:
        return {"t": None, "p": None}
    t = float(np.sum(window) / (np.sqrt(len(window)) * s))
    return {"t": t, "p": _p(t)}


def generalized_sign(events, a, b):
    """Cowan (1992) generalised sign test against the estimation-period positive share."""
    cars, base = [], []
    for e in events:
        window = [r["ar"] for r in e["series"] if a <= r["offset"] <= b]
        if len(window) == b - a + 1 and all(v is not None for v in window):
            cars.append(sum(window))
            residuals = np.asarray(e["estimation"]["residuals"])
            base.append(float(np.mean(residuals > 0)))
    n = len(cars)
    if n < 3:
        return {"n": n, "z": None, "p": None}
    p_hat = float(np.mean(base))
    wins = sum(c > 0 for c in cars)
    z = (wins - n * p_hat) / np.sqrt(n * p_hat * (1 - p_hat))
    return {"n": n, "positive": int(wins), "expected_share": p_hat, "z": float(z), "p": _p(z)}


def clustered(values, clusters, draws=20000, seed=SEED):
    """Date-clustered SE of the mean and a cluster sign-flip randomisation p-value."""
    x = np.asarray(values, dtype=float)
    n = len(x)
    if n < 3:
        return {"n": n, "se": None, "t": None, "p": None, "randomization_p": None}
    groups = sorted(set(clusters))
    g = len(groups)
    resid = x - x.mean()
    sums = np.array([resid[[c == k for c in clusters]].sum() for k in groups])
    se = float(np.sqrt((g / (g - 1)) * np.sum(sums ** 2)) / n)
    t = float(x.mean() / se) if se > 0 else None
    totals = np.array([x[[c == k for c in clusters]].sum() for k in groups])
    rng = np.random.default_rng(seed)
    flips = rng.choice([-1.0, 1.0], size=(draws, g))
    null = np.abs(flips @ totals) / n
    randomization = float((np.sum(null >= abs(x.mean()) - 1e-15) + 1) / (draws + 1))
    return {"n": n, "clusters": g, "se": se, "t": t, "p": _p(t, g - 1) if t is not None else None,
            "randomization_p": randomization}


def power(sd, n, alpha=0.05, target=0.8, effects=(0.0025, 0.005, 0.01, 0.02)):
    """Normal-approximation power for a one-sample two-sided test of mean CAR."""
    if sd is None or n is None or n < 2:
        return None
    za, zb = stats.norm.isf(alpha / 2), stats.norm.isf(1 - target)
    return {"sd": sd, "n": n, "alpha": alpha, "power": target,
            "minimum_detectable_mean_car": float((za + zb) * sd / np.sqrt(n)),
            "required_n": {f"{e:.4f}": int(np.ceil(((za + zb) * sd / e) ** 2)) for e in effects}}


def window_tests(events, a, b):
    complete = [e for e in events if standardized_car(e, a, b) is not None]
    cars = [sum(r["ar"] for r in e["series"] if a <= r["offset"] <= b) for e in complete]
    return {"window": [a, b], "n": len(complete),
            "bmp": bmp(complete, a, b), "corrado_rank": corrado_rank(complete, a, b),
            "generalized_sign": generalized_sign(complete, a, b),
            "date_clustered": clustered(cars, [e["event_date"] for e in complete])}
