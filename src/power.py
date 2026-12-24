"""Minimum detectable effects from MARGINAL variances only. Never pairs a signal with an outcome."""
import json, numpy as np, pandas as pd
from prices import *
K = 1.96 + 0.84   # two-sided 5%, 80% power, before Holm
KH = 2.73 + 0.84  # same at Holm's strictest step with 8 tests
def main():
    s = yahoo("SPY"); s = s[(s.index >= "2009-01-01") & (s.index <= "2026-12-23")]
    r = np.log(s.adj).diff().dropna(); w = r.resample("W-FRI").sum()
    out = {}
    n, N = 215, len(w) - 430
    out["H1/H2 weekly mean difference, bp"] = [k * w.std() * np.sqrt(1/n + 1/N) * 1e4 for k in (K, KH)]
    d = r[r.index <= "2025-12-12"]
    out["H4 next-day return per 1 sd signal, bp"] = [k * d.std() / np.sqrt(len(d)) * 1e4 for k in (K, KH)]
    out["H3 next-5-day return per 1 sd signal, bp (non-overlap equiv.)"] = [k * d.std() * np.sqrt(5) / np.sqrt(len(d) / 5) * 1e4 for k in (K, KH)]
    t = pd.read_parquet(DER / "intraday.parquet"); t = t[t.ok]; g = gex().gex.shift(1).reindex(t.index)
    for lab, m in {"2020-06..2025": t.index >= "2020-06-01", "2011-05..2025": g.notna()}.items():
        for nm, neg in (("neg", g < 0), ("pos", g >= 0)):
            q = t[m & neg]; lh = np.log(q.p1600 / q.p1530)
            rod = np.log(q.p1530 / q.p0930)
            out[f"H6 slope {lab} {nm} n={len(q)}, x100"] = [k * lh.std() / (rod.std() * np.sqrt(len(q))) * 100 for k in (K, KH)]
    for a, b in out.items(): print(f"{a:62s} {b[0]:6.2f}  {b[1]:6.2f}")
    json.dump(out, open(ROOT / "results/power.json", "w"), indent=1)
main()
