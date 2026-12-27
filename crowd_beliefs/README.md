# crowd_beliefs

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

**Result.** H1 is not supported. US general elections are more timid than primaries, but foreign elections are about as timid. The direct check for one national surprise shows the miscalibration follows each cycle's national swing: it favoured Republicans in 2024 and Democrats in 2026. That points to under-reaction to the shared national environment, not partisan identity. Within-party primaries are close to calibrated. Details are in [`instinct_testbed/FINDINGS.md`](instinct_testbed/FINDINGS.md).

### Candidates for the next questions

- **Do crowds neglect correlation?** *(leading candidate, follows from Question 1)* Do traders price each race as if it were independent of the shared national signal? This is a known lab bias (Enke & Zimmermann, 2019), testable here with real money across hundreds of linked contracts.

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
