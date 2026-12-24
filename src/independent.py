"""Second implementation of H1, H4, H5, H6, H7 from PREREGISTRATION.md.

Deliberately imports nothing from the first one and changes every ingredient it can:
  prices   dataset's own SPY file / ^SP500TR / ^GSPC  (first: Yahoo SPY)
  gamma    vendor's published gamma column            (first: own Black-Scholes)
  charm    invert the vendor's delta to moneyness, shorten time, re-price (first: own formula from spot)
  joins    SQL, not pandas
  errors   circular block bootstrap                   (first: Newey-West / clustered)
"""
import datetime as dt, io, json, math, zipfile
from pathlib import Path
import duckdb, numpy as np
ROOT = Path(__file__).resolve().parents[1]; R = ROOT / "data/raw"
rng = np.random.default_rng(99); con = duckdb.connect(); con.sql("set threads=4")
U = np.datetime64

def boot(y, X, k, block, reps=4000):
    """OLS coefficient k with a circular block bootstrap interval (percentile-t is not needed at these n)."""
    X = np.c_[np.ones(len(y)), X]; n, p = X.shape; ok = np.isfinite(y) & np.isfinite(X).all(1); y, X = y[ok], X[ok]; n = len(y)
    b = np.linalg.solve(X.T @ X, X.T @ y)
    xx = np.einsum("ni,nj->nij", X, X).reshape(n, -1); xy = X * y[:, None]
    def ring(a): c = np.vstack([np.zeros(a.shape[1]), np.cumsum(np.vstack([a, a[:block]]), 0)]); return c[block:block + n] - c[:n]
    A, B = ring(xx), ring(xy); m = math.ceil(n / block); out = np.empty(reps)
    for i in range(reps):
        s = rng.integers(0, n, m); out[i] = np.linalg.solve(A[s].sum(0).reshape(p, p), B[s].sum(0))[k + 1]
    lo, hi = np.quantile(out, [.025, .975]); se = out.std()
    return dict(est=b[k + 1], lo=lo, hi=hi, se=se, p=math.erfc(abs(b[k + 1] / se) / math.sqrt(2)), n=n)

def yh(sym, *f):
    j = json.load(open(R / f"yahoo/{sym}.json"))["chart"]["result"][0]; q = j["indicators"]["quote"][0]
    d = np.array([U(dt.datetime.fromtimestamp(t + j["meta"]["gmtoffset"], dt.UTC).date()) for t in j["timestamp"]])
    v = np.array([[np.nan if x is None else x for x in q[c]] for c in f], float).T
    ok = np.isfinite(v).all(1) & (d <= U("2026-12-23")); d, v = d[ok], v[ok]; d, i = np.unique(d, return_index=True); return d, v[i]

def third_friday(y, m):
    first = dt.date(y, m, 1); return first + dt.timedelta((4 - first.weekday()) % 7 + 14)

def lookup(d, v, q, back=0):
    """value on exactly the dates q, or `back` rows earlier; nan if q not present"""
    i = np.searchsorted(d, q); i2 = np.clip(i, 0, len(d) - 1); ok = d[i2] == q; j = i2 - back
    return np.where(ok & (j >= 0), v[np.clip(j, 0, None)], np.nan)

def run_z(x, n=252):
    o = np.full(len(x), np.nan); c = s = s2 = 0.0
    for i, v in enumerate(x):
        if c >= n:
            mu = s / c; o[i] = (v - mu) / math.sqrt((s2 - c * mu * mu) / (c - 1))
        if math.isfinite(v): c += 1; s += v; s2 += v * v
    return o

def vix(): 
    a = np.genfromtxt(R / "cboe/VIX.csv", delimiter=",", skip_header=1, dtype=str)
    return np.array([U(f"{x[6:]}-{x[:2]}-{x[3:5]}") for x in a[:, 0]]), a[:, 4].astype(float)

def h1():
    d, v = yh("SP500TR", "close"); p = v[:, 0]; wk = (d.astype("datetime64[D]").astype(int) + 3) // 7   # Monday-based week number
    last = np.r_[wk[1:] != wk[:-1], False]        # drops the unfinished final week
    dw, pw, ww = d[last], p[last], wk[last]; r = np.diff(np.log(pw)); dw, ww = dw[1:], ww[1:]
    op = {(int(U(third_friday(y, m)).astype("datetime64[D]").astype(int)) + 3) // 7 for y in range(2008, 2027) for m in range(1, 13)}
    o1 = np.array([w in op for w in ww]); o2 = np.array([w - 1 in op for w in ww]); s = (dw >= U("2009-01-01"))
    k = s & (o1 | ~o2); return boot(r[k] * 1e4, o1[k].astype(float)[:, None], 0, 8)

def chain():
    """Vendor greeks. Charm = delta next session minus delta now, by re-pricing around the vendor's own delta:
    invert vendor delta to d1, then shrink time. Avoids using spot, rates or my d1 formula."""
    f = R / "opt/SPY_options.parquet"; und = R / "opt/SPY_underlying.parquet"
    con.sql(f"""create or replace table px as select cast(date as date) d, close, adjusted_close adj, volume from '{und}' where cast(date as date)>='2007-06-01'""")
    con.sql("create or replace table nx as select d, lead(d) over(order by d) n from px")
    out = []
    from scipy.special import ndtri, ndtr
    ses = con.sql("select d from px order by d").fetchnumpy()["d"].astype("datetime64[D]")
    for y in range(2008, 2026):
        q = con.sql(f"""select cast(o.date as date) d, cast(o.expiration as date) e, o.strike k, o.type='call' c, o.implied_volatility v, o.delta dl, o.gamma g, o.open_interest oi, px.close s, nx.n
          from '{f}' o join px on px.d=cast(o.date as date) join nx on nx.d=px.d where year(o.date)={y} and nx.n is not null and o.open_interest>0 and o.implied_volatility between 0.01 and 3""").fetchnumpy()
        d, e, n = (q[c].astype("datetime64[D]") for c in ("d", "e", "n"))
        i = np.searchsorted(ses, e, side="right") - 1; e = np.where(e <= ses[-1], ses[np.clip(i, 0, None)], e)
        T, dtm = (e - d).astype(int) / 365, (n - d).astype(int) / 365; k = T > 0
        c, dl, v, s, K, oi, g = (np.ma.filled(q[x], np.nan)[k] for x in ("c", "dl", "v", "s", "k", "oi", "g")); T, dtm, d = T[k], dtm[k], d[k]; c = c.astype(bool)
        N = np.clip(np.where(c, dl, dl + 1), 1e-6, 1 - 1e-6); d1 = ndtri(N); sq = v * np.sqrt(T); lm = d1 * sq - sq * sq / 2   # vendor-implied log-moneyness
        T1 = T - dtm; live = T1 > 1e-6; N1 = np.where(lm > 0, 1.0, 0.0); s1 = v[live] * np.sqrt(T1[live]); N1[live] = ndtr((lm[live] + s1 * s1 / 2) / s1)
        w = oi * 100 * s; sign = np.where(c, 1, -1); u, j = np.unique(d, return_inverse=True)
        out.append(np.c_[u.astype(int), np.bincount(j, -sign * (N1 - N) * w), np.bincount(j, sign * g * s * .01 * w)])
    return np.vstack(out)

def h45(ch):
    p = con.sql("select d, close, adj, volume from px order by d").fetchnumpy(); d = p["d"].astype("datetime64[D]")
    dv = p["close"] * p["volume"]; cs = np.r_[0, np.cumsum(dv)]; adv = np.full(len(d), np.nan); adv[19:] = (cs[20:] - cs[:-20]) / 20
    r = np.r_[np.nan, np.diff(np.log(p["adj"]))]; cd = ch[:, 0].astype(int).astype("datetime64[D]")
    x = lookup(cd, ch[:, 1], d) / adv; z = run_z(x); vd, vv = vix(); lv = np.log(lookup(vd, vv, d)); y = np.r_[r[1:], np.nan] * 1e4
    k = (d >= U("2009-01-01")) & (d <= U("2025-12-12")); h4 = boot(y[k], np.c_[z, r, lv][k], 0, 10)
    # H5 with S&P 500 index high/low and SqueezeMetrics GEX, plus vendor-gamma SPY GEX
    gd, g = yh("GSPC", "high", "low"); lp = np.log(np.maximum(np.log(g[:, 0] / g[:, 1]), 1e-9) / math.sqrt(4 * math.log(2)))
    sd, sv = yh("SPY", "close", "volume"); q = sv[:, 0] * sv[:, 1]; c2 = np.r_[0, np.cumsum(q)]; a2 = np.full(len(sd), np.nan); a2[19:] = (c2[20:] - c2[:-20]) / 20
    lp = lookup(gd, lp, sd); m = lambda n: np.r_[np.full(n - 1, np.nan), np.convolve(lp, np.ones(n) / n, "valid")]
    sq = np.genfromtxt(R / "sq/DIX.csv", delimiter=",", skip_header=1, dtype=str); qd = sq[:, 0].astype("datetime64[D]"); qv = sq[:, 3].astype(float)
    zs = run_z(lookup(qd, qv, sd) / a2); zo = run_z(lookup(cd, ch[:, 2], sd) / a2); lvv = np.log(lookup(vd, vv, sd)); yy = np.r_[lp[1:], np.nan] * 100
    X = lambda s: np.c_[s, lp, m(5), m(22), lvv]; k = sd >= U("2018-01-01")
    return h4, boot(yy[k], X(zs)[k], 0, 10), boot(yy[k], X(zo)[k], 0, 10)

def h6():
    """Stamps read as New York time; weeks where the opening bell is not at 09:30 are dropped rather than repaired."""
    P = {}
    for y in range(2020, 2026):
        z = zipfile.ZipFile(R / f"hist/{y}.zip"); nm = [n for n in z.namelist() if n.endswith("csv")][0]
        for ln in io.TextIOWrapper(z.open(nm)):
            t = ln[9:13]
            if t in ("1529", "1528", "1559", "1558", "0929", "0930"): P.setdefault(ln[:8], {})[t] = float(ln.split(";")[4])
    gd, gv = yh("GSPC", "close"); off = {d.astype(object).strftime("%Y%m%d"): v for d, v in zip(gd, gv[:, 0])}; days = sorted(set(P) & set(off))
    sq = np.genfromtxt(R / "sq/DIX.csv", delimiter=",", skip_header=1, dtype=str); gx = {a.replace("-", ""): float(b) for a, b in sq[:, [0, 3]]}; gk = sorted(gx)
    early = {"20201127", "20201224", "20211126", "20221125", "20230703", "20231124", "20240703", "20241129", "20241224", "20250703", "20251128", "20251224"}
    x, y, D = [], [], []; osd = sorted(off)
    for d in days:
        if d < "20200601" or d in early: continue
        i = osd.index(d); pv = osd[i - 1]; a = P[d]; e = a.get("1559", a.get("1558")); h = a.get("1529", a.get("1528")); q = P.get(pv, {}); c0 = q.get("1559", q.get("1558"))
        if None in (e, h, c0) or pv not in gx or pv in early or gx[pv] >= 0: continue
        if abs(math.log(e / off[d])  - math.log(c0 / off[pv])) > .004: continue    # misaligned clock or bad tick
        x.append(math.log(h / c0)); y.append(math.log(e / h)); D.append(d)
    return boot(np.array(y), np.array(x)[:, None], 0, 1)

def h7():
    ys, ex, day = [], [], []
    for t in ("SPY", "QQQ", "IWM"):
        d, v = yh(t, "close"); k = d <= U("2025-12-12"); d, S = d[k], v[k, 0]; r = np.r_[np.nan, np.diff(np.log(S))]
        f = f"'{R}/opt/{t}_options.parquet'"; lst = np.sort(con.sql(f"select distinct cast(expiration as date) e from {f}").fetchnumpy()["e"].astype("datetime64[D]"))
        for y in range(2008, 2026):
            q = con.sql(f"select cast(date as date) d, cast(expiration as date) e, strike k, sum(open_interest) oi from {f} where date between '{y-1}-12-15' and '{y}-12-31' group by all").fetchnumpy()
            qd, qe = q["d"].astype("datetime64[D]"), q["e"].astype("datetime64[D]")
            for m in range(1, 13):
                tf = U(third_friday(y, m)); i = np.searchsorted(d, tf, side="right") - 1
                if tf > d[-1] or i < 40: continue
                near = lst[(lst >= d[i]) & (lst <= tf + np.timedelta64(1, 'D'))]
                if not len(near): continue
                for j in range(10):
                    s0, s1, dd = S[i - j - 1], S[i - j], d[i - j]
                    a = (qd == dd) & np.isin(qe, near) & (np.abs(q["k"] / s0 - 1) <= .015)
                    if not a.any():
                        continue
                    ks, inv = np.unique(q["k"][a], return_inverse=True); K = ks[np.argmax(np.bincount(inv, q["oi"][a].astype(float)))]
                    sd = r[i - j - 20:i - j].std(ddof=1); u = math.log(s0 / K) / sd
                    zz = GH[0] * math.sqrt(2); walk = float((np.abs(u + zz) * GH[1]).sum() / math.sqrt(math.pi))
                    ys.append(abs(math.log(s1 / K)) / sd - walk); ex.append(j == 0); day.append((y - 2008) * 12 + m)
    ys, ex, day = map(np.array, (ys, ex, day)); u = np.unique(day)
    est = lambda w: (w[0] / w[1]) - (w[2] / w[3]); A = np.array([[ys[(day == m) & ex].sum(), ((day == m) & ex).sum(), ys[(day == m) & ~ex].sum(), ((day == m) & ~ex).sum()] for m in u], float)
    B = np.array([est(A[rng.integers(0, len(u), len(u))].sum(0)) for _ in range(4000)]); e = est(A.sum(0))
    return dict(est=e, lo=np.quantile(B, .025), hi=np.quantile(B, .975), se=B.std(), p=math.erfc(abs(e / B.std()) / math.sqrt(2)), n=len(ys))
GH = np.polynomial.hermite.hermgauss(80)

if __name__ == "__main__":
    o = dict(H1=h1(), H6=h6()); c = chain(); o["H4"], o["H5"], o["H5_own"] = h45(c); o["H7"] = h7()
    first = json.load(open(ROOT / "results/primary.json")); first["H5_own"] = first["H5"]["kill"]["own_spy"]
    for k, v in sorted(o.items()):
        a = first[k]; v["first"] = {q: a[q] for q in ("est", "lo", "hi", "n")}
        print(f"{k:7s} first {a['est']:8.3f} [{a['lo']:8.3f},{a['hi']:8.3f}] n={a['n']}   second {v['est']:8.3f} [{v['lo']:8.3f},{v['hi']:8.3f}] n={v['n']}")
    json.dump(o, open(ROOT / "results/independent.json", "w"), indent=1, default=float)
