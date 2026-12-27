# crowd_beliefs testbed: findings

Working notes and results. Scripts are in this folder. Raw API caches go in `data/`, which is gitignored. Run with `../../remaining_vote/instinct_testbed/.venv/bin/python <script>`.

## Question 1: how do real-money crowds price political probabilities?

On election night we found favourites underpriced: they won more often than their price implied. Is that a general feature of how people price chances, or an election-night quirk? Prediction markets are an unusual place to test it:
- thousands of real-money probability statements on politics;
- every one resolves to a known yes or no;
- they run from hours to more than a year before resolution.

**Why it's interesting.**
- **Prospect theory** says people overweight small probabilities, which makes longshots overpriced and favourites underpriced.
- **A purely economic account** says favourites look underpriced because buying a 95¢ contract that pays $1 in a year ties up money for a small return. Then the gap should grow with time to resolution and shrink when the cost of capital is low.

The two accounts make different predictions, so the data can separate them.

**Fixed measure (set before looking at the data).**
- **Universe:** every settled binary Kalshi market in the Politics and Elections categories with at least 1,000 contracts traded (`fetch_markets.py`).
- **Price:** the daily close (bid/ask midpoint if both quoted, else last trade) at fixed horizons before close: 1 day, 1 week, 1 month and 3 months.
- **Calibration:** in 5¢ price bins, compare the share that resolved YES with the average price.
- **One-number summary:** the slope b in logit(P(YES)) = a + b·logit(price), fit by logistic regression with errors clustered by event.
  - b = 1: calibrated.
  - b > 1: prices are too timid, with favourites underpriced and longshots overpriced.
  - b < 1: prices are too extreme.
- **Money:** the average return per $1 from buying YES, or NO, in each price bin.
- **Splits, all pre-registered:**
  - horizon;
  - volume tercile;
  - election-outcome markets vs. other political events (policy, appointments, statements);
  - two-outcome vs. multi-outcome events.

**Amendment (made before seeing any results).** A 20-market test showed that many markets close well after their outcome is known. For example, Bolivia's presidential market sat at 99¢ for weeks between the vote and its close. Near close, a price of 98¢ often means "decided, waiting for settlement", not a belief.
- So the calibration slope uses only prices of 3–97¢, where the outcome is still open.
- Prices outside that range are shown in the plots but excluded from the slope.
- This uses only the price at the time (no look-ahead). Every observation it drops is beyond 3¢ or 97¢.
