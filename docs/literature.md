# Where the claims come from

Read directly unless marked.

- **SqueezeMetrics, Gamma Exposure (2016, revised Dec 2017).** [Paper](https://squeezemetrics.com/monitor/download/pdf/white_paper.pdf). Assumes investors sell calls and buy puts, and
  that dealers hedge. Reports next-day SPX sd of 0.55% in the top GEX quartile and 0.85% in the second. In 2018 to 2026 I get 0.74% and 0.81%.
  The order holds. The gap is much smaller.
- **Baltussen, Da, Lammers, Martens (2021), JFE 142.** [Paper](https://www3.nd.edu/~zda/intramom.pdf). Table 7: last half hour on the rest of the day, slope 6.63 (x100, t 4.78) when net gamma
  is negative, 0.82 (t 1.03) otherwise, January 1996 to May 2020. Same sign assumption.
- **Stivers and Sun (2013), JBF 37.** [Abstract](https://ideas.repec.org/a/eee/jbfina/v37y2013i11p4226-4240.html). High returns for S&P 100 stocks in expiration weeks, modest underperformance in the week after. Main sample 1996 to 2008,
  longer one from 1983 ([summary](https://cxoadvisory.com/calendar-effects/option-expiration-week-stock-return-drill-down)). Read: abstract and summaries only. Their result is for stocks. I test the index version that commentators use.
- **Ni, Pearson, Poteshman (2005), JFE 78.** Optionable stocks close near strikes on expiration. Read: abstract only.
- **Golez and Jackwerth (2012), JFE 106.** Pinning in S&P 500 futures on serial expirations, none in the index basket. Read: abstract only.
- **Ni, Pearson, Poteshman, White (2021), RFS 34.** Net gamma of likely hedgers lowers stock volatility, using real position data. Read: 2006 draft.
- **Barbon, Beckmeyer, Buraschi, Moerke (2021).** End-of-day momentum from gamma imbalance and leveraged ETFs. Read: abstract and parts.
- **DeLorenzo (2023), Volland.** [Paper](https://vol.land/VollandWhitePaper.pdf). Vendor paper with proprietary positioning. Claims a charm edge on expiration day. I cannot test that with free data.
- **Practitioner versions.** [Systematic Individual Investor (2021)](https://systematicindividualinvestor.com/2021/03/12/tradable-effects-of-options-market-liquidity-flows/) for the monthly cycle and the overnight claim,
  [Cem Karsan threads](https://threadreaderapp.com/thread/1314405989815328768.html) for vanna and charm support and the window of weakness. I found no primary source giving exact window dates, so H2 uses the full week after OPEX.
