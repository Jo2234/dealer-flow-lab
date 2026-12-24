"""Ghost book: gamma from fake open interest that knows price history but no real positions after 2017."""
from concurrent.futures import ProcessPoolExecutor
import duckdb, numpy as np, pandas as pd
import greeks as G
from exposures import path, sessions, spot_series, last_session
from prices import DER
MB = np.r_[-np.inf, np.arange(-.40, .401, .01), np.inf]; TB = [0, 2, 5, 10, 20, 40, 70, 130, 260, 2000]

def load(y):
    con = duckdb.connect(); con.sql("set threads=2")
    x = con.sql(f"""select date d, expiration e, strike k, type='call' c, implied_volatility v, open_interest oi
        from '{path("SPY")}' where year(date)={y}""").df()
    ses = sessions(); x["d"] = pd.to_datetime(x.d).dt.as_unit("ns"); x = x[x.d.isin(ses)]
    x["e"] = last_session(pd.to_datetime(x.e).dt.as_unit("ns"), ses)
    s = spot_series("SPY"); x["S"] = x.d.map(s); x["A"] = x.d.map(s.rolling(60).mean().shift(1))
    x["dte"] = (x.e - x.d).dt.days; x = x[(x.dte > 0) & x.v.between(.01, 3) & x.A.notna()]
    x["mb"] = np.digitize(np.log(x.k / x.A), MB); x["tb"] = np.digitize(x.dte, TB)
    return x

def shape(y):   # total OI per cell per day, and number of listed contracts, so density of listing does not matter
    x = load(y); g = x.groupby(["c", "tb", "mb"]).agg(oi=("oi", "sum")); g["days"] = x.d.nunique(); return g

def apply(a):
    y, sh = a; x = load(y)
    n = x.groupby(["d", "c", "tb", "mb"]).k.transform("size")
    x["f"] = sh.reindex(pd.MultiIndex.from_frame(x[["c", "tb", "mb"]])).fillna(0).to_numpy() / n
    g = G.gamma(x.S.to_numpy(float), x.k.to_numpy(float), x.dte.to_numpy() / 365, x.v.to_numpy(float)) * x.S ** 2 * .01 * 100 * np.where(x.c, 1, -1)
    return pd.DataFrame({"ghost": g * x.f, "real": g * x.oi}).groupby(x.d).sum()

if __name__ == "__main__":
    with ProcessPoolExecutor(4) as p:
        sh = pd.concat(p.map(shape, range(2008, 2018))).groupby(level=[0, 1, 2]).sum(); sh = sh.oi / sh.days.max()
        r = pd.concat(p.map(apply, [(y, sh) for y in range(2008, 2026)]))
    r.to_parquet(DER / "ghost.parquet"); print(len(r), r.corr("spearman").iloc[0, 1])
