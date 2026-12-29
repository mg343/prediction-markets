# prediction_markets

## Mihir's research projects/ideas in prediction markets

**Start with [STORY.md](STORY.md)**: a five-minute, plain-language account of what we asked, what we found and why each step led to the next. The two projects below are one arc around a single question: **when people bet real money on elections, does the price use all the public information available, and if not, what kind does it miss?** `remaining_vote` asked it on election night; `crowd_beliefs` asks it in the months before.

## Projects

### [remaining_vote](remaining_vote/)

![Mississippi Senate 2026, election night: public models vs Kalshi at each count update](remaining_vote/plots/ms_models_vs_kalshi.png)

*A project in the Sethi lab. Thanks to Andrew Gelman for early discussion of the idea.*

How much of a market's election-night confidence comes from public information, meaning the structure of the uncounted vote, and how much from information beyond it? The motivating case is the 2026 Mississippi Senate race: with 95.6% counted, Colom led by 65 votes and trackers called it too close to call, yet Kalshi had Colom at about 90% (midday the day after the election, as counting continued). Because ballots are counted in a structured order (by county, precinct and vote type), the uncounted vote is not a random sample, and its lean may have been predictable from public data.

We compared market prices minute by minute with public models of the remaining vote, then tested market behaviour across 143 races in 2024 and 2026. **Finished. Finding:** election-night markets beat the official call by hours, but they were slow to use information that isn't on the scoreboard, and they underpriced favourites. Prices settled about 2 hours before the AP call, and a public county model caught up to the market rather than the reverse. But three things went the other way, each seen in two races or two election years. Favourites won more often than their prices said (in 2024 and 2026, but not in a 2022 check on Polymarket). Markets moved only part of the way toward the national swing shown by earlier states: about a third pooled over 74 races, with full absorption rejected at p < 0.05 in each of 2022, 2024 and 2026, the one pattern that held in all three years. In Pennsylvania 2024 they priced the public ballot-type information 1.5–3 hours late. Nothing observed requires private information. Short paper: [report.pdf](remaining_vote/report/report.pdf).

### [crowd_beliefs](crowd_beliefs/)

![Kalshi election markets a week before election day: how often contracts won at each price, by group](crowd_beliefs/instinct_testbed/results/partisan.png)

*Primaries and foreign elections sit on the diagonal (prices matched reality). Only US general elections are off: favourites won more often than priced.*

What do prediction-market prices actually measure: what a crowd honestly believes about the world, or those beliefs bent by human psychology and by the market's own plumbing? A price of 62¢ is usually read as "a 62% chance". That reading assumes people bet what they think rather than what they hope, judge small chances correctly, and that fees and locked-up capital don't distort the price. Political markets make this unusually testable. Every contract resolves, so beliefs can be scored against outcomes. The same races trade on venues with different crowds (Kalshi and Polymarket). Every trade is public.

Existing work reports that political markets underprice favourites and overprice long shots: prices sit too close to 50/50. **Question 1** found that, measured properly, Kalshi's within-party primaries and foreign elections are calibrated, and only US general elections are off (difference from primaries +0.82, 95% interval +0.55 to +1.18). **Question 2** found that traders do price the link between races: the national House seat market is about 3 times wider than independent races would imply. **Question 3** (does national news reach state markets slowly in the months before?) couldn't be answered: the 2025–26 off-cycle elections held almost no surprises. **A final check** split the general-election mispricing into two habits: part of the shared national swing goes unpriced, and favourites of both parties are priced too close to 50/50. **Overall answer** (with remaining_vote, in [STORY.md](STORY.md#8-the-answer)): prices use visible, local information fast and under-use information shared across many races.
