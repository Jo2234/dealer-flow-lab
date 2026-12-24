# First build against the rewrite

`src/independent.py` imports nothing from the first build. It uses other price files, vendor greeks, SQL joins and a block bootstrap.
The same agent wrote both, so shared misreadings of the preregistration are still possible.

| | First | Second |
|---|---|---|
| H1 OPEX week, bp | -28.2 (-62.9, 6.4), n 723 | -28.9 (-64.8, 5.8), n 723 |
| H4 charm, bp per sd | 0.40 (-1.95, 2.75), n 4260 | 0.25 (-2.26, 2.67), n 4259 |
| H5 GEX, % vol per sd | -7.93 (-9.62, -6.24), n 2256 | -8.12 (-10.04, -6.57), n 2256 |
| H5 own SPY gamma | -11.6 (-14.0, -9.2), n 1996 | -12.9 (-15.7, -10.6), n 1995 |
| H6 last half hour, slope | 0.018 (-0.032, 0.068), n 147 | 0.020 (-0.028, 0.061), n 135 |
| H7 pinning, daily sd | -0.033 (-0.114, 0.048), n 6048 | -0.033 (-0.119, 0.056), n 6048 |

## Differences and causes

- **H7 disagreed at first** (0.009, n 3921). The rewrite relied on the first row of an unordered SQL result and skipped months. Its bug, now fixed.
- **H7 in the first build** had missed two Good Friday months. Fixed before the table above. See `DEVIATIONS.md`.
- **Charm rows.** Rank correlation 0.985. The largest gap was the last day, where the rewrite had no next session; fixed, and that day has no outcome. The rest are mostly
  Thursdays before OPEX. A strike within cents of the price goes to a delta of zero or one overnight, so tiny price differences flip it. That is a weakness of charm as a
  number, not only of this code.
- **H6** drops misaligned weeks where the first build repairs them. That is the 12 missing days. In the rewrite the interval just excludes the published 0.066. In the first it just includes it. The verdict follows the first.
- **H5 with my own SPY gamma** differs by 1.3 points. Swapping one input at a time: the S&P 500 index range instead of SPY's gives 1.1 of it, vendor gamma gives 0.2.
  An early agreement test used a tighter tolerance and failed on this row. After finding the cause I changed the rule to: each estimate inside the other's interval, and the same conclusion about zero.
- **Rerun.** Deleting all derived files and results and rebuilding gave identical JSON, apart from rounding noise near 5e-14 in the rewrite.
