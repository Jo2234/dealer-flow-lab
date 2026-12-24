# dealer-flow-lab

I tested eight popular vanna, charm and dealer gamma claims. One held up.

**Read it:** open `site/index.html`. It is one local file and needs no server.

| Claim | Verdict | Estimate, 95% interval | Size that matters |
|---|---|---|---|
| High gamma, calmer next day | **Supported** | -7.9% vol per sd (-9.6, -6.2) | 5% |
| OPEX week drifts up | Ruled out at that size | -28 bp/week (-63, +6) | 25 bp |
| Charm drift, next day | Ruled out at that size | +0.4 bp per sd (-2.0, +2.7) | 3 bp |
| Charm explains overnight returns | Ruled out at that size | 0.0 bp per sd (-1.6, +1.6) | 2 bp |
| Week after OPEX is weak | Inconclusive | +4 bp/week (-31, +38) | 25 bp |
| Vanna rally, next 5 days | Inconclusive | +3.7 bp per sd (-7.3, +14.6) | 10 bp |
| Last half hour momentum in negative gamma | Inconclusive | slope 0.018 (-0.032, +0.068) | 0.066 |
| Pinning at monthly expiration, index ETFs | Inconclusive | -0.03 daily sd (-0.11, +0.05) | 0.10 |

The gamma result shrinks to -2.5% (-4.5, -0.4) with every control added. It is a volatility forecast. It is not a trading result, and not proof that dealers cause it.

## Where to look

- `PREREGISTRATION.md` rules, committed (`a7d7e2d`) before any signal met any outcome
- `DEVIATIONS.md` every change after that
- `docs/data.md` what free data can and cannot support
- `docs/literature.md` where each claim comes from
- `docs/reconciliation.md` first build against the independent rewrite
- `docs/defence.md` hard questions and short answers
- `results/*.json` every number on the page

## Rerun

Needs [uv](https://docs.astral.sh/uv/), about 1.5 GB of free downloads, no accounts.

    make data      # downloads and checks hashes
    make results   # a couple of minutes
    make test site

SqueezeMetrics, Yahoo, Cboe and HistData files are not in the repo and should not be redistributed. `site/index.html` embeds weekly S&P 500
returns derived from Cboe's file. Check Cboe's terms before putting the page online.

Built with Claude as the research agent. Lab notes, not financial advice.
