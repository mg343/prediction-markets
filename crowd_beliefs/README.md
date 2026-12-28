# crowd_beliefs

![Kalshi election markets: calibration by group, and timidity in US general elections vs primaries and foreign elections](instinct_testbed/results/partisan.png)

*Kalshi election "who wins" contracts, priced one week before election day.*
- *Left: how often contracts at each price actually resolved YES. The dotted diagonal is perfect calibration.*
- *Right: the calibration slope b (1 = calibrated, above 1 = timid: favourites underpriced, long shots overpriced), with 95% event-cluster intervals.*

*US primaries and foreign elections sit on the diagonal. Only US general elections (Democrat vs Republican) are timid, and their 2026 miss followed that year's national swing. Made by [`partisan.py`](instinct_testbed/partisan.py) (Question 1 below).*

What do prediction-market prices actually measure: what a crowd honestly believes about the world, or those beliefs bent by human psychology and by the market's own plumbing?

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
- **Prices are miscalibrated in a known way.** Kalshi has a long-shot bias (Bürgi, Deng & Whelan, 2025). Political markets are the most persistently *timid* domain, with prices too close to 50%, on both Kalshi and Polymarket (Le, 2026).
- **Which trades are informative** has been studied with Polymarket wallet IDs: about 3% of accounts carry the skill (Gómez-Cram et al., 2026).
- **Reactions to news** have been studied on Polymarket in 2024 (Tsang & Yang, 2026).

What is *not* known is **why political crowds are timid**. That is the question below.

### Question 1: is partisanship what makes political crowds timid? *(done: no; see result below)*

**Question.** Political markets price favourites too low and long shots too high. Is that because people have a side?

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
| **H1: partisanship makes prices timid** | b is larger (prices more compressed toward 50%) in general elections than in both comparison groups. |

**What each outcome would mean.**
- **H1:** identity measurably distorts real-money beliefs. When a crowd has two camps, the price gets pulled toward 50% and understates the favourite. Market odds on partisan races should be read as too cautious. A follow-up then asks whether one camp drives it (one-sided wishful thinking) or both do (disagreement).
- **H0:** political timidity is not about partisanship. It's about elections in general, or about market structure. That rules out the most natural explanation about people and points the next question at plumbing.

**What could fake the result, and the check for each.**
1. **One national surprise.** US general elections are mostly from the single 2026 midterm, so one wave could make many favourites lose together. *Check:* compare races where the Democrat was favoured with races where the Republican was favoured. A shared wave hurts one side's favourites only; timidity from partisanship hurts both.
2. **Attention and liquidity.** General elections draw more money. *Check:* compare within volume terciles.
3. **Timing.** Horizons measured from close time are wrong for elections, which often close weeks after the result. *Check:* measure horizons back from the day each outcome became clear, defined the same way for every group: the first day the price leaves 3–97¢ for good.
4. **Double counting.** A race listed as both "Democrat wins" and "Republican wins" would count twice. *Check:* keep one contract per race.
5. **Stale prices.** *Check:* use the bid/ask midpoint only when both are quoted, with no fallback to old trades.

**Decision rule.**
- **Primary test:** b(general) − b(primary) and b(general) − b(foreign), each at 1 week before the outcome became clear. Each needs a 95% event-cluster bootstrap interval above 0.
- **H1 is accepted** only if both differences pass, the 1-month horizon has the same sign, and checks 1 and 2 hold.

**Result (corrected 2026-12-27).** The first run's timing anchor was biased: it made even a simulated, perfectly calibrated market look timid. With an outcome-blind anchor:
- Primaries (b = 0.92) and foreign elections (0.95) are **calibrated**.
- **Only US general elections are timid** (1.74).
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

### Question 3 (next): do prices fully absorb national news when it arrives?

The ex-ante version of Question 1. Instead of asking whether one cycle's final prices were right (one draw of the world), ask what happens *after dated public signals*: generic-ballot polls, special-election results and major national events.
- **Under-reaction:** prices keep drifting in the same direction afterwards.
- **Over-reaction:** they reverse.
- **Efficiency:** neither.

Each cycle has many such events, so this is a statement about how people process information. The design will be written, with a calibrated-market simulation run through the pipeline, before any analysis.

### Candidates for the next questions


- **Do prices obey the rules of probability on Kalshi, and who fixes them when they don't?** "At least X" ladders must be monotone, and outcome buckets must sum to $1. Measure violations net of fees and spread, and how long they last. This has been documented on Polymarket (Saguillo et al., 2025), not on Kalshi.
- **Do people pay for the word "YES"?** Same payoff, different label. Partly documented on Kalshi (a Stanford Law analysis, 2026), but whether it is framing or the long-shot effect is unsettled.


## Where this comes from

This project grew out of [`remaining_vote`](../remaining_vote/), which asked whether election-night prices were explained by the public vote count. Its most general findings were about behaviour, not counting:
- favourites lost about a third as often as their prices implied, in both 2024 and 2026;
- markets under-reacted to the national swing;
- Kalshi and Polymarket agreed closely.

crowd_beliefs takes those patterns from election night to the whole lifetime of political markets.

## Working rules

- Every question starts with a written design: H0, H1, what each outcome would mean, what could fake the result, and a decision rule. Run it only if both outcomes would teach us something.
- Each question must teach something about people or markets that someone outside election forecasting would find interesting.
- Breadth before depth: use every market available, and one fixed, simple measure.
- No bespoke models as yardsticks.
- One session per question, then a plain-language takeaway.

Working scripts, notes and results are in [`instinct_testbed/`](instinct_testbed/) (`FINDINGS.md`).
