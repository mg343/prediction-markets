# prediction_markets

## Mihir's research projects/ideas in prediction markets

## Projects

### [remaining_vote](remaining_vote/)

![Mississippi Senate 2026, election night: public models vs Kalshi at each count update](remaining_vote/plots/ms_models_vs_kalshi.png)

*A project in the Sethi lab. Thanks to Andrew Gelman for early discussion of the idea.*

How much of a market's election-night confidence comes from public information, meaning the structure of the uncounted vote, and how much from information beyond it? The motivating case is the 2026 Mississippi Senate race: with 95.6% counted, Colom led by 65 votes and trackers called it too close to call, yet Kalshi had Colom at 92%. Because ballots are counted in a structured order (by county, precinct and vote type), the uncounted vote is not a random sample, and its lean may have been predictable from public data.

The plan is to build a set of public benchmark models of the remaining vote, from a simple county baseline to a hierarchical model with partial pooling and correlated errors, alongside existing live models such as the NYT Needle and the Washington Post model. We then compare them minute by minute with market prices. Encompassing tests, lead/lag event studies and calibration checks separate private information from better public processing, market frictions and overconfidence. Repeating this across many races asks whether market depth reduces noise or concentrates informed trading.

### [crowd_beliefs](crowd_beliefs/)

What do prediction-market prices actually measure: what a crowd honestly believes about the world, or those beliefs bent by human psychology and by the market's own plumbing? A price of 62¢ is usually read as "a 62% chance". That reading assumes people bet what they think rather than what they hope, judge small chances correctly, and that fees and locked-up capital don't distort the price. Political markets make this unusually testable. Every contract resolves, so beliefs can be scored against outcomes. The same races trade on venues with different crowds (Kalshi and Polymarket). Every trade is public.

The project asks four questions across the whole universe of political markets, each with one fixed, simple measure:
1. Are longshots overpriced and favourites underpriced, and is that psychology or the cost of tying up money?
2. Does who is in the crowd change the price of the same event?
3. Do large trades carry information while small trades revert?
4. How fast and how fully do prices react to news?
