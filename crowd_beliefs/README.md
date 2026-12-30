# crowd_beliefs

![Kalshi election markets: calibration by group: favourites underpriced in US general elections vs primaries and foreign elections](instinct_testbed/results/partisan.png)

*Kalshi election "who wins" contracts, priced one week before election day.*
- *Left: how often contracts at each price actually resolved YES. The dotted diagonal is perfect calibration.*
- *Right: the calibration slope b, one number for how well prices match outcomes. b = 1: a 70¢ contract wins about 70% of the time. Above 1: prices are squeezed toward 50¢, so favourites are underpriced and long shots overpriced. Bars are 95% intervals that treat contracts from the same election event as one unit ("event-cluster").*

*US primaries and foreign elections sit on the diagonal. Only US general elections (Democrat vs Republican) are off (favourites underpriced), and their 2026 miss followed that year's national swing. Made by [`partisan.py`](instinct_testbed/partisan.py) (Question 1 below).*

What do prediction-market prices actually measure: what a crowd honestly believes about the world, or those beliefs bent by human psychology and by the market's own plumbing?

## The arc so far

This project grew out of [`remaining_vote`](../remaining_vote/), which found that election-night markets beat the official call by hours but underpriced favourites, and that markets for late-closing states moved toward the national swing shown by earlier states before their own count (whether far enough is unproven). Most people meet these prices months before an election, in headlines such as Kalshi's 63.5¢ for Democrats winning the House (noon, 4 November 2025). Published work says political markets' prices sit too close to 50/50 (favourites underpriced), but not why. We test explanations one at a time. Full designs are below; numbers are in [`instinct_testbed/FINDINGS.md`](instinct_testbed/FINDINGS.md); the plain-language version is in [`../STORY.md`](../STORY.md).

1. **Q1: is it partisanship?** *Why:* the most natural explanation about people is that they bet with their hearts. *How:* compare calibration (the slope b) in US general elections (Democrat vs Republican) with US primaries and foreign elections, where no two-party identity is at stake. *Result:* primaries (b = 0.92) and foreign elections (0.95) are calibrated; only US general elections are off (1.74). A first run said otherwise, but a review found a timing bug that made even a simulated, perfectly accurate market look off. *Meaning:* political crowds are **not** off in general. The miss is confined to the one group whose races share a national swing, and in 2026 it was one-sided: Democratic favourites beat their prices by 12 points, Republican favourites fell 6 short. That looks less like prices squeezed toward 50¢ and more like one swing the market didn't fully price, spread over hundreds of races. Partisanship can't be separated from the shared swing, because only general elections have both. That raised Q2.
2. **Q2: do traders miss that races are linked?** *Why:* if the miss follows a shared swing, maybe traders price each race as if it were independent (a bias known from the lab). *How:* compare the spread of the national House seat-count market with the spread implied by the district markets if races were independent. *Result:* the seat market was about 3 times wider (variance about 10 times larger). Traders do price the link. *Meaning:* traders know races move together. Democrats' 258 seats landed beyond about the 90th percentile of the ladder (27 Oct 2026), a 1-in-10 outcome. That fits a crowd that underestimated the swing, and also a sensible crowd with a bad year; one outcome can't tell them apart. With only about two election years, scoring prices against outcomes can't get further. That raised Q3, which watches price moves after dated news instead.
3. **Q3 (designed, not yet run): does national news reach every linked market at once?** *Why:* it can separate a slow crowd from an unlucky year, because it uses many dated news events rather than two election outcomes. It also extends election night's cross-state reaction to the months before. One event looks like it: on 4 Nov 2025 the House-control market jumped the night Democrats won NJ and Virginia, while 13 statewide markets took about three more days to make most of their move. *How:* across 20–30 dated news events, measure how much of each linked market's move arrives after the news window. A fully up-to-date market says zero. *Meaning either way:* a positive answer is limited attention, shown with real money, and a practical warning: after big national news, a thin state-race price may be days stale. Zero says even thin markets are current, and the 2026 miss is more likely an unlucky year than a slow crowd.

## Background

A prediction-market price is a belief with money behind it. A contract that pays $1 if Republicans win the Senate, trading at 62¢, says the crowd puts the chance at about 62%. That reading is behind most of the excitement about prediction markets, and behind their growing use by journalists, campaigns and policymakers.

The reading assumes two things:
1. **Prices are honest beliefs.** People bet what they think will happen, not what they hope will happen, and they judge small and large chances correctly.
2. **The market passes those beliefs through without distortion.** Fees, the cost of tying up money until a contract resolves, and the difficulty of correcting a mispriced contract don't bend the price.

Neither assumption has to hold. Decades of psychology say people overweight small chances, see what they want to see, and react unevenly to news. Decades of finance say prices drift from true values when correcting them is costly or slow. Political markets are where both pressures are strongest: the events matter to people's identities, and many contracts take months to resolve.

## Why prediction markets can answer this

Most of what economists know about how beliefs turn into prices comes from settings where the "true" answer never arrives, such as stock prices. Prediction markets differ in four ways that make the question testable:

- **Every price resolves.** Each contract ends at yes or no, so thousands of real-money probability statements can be scored against what actually happened.
- **The same event trades in several places.** Kalshi (US-regulated) and Polymarket (crypto, offshore) draw different crowds. Comparing their prices on the same race shows whether who is in the crowd changes the belief.
- **Every trade is public.** The time, size and side of each trade show who moves prices, and whether those moves last or reverse.
- **Related contracts must add up.** The chance of winning the Senate has to match the chances in the individual races. When they don't, that shows how much distortion the market's frictions allow.

## Experimental design

Each question below is written as a test, before any analysis, using the same template:
- **Question:** what we're asking.
- **H0 and H1:** the null hypothesis and the alternative.
- **What each outcome would mean:** a question is only worth running if *both* outcomes teach us something.
- **What could fake the result:** confounds, each with a planned check.
- **Decision rule:** what counts as a finding, fixed in advance.

The lesson from `remaining_vote`: it ended with "the market and our model disagree", and nobody could say whether that meant something about markets or something about our model. Every question here is designed so both answers are interpretable.

### What's already known, and the open question

A contrarian review (in [`instinct_testbed/REVIEW.md`](instinct_testbed/REVIEW.md)) found that the first version of these questions was largely answered already:
- **Prices are miscalibrated in a known way.** Kalshi has a long-shot bias (Bürgi, Deng & Whelan, 2025). Political markets are the domain where prices are most persistently too close to 50/50, with prices too close to 50%, on both Kalshi and Polymarket (Le, 2026).
- **Which trades are informative** has been studied with Polymarket wallet IDs: about 3% of accounts carry the skill (Gómez-Cram et al., 2026).
- **Reactions to news** have been studied on Polymarket in 2024 (Tsang & Yang, 2026).

What is *not* known is **why political prices sit too close to 50/50**. That is the question below. *(Its answer, in short: they mostly aren't. Only US general elections are off; see the result.)*

### Question 1: is partisanship why political prices sit too close to 50/50? *(done: H1 not accepted; only US general elections are off, see result below)*

**Question.** Political markets price favourites too low and long shots too high. Is that because people have a side?

*The measure.* The calibration slope b comes from regressing whether each contract won on its price, both on the log-odds scale. b = 1 means prices match outcomes; b > 1 means prices sit too close to 50¢ (off); b < 1 means too extreme.

**The comparison.** Three groups of contracts of the same kind ("who wins this election?"), differing in how much US partisan identity is at stake:

| Group | Example | Partisan identity at stake |
|---|---|---|
| **US general elections** (Democrat vs Republican) | "Will a Republican win the House race for NY-3?" | High: two camps, each with a side |
| **US primaries** (within one party) | "Will Jimmy Patronis be the Republican nominee for FL-01?" | Low: same country and year, no D-vs-R identity |
| **Foreign elections** | "Who will win the Bolivian presidential election?" | Low for Kalshi's US traders, and many independent outcomes |

Groups are assigned by a fixed keyword rule on the market title, written before looking at outcomes. Contracts about vote shares, margins and turnout ladders are excluded. *Amendment, from a spot check of titles before any outcome was examined:* contracts that aren't "who wins" (endorsements, "combo" and "X AND Y" contracts, "will X leave office before...") are excluded too.

| | |
|---|---|
| **H0: no partisanship effect** | The calibration slope b is the same in general elections as in primaries and foreign elections. |
| **H1: partisanship squeezes prices toward 50/50** | b is larger (prices more compressed toward 50%) in general elections than in both comparison groups. |

**What each outcome would mean.**
- **H1:** identity measurably distorts real-money beliefs. When a crowd has two camps, the price gets pulled toward 50% and understates the favourite. Market odds on partisan races should be read as too cautious. A follow-up then asks whether one camp drives it (one-sided wishful thinking) or both do (disagreement).
- **H0:** the squeeze toward 50/50 is not about partisanship. It's about elections in general, or about market structure. That rules out the most natural explanation about people and points the next question at plumbing.

**What could fake the result, and the check for each.**
1. **One national surprise.** US general elections are mostly from the single 2026 midterm, so one wave could make many favourites lose together. *Check:* compare races where the Democrat was favoured with races where the Republican was favoured. A shared wave hurts one side's favourites only; mispricing from partisanship hurts both.
2. **Attention and liquidity.** General elections draw more money. *Check:* compare within volume terciles.
3. **Timing.** Horizons measured from close time are wrong for elections, which often close weeks after the result. *Check:* measure horizons back from the day each outcome became clear, defined the same way for every group: the first day the price leaves 3–97¢ for good.
4. **Double counting.** A race listed as both "Democrat wins" and "Republican wins" would count twice. *Check:* keep one contract per race.
5. **Stale prices.** *Check:* use the bid/ask midpoint only when both are quoted, with no fallback to old trades.

**Decision rule.**
- **Primary test:** b(general) − b(primary) and b(general) − b(foreign), each at 1 week before the outcome became clear. Each needs a 95% event-cluster bootstrap interval above 0 (resampling whole election events, so contracts on the same event don't count as independent evidence).
- **H1 is accepted** only if both differences pass, the 1-month horizon has the same sign, and checks 1 and 2 hold.

**Result (corrected 2026-12-27).** The first run's timing anchor was biased: it made even a simulated, perfectly accurate market look off. With an outcome-blind anchor:
- Primaries (b = 0.92) and foreign elections (0.95) are **calibrated**.
- **Only US general elections are off** (1.74: favourites underpriced).
- H1 is still not accepted. In this design partisanship can't be separated from the one shared national swing, and the 2026 miss is one-sided toward the swing party. With about two cycles, behavioural under-reaction can't be told apart from an unlucky draw.

Details are in [`instinct_testbed/FINDINGS.md`](instinct_testbed/FINDINGS.md).

### Question 2: do crowds price races as if they were independent? *(answered without running: no)*

**Result.** The national seat ladder implied a seat-count SD of about 14 seats, against 4.3 if races were independent (R ≈ 10). Traders price the link between races, so correlation neglect is rejected by one number. The 2026 miss was about *where* the swing landed (Democrats won 258, beyond the ladder's ~90th percentile). The state-level design below was also unworkable: thin markets, and all states sharing one shock. It is kept for the record.


**Why this question.** Question 1 found that general-election miscalibration follows each year's national swing: races that share a national environment moved together, and the market underpriced that. The natural question about people is whether traders *see* that races are linked. In the lab, people neglect correlation between information sources (Enke & Zimmermann, 2019, *Review of Economic Studies*). Nobody appears to have tested it with real money on linked outcomes. A literature search found inconsistent pricing of logically related contracts (Rothschild & Pennock, 2014; a PredictIt conjunction-fallacy poster) and commentary that markets missed 2026's correlated upsets, but no test of correlation neglect.

**A first-principles point that shapes the design.** Correlation does not change the price of any *single* race: P(Democrat wins NY-3) is the same whether or not races are linked. So correlation neglect can't be seen in single-race prices (Question 1's under-reaction is about levels, not correlation). It shows up only in contracts about *many races at once*: seat counts. If ten races are each a coin flip and independent, "Democrats win 5 of 10" is very likely and "win all 10" almost impossible. If they share a national swing, the extremes become far more likely.

**The comparison.** Kalshi lists both kinds of contract for the 2026 House:
- **District markets** ("Will a Democrat win the House race for PA-07?"), from which we compute how spread out a state's (or the country's) Democratic seat total would be *if races were independent*.
- **Seat-count markets**, priced directly by traders: 18 states ("Will Democrats win exactly 4 seats in Nevada?") and one national ladder ("at least 254 seats").

Measure: **R = variance of the seat total implied by the seat-count market ÷ variance implied by district prices assuming independence**, on the same day. Districts without a market are safe seats; they shift the total but add almost no variance.

| | |
|---|---|
| **H0: traders price the link** | R is well above 1, near what a shared national swing implies. |
| **H1: correlation neglect** | R is close to 1: the seat-count market is about as narrow as if races were independent. |

**What each outcome would mean.**
- **H1:** a documented lab bias survives real money and arbitrage. Seat-count markets would systematically overprice the middle and underprice landslides in either direction, and the crowd's sense of risk would be too narrow exactly where it matters (chamber control).
- **H0:** traders do understand that races are linked, so the single-race under-reaction in Question 1 is not a failure to see the link. It is a failure to know *which way* the shared swing will go, which points to under-reaction to the national signal itself.
- **In between (R above 1 but well below the benchmark):** partial neglect, the most common lab result.

**Benchmark for "what a shared swing implies".** Treat each district price as a normal forecast of the Democratic margin with total uncertainty σ = 8 points, split into a shared national part σ_nat and an independent local part. Pre-specified σ_nat = 3 points (a typical national House polling error), with 2 and 4 as sensitivity. This gives R_benchmark for each state and day.

**What could fake the result, and the check for each.**
1. **Thin, stale seat-count markets.** *Check:* use only the bid/ask midpoint when both are quoted; repeat on buckets with ≥ 1,000 contracts traded; report the share of the bucket distribution that comes from stale quotes.
2. **Open-ended buckets** ("more than 7") hide the tails. *Check:* place tail mass at the boundary (a lower bound on variance, so it biases *toward* H1) and at boundary ± 2 seats.
3. **Bucket prices don't sum to $1** (spread, fees). *Check:* rescale to 1 and report the raw sum.
4. **Small states have little room for correlation** (Utah: 4 seats). *Check:* the main test uses states with ≥ 3 contested districts (district price 10–90¢); report all.
5. **Timing:** election night rewrites everything. *Check:* use prices 1 week and 1 month before Election Day (Nov 3, 2026), not before close.

**Decision rule.**
- **Primary:** median log R across eligible states, 1 week before Election Day, with a 95% bootstrap interval over states.
- **H1 (neglect)** if the interval includes log R = 0 *and* lies below log R_benchmark.
- **H0 (priced)** if the interval excludes 0 and includes log R_benchmark.
- **Partial neglect** if it lies strictly between.
- The national ladder is reported alongside as one large case; it can't be bootstrapped.
- The 1-month horizon must agree in direction; checks 1–3 must not reverse the verdict.

### Question 3: does national news reach every linked market at once? *(done: could not be answered with these events)*

**Result.** The test ran as committed (`q3_diffusion.py`), but its central assumption failed: **the off-cycle election nights were mostly not news to the market.**
- House and Senate control stayed flat at 10 of the 18 event-and-headline pairings.
- Only the 4 November 2025 elections moved them meaningfully (House control +12.5¢). Tennessee's and Georgia's specials moved them 1–3¢.
- That fits what Kalshi's own special-election markets showed: most specials came in close to where they were priced, so there was nothing new to pass on.
- With almost no news to react to, the slope is noise. The pre-registered rule returns *inconclusive* (primary estimate −0.26, 95% interval −0.50 to −0.02, driven by markets drifting on nights when the headline did not move at all). The placebo and tradeable versions are unstable for the same reason.
- **What it means:** we can't tell from 2025–26 whether national news seeps slowly into thin state markets. The single big news night (4 Nov 2025) remains a puzzle, not a pattern. The robust finding is still the election-night one, seen in all three years: late-closing markets move toward the swing shown by earlier states (whether far enough is open). Pushing Q3 further would need surprises that this period did not supply.

**Original design** (kept for the record):

**The puzzle.** On 4 November 2025, Democrats won the New Jersey and Virginia governor races and California passed Prop 50.
- Kalshi's **House-control** market went from **63.5¢ at noon to 71.5¢ by 2am**, on about 55,000 contracts.
- The 13 **statewide 2026 Senate and governor** markets barely moved that night; 9 of them traded fewer than 20 contracts in that window.
- Over the next three days, those 13 kept moving the same way: Maine Senate 55¢ → 61¢, Texas 17.5¢ → 20¢. About **60% of their move came after the news night**, while the headline control markets gave a little back.
- If prices were fully up to date, the move after the night should average zero.

This is one event, and it has confounds (Maine had race-specific news), so it is a puzzle, not a finding.

**Key observation (why prediction markets are the right tool).** One national shock hits hundreds of contracts whose exposure is known in advance: a pro-Democratic surprise should raise every Democratic contract's probability by about the same amount, at once, on a probit scale (probabilities converted to standard-normal units, so that a move from 50¢ to 60¢ and one from 90¢ to 95¢ can be compared as shifts in the underlying vote margin).
- Each news event can be measured in the market's own units. Kalshi's special-election margin markets give the expected result just before polls close.
- Contracts settle within months, and Kalshi pays interest on open positions, so neither risk premia nor carrying costs can explain drift.
- In stock markets, news about linked firms is known to arrive late (Cohen & Frazzini, 2008), but there the links are inferred and risk muddies everything. Here the links are explicit.

**The question.** When dated national news arrives (special elections, off-year elections, court rulings), does it reach all linked contracts within hours? Or does it hit the deep headline market first and seep into thin state and district markets over days?

**Core hypothesis (slow diffusion).** After each dated national signal, linked markets keep moving in the headline's direction while the headline itself stays flat.

| | |
|---|---|
| **Measured quantity** | γ: the slope of a linked market's probit change from +2 hours to +7 days, on the headline market's probit change in the event window (−6 hours to +2 hours). Equivalently, D, the share of the total move that arrives after the window. |
| **Unit** | One (event, linked market) pair, clustered by event. About 20–30 events between Nov 2024 and Oct 2026, at least 7 days apart. |
| **Rational benchmark** | γ = 0 (D = 0). Election night's analogue was D ≈ 0.5 (a figure since withdrawn: see the 29 December 2026 correction in FINDINGS.md). |

| | |
|---|---|
| **H0: up to date** | γ = 0. Linked markets absorb national news within hours. |
| **H1: slow diffusion** | γ > 0. News is priced where attention is, and reaches linked contracts late. |

**What each outcome would mean.**
- **H1:** limited attention, shown with real money and links known in advance. It also gives a mechanism for Question 1's underpriced favourites: national news that never fully reached safe seats, piling up over the cycle. Read headline prices as the crowd's real belief and thin linked prices as stale copies.
- **H0:** even thin markets are current. The underpriced favourites in Question 1 and on election night is then about price *levels* (a bias, frictions, or one unlucky draw), not slow processing of news. The next question should be about levels.
- **γ < 0 (over-reaction, then reversal):** the headline market overshoots, as Tsang & Yang (2026) found for the 2024 debate.

**Why this escapes the "two national draws" problem.** The test is about price *changes*, not outcomes. If prices are up to date, changes in non-overlapping windows are uncorrelated even though all races share one national swing. Each event is then its own draw, and how 2026 ended never enters. The surprises also have mixed signs: TN-7 and NJ-11 both came in slightly Republican relative to the market.

**What could fake the result, and the check for each.**
1. **Stale quotes make the midpoint lag mechanically.** *Check:* re-measure on tradeable prices (buy at the ask at +2 hours, sell at the bid at +7 days). Drift that doesn't survive the spread is a quote lag, not a mistake.
2. **Other news inside the 7 days, or pre-existing trends.** *Check:* require the headline to be flat after the window. Run the same regression on random non-event days and on pre-event windows as placebos.
3. **Race-specific news.** *Check:* use the median market per event; drop markets with their own dated news.
4. **Structural events** (Prop 50 changes House seats, not Senate seats). *Check:* the primary sample is events with no structural content. Pair House control with district markets and Senate control with Senate races.

**Decision rule.**
- **Primary test:** γ at +7 days, with a wild cluster bootstrap over events (a resampling method that gives honest intervals when there are only a few dozen independent events).
- **H1** if the 95% interval is above 0, the placebo interval covers 0, *and* the tradeable-price version has the same sign.
- **H0** if the interval covers 0 *and* its upper bound is below 0.20, which rules out more than about a fifth of the move arriving late. *(Amended from 0.15 after the simulated null below, before any real data: with 25 events, 0.15 left a truly up-to-date market "inconclusive" about 40% of the time.)*
- **Otherwise, inconclusive.**
- 1-day and 14-day windows are reported as sensitivity checks.

**Simulated null (run before any real analysis).** Build a synthetic market that is up to date by construction: a national random walk with jumps on the real event dates, race margins equal to their own mean plus national swing plus local noise, and prices equal to the exact win probabilities. Add 1¢ ticks, spreads and sparse trading matched to the real zero-volume rate. Then run the full pipeline:
- The tradeable-price γ must come out ≈ 0. The midpoint γ shows how much staleness alone produces.
- Inject 50% delayed diffusion and confirm the pipeline recovers about 0.5 with ~20 events. That gives the test's power.

**Simulated null: done** ([`diffusion_sim.py`](instinct_testbed/diffusion_sim.py), 300 synthetic studies of 25 events × 20 linked markets each).
- **The quick measurement is badly biased.** On a market that is up to date by construction, forward-filling thin markets' hourly prices produces γ ≈ 0.61: it "finds" that 60% of the news arrives late when none does. Thin markets simply don't print a price every hour.
- **The clean measurement works.** Using only hours with a real printed price, it gives γ ≈ 0.00 when markets are up to date (false alarm rate 5%), and γ ≈ 0.46 when half the news truly arrives late (true value 0.5; detected in essentially every study).
- **The real analysis therefore uses only printed prices, never forward-filled ones.**
- **The motivating puzzle survives this correction.** On 4 November 2025, the clean measurement gives the same post-news drift for the linked markets as the quick one (+0.026 vs +0.027 probit). The moves are small (about 1¢) and in thin markets, so it is still only a puzzle.

**Event list and power (checked before any real analysis).** Kalshi's own settled markets give about **10–12 election-night events** with linked markets open, listed in [`events.csv`](instinct_testbed/events.csv): special House elections, the 2025 off-year elections, and Wisconsin Supreme Court races. That is fewer than the 20–30 the design assumed. Re-running the simulation with 10 events:
- If half of each move really arrives late, the test detects it about 95% of the time; if a third does, about 70%.
- If markets really are up to date, the test confirms it cleanly less than half the time, and otherwise comes back inconclusive. False alarms run at 7–10% with simple clustered errors, which is why the real analysis uses the wild cluster bootstrap.

*Amendment (made before any result was seen):* the three events whose dates had to be inferred from trading volume (CA-01, CA-14, GA-13) are dropped, because the inferred dates did not match plausible election days and the test needs the poll-close hour. That leaves 9 events, 8 in the primary sample.

So **a "yes, news arrives late" would be convincing; a "no" will probably read as "not detectable with this many events"**. Adding state-legislative special elections is the main way to get more events.

**Feasibility (checked).**
- Hourly candles for settled Kalshi markets are available (`/historical/markets/{ticker}/candlesticks?period_interval=60`).
- Statewide Senate and governor markets have been open since Dec 2024 – Jan 2025, and 708 House district markets since Jan–Mar 2026.
- Special-election winner and margin markets exist for AZ-7, TN-7, TX-18, GA-14, NJ-11 and CA-14.
- Still needed: a timestamped event list (Ballotpedia).
- Daily data is too coarse (a 5-day lag slope comes with an interval of ±0.2), so hourly windows are required.

**Literature and the gap.**
- Betting prices update quickly and fully after goals (Croxson & Reade, 2014).
- Intrade kept trending for 10–15 minutes after goals (Gil & Levitt, 2007).
- Bettors under-react to ordinary news and over-react to surprising news (Choi & Hui, 2014).
- A single Polymarket market reversed after the 2024 debate (Tsang & Yang, 2026).
- All of this studies reaction *within one contract*. None tests diffusion *across contracts with known links*, which is what prediction markets uniquely allow.

### Candidates for the next questions


- **Do prices obey the rules of probability on Kalshi, and who fixes them when they don't?** "At least X" ladders must be monotone, and outcome buckets must sum to $1. Measure violations net of fees and spread, and how long they last. This has been documented on Polymarket (Saguillo et al., 2025), not on Kalshi.
- **Do people pay for the word "YES"?** Same payoff, different label. Partly documented on Kalshi (a Stanford Law analysis, 2026), but whether it is framing or the long-shot effect is unsettled.


## Where this comes from

*(Also summarised in "The arc so far" above.)*

This project grew out of [`remaining_vote`](../remaining_vote/), which asked whether election-night prices were explained by the public vote count. Its most general findings were about behaviour, not counting:
- favourites lost about a third as often as their prices implied, in both 2024 and 2026;
- markets for late-closing states moved toward the national swing shown by earlier states (an earlier claim that they moved too little is withdrawn; see the 29 December 2026 correction in [`instinct_testbed/FINDINGS.md`](instinct_testbed/FINDINGS.md));
- Kalshi and Polymarket agreed closely.

crowd_beliefs takes those patterns from election night to the whole lifetime of political markets.

## Working rules

- Every question starts with a written design: H0, H1, what each outcome would mean, what could fake the result, and a decision rule. Run it only if both outcomes would teach us something.
- Each question must teach something about people or markets that someone outside election forecasting would find interesting.
- Breadth before depth: use every market available, and one fixed, simple measure.
- No bespoke models as yardsticks.
- One session per question, then a plain-language takeaway.

Working scripts, notes and results are in [`instinct_testbed/`](instinct_testbed/) (`FINDINGS.md`).
