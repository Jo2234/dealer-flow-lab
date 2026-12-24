"""Daily price loaders. Raw files are cached under data/raw and never committed."""
import io, json, zipfile
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]
RAW, DER = ROOT / "data/raw", ROOT / "data/derived"

def yahoo(sym):
    r = json.load(open(RAW / f"yahoo/{sym}.json"))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    ix = pd.to_datetime(np.array(r["timestamp"]) + r["meta"]["gmtoffset"], unit="s").normalize()
    d = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close", "volume")}, index=ix)
    d["adj"] = r["indicators"]["adjclose"][0]["adjclose"]
    return d[~d.index.duplicated()].dropna(subset=["close"])

def cboe(name):
    d = pd.read_csv(RAW / f"cboe/{name}.csv", parse_dates=["DATE"], index_col="DATE").sort_index()
    return d["CLOSE"] if "CLOSE" in d else d[name]

def gex():
    return pd.read_csv(RAW / "sq/DIX.csv", parse_dates=["date"], index_col="date").sort_index()

def riskfree():
    z = zipfile.ZipFile(RAW / "ff/ff_daily.zip"); t = z.read(z.namelist()[0]).decode("latin1").splitlines()
    rows = [l.split(",") for l in t if l[:8].strip().isdigit() and len(l[:8].strip()) == 8]
    return pd.Series([float(r[4]) / 100 for r in rows], index=pd.to_datetime([r[0].strip() for r in rows]), name="rf")
