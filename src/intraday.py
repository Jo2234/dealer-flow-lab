"""HistData SPXUSD 1-minute bars -> one row per full NYSE session.

HistData documents its stamps as "EST without daylight saving". That is wrong for this
file: stamps follow New York wall-clock time, apart from one-hour offsets in some weeks
near clock changes from late 2022. Each ISO week is therefore aligned by picking the
offset (0 or -60 min) whose 09:30-16:00 return best matches SPY's official open-to-close
return. Bar stamps are bar-open times: the price "at 15:30" is the close of the 15:29 bar.
"""
import io, zipfile
from concurrent.futures import ProcessPoolExecutor
import numpy as np, pandas as pd
import pandas_market_calendars as mcal
from prices import RAW, DER, yahoo
MARKS = ["10:00", "12:00", "15:00", "15:30", "15:45", "16:00"]
TOL = pd.Timedelta(minutes=5)
MAX_ERR = 50e-4   # drop sessions whose open-to-close differs from SPY's by more than 50 bp

def load_year(y):
    z = zipfile.ZipFile(RAW / f"hist/{y}.zip")
    n = [x for x in z.namelist() if x.endswith(".csv")][0]
    d = pd.read_csv(io.BytesIO(z.read(n)), sep=";", header=None, names=list("tohlcv"))
    d.index = pd.to_datetime(d.pop("t"), format="%Y%m%d %H%M%S")
    return d[~d.index.duplicated()].sort_index()

def at_open(d, days, shift):
    return d.o.reindex(days + pd.Timedelta(minutes=570 + shift), method="bfill", tolerance=TOL).to_numpy()

def at(d, days, hhmm, shift):
    h, m = map(int, hhmm.split(":"))
    return d.c.reindex(days + pd.Timedelta(minutes=h * 60 + m - 1 + shift), method="ffill", tolerance=TOL).to_numpy()

def build_year(arg):
    y, days, oc = arg
    d = load_year(y)
    err = {s: pd.Series(np.abs(np.log(at(d, days, "16:00", s) / at_open(d, days, s)) - oc.to_numpy()), index=days) for s in (0, -60)}
    wk = days.to_period("W")
    e = pd.DataFrame({s: v.groupby(wk).median() for s, v in err.items()})
    shift = np.where(e[-60].fillna(9) < e[0].fillna(9), -60, 0)
    shift = pd.Series(shift, index=e.index).reindex(wk).to_numpy()
    out = pd.DataFrame(index=days); out["shift"] = shift
    for s in (0, -60):
        k = shift == s; dd = days[k]
        if not len(dd): continue
        out.loc[k, "p0930"] = at_open(d, dd, s)
        for m in MARKS: out.loc[k, "p" + m.replace(":", "")] = at(d, dd, m, s)
    out["err"] = np.abs(np.log(out.p1600 / out.p0930) - oc)
    return out

def build():
    spy = yahoo("SPY"); oc = np.log(spy.close / spy.open)
    cal = mcal.get_calendar("NYSE").schedule("2010-11-01", "2025-12-31")
    full = cal.index[(cal.market_close - cal.market_open) == pd.Timedelta(hours=6.5)].as_unit("ns")
    oc.index = oc.index.as_unit("ns")
    full = full[full.isin(oc.index)]
    args = [(y, full[full.year == y], oc[full[full.year == y]]) for y in range(2010, 2026)]
    with ProcessPoolExecutor(5) as p: t = pd.concat(p.map(build_year, args))
    t["ok"] = t.notna().all(axis=1) & (t.err <= MAX_ERR)
    return t

if __name__ == "__main__":
    t = build(); DER.mkdir(exist_ok=True); t.to_parquet(DER / "intraday.parquet")
    print(t.groupby(t.index.year).agg(days=("ok", "size"), ok=("ok", "sum"), shifted=("shift", lambda s: (s != 0).sum()), med_err_bp=("err", lambda s: s.median() * 1e4)).round(2))
