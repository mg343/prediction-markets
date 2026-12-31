# prediction_markets

## Mihir's research projects/ideas in prediction markets

## Projects

### [remaining_vote](remaining_vote/)

![Who gets to the answer first depends on what is public: Mississippi 2026 (market leads) and Pennsylvania 2024 (model leads)](remaining_vote/report/fig2_contrast.png)

*A project in the Sethi lab. Thanks to Andrew Gelman for early discussion of the idea.*

In the 2026 Mississippi Senate race, Colom led by 65 votes with 95.6% counted and trackers called it too close to call, yet Kalshi had him at about 90%. Where does that kind of confidence come from: public information, or something more?

**Status: finished.** Short paper: [report.pdf](remaining_vote/report/report.pdf). The answer depends on what is public:
- **When only county vote counts are public, the market is ahead.** Public models of the remaining vote caught up to Kalshi, not the other way round: across 7 close races they closed 86% of the gap within two hours. Nothing we saw requires private information. Traders were reading public numbers faster.
- **However, when the public can see what kind of ballots are left, a simple model is ahead.** In Pennsylvania 2024, a model using the state's public mail-ballot file called the race 1.5 to 3 hours before Kalshi, Polymarket or the NYT model. That is one race, so we treat it as an illustration.
- **Markets also move on other states' results.** Before a late-closing state has counted a single vote, its market drifts toward the way the night is breaking elsewhere: a median of about 5 points, in the right direction in 48 of 56 races across 2022, 2024 and 2026, and further the longer the state waits. Whether they move far enough is still open.

### [crowd_beliefs](crowd_beliefs/)

![Kalshi election markets a week before election day: how often contracts won at each price, by group](crowd_beliefs/instinct_testbed/results/partisan.png)

*A project in the Sethi lab.*

When a market says 70% a week before an election, does that thing happen 70% of the time? Across Kalshi's election markets: yes for primaries and foreign elections. In US general elections it doesn't: favourites of both parties won more often than their prices said. Because those races share a national swing, part of that swing also went unpriced. *Status: on hold while the next question is reframed.* The longer story is in [STORY.md](STORY.md).

## Next up

A question from the election-night work: **when an early state's polls close and its results come in, how far and how fast do markets for states that haven't reported yet move?** The idea is to measure the surprise in each early wave of results and test whether still-open markets react in proportion, in the window before their own first votes are counted.

**First answer (December 2026, 2026 races): yes, about half as far.** Take each competitive 2026 race at the moment its own first votes come in (from civicAPI, corrected for a 5–10 minute feed lag). Its Kalshi market has already moved the same way as the states already reporting in 18 of 22 races, typically about half as far (correlation +0.43). For example, the Maine Senate market moved 20 points toward the Democrat before Maine counted a single vote, while the reporting states had moved 15. For most states first votes arrive within minutes of poll close; a few, like Maine and Nevada, wait much longer and keep moving. 2024 points the same way but weakly. Details: [FINDINGS.md](https://github.com/mg343/prediction-markets/blob/instinct/remaining_vote/instinct_testbed/FINDINGS.md), Rounds 29–31.

<img src="remaining_vote/instinct_testbed/plots/xfirstvote.png" width="500">
