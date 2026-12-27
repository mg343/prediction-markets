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

### Question 1: do people with money on the line misjudge long shots? *(in progress)*

**Question.** When a political market says 10%, does the event happen 10% of the time?

**Measure.** Take every settled Kalshi politics and elections market and compare its price with what happened, at 1 day, 1 week, 1 month and 3 months before close. One number summarises the result: the calibration slope b.
- b = 1: prices are right.
- b > 1: long shots are overpriced and favourites underpriced.
- b < 1: prices are too extreme.

| | |
|---|---|
| **H0: calibrated** | Events priced at p happen p of the time (b = 1). |
| **H1: long-shot bias** | Cheap contracts win less often than their price says, and expensive ones more often (b > 1). |

**If H1 holds, why?** Two explanations leave different fingerprints:

| Explanation | Fingerprint |
|---|---|
| **People:** humans overweight small chances (prospect theory). | The bias is about the same at every horizon and in big and small markets. |
| **Plumbing, cost of money:** a 95¢ contract that pays $1 in three months ties up money for little return. | The bias grows with time to resolution and almost vanishes a day before. |
| **Plumbing, thin markets:** nobody bothers to correct small mispricings. | The bias is concentrated in low-volume markets. |

**What each outcome would mean.**
- **H0 (calibrated):** political market prices can be read literally as probabilities, even for long shots. The favourite underpricing we found on election night was a quirk of that night. This would be notable in itself, because long-shot bias is one of the most reliable findings in horse-race and sports betting.
- **H1 with the people fingerprint:** real-money crowds misjudge small chances the way psychology predicts, and depth doesn't fix it. A headline like "markets give X a 10% chance" overstates X's chances.
- **H1 with a plumbing fingerprint:** the bias is a price for tying up capital or for thin trading, not a mistake. Better market design, such as paying interest on positions or attracting more liquidity, would remove it.

**What could fake the result, and the check for each.**
1. **Decided markets still trading at 99¢.** Many contracts sit at 99¢ for weeks after the outcome is known. *Check:* fit b only on prices between 3¢ and 97¢ (done).
2. **One shared surprise.** A single national wave can make many favourites lose together and look like a bias. *Check:* cluster errors by event, and repeat the fit year by year and for each party separately.
3. **Bucket markets that add to more than 100%.** In multi-outcome events the prices summed across outcomes can exceed $1, which makes long shots look overpriced mechanically. *Check:* rescale prices within each event to sum to 100%, then refit.
4. **Wide spreads on cheap contracts.** The midpoint of a 0¢–4¢ quote is 2¢ whatever anyone believes. *Check:* refit using the last trade price.
5. **Selecting popular markets.** The 1,000-contract volume filter keeps markets that drew attention. *Check:* refit with a 100-contract filter.

**Decision rule.**
- **Calibrated**, unless the 95% confidence interval for b excludes 1.
- **A horizon effect** if the interval for b(3 months) − b(1 day) excludes 0. **A volume effect** likewise for high vs. low volume.
- **A finding counts as robust** only if it survives checks 2–5.
- *For transparency:* I took a partial look (4,483 markets, an alphabetical subset) before writing this design. The rules above are standard ones and were not tuned to that look.

### Question 2: does who is in the crowd change the price? *(planned)*

- **Question.** Do Kalshi (US-regulated) and Polymarket (crypto, offshore, with a reputedly more right-leaning user base) price the same race the same?
- **H0:** the gaps between venues are small and point in no particular direction.
- **H1:** Polymarket prices Republicans systematically higher.
- **If H1:** beliefs carry identity, and money doesn't wash it out because arbitrage between venues is costly. "The market's probability" then depends on which market you ask. A follow-up asks which venue was right.
- **If H0:** real money aligns crowds with different identities on a single price, which is evidence that markets aggregate rather than reflect their users.
- **What could fake it:** contracts with different wording or resolution rules (*check:* match only identical events); deposit and fee frictions, which widen gaps but in no particular direction (*check:* test the gaps' direction by party, not just their size); prices taken at slightly different times (*check:* align on the same minute).
- **Decision rule:** the average gap, signed by party, has a 95% interval that excludes 0.

### Question 3: whose trades carry information? *(planned)*

- **Question.** When a trade moves the price, does the move last?
- **H0:** price moves from trades of every size last equally.
- **H1:** moves from large trades last, while moves from small trades partly reverse.
- **If H1:** informed money is concentrated among a few large traders, and small traders mostly add noise. That is the classic informed-vs-noise trader split, observable here trade by trade.
- **If H0:** size doesn't identify informed traders, so information is spread across the crowd.
- **What could fake it:** large trades clustering at news times, so the news moves the price, not the trade (*check:* compare trades within the same hour); large orders split into many small ones (*check:* group consecutive same-side trades).
- **Decision rule:** the share of the price move that reverses within 1 hour and within 1 day, by trade-size bin. The large-vs-small difference must have a 95% interval excluding 0.

### Question 4: do crowds over- or under-react to news? *(planned)*

- **Question.** After a scheduled political event (a debate, a big poll release), is the first price move the whole move?
- **H0:** after the first jump there is no predictable drift.
- **H1a, under-reaction:** prices keep drifting in the same direction. Crowds are slow to absorb news.
- **H1b, over-reaction:** prices partly reverse. Crowds overshoot.
- **If H0:** prices absorb public news at once, which is strong evidence that these markets are efficient.
- **If H1a or H1b:** a measurable, predictable error in how crowds digest political news, and its direction says which kind.
- **What could fake it:** other news arriving in the same window (*check:* compare with placebo times on days with no event); choosing only memorable events (*check:* use a complete calendar of scheduled events).
- **Decision rule:** the drift over 1–24 hours after the event, regressed on the first jump, compared with placebo times.

Together, the four answers say how far a political prediction-market price can be read as "the crowd's probability", and where it can't, whether the cause is the people or the plumbing.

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
