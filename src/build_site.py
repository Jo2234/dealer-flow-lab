"""results/*.json + template -> one self-contained page, site/index.html. No network, no libraries."""
import json
import numpy as np, pandas as pd
from prices import ROOT, cboe
from signals import ns
from tests_primary import weekly
def J(n): return json.load(open(ROOT / f"results/{n}.json"))
def by_year(w, o1, o2):
    """Year -> [ordinary, OPEX, week after] as [count, sum, sum of squares], bp. Yearly totals only: the page must not carry the return series."""
    out = {}
    for p, a, b, r in zip(w.index, o1, o2, w):
        r = round(float(r) * 1e4, 1); c = out.setdefault(int(p.end_time.year), [[0, 0, 0] for _ in range(3)])[1 if a else 2 if b else 0]
        c[0] += 1; c[1] += r; c[2] += r * r
    return {y: [[n, round(s, 1), round(q, 2)] for n, s, q in v] for y, v in out.items()}
def main():
    P, V, X, I, K = J("primary"), J("verdicts"), J("extra"), J("independent"), J("known_answer")
    s = pd.DataFrame({"r": np.log(ns(cboe("SPX"))).diff()}); w, o1, o2, _ = weekly(s, "1983-01-01", "2026-12-31")
    claims = {k: {q: v[q] for q in ("est", "lo", "hi", "p", "holm", "n", "unit", "claim_sign", "sesoi")} | V[k] for k, v in P.items()}
    for k, v in I.items():
        if k in claims: claims[k]["second"] = [v["est"], v["lo"], v["hi"]]
    k5 = P["H5"]["kill"]
    D = dict(claims=claims, X={q: X[q] for q in ("attacks", "bins", "white_paper", "S1", "S2", "S4", "S5", "S6")}, known=K,
             k5=dict(oos=k5["oos"], own=k5["own_spy"], lag=k5["lag"], price=k5["price_only"]),
             years=by_year(w, o1, o2))
    t = (ROOT / "site/template.html").read_text(); (ROOT / "site/index.html").write_text(t.replace("/*DATA*/null", json.dumps(D, separators=(",", ":"), default=float)))
    print("site/index.html", (ROOT / "site/index.html").stat().st_size // 1024, "KB")
if __name__ == "__main__": main()
