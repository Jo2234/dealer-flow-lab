# Hard questions

**What did you find, in one line?**
GEX predicts lower next-day volatility beyond VIX, out of sample. Nothing I tested predicts direction.

**Isn't GEX just inverse VIX?**
Largely. VIX and past volatility are in the baseline. GEX adds 2.1 points of out-of-sample R2, from 59.2% to 61.3%. Raw quintiles look far stronger, and most of that is VIX.

**Isn't it just past returns, then?**
Partly. I built a fake options book that knows price history and no positions after 2017. It predicts volatility too. Real GEX still adds -6.4% per sd next to it. With every control the effect is -2.5%, interval -4.5 to -0.4.

**So dealers cause it?**
I cannot say. The sign is assumed. The CFTC check did not confirm it (-0.09, interval -0.18 to 0.00). Ni et al. (2021) have real position data and are the better evidence for the mechanism.

**Can you trade it?**
Not shown. You would need options to misprice volatility after the bid-ask spread. I tested a forecast.

**Seven nulls. Is your test just weak?**
For some, yes, and I said so before running them. OPEX tests catch a 50 bp week 77% of the time and a 25 bp week 22% of the time. The daily charm test catches 5 bp 95% of the time. That is why I separate ruled out from inconclusive.

**Then how is OPEX drift ruled out?**
Because the estimate is negative. The interval tops out at +6 bp, below the 25 bp I set. A small positive drift is still possible.

**Did OPEX effects ever exist?**
On the index from 1983 to 2008, OPEX week was +17 bp (not significant) and the week after was -34 bp (t -2.4, one of several secondary tests). From 2009 the week after is +5 bp. That fits decay or luck. I cannot separate them.

**Anything that nearly passed?**
Vanna. Without February to May 2020 it has p 0.03, and with unsigned exposure added p 0.04. Those are two cuts among many, it fails when delayed a day, and the simple rule loses money at 2 bp. I would not lean on it. OPEX week since 2020 is -66 bp (t -2.2), the opposite of the claim, and also a secondary cut.

**Why shuffle the vanna exposure?**
Price and VIX move together. Multiply VIX change by any positive number and you get a chart that looks like dealer flow. Real exposure explains 31% of same-day moves, shuffled 47%, VIX change alone 65%.

**What would change your mind?**
Signed dealer positions from Cboe open/close data. If the true sign made vanna or charm predict returns out of sample, the assumption was the problem.

**Was it really preregistered?**
In a local git commit, before any signal met any outcome. No outside timestamp. I also knew the papers and the rough path of the market. The extra attacks on GEX came after it passed, and could only weaken it.

**Who did the work?**
Claude wrote the code and ran the tests. Know the preregistration, the greeks and this page well enough to rederive them before presenting it as yours.
