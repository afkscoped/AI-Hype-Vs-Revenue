import numpy as np
import pytest

from backend.finance import market_model
from backend.inference import (average_residual_correlation, bmp, clustered, corrado_rank, generalized_sign,
                               power, standardized_car, window_tests)
from backend.pipeline import market_fingerprint


def synthetic_events(n=40, shift=0.0, seed=1, common=0.0):
    rng = np.random.default_rng(seed)
    shared = rng.normal(0, 0.01, 200)
    events = []
    for i in range(n):
        rm = rng.normal(0, 0.01, 141)
        ar = rng.normal(0, 0.015, 141) + common * shared[:141]
        ar[121:124] += shift / 3  # offsets -1..+1 when estimation starts at -121
        offsets = list(range(-121, 20))
        dates = [f"d{j:03d}" for j in range(141)]
        est = slice(0, 110)
        events.append({"event_date": f"e{i % 15}", "sigma": float(np.std(ar[est], ddof=2)),
                       "series": [{"offset": o, "date": d, "ar": float(a), "rm": float(m)}
                                  for o, d, a, m in zip(offsets, dates, ar, rm)],
                       "estimation": {"dates": dates[est], "residuals": ar[est].tolist(), "rm": rm[est].tolist()}})
    return events


def test_null_tests_do_not_reject_and_large_effect_does():
    null = window_tests(synthetic_events(shift=0.0), -1, 1)
    assert null["bmp"]["p"] > 0.01 and null["corrado_rank"]["p"] > 0.01
    effect = window_tests(synthetic_events(shift=0.03), -1, 1)
    assert effect["bmp"]["p"] < 0.001
    assert effect["corrado_rank"]["p"] < 0.001
    assert effect["generalized_sign"]["p"] < 0.001
    assert effect["date_clustered"]["p"] < 0.001


def test_standardized_car_matches_hand_calculation():
    event = synthetic_events(n=1)[0]
    window = [r for r in event["series"] if -1 <= r["offset"] <= 1]
    rm = np.array(event["estimation"]["rm"])
    rw = np.array([r["rm"] for r in window])
    var = event["sigma"] ** 2 * (3 + 9 / len(rm) + (np.sum(rw - rm.mean())) ** 2 / np.sum((rm - rm.mean()) ** 2))
    assert standardized_car(event, -1, 1) == pytest.approx(sum(r["ar"] for r in window) / np.sqrt(var))


def test_kolari_pynnonen_adjustment_shrinks_t_under_correlation():
    events = synthetic_events(shift=0.02, common=2.0)
    rbar, pairs = average_residual_correlation(events)
    assert rbar > 0.2 and pairs > 0
    result = bmp(events, -1, 1)
    assert abs(result["adjusted_t"]) < abs(result["t"])


def test_clustered_and_power():
    values = [0.01, 0.01, -0.02, 0.03, 0.0, 0.015]
    result = clustered(values, ["a", "a", "b", "c", "d", "d"], draws=2000)
    assert result["clusters"] == 4 and result["se"] > 0 and 0 < result["randomization_p"] <= 1
    p = power(0.025811562, 22)
    assert p["minimum_detectable_mean_car"] == pytest.approx(0.0154, abs=0.0002)
    assert p["required_n"]["0.0050"] == 210


def test_two_factor_model_recovers_coefficients():
    rng = np.random.default_rng(0)
    market, peer = rng.normal(0, .01, 150), rng.normal(0, .01, 150)
    stock = .0001 + .8 * market + .5 * peer
    fit = market_model(stock, market, 100, peer)
    assert fit["beta"] == pytest.approx(.8) and fit["beta_peer"] == pytest.approx(.5)


def test_market_fingerprint_ignores_rows_after_as_of(tmp_path):
    first, second = tmp_path / "A.ohlcv.json", tmp_path / "B.ohlcv.json"
    row = {"date": "2024-01-02", "close": 10, "prev_close": 9, "volume": 5, "trades": 1}
    first.write_text('{"data":[%s]}' % str(row).replace("'", '"'), encoding="utf-8")
    later = dict(row, date="2027-01-01")
    second.write_text('{"data":[%s,%s]}' % (str(later).replace("'", '"'), str(dict(row, trades=7)).replace("'", '"')),
                      encoding="utf-8")
    assert market_fingerprint(first, "2026-11-29") == market_fingerprint(second, "2026-11-29")


def test_same_firm_pairs_do_not_inflate_residual_correlation():
    from backend.inference import average_residual_correlation
    rng = np.random.default_rng(7)
    dates = [f"d{i:03d}" for i in range(60)]
    common, own = rng.normal(size=60), rng.normal(size=60)
    event = lambda firm, resid: {"firm": firm, "estimation": {"dates": dates, "residuals": list(resid)}}
    same = [event("A", own), event("A", own + 1e-3 * rng.normal(size=60))]
    assert average_residual_correlation(same) == (0.0, 0)
    mixed = same + [event("B", common)]
    rbar, pairs = average_residual_correlation(mixed)
    assert pairs == 2 and abs(rbar) < 0.5
