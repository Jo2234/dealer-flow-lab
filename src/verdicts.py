"""Turns numbers into verdicts using only the preregistered rules. No judgement here."""
import json
from prices import ROOT

def ok(v, sg, p=.05): return v["est"] * sg > 0 and v["p"] < p

def decide(k, v):
    sg = v["claim_sign"]; K = v["kill"]
    if v["holm"] >= .05:
        far = v["hi"] if sg > 0 else -v["lo"]
        return ("Ruled out at the size that matters" if far < v["sesoi"] else "Inconclusive"), {}
    if v["est"] * sg < 0: return "Reversed", {}
    c = {}
    if "lag" in K: c["1 lag"] = ok(K["lag"], sg)
    if "sign_control" in K: c["2 dealer sign"] = ok(K["sign_control"], sg)
    if "price_only" in K: c["3 price-only stand-in"] = ok(K["price_only"], sg)
    if "own_spy" in K: c["4 second source"] = ok(K["own_spy"], sg)
    c["5 regimes"] = all(h * sg > 0 for h in K["halves"]) and (("ex_covid" not in K) or ok(K["ex_covid"], sg))
    if "placebo_beats" in K: c["6 placebo calendar"] = K["placebo_beats"] >= .95
    if "oos" in K: c["7 out of sample"] = K["oos"]["gain_points"] >= 1
    if "cost" in K: c["8 costs"] = K["cost"]["2bp"]["lo"] > 0
    return ("Supported" if all(c.values()) else "Detected, not attributable"), c

def main():
    R = json.load(open(ROOT / "results/primary.json")); o = {}
    for k, v in R.items():
        d, c = decide(k, v); o[k] = dict(verdict=d, kills=c); print(k, d, c)
    a = json.load(open(ROOT / "results/extra.json"))["attacks"]
    o["H5"]["extra_attacks_survived"] = all(ok(a[x], -1) for x in ("A1_sq", "A3_sq_given_ghost", "A3_own_given_ghost"))
    print("H5 extra attacks survived:", o["H5"]["extra_attacks_survived"])
    json.dump(o, open(ROOT / "results/verdicts.json", "w"), indent=1)
if __name__ == "__main__": main()
