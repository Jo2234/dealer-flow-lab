"""Eight preregistered tests and their kill tests. Writes results/primary.json."""
import json, sys
import duckdb, numpy as np, pandas as pd, statsmodels.api as sm
from scipy.stats import norm
from prices import DER, RAW, ROOT, yahoo, cboe
from calendar_opex import opex_dates, sessions
from signals import daily, ns, END
from exposures import last_session
RNG = np.random.default_rng(20261224)

def ols(y, X, lags=None, cluster=None):
    d = pd.concat([y.rename("y"), X], axis=1).replace([np.inf, -np.inf], np.nan).dropna()
    m = sm.OLS(d.y, sm.add_constant(d.drop(columns="y")))
    if cluster is not None: f = m.fit(cov_type="cluster", cov_kwds={"groups": cluster.loc[d.index]})
    elif lags: f = m.fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    else: f = m.fit(cov_type="HC1")
    return f

def rec(f, k, scale=1.0):
    b, s = f.params[k] * scale, f.bse[k] * scale
    return dict(est=b, se=s, lo=b - 1.96 * s, hi=b + 1.96 * s, t=b / s, p=float(f.pvalues[k]), n=int(f.nobs))

def cost(x, trips, sign=1):
    """Mean net return per period in bp for a rule; x = per-period returns, trips = round trips per period."""
    out = {}
    for c in (0, 2, 5):
        n = (x - trips * c / 1e4).dropna(); m, s = n.mean() * 1e4, n.std() / np.sqrt(len(n)) * 1e4
        out[f"{c}bp"] = dict(mean=m, lo=m - 1.96 * s, hi=m + 1.96 * s)
    return out

# ---------- weekly calendar tests ----------
def weekly(d, a, b):
    ses = sessions(a, b); op = opex_dates(ses)
    w = d.r.loc[a:b].dropna(); w = w[w.index <= END].groupby(w.index[w.index <= END].to_period("W-SUN")).sum(min_count=1)
    if END.day_of_week < 4 and w.index[-1] == END.to_period("W-SUN"): w = w.iloc[:-1]
    o = op.to_period("W-SUN")
    return w, w.index.isin(o), w.index.isin(o + 1), o

def week_diff(w, hit, base, lags=5):
    k = hit | base
    return ols(w[k], pd.DataFrame({"x": hit[k].astype(float)}, index=w[k].index), lags)

def h12(d, a="2009-01-01", b="2026-12-31"):
    w, o1, o2, wk = weekly(d, a, b); base = ~o1 & ~o2
    r1, r2 = week_diff(w, o1, base), week_diff(w, o2, base)
    # placebo calendars: one random week per month plays OPEX, the next plays the window
    mon = pd.Series(range(len(w)), index=w.index).groupby(w.index.end_time.to_period("M"))
    groups = [g.to_numpy() for _, g in mon]; v = w.to_numpy(); n = len(v); P = []
    for _ in range(5000):
        i = np.array([RNG.choice(g) for g in groups]); A = np.zeros(n, bool); A[i] = True
        B = np.zeros(n, bool); B[(i + 1)[i + 1 < n]] = True; B &= ~A; C = ~A & ~B
        P.append((v[A].mean() - v[C].mean(), v[B].mean() - v[C].mean()))
    P = np.array(P) * 1e4
    H = len(w) // 2
    def half(o): return [rec(week_diff(w.iloc[s], o[s], base[s]), "x", 1e4)["est"] for s in (slice(0, H), slice(H, None))]
    cov = ~((w.index.end_time >= "2020-02-01") & (w.index.start_time < "2020-06-01"))
    out = {}
    for k, r, o, j, sg in (("H1", r1, o1, 0, 1), ("H2", r2, o2, 1, -1)):
        q = rec(r, "x", 1e4)
        out[k] = dict(q, unit="bp/week", mean_hit=w[o].mean() * 1e4, mean_other=w[base].mean() * 1e4,
            kill=dict(placebo_beats=float((sg * P[:, j] < sg * q["est"]).mean()), halves=half(o),
                      ex_covid=rec(week_diff(w[cov], o[cov], base[cov]), "x", 1e4), cost=cost(sg * w[o], 1)),
            weeks=dict(hit=(w[o] * 1e4).round(1).tolist(), other=(w[base] * 1e4).round(1).tolist()))
    return out

# ---------- daily signal tests ----------
def panel(d, y, sig, ctrl, lags, a, b, scale=1e4, extra=()):
    q = d.loc[a:b]
    X = q[[sig, *ctrl, *extra]]
    return rec(ols(y.loc[a:b], X, lags), sig, scale)

PRICE = ("past1", "past5", "past20", "term")
def daily_kills(d, y, sig, gross, ctrl, lags, a, b, scale, others=()):
    ylag = y; L = d.copy(); L[sig] = d[sig].shift(1)
    m = d.loc[a:b]; mid = m.index[len(m) // 2]
    ex = d[~((d.index >= "2020-02-01") & (d.index < "2020-06-01"))]
    price = [p for p in PRICE if not (p == "past1" and "r" in ctrl)]
    k = dict(lag=panel(L, ylag, sig, ctrl, lags, a, b, scale),
             sign_control=panel(d, y, sig, ctrl, lags, a, b, scale, [gross]),
             gross_alone=panel(d, y, gross, ctrl, lags, a, b, scale),
             price_only=panel(d, y, sig, ctrl, lags, a, b, scale, price),
             halves=[panel(d, y, sig, ctrl, lags, a, mid, scale)["est"], panel(d, y, sig, ctrl, lags, mid, b, scale)["est"]],
             ex_covid=panel(ex, y, sig, ctrl, lags, a, b, scale))
    for nm, s in others: k[nm] = panel(d, y, s, ctrl, lags, a, b, scale)
    return k

def h348(d):
    a, b = "2009-01-01", "2025-12-12"
    y5 = d.r.shift(-1).rolling(5).sum().shift(-4); y1 = d.r.shift(-1); yo = d.r_on.shift(-1)
    out = {}
    for k, y, s, g, ctrl, lags in (("H3", y5, "z_vanna_naive", "z_vanna_gross", ["r", "dvix", "lvix"], 10),
                                   ("H4", y1, "z_charm_naive", "z_charm_gross", ["r", "lvix"], 5),
                                   ("H8", yo, "z_charm_naive", "z_charm_gross", ["r", "lvix"], 5)):
        fam = s.split("_")[1]
        q = panel(d, y, s, ctrl, lags, a, b)
        pos = np.sign(d[s].loc[a:b]); x = pos * (y.loc[a:b] if k != "H3" else y1.loc[a:b])
        trips = 1.0 if k == "H8" else (pos.diff().abs() / 2)
        out[k] = dict(q, unit="bp per sd", kill=daily_kills(d, y, s, g, ctrl, lags, a, b, 1e4,
                [("short_all", f"z_{fam}_short_all"), ("long_all", f"z_{fam}_long_all")]) | dict(cost=cost(x, trips)))
    return out

def h5(d, sig="z_gex_sq", a="2018-01-01", b="2026-12-23"):
    d = d.copy(); y = d.lvol.shift(-1)
    d["v1"], d["v5"], d["v22"] = d.lvol, d.lvol.rolling(5).mean(), d.lvol.rolling(22).mean()
    ctrl = ["v1", "v5", "v22", "lvix"]
    q = panel(d, y, sig, ctrl, 5, a, b, 100)
    k = daily_kills(d, y, sig, "z_gex_gross", ctrl, 5, a, b, 100, [("own_spy", "z_gex_naive")])
    # expanding-window forecasts, refit monthly; the target of day t is only known at t+1
    D = pd.concat([y.rename("y"), d[[*ctrl, sig]]], axis=1).dropna(); P = {}
    for nm, cols in (("base", ctrl), ("gex", [*ctrl, sig])):
        pr = pd.Series(index=D.loc[a:b].index, dtype=float)
        for m, g in pr.groupby(pr.index.to_period("M")):
            tr = D[D.index < g.index[0]].iloc[:-1]
            beta = np.linalg.lstsq(np.c_[np.ones(len(tr)), tr[cols]], tr.y, rcond=None)[0]
            pr[g.index] = np.c_[np.ones(len(g)), D.loc[g.index, cols]] @ beta
        P[nm] = pr
    Y = D.y.loc[a:b]; mse = {n: ((Y - p) ** 2).mean() for n, p in P.items()}; v = ((Y - D.y[D.index < a].mean()) ** 2).mean()
    cw = (Y - P["base"]) ** 2 - ((Y - P["gex"]) ** 2 - (P["base"] - P["gex"]) ** 2)
    f = sm.OLS(cw, np.ones(len(cw))).fit(cov_type="HAC", cov_kwds={"maxlags": 5})
    k["oos"] = dict(r2_base=1 - mse["base"] / v, r2_gex=1 - mse["gex"] / v, gain_points=100 * (mse["base"] - mse["gex"]) / v,
                    clark_west_t=float(f.tvalues.iloc[0]))
    return dict(q, unit="% vol per sd", kill=k)

def intraday(d):
    t = pd.read_parquet(DER / "intraday.parquet"); t.index = t.index.as_unit("ns"); t = t[t.ok]
    t["rod"] = d.r_on.reindex(t.index) + np.log(t.p1530 / t.p0930); t["lh"] = np.log(t.p1600 / t.p1530)
    return t

def h6(d, a="2020-06-01", b="2025-12-31"):
    t = intraday(d); g = d.gex_sq_raw.shift(1); g2 = d.gex_sq_raw.shift(2)
    def slope(m, tt=t): return rec(ols(tt.lh[m], tt[["rod"]][m]), "rod")
    per = (t.index >= a) & (t.index <= b); G, G2 = g.reindex(t.index), g2.reindex(t.index)
    q = slope(per & (G < 0)); pos = slope(per & (G >= 0))
    # own SPY series has a different level, so match SqueezeMetrics' share of negative days in this window
    own = d.gex_naive.shift(1).reindex(t.index); cut = own[per].quantile((G[per] < 0).mean())
    X = pd.DataFrame({"rod": t.rod, "neg": (G < 0) * 1.0, "rodneg": t.rod * (G < 0)})[per]
    idx = t.index[per & (G < 0)]; mid = idx[len(idx) // 2]
    bigmove = t.rod.abs() > t.rod[per].abs().quantile(1 - (G[per] < 0).mean())
    vix = d.lvix.shift(1).reindex(t.index); hv = vix > vix[per].quantile(1 - (G[per] < 0).mean())
    pnl = (np.sign(t.rod) * t.lh)[per & (G < 0)]
    return dict(q, unit="slope", kill=dict(positive_gamma=pos, difference=rec(ols(t.lh[per], X), "rodneg"),
        lag=slope(per & (G2 < 0)), own_spy=slope(per & (own < cut)), high_vix_instead=slope(per & hv),
        high_vix_positive_gamma=slope(per & hv & (G >= 0)),
        halves=[slope(per & (G < 0) & (t.index < mid))["est"], slope(per & (G < 0) & (t.index >= mid))["est"]],
        cost=cost(pnl, 1)), points=dict(x=(t.rod[per & (G < 0)] * 1e4).round(1).tolist(), y=(t.lh[per & (G < 0)] * 1e4).round(1).tolist()))

# ---------- pinning ----------
def pin_rows(t, win=0.015):
    s = ns(yahoo(t)); s = s[s.index <= "2025-12-12"]; ses = s.index
    op = opex_dates(sessions("2008-01-01", "2025-12-31")); op = op[(op <= ses[-1])]
    con = duckdb.connect(); con.sql("set threads=4")
    days = pd.DataFrame([(ses[i - j], e, j) for e in op for i in [ses.get_loc(e)] for j in range(10)], columns=["d", "e", "j"])
    days["prev"] = [ses[ses.get_loc(x) - 1] for x in days.d]
    days["S0"], days["S1"] = s.close.reindex(days.prev).to_numpy(), s.close.reindex(days.d).to_numpy()
    con.register("days", days.assign(d=days.d.astype("datetime64[us]"), e=days.e.astype("datetime64[us]"), prev=days.prev.astype("datetime64[us]")))
    # listed expiry was the Saturday after OPEX until 2015; map every listed date to its last session
    ex = con.sql(f"select distinct expiration x from '{RAW}/opt/{t}_options.parquet'").df()
    ex["e"] = last_session(ex.x, sessions("2008-01-01", "2026-12-31")).astype("datetime64[us]"); con.register("ex", ex)
    q = con.sql(f"""select y.d, y.e, y.j, y.S0, y.S1, o.strike k, sum(o.open_interest) oi
      from days y join ex on ex.e = y.e join '{RAW}/opt/{t}_options.parquet' o on o.date = y.d
       and o.expiration = ex.x and abs(o.strike/y.S0-1) <= {win}
      group by all""").df()
    q = q.sort_values(["d", "oi", "k"], ascending=[True, False, True]).drop_duplicates("d")
    sd = np.log(s.close).diff().rolling(20).std()
    for c in ("d", "e"): q[c] = pd.to_datetime(q[c]).dt.as_unit("ns")
    prev = pd.Series(ses[:-1], index=ses[1:]); q["sd"] = sd.reindex(q.d.map(prev)).to_numpy()
    m = np.log(q.S0 / q.k) / q.sd; y1 = np.abs(np.log(q.S1 / q.k)) / q.sd
    q["y"] = y1 - (np.sqrt(2 / np.pi) * np.exp(-m ** 2 / 2) + m * (1 - 2 * norm.cdf(-m)))
    q["exp"] = (q.j == 0) * 1.0; q["tk"] = t
    return q.set_index("d")

def h7():
    q = pd.concat([pin_rows(t) for t in ("SPY", "QQQ", "IWM")]).dropna(subset=["y"])
    def est(z): 
        z = z.reset_index(); c = z.d.astype("int64") // 86400_000_000_000
        return rec(ols(z.y, z[["exp"]], cluster=c), "exp")
    r = est(q); mid = q.index.sort_values()[len(q) // 2]
    piv = q.reset_index().groupby(["e", "j"]).y.mean().unstack(); a = piv.to_numpy(); P = []
    for _ in range(5000):
        j = RNG.integers(0, 10, len(a)); sel = a[np.arange(len(a)), j]; P.append(np.nanmean(sel) - (np.nansum(a) - np.nansum(sel)) / (np.isfinite(a).sum() - np.isfinite(sel).sum()))
    return dict(r, unit="daily sd", kill=dict(placebo_beats=float((np.array(P) > r["est"]).mean()), halves=[est(q[q.index < mid])["est"], est(q[q.index >= mid])["est"]],
        ex_covid=est(q[~((q.index >= "2020-02-01") & (q.index < "2020-06-01"))])), by_ticker={t: est(q[q.tk == t]) for t in ("SPY", "QQQ", "IWM")},
        by_day={int(j): float(v) for j, v in q.groupby("j").y.mean().items()}), q

CLAIM = {"H1": (1, 25), "H2": (-1, 25), "H3": (1, 10), "H4": (1, 3), "H5": (-1, 5), "H6": (1, .0663), "H7": (-1, .10), "H8": (1, 2)}

def holm(ps):
    ks = sorted(ps, key=ps.get); out, m = {}, 0
    for i, k in enumerate(ks): m = max(m, min(1, ps[k] * (len(ks) - i))); out[k] = m
    return out

def main():
    d = daily(); R = {}
    R |= h12(d); R |= h348(d); R["H5"] = h5(d); R["H6"] = h6(d)
    R["H7"], pins = h7(); pins.to_parquet(DER / "pins.parquet")
    H = holm({k: v["p"] for k, v in R.items()})
    for k in sorted(R):
        v = R[k]; sg, sz = CLAIM[k]; v.update(holm=H[k], claim_sign=sg, sesoi=sz)
        far = v["hi"] if sg > 0 else -v["lo"]
        v["stage1"] = ("passes Holm" if v["est"] * sg > 0 else "reversed") if H[k] < .05 else ("ruled out at size that matters" if far < sz else "inconclusive")
    json.dump({k: R[k] for k in sorted(R)}, open(ROOT / "results/primary.json", "w"), indent=1, default=float)
    return R

if __name__ == "__main__":
    R = main()
    for k in sorted(R):
        v = R[k]; print(f"{k} {v['est']:8.3f} [{v['lo']:8.3f},{v['hi']:8.3f}] t={v['t']:6.2f} p={v['p']:.4f} holm={v['holm']:.3f} n={v['n']} {v['unit']:12s} {v['stage1']}")
