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

## The questions

Each question uses the whole universe of markets with one simple, fixed measure, set before looking at the data.

1. **How do real-money crowds price political chances?** *(in progress)* Across every settled Kalshi politics and elections market, are longshots overpriced and favourites underpriced? If the gap grows with time to resolution, it is the cost of tying up money. If it doesn't, it is a misjudgment of small chances.
2. **Does identity bend beliefs?** *(planned)* On the same races, is one venue systematically more pro-Republican? Do the gaps persist when arbitrage would profit?
3. **Who moves prices?** *(planned)* Do large trades move prices for good, while small trades revert? Do traders pile onto their own side after bad news?
4. **How do crowds react to news?** *(planned)* After debates, polls and scandals: how fast do prices move, do they overshoot, and do they settle back?

Together, the answers say how far a political prediction-market price can be read as "the crowd's probability", and where it can't, whether the cause is the people or the plumbing.

## Where this comes from

This project grew out of [`remaining_vote`](../remaining_vote/), which asked whether election-night prices were explained by the public vote count. Its most general findings were about behaviour, not counting:
- favourites lost about a third as often as their prices implied, in both 2024 and 2026;
- markets under-reacted to the national swing;
- Kalshi and Polymarket agreed closely.

crowd_beliefs takes those patterns from election night to the whole lifetime of political markets.

## Working rules

- Each question must teach something about people or markets that someone outside election forecasting would find interesting.
- Breadth before depth: use every market available, and one fixed, simple measure.
- No bespoke models as yardsticks.
- One session per question, then a plain-language takeaway.

Working scripts, notes and results are in [`instinct_testbed/`](instinct_testbed/) (`FINDINGS.md`).
