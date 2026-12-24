"""Option chains -> one row per ticker-day of raw exposures, split by call/put.

No dealer sign is applied here. Signs are an assumption, so they are applied later
(see signs.py) and can be swapped. All quantities use the row's own closing spot and IV
and exclude contracts that expire that day.
  gamma_*  : $ of stock re-hedged per 1% spot move, per side
  vanna_*  : $ change in delta for +1 vol point
  delta_*  : $ delta of the open interest
  charm_*  : $ change in delta from this close to the next session, spot and IV fixed
             (exact re-pricing with T shortened, so expiry is handled without blow-ups)
"""
import sys
from concurrent.futures import ProcessPoolExecutor
import duckdb, numpy as np, pandas as pd
import pandas_market_calendars as mcal
import greeks as G
from prices import RAW, DER

def path(t): return RAW / f"opt/{t}_options.parquet"

def sessions():
    return mcal.get_calendar("NYSE").schedule("2007-12-01", "2026-12-31").index.as_unit("ns")

def last_session(e, ses):
    u = pd.DatetimeIndex(e.unique()).as_unit("ns")
    i = ses.searchsorted(u, side="right") - 1
    m = pd.Series(np.where(u <= ses[-1], ses[np.clip(i, 0, None)], u), index=u)
    return pd.to_datetime(e.map(m)).dt.as_unit("ns")

def spot_series(t):
    d = pd.read_parquet(RAW / f"opt/{t}_underlying.parquet")
    d.index = pd.to_datetime(d.date).dt.as_unit("ns")
    return d.close[~d.index.duplicated()].sort_index()

def side_exposures(S, K, T, v, call, w, dt):
    """w = shares (OI*100). dt = years to next session."""
    g = G.gamma(S, K, T, v) * S * S * 0.01 * w
    va = G.vanna(S, K, T, v) * S * 0.01 * w
    d0 = G.delta(S, K, T, v, call)
    T1 = T - dt
    itm = np.where(call, S > K, S < K) * np.where(call, 1.0, -1.0)
    live = T1 > 1e-6
    d1 = itm.astype(float)
    d1[live] = G.delta(S[live], K[live], T1[live], v[live], call[live])
    return g, va, (d1 - d0) * S * w, d0 * S * w

def year(arg):
    t, y = arg
    q = f"""select cast(date as date) d, cast(expiration as date) e, strike k, lower(type)='call' c,
                   implied_volatility v, open_interest oi, volume vol, delta dv
            from '{path(t)}' where cast(date as date) between '{y}-01-01' and '{y}-12-31'"""
    con = duckdb.connect(); con.sql("set threads=2"); x = con.sql(q).df()
    if not len(x): return None
    x["d"] = pd.to_datetime(x.d).dt.as_unit("ns"); x["e"] = pd.to_datetime(x.e).dt.as_unit("ns")
    ses = sessions(); x = x[x.d.isin(ses)]
    x["e"] = last_session(x.e, ses)      # Saturday- or holiday-dated expiries die at the prior session
    x["S"] = x.d.map(spot_series(t))
    nxt = pd.Series(ses[1:], index=ses[:-1])
    dt = (x.d.map(nxt) - x.d).dt.days.to_numpy() / 365
    dte = (x.e - x.d).dt.days
    base = x.groupby("d").agg(n=("k", "size"), oi_all=("oi", "sum"), vol_all=("vol", "sum"), S=("S", "first"))
    ok = (dte > 0) & (x.oi > 0) & x.v.between(0.01, 3) & x.S.notna()
    base["oi_used"] = x[ok].groupby("d").oi.sum(); 
    x, dt, dte = x[ok], dt[ok.to_numpy()], dte[ok]
    g, va, ch, de = side_exposures(x.S.to_numpy(float), x.k.to_numpy(float), dte.to_numpy() / 365.0,
                               x.v.to_numpy(float), x.c.to_numpy(bool), x.oi.to_numpy(float) * 100, dt)
    z = pd.DataFrame({"d": x.d.to_numpy(), "s": np.where(x.c, "c", "p"), "gamma": g, "vanna": va, "charm": ch, "delta": de})
    a = z.groupby(["d", "s"]).sum().unstack("s"); a.columns = [f"{i}_{j}" for i, j in a.columns]
    return base.join(a)

def build(t):
    with ProcessPoolExecutor(4) as p: r = pd.concat([o for o in p.map(year, [(t, y) for y in range(2008, 2026)]) if o is not None])
    r.to_parquet(DER / f"exp_{t}.parquet"); return r

if __name__ == "__main__":
    for t in sys.argv[1:] or ["SPY", "QQQ", "IWM"]:
        r = build(t); print(t, len(r), r.index[0].date(), r.index[-1].date())
