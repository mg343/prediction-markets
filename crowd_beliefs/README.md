# crowd_beliefs

![Kalshi election markets: how often contracts won at each price, by group](instinct_testbed/results/partisan.png)

*Kalshi election "who wins" contracts, priced one week before election day. Left: how often contracts at each price actually won. On the dotted diagonal, a 70¢ contract wins 70% of the time. Right: one number per group for how far prices sat from reality (1 = accurate).*

*A project in the Sethi lab.*

**The question.** When a market says 70% a week before an election, does that thing happen 70% of the time? This is the same question as [`remaining_vote`](../remaining_vote/), asked before election night instead of during the count.

**What we found.**
- **Primaries and foreign elections:** prices matched reality.
- **US general elections (Democrat vs Republican):** prices were off. Favourites won more often than priced; the gap from primaries is +0.82 on the scale above (95% interval +0.55 to +1.18).
- **Two parts to that miss.** Part of the shared national swing went unpriced. Even allowing for that, favourites of *both* parties were priced too close to 50/50. A week before the 2026 election, Democratic favourites priced around 87% won 99%, and Republican favourites priced around 86% still won 80%.
- **Traders do know races move together.** The national House seat market was about 3 times wider than it would be if races were independent.
- **One question couldn't be answered.** We asked whether national news reaches state markets slowly in the months before an election, but the 2025-26 off-cycle elections held almost no surprises to test it on.

**Status.** On hold while the next question is reframed. The plain-language account of both projects is in [`STORY.md`](../STORY.md).
