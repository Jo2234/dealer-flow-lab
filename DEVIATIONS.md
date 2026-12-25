# Deviations and additions after the preregistration (commit a7d7e2d)

1. **Saturday expiries (fixed before the first run).** Monthly options were dated Saturday until 2015. Unfixed, contracts that had
   died on Friday counted as live with one day left. They are now mapped to the last session. This is what the preregistration
   already said ("contracts expiring that day are excluded"), so it is a bug fix and not a rule change.
2. **H7 Good Friday bug (fixed after the first run, results already seen).** The expiring series was missed when OPEX moved to Thursday and
   the contract was dated Saturday (March 2008, April 2014). Before the fix: -0.028 [-0.110, 0.053].
3. **Extra attacks on H5 (written after seeing H5 pass, before running them).** H5 passed all its preregistered kill tests.
   These extra attacks can only weaken the conclusion, never strengthen it:
   - A1 add log dollar volume, same-day signed return and its negative part, VVIX, SKEW and VIX9D to the controls.
   - A2 a **ghost book**: rebuild SPY gamma with fake open interest. The fake book is the average 2008-2017 open-interest shape by
     call/put, days to expiry, and strike relative to the trailing 60-day average price. It knows price history and nothing about actual
     positions after 2017. Compare it with the real book.
   - A3 give both series to the same regression.
   Rule: if real GEX loses p < 0.05 under A1, or adds nothing (p > 0.05) next to the ghost book under A3, the public
   verdict becomes "useful forecast, not evidence about dealers". The preregistered verdict is shown either way.

4. **Git history (25 December 2026, before the first push).** The first four commits were rewritten to swap a private email for a GitHub address
   and to leave out lists of weekly and intraday returns from a built page and `results/primary.json`. Hashes changed, so the preregistration commit went from `ca4b677` to `a7d7e2d`.
   `PREREGISTRATION.md`, the code, every estimate and the commit dates did not change. The dates were always my own clock, not outside proof.
