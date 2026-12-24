"""Extra H5 attacks (DEVIATIONS.md item 3) and preregistered secondary tests. Writes results/extra.json."""
import json
import numpy as np, pandas as pd
from prices import DER, RAW, ROOT, cboe
from signals import daily, expanding_z, ns
from tests_primary import ols, rec, panel, h12, h348, h6, weekly, week_diff
from calendar_opex import opex_dates, sessions
RNG = np.random.default_rng(7)

def attacks(d):
    d = d.copy(); y = d.lvol.shift(-1)
    d["v1"], d["v5"], d["v22"] = d.lvol, d.lvol.rolling(5).mean(), d.lvol.rolling(22).mean()
    base = ["v1", "v5", "v22", "lvix"]
    g = ns(pd.read_parquet(DER / "ghost.parquet")).reindex(d.index)
    d["z_ghost"] = expanding_z(g.ghost / d.adv)
    d["ladv"], d["lvol$"] = np.log(d.adv), np.log(d.adv / d.adv.rolling(20).mean())
    d["neg"] = d.r.clip(upper=0)
    for v in ("VVIX", "SKEW"): d[v] = np.log(ns(cboe(v)).reindex(d.index))
    d["l9"] = np.log(d.VIX9D)
    a1 = ["ladv", "r", "neg", "VVIX", "SKEW", "l9"]; price = ["past5", "past20", "term"]
    a, b, b2 = "2018-01-01", "2026-12-23", "2025-12-12"
    P = lambda s, ex=(), e=b: panel(d, y, s, base, 5, a, e, 100, ex)
    return dict(
        baseline_sq=P("z_gex_sq"), baseline_own=P("z_gex_naive"),
        A1_sq=P("z_gex_sq", a1), A1_own=P("z_gex_naive", a1), A1_price_sq=P("z_gex_sq", a1 + price), A1_price_own=P("z_gex_naive", a1 + price),
        A2_ghost=P("z_ghost"),
        A3_sq_given_ghost=P("z_gex_sq", ["z_ghost"], b2), A3_ghost_given_sq=P("z_ghost", ["z_gex_sq"], b2),
        A3_own_given_ghost=P("z_gex_naive", ["z_ghost"], b2), A3_ghost_given_own=P("z_ghost", ["z_gex_naive"], b2),
        A3_all_sq=P("z_gex_sq", ["z_ghost"] + a1 + price, b2),
        corr=d.loc[a:b2, ["z_gex_sq", "z_gex_naive", "z_ghost"]].corr("spearman").round(3).to_dict())

def bins(d):
    """For the write-up: next-day vol by GEX quintile, raw and after removing what vol history and VIX explain."""
    d = d.copy(); y = d.lvol.shift(-1); d["v5"], d["v22"] = d.lvol.rolling(5).mean(), d.lvol.rolling(22).mean()
    q = pd.concat([y.rename("y"), d[["lvol", "v5", "v22", "lvix", "z_gex_sq", "gex_sq_raw"]]], axis=1).loc["2018":].dropna()
    f = ols(q.y, q[["lvol", "v5", "v22", "lvix"]]); q["res"] = q.y - f.fittedvalues
    fx = ols(q.z_gex_sq, q[["lvol", "v5", "v22", "lvix"]]); q["zres"] = q.z_gex_sq - fx.fittedvalues
    k = pd.qcut(q.z_gex_sq, 5, labels=False); kr = pd.qcut(q.zres, 5, labels=False)
    ann = lambda s: float(np.exp(s.mean()) * np.sqrt(252) * 100)
    return dict(raw=[ann(q.y[k == i]) for i in range(5)], vix=[float(np.exp(q.lvix[k == i].mean())) for i in range(5)],
                resid=[float(100 * np.expm1(q.res[kr == i].mean())) for i in range(5)])

def white_paper(d):
    """SqueezeMetrics 2017 said next-day SPX sd is 0.55% in the top GEX quartile, 0.85% in the second. Before and after."""
    r = np.log(d.spot).diff().shift(-1) * 100; o = {}
    for lab, s in {"2011-2017": slice("2011-05", "2017-12"), "2018-2026": slice("2018", "2026")}.items():
        g = d.gex_sq_raw.loc[s].dropna(); k = pd.qcut(g, 4, labels=False); o[lab] = [float(r.reindex(g.index)[k == i].std()) for i in (3, 2, 1, 0)]
    return o

def s1(d):
    a, b = "2020-01-01", "2025-12-12"; y5 = d.r.shift(-1).rolling(5).sum().shift(-4)
    w = h12(d, "2020-01-01", "2026-12-31")
    keep = ("est", "lo", "hi", "t", "p", "n")
    return dict(H1={k: w["H1"][k] for k in keep}, H2={k: w["H2"][k] for k in keep},
        H3=panel(d, y5, "z_vanna_naive", ["r", "dvix", "lvix"], 10, a, b), H4=panel(d, d.r.shift(-1), "z_charm_naive", ["r", "lvix"], 5, a, b),
        H8=panel(d, d.r_on.shift(-1), "z_charm_naive", ["r", "lvix"], 5, a, b))

def s2():
    s = ns(cboe("SPX")); d = pd.DataFrame({"r": np.log(s).diff()}); o = {}
    for lab, a, b in (("1983-2008", "1983-01-01", "2008-12-31"), ("2009-2026", "2009-01-01", "2026-12-31")):
        w, o1, o2, _ = weekly(d, a, b); base = ~o1 & ~o2
        o[lab] = dict(H1=rec(week_diff(w, o1, base), "x", 1e4), H2=rec(week_diff(w, o2, base), "x", 1e4))
    return o

def s3(d):
    w, o1, _, _ = weekly(d, "2009-01-01", "2025-12-12")
    prev = d[["charm_naive", "gamma_p", "adv"]].copy(); prev["put"] = prev.gamma_p / prev.adv
    last = prev.groupby(prev.index.to_period("W-SUN")).last().shift(1).reindex(w.index)[o1]
    z = (last - last.mean()) / last.std(); return {c: rec(ols(w[o1], z[[c]], 1), c, 1e4) for c in ("charm_naive", "put")}

def s5(d):
    c = pd.read_csv(RAW / "cftc/tff_sp500.csv"); c["d"] = pd.to_datetime(c.report_date_as_yyyy_mm_dd).dt.as_unit("ns")
    c["net"] = c.dealer_positions_long_all - c.dealer_positions_short_all
    p = c.pivot_table(index="d", columns="cftc_contract_market_code", values="net")
    net = p["13874A"] + 5 * p["138741"].fillna(0); out = {}
    x = d.reindex(net.index); r = np.log(d.spot).reindex(net.index).diff()
    for nm, (a, b) in dict(naive=(1, -1), short_all=(-1, -1), long_all=(1, 1)).items():
        need = -(a * x.delta_c + b * x.delta_p) / (50 * x.spot * 10)
        q = pd.DataFrame({"need": need.diff(), "r": r}); q = (q - q.mean()) / q.std(); dy = net.diff()
        dy = dy[dy.index >= "2008-01-08"]; dy = (dy - dy.mean()) / dy.std(); q = q.reindex(dy.index)
        # diff only across consecutive weeks
        ok = pd.Series(dy.index, index=dy.index).diff().dt.days.between(6, 8); dy, q = dy[ok], q[ok]
        out[nm] = dict(alone=rec(ols(dy, q[["need"]], 4), "need"), with_return=rec(ols(dy, q, 4), "need"))
    return out

def s6(d):
    q = pd.concat([d.r, d.dvix, ((d.vanna_c - d.vanna_p) / d.adv).shift(1).rename("ex")], axis=1).loc["2009":"2025-12-12"].dropna()
    r2 = lambda ex: float(np.corrcoef(q.r, -ex * q.dvix)[0, 1] ** 2)
    sh = [r2(RNG.permutation(q.ex.to_numpy())) for _ in range(1000)]
    return dict(real=r2(q.ex.to_numpy()), shuffled_mean=float(np.mean(sh)), shuffled_lo=float(np.quantile(sh, .025)), shuffled_hi=float(np.quantile(sh, .975)),
                vix_only=float(q.r.corr(q.dvix) ** 2))

if __name__ == "__main__":
    d = daily(); full = h6(d, "2011-05-01", "2025-12-31")
    R = dict(attacks=attacks(d), bins=bins(d), white_paper=white_paper(d), S1=s1(d), S2=s2(), S3=s3(d),
             S4=dict(neg={k: v for k, v in full.items() if k not in ("kill", "points")}, pos=full["kill"]["positive_gamma"], diff=full["kill"]["difference"], own=full["kill"]["own_spy"], in_paper=h6(d, "2011-05-01", "2020-05-31")["est"]), S5=s5(d), S6=s6(d))
    json.dump(R, open(ROOT / "results/extra.json", "w"), indent=1, default=float)
    def show(k, v, ind=0):
        if isinstance(v, dict) and "est" in v: print(" " * ind + f"{k:22s} {v['est']:8.3f} [{v['lo']:.3f},{v['hi']:.3f}] t={v['t']:.2f} n={v['n']}")
        elif isinstance(v, dict): print(" " * ind + k); [show(a, b, ind + 2) for a, b in v.items()]
        else: print(" " * ind + k, v)
    show("extra", R)
