"""Known-answer check: plant the claimed effect in real data and see whether each test finds it.
A pipeline that only ever says 'nothing' proves little unless it can also say 'something'."""
import json, numpy as np, pandas as pd
from prices import ROOT, DER
from signals import daily
from tests_primary import panel, ols, rec, intraday, weekly, week_diff
rng = np.random.default_rng(5); d = daily(); a, b = "2009-01-01", "2025-12-12"; o = {}
def rate(f, n=300): return float(np.mean([f() for _ in range(n)]))
q = d.loc[a:b]; X = pd.DataFrame({"s": q.z_charm_naive, "r": q.r, "v": q.lvix}).dropna(); y = d.r.shift(-1).reindex(X.index).to_numpy()
def shifted(eff):   # circular shift breaks any real link but keeps volatility clustering
    def f():
        z = np.roll(X.s.to_numpy(), rng.integers(250, len(X) - 250)); k = rec(ols(pd.Series(y + eff * z / 1e4, X.index), X.assign(s=z), 5), "s")
        return k["p"] < .05 and k["est"] > 0
    return f
o["H4 finds a planted effect"] = {f"{e} bp per sd": rate(shifted(e), 150) for e in (0, 3, 5, 8)}
w, o1, o2, _ = weekly(d, "2009-01-01", "2026-12-31"); v = w.to_numpy(); M = np.where(o1)[0]
def cal(eff):
    def f():
        s = pd.Series(np.roll(v, rng.integers(5, len(v) - 5)), w.index); s = s + eff / 1e4 * o1; k = rec(week_diff(s, o1, ~o1 & ~o2), "x")
        return k["p"] < .05 and k["est"] > 0
    return f
o["H1 finds a planted effect"] = {f"{e} bp per week": rate(cal(e), 150) for e in (0, 25, 50, 75)}
json.dump(o, open(ROOT / "results/known_answer.json", "w"), indent=1); print(json.dumps(o, indent=1))
