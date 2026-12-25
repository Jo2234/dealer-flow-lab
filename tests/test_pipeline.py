import numpy as np, pandas as pd, pytest
from calendar_opex import opex_dates, sessions
from exposures import last_session, side_exposures
from tests_primary import holm, ols, rec
from signals import expanding_z, daily
from prices import RAW

raw = pytest.mark.skipif(not (RAW / "opt/SPY_options.parquet").exists(), reason="raw data not downloaded")

def test_opex_good_friday_moves_to_thursday():
    o = opex_dates(sessions("2019-01-01", "2025-12-31"))
    assert pd.Timestamp("2019-04-18") in o and pd.Timestamp("2025-04-17") in o and pd.Timestamp("2024-06-21") in o
    assert len(o) == 84

def test_saturday_expiry_dies_on_friday():
    ses = sessions("2012-01-01", "2012-12-31")
    e = pd.Series(pd.to_datetime(["2012-06-16", "2012-06-22"])).dt.as_unit("ns")
    assert list(last_session(e, ses)) == [pd.Timestamp("2012-06-15"), pd.Timestamp("2012-06-22")]

def test_charm_of_expiring_option_lands_on_intrinsic():
    one = lambda x: np.array([x], float)
    _, _, ch, de = side_exposures(one(100), one(95), one(1/365), one(.2), np.array([False]), one(100), one(1/365))
    assert ch[0] == pytest.approx(-de[0])      # OTM put delta goes to exactly zero

def test_holm_matches_hand_calc():
    assert holm({"a": .01, "b": .04, "c": .03}) == pytest.approx({"a": .03, "c": .06, "b": .06})

def test_expanding_z_has_no_future():
    x = pd.Series(np.random.default_rng(0).normal(size=600)); y = x.copy(); y[500:] = 99
    pd.testing.assert_series_equal(expanding_z(x)[:500], expanding_z(y)[:500])

def test_hac_size_under_null_with_overlap():
    r = np.random.default_rng(1); hits = 0
    for _ in range(200):
        e = pd.Series(r.normal(size=1500)); s = pd.Series(r.normal(size=1500))
        hits += rec(ols(e.rolling(5).sum().shift(-5), pd.DataFrame({"s": s}), 10), "s")["p"] < .05
    assert hits / 200 < .11

@raw
def test_signals_do_not_change_when_the_future_is_deleted(monkeypatch):
    import signals
    full = daily(); cut = pd.Timestamp("2019-06-28")
    y0, c0, g0 = signals.yahoo, signals.cboe, signals.gex
    monkeypatch.setattr(signals, "yahoo", lambda s: y0(s)[:cut]); monkeypatch.setattr(signals, "cboe", lambda s: c0(s)[:cut]); monkeypatch.setattr(signals, "gex", lambda: g0()[:cut])
    part = daily(); cols = [c for c in full if c.startswith("z_")]
    a, b = full.loc[:cut, cols], part.loc[:cut, cols]
    assert len(cols) >= 12 and b.notna().sum().min() > 1000
    # adjusted close/ADV do not enter with future info
    pd.testing.assert_frame_equal(a, b, rtol=1e-9)

def test_two_implementations_agree():
    import json
    from prices import ROOT
    for k, v in json.load(open(ROOT / "results/independent.json")).items():
        a = v["first"]
        assert a["lo"] < v["est"] < a["hi"] and v["lo"] < a["est"] < v["hi"], k   # each inside the other's interval
        assert (a["lo"] * a["hi"] > 0) == (v["lo"] * v["hi"] > 0), k                # same conclusion about zero

def test_verdict_rules():
    from verdicts import decide
    v = dict(claim_sign=1, sesoi=3, kill={}, holm=.5, p=.2, est=.4, lo=-2, hi=2.7)
    assert decide("x", v)[0].startswith("Ruled out")
    assert decide("x", {**v, "hi": 3.1})[0] == "Inconclusive"
    assert decide("x", {**v, "holm": .01, "est": -4})[0] == "Reversed"
    bad = {"halves": [1, 2], "lag": dict(est=1, p=.3)}
    assert decide("x", {**v, "holm": .01, "est": 4, "kill": bad})[0] == "Detected, not attributable"

def test_nothing_published_carries_a_return_series():
    import json
    from prices import ROOT
    def longest(o): return max([len(o) if isinstance(o, list) else 0, *map(longest, o.values() if isinstance(o, dict) else o)]) if isinstance(o, (dict, list)) else 0
    page = (ROOT / "site/index.html").read_text(); data = json.JSONDecoder().raw_decode(page, page.index("const D=") + 8)[0]
    assert longest(data) <= 10
    for f in (ROOT / "results").glob("*.json"): assert longest(json.load(open(f))) <= 10, f.name
