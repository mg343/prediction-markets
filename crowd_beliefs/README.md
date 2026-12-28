# crowd_beliefs

![Kalshi election markets: how often contracts won at each price, by group](instinct_testbed/results/partisan.png)

*Kalshi election "who wins" contracts, priced one week before election day.*
- *Left: how often contracts at each price actually won. The dotted diagonal means prices matched reality: a 70¢ contract won 70% of the time.*
- *Right: one number per group for how far prices sat from reality (1 = accurate; above 1 = favourites underpriced).*

*US primaries and foreign elections sit on the diagonal. Only US general elections (Democrat vs Republican) are off: favourites were underpriced, and the 2026 miss followed that year's national swing. The difference from primaries is +0.82 (95% interval +0.55 to +1.18). The plain-language story is in [`STORY.md`](../STORY.md).*

What prediction markets reveal about how people form and price beliefs, with politics as the setting.

This project is separate from `remaining_vote`, which was about election-night counting and is now closed (`remaining_vote/instinct_testbed/POSTMORTEM.md` explains why).

**Working rules.**
- Each question must teach something about people or markets that someone outside election forecasting would find interesting.
- Breadth before depth: use every market we can get, and one fixed, simple measure.
- No bespoke models as yardsticks.
- One session per question, then a plain-language takeaway.

**Questions.**
1. *How do real-money crowds price political probabilities?* Are longshots overpriced and favourites underpriced across every settled Kalshi politics market? Is that a misjudgment of small chances, or the cost of tying up money until a contract resolves? (in progress)
2. *Does identity bend beliefs?* The same races on Kalshi and Polymarket, which have different crowds. (planned)
3. *Who moves prices?* Do large trades carry information, and do small trades revert? (planned)
4. *How do crowds react to news?* Speed, overshoot and settling after debates, polls and scandals. (planned)

Working scripts, notes and results are in [`instinct_testbed/`](instinct_testbed/) (`FINDINGS.md`).
