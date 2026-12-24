"""Signals exactly as defined in PREREGISTRATION.md. Row t uses nothing later than the close of t."""
import numpy as np, pandas as pd
from prices import DER, yahoo, cboe, gex, riskfree
END = pd.Timestamp("2026-12-23")   # last complete session at download

def ns(x): x = x.copy(); x.index = x.index.as_unit("ns"); return x

def expanding_z(x, n=252):
    m, s = x.expanding(n).mean().shift(1), x.expanding(n).std().shift(1)
    return (x - m) / s

SIGNS = {"naive": (1, -1), "short_all": (-1, -1), "long_all": (1, 1)}   # dealer position in calls, puts

def daily():
    s = ns(yahoo("SPY")); s = s[s.index <= END]
    d = pd.DataFrame(index=s.index)
    rf = ns(riskfree()).reindex(d.index).ffill()
    lr = np.log(s.adj).diff()
    d["r"] = lr - np.log1p(rf)
    adj_open = s.open * s.adj / s.close
    d["r_on"] = np.log(adj_open / s.adj.shift(1))
    d["r_id"] = np.log(s.close / s.open)
    d["lvol"] = np.log(np.sqrt(np.log(s.high / s.low) ** 2 / (4 * np.log(2))))
    d["adv"] = (s.close * s.volume).rolling(20).mean()
    d["spot"] = s.close
    for v in ("VIX", "VIX9D", "VIX3M"): d[v] = ns(cboe(v)).reindex(d.index)
    d["lvix"], d["dvix"] = np.log(d.VIX), d.VIX.diff()
    x = pd.read_parquet(DER / "exp_SPY.parquet")
    for c in [c for c in x if c[-2:] in ("_c", "_p")]: d[c] = x[c].reindex(d.index)
    for nm, (c, p) in SIGNS.items():
        d[f"charm_{nm}"] = -(c * d.charm_c + p * d.charm_p) / d.adv
        d[f"vanna_{nm}"] = -((c * d.vanna_c + p * d.vanna_p) / d.adv).shift(1) * d.dvix
        d[f"gex_{nm}"] = (c * d.gamma_c + p * d.gamma_p) / d.adv
    # sign-free size
    d["charm_gross"] = (d.charm_c.abs() + d.charm_p.abs()) / d.adv
    d["vanna_gross"] = ((d.vanna_c.abs() + d.vanna_p.abs()) / d.adv).shift(1) * -d.dvix
    d["gex_gross"] = (d.gamma_c + d.gamma_p) / d.adv
    d["gex_sq_raw"] = ns(gex()).gex.reindex(d.index)
    d["gex_sq"] = d.gex_sq_raw / d.adv
    for c in [c for c in d if c.startswith(("charm_n", "charm_s", "charm_l", "charm_g", "vanna_n", "vanna_s", "vanna_l", "vanna_g", "gex_n", "gex_s", "gex_l", "gex_g")) and c != "gex_sq_raw"]:
        d["z_" + c] = expanding_z(d[c])
    for k in (1, 5, 20): d[f"past{k}"] = d.r.rolling(k).sum()
    d["term"] = np.log(d.VIX9D / d.VIX3M)
    return d
