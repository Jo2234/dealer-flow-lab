# Preregistration

Written and committed before any signal was paired with any outcome. The commit hash is the timestamp.
Changes after that commit go in `DEVIATIONS.md`, with the reason. The bar does not move.

**What had been looked at when this was written.** Coverage, duplicates, open-interest timing, agreement
between two gamma series, intraday clock alignment, marginal variances for the power table, and counts of
negative-gamma days. No signal-outcome relationship.

**What this is not.** Not blind to market history. The papers below and the general path of the S&P 500 were
known to the author (an AI agent working for Johan). Preregistration limits choices here; it cannot erase that.

## Definitions

- **Return**: SPY log total return (dividend-adjusted close) minus the T-bill rate. bp = 0.01%.
- **OPEX**: the third Friday of the month, or the Thursday before it if the exchange is closed.
- **Exposures** use each SPY option row's open interest (verified to be start-of-day), closing spot and IV.
  Contracts expiring that day are excluded. Black-Scholes, zero rates.
- **Baseline dealer sign** ("naive"): dealers long every call, short every put. This is the convention in
  SqueezeMetrics (2017) and Baltussen et al. (2021). It is an assumption, not data.
- **Charm flow** at close t: dollars dealers must buy by the next close if spot and IV do not move
  = `charm_p - charm_c`, divided by trailing 20-day average SPY dollar volume.
- **Vanna flow** on day t: dollars dealers must have bought because IV moved that day
  = `-(vanna_c - vanna_p)[t-1] x (VIX[t] - VIX[t-1])`, same scaling.
- **GEX**: SqueezeMetrics SPX series divided by the same dollar volume. My SPY version is the second source.
- **z**: standardised with an expanding mean and sd, at least 252 prior days, nothing from the future.

## Eight primary tests (one family)

| | Claim as made | Test | Sample | Claimed sign | Smallest size that matters |
|---|---|---|---|---|---|
| H1 | OPEX week drifts up (Stivers & Sun 2013; practitioner "charm into OPEX") | Mean return of the week ending on OPEX minus other weeks (neither H1 nor H2 weeks) | 2009-01 to 2026-12, after their sample | + | 25 bp/week |
| H2 | "Window of weakness" after OPEX (Karsan) | Mean return of the following week minus the same other weeks | same | - | 25 bp/week |
| H3 | Vanna rally: falling IV forces dealer buying that carries the market up | Next-5-day return on z(vanna flow), controlling for day-t return, VIX change, log VIX | 2009 to 2025-12 | + | 10 bp per sd |
| H4 | Charm: time decay forces predictable dealer buying | Next-day return on z(charm flow), controlling for day-t return and log VIX | 2009 to 2025-12 | + | 3 bp per sd |
| H5 | High gamma damps volatility, beyond what VIX knows (SqueezeMetrics 2017) | Next-day log Parkinson volatility on z(GEX), controlling for its 1/5/22-day averages and log VIX | 2018-01 to 2026-12, after the paper | - | 5% per sd |
| H6 | In negative gamma the last half hour extends the day's move (Baltussen et al. 2021) | Slope of 15:30-16:00 return on previous close-to-15:30 return, on days with GEX[t-1] < 0 | 2020-06 to 2025-12, after the paper | + | 0.0663, their Table 7 |
| H7 | Price is pinned to the big strike on expiration (Ni et al. 2005, for stocks) | See below | 2008 to 2025-12, SPY, QQQ, IWM | - | 0.10 daily sd |
| H8 | Vanna/charm flows are why returns come overnight | Close-to-next-open return on z(charm flow), same controls as H4 | 2009 to 2025-12 | + | 2 bp per sd |

**H7 detail.** Take the 10 sessions ending on each monthly OPEX. Each day, the pin K* is the strike with the most
open interest (calls + puts) in the expiring series, within 1.5% of the previous close. Outcome: distance of the
close from K* in daily sds (trailing 20-day), minus the distance a driftless normal walk from the previous close would give.
Test: expiration day minus the other nine days. Errors clustered by date.

**Inference.** OLS. Newey-West errors: 5 lags for daily and weekly tests, 10 for H3 (overlapping returns), 0 for H6
(heteroskedasticity-robust only). Two-sided p-values. Holm correction across the eight at 5%.

## Kill tests, applied to any primary that passes Holm

1. **Lag**: signal delayed one more day still has the claimed sign and p < 0.05 (H3, H4, H5, H6, H8).
2. **Dealer sign**: the naive sign must beat sign-free versions. The signed signal must stay significant when total
   unsigned exposure (calls + puts) is added as a control. If it does not, the result is not evidence about *dealers*.
3. **Price-only stand-in**: stays significant after adding the past 1, 5 and 20-day returns and VIX9D/VIX3M.
4. **Second source**: same sign and p < 0.05 with the other gamma series (H5, H6).
5. **Regimes**: same sign in both halves of the sample, and p < 0.05 with Feb-May 2020 removed.
6. **Placebo calendar** (H1, H2, H7): real OPEX dates beat 95% of calendars built by moving each month's date at random.
7. **Out of sample** (H5): expanding-window forecasts from 2018 improve R2 by at least 1 point over the same model without GEX.
8. **Costs** (return claims): the obvious rule earns a positive mean net of 2 bp per round trip, 95% interval above zero. 5 bp is reported too.

## Verdicts

- **Supported**: claimed sign, Holm p < 0.05, every applicable kill test passed.
- **Detected, not attributable**: passes Holm, fails at least one kill test (named).
- **Reversed**: passes Holm with the opposite sign.
- **Ruled out at the size that matters**: not significant, and the 95% interval excludes the smallest size that matters.
- **Inconclusive**: not significant, and the interval still includes it. This is not "false".

## Power, from marginal variances (80%, before Holm)

H1/H2 can detect about 53 bp/week, twice the size that matters, so *inconclusive is the likely outcome of a null*.
H4 can detect about 5 bp/day per sd. H3 about 24 bp per sd. H6 has 147 negative-gamma days and detects a slope near 0.08,
slightly larger than the published one. Said now so that it cannot be used as an excuse later.

## Secondary, reported with no pass/fail weight

- S1 H1 to H4 and H8 on 2020 onward only, when the claims became popular.
- S2 H1 and H2 on 1983 to 2008, to see whether the published effect appears in its own period (price index, no dividends).
- S3 Does the size of the expiring put position predict the size of OPEX-week drift?
- S4 H6 on the full 2011 to 2025 sample.
- S5 Is the dealer-sign assumption visible in reality? Weekly change in CFTC dealer S&P futures position against the change the
  model says dealers needed, under three sign conventions: naive, dealers short everything, dealers long everything.
- S6 Same-day SPY return on vanna flow, next to the same regression with exposure randomly shuffled across dates. If shuffled exposure
  does as well, the famous "vanna rally" chart is spot-vol correlation.

## Independent reimplementation

H1, H4, H5, H6 and H7 are rewritten from this document without importing the first implementation: different greeks code path,
different data joins, different inference (block bootstrap). Differences are explained in `docs/reconciliation.md`.
