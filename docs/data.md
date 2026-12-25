# Data gate

Checked 24 December 2026. Nothing paid, no accounts.

| Source | Coverage | Check | Problem |
|---|---|---|---|
| SPY, QQQ, IWM option chains ([mirror](https://github.com/lambdaclass/options_portfolio_backtester/releases/tag/data-v1), [second mirror, MIT label](https://github.com/anahatsingh-ui/options-dataset-hist)) | 2008 (QQQ 2011) to 12 Dec 2025 | SHA-256 matches the pinned hashes. SPY: no duplicate rows, 4 missing sessions, spot matches Yahoo | Original publisher is gone and never documented the source |
| [SqueezeMetrics GEX](https://squeezemetrics.com/monitor/dix) | May 2011 on | Rank correlation with my SPY gamma 0.66 to 0.90 inside each year | Proprietary, may be revised |
| [Cboe](https://www.cboe.com/tradable_products/vix/vix_historical_data/) VIX, VIX9D, VIX3M, VVIX, SKEW, SPX | 1990 or later; SPX close from 1975 | Official | |
| Yahoo SPY, QQQ, IWM, S&P 500, total return index | 1993 or later | Cross-checked against the option files | Personal use |
| [HistData](https://www.histdata.com) S&P 500 one-minute bars | Nov 2010 to 2025 | About 1 to 3 bp from SPY open to close | See below |
| [CFTC](https://publicreporting.cftc.gov) dealer futures positions | June 2006 on, weekly | Public domain | Broad dealer category |

## Three things that would have broken results

1. **Which day is open interest from?** In 97% to 99.5% of contracts, the change in open interest from row t to t+1 is no larger than the volume
   on day t. Against the volume on t+1 that fails about 20% of the time. So row t holds the count from the start of day t. No lookahead.
2. **HistData's clock.** The site says EST with no daylight saving. The file follows New York time, with one-hour slips around clock changes from 2022.
   Taken at its word, every summer "last half hour" would have been the wrong hour.
3. **Saturday expiries.** Until 2015 monthly options were dated Saturday. Unfixed, dead contracts count as live on OPEX Friday with enormous gamma.

## Terms

Read on 25 December 2026. My reading, not legal advice.

| Source | What the terms say | Here |
|---|---|---|
| [Cboe](https://www.cboe.com/terms/) | One copy for personal, non-commercial use. No publishing or derivative works without written consent | No price or return series in the repo. Published numbers are summary statistics |
| [SqueezeMetrics](https://squeezemetrics.com/monitor/terms) | No systematic retrieval to build a collection or database without permission. Silent on derived results | One CSV, downloaded once, not included |
| [Yahoo](https://legal.yahoo.com/us/en/yahoo/terms/otos/index.html) | No automated collection without permission. No redistribution | `fetch.py` does automate this. Not included |
| [HistData](https://www.histdata.com/f-a-q/) | No licence found. Sells FTP access for bulk downloads | `fetch.py` automates the free download. Not included |
| [Option chains](https://github.com/lambdaclass/options_portfolio_backtester/blob/master/data/DATA_NOTICE.md) | Shared for research and education. No licence claimed over the data | Not included |
| [Ken French](https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/data_library.html) | Summary statistics and charts allowed. No redistribution | Not included |
| S&P Dow Jones | Terms page could not be read | Not checked |

## What free data cannot support

- Who holds what. Cboe's open/close data is paid. The dealer sign stays an assumption.
- Same-day option flows through the day.
- SPX chains with history. SPY stands in for the vanna and charm tests, and is a fraction of the SPX market.
- Pinning in single stocks. The 100-ticker version of the option dataset is no longer online.

Looked at and not used: DoltHub options (no open interest), OptionsDX (needs an account), OCC (open interest is a current snapshot, volume goes back two years).
