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


---

## ~~Result: is partisanship what makes political crowds timid?~~ SUPERSEDED: see *Correction* below (the timing anchor was biased)

*Context: the original Question 1 above was found to be already answered (see `REVIEW.md`). This is the redesigned test. Its rules were committed (890f2d4) before the results were computed.*

**Data.** Kalshi election "who wins" contracts with ≥ 1,000 contracts traded, one contract per mirror pair, priced from the bid/ask midpoint only when both sides were quoted. Horizons count back from the day each outcome became clear.

| Group | Contracts (1 week) | Events | b at 1 week | b at 1 month |
|---|---|---|---|---|
| US general elections (D vs R) | 675 | 533 | **1.64** ± 0.26 | 1.53 ± 0.22 |
| US primaries | 1,520 | 600 | **1.11** ± 0.12 | 1.11 ± 0.14 |
| Foreign elections | 336 | 119 | **1.46** ± 0.33 | 1.14 ± 0.34 |

(b = 1 is calibrated; b > 1 is timid. Intervals are ±1.96 event-clustered standard errors.)

**Verdict under the pre-registered rule: H1 is not supported.**
- b(general) − b(primary) = +0.53 [+0.27, +0.89]: passes.
- b(general) − b(foreign) = +0.18 [−0.31, +0.61]: fails. Foreign elections are about as timid as US general elections.
- The 1-month results agree: +0.43 [+0.19, +0.74] passes, +0.39 [−0.02, +0.79] fails.
- Check 2 (volume) holds: general > primary in every volume tercile.
- **Check 1 (one national surprise) fails when done directly.** The slope-based version (b > 1 in both Democrat-favoured and Republican-favoured races) was misleading. A slope fit on a mix of D-side and R-side contracts blurs a one-sided shift into apparent timidity. The direct version asks whether favourites beat their price in both kinds of race:

| Cycle (1 week before the outcome was clear) | D-favoured: favourite won − price | R-favoured: favourite won − price | Democrats won − average D price |
|---|---|---|---|
| 2024 races (33) | −0.02 [−0.18, +0.13] | **+0.11** [−0.01, +0.21] | **−0.06** |
| 2026 races (430) | **+0.09** [+0.07, +0.11] | −0.03 [−0.07, +0.00] | **+0.06** |

Each cycle, the favourites of the party the national swing carried beat their prices; the other party's favourites did not. The direction flips between 2024 (a Republican year) and 2026 (a Democratic year). That is the fingerprint of a shared swing, not of timidity from partisanship. It also rules out a fixed partisan lean in the crowd, which would point the same way both years.

**What we learned.**
1. **Partisan identity is not what makes political crowds timid.** Where both parties face off, the miscalibration follows the year's national swing and changes direction with it.
2. **Political crowds are not inherently timid.** Within-party primaries are close to calibrated (b ≈ 1.1). Exploratory: this holds both for head-to-head primaries (b = 0.96) and for multi-candidate fields (1.12). Meanwhile general elections are timid in both formats (1.66 / 1.65), so contest format is not the cause.
3. **The miscalibration in general elections is an under-reaction to the shared national environment.** The market underpriced the seats of whichever party the swing favoured: in 2026, safe Democratic seats priced at ~90% won ~100%. This matches `remaining_vote` (Rounds 11–12), where election-night prices moved only ~40–45% of the way toward the year's swing.
   - Exploratory: a single shift per cycle in the regression does not absorb it (b stays at ~2.3). The shortfall is concentrated in the swing party's safe seats, not spread evenly.
4. **A caution for the literature.** Pooled calibration slopes for "political markets" (e.g. Le 2026) mix hundreds of races that share one national swing per cycle. The effective sample is a handful of cycles, so "political markets are timid" may largely be "markets under-react to national swings".

**Caveats.**
- Only two US cycles (2024 with 33 races, 2026 with 430). The 2024 half is thin.
- Foreign elections have wide intervals, and their mild timidity is unexplained.
- Groups are assigned by a keyword rule; a sample is in `results/partisan_groups_sample.csv`.
- Items marked exploratory were not in the pre-registered design.

**The open question this raises, about people:** do crowds neglect correlation? That is, do they price each race as if it were independent of the shared national signal? Correlation neglect is a documented bias in the lab (Enke & Zimmermann, 2019). Prediction markets would test it with real money and hundreds of linked contracts.

Outputs: `results/partisan.png`, `results/partisan_slopes.csv`, `results/partisan_decision.csv`, `results/partisan_groups_sample.csv`.


---

## Correction (2026-12-27): the Q1 timing anchor was biased, and the corrected result

**What was wrong.** A second contrarian review found that the horizon anchor was biased. "The day after the price last sat inside 3–97¢" depends on the realised price path: a contract measured a week before it leaves the band is one that is about to move toward its outcome.
- **Verified by simulation:** a perfectly calibrated market run through that anchor gives **b = 1.54 ± 0.09**, versus **1.00 ± 0.11** on a fixed date.
- **The fix:** `partisan.py` now counts back from each event's **peak-volume day**, an outcome-blind proxy for election day.

**Corrected results** (1 week before election day; b = 1 is calibrated):

| Group | b at 1 week | b at 1 month |
|---|---|---|
| US general elections (D vs R) | **1.74** ± 0.30 | 1.56 ± 0.25 |
| US primaries | **0.92** ± 0.13 | 0.99 ± 0.16 |
| Foreign elections | **0.95** ± 0.25 | 1.04 ± 0.38 |

**Pre-registered rule, checked point by point:**
- b(general) − b(primary) = +0.82 [+0.55, +1.18]: passes.
- b(general) − b(foreign) = +0.79 [+0.41, +1.20]: passes.
- 1 month: both differences have the same sign (+0.57 and +0.52; the second interval just touches 0).
- Check 2 (volume): general is above both comparison groups in the mid and high terciles; in the low tercile foreign is noisy (n = 45).
- **Check 1 (one national surprise) fails.** Re-run on the corrected panel:
  - 2026: Democratic favourites beat their prices by +0.12; Republican favourites fell short by −0.06.
  - 2024 (27 races): both sides' favourites beat their prices, Republicans' by more (+0.18 vs +0.06).
  - The 2026 miss is one-sided, which is what a single shared swing produces.

**Verdict: H1 is not accepted, but the substantive picture changes.**
- **Corrected:** political crowds are *not* timid in general. Within-party primaries and foreign elections are calibrated. The earlier statement that "foreign elections are about as timid" was produced by the biased anchor.
- **Only US general elections are miscalibrated.** They are the only group whose races share one national shock, so in this design partisanship and the shared swing can't be told apart: they occur together.
- The direct check points to the shared swing: in 2026 the market underpriced the swing party's favourites.
- **With effectively two cycles, this can't separate behavioural under-reaction from an unlucky draw**, since a calibrated forecast can also land in the tail. An answer about people needs a test that uses information available at the time (see README, next question).

## Question 2 (correlation neglect): answered by one number, so not run as designed

On 27 Oct 2026, a week before Election Day:
- The national seat ladder (KXDHOUSEWON) priced P(D ≥ 218) ≈ 0.91, P(≥ 242) ≈ 0.42 and P(≥ 254) ≈ 0.12. That implies a seat-count SD of about **14 seats**.
- The 334 priced district markets, treated as independent, imply an SD of **4.3 seats**.
- The variance ratio is **R ≈ 10**. Traders clearly priced the link between races, so correlation neglect (R ≈ 1) is rejected at a glance.
- The crowd got the *location* wrong: Democrats won 258 seats, beyond roughly the 90th percentile of the ladder.

The state-level design was also unworkable:
- Median final-week volume was about 600 contracts per state.
- Bucket prices summed to between 0.46 and 1.08.
- Only about 4 states had ≥ 3 contested districts.
- All 18 states share one national shock anyway.

**Takeaway:** the 2026 miss was not a failure to see that races move together. It was a failure on *where* the shared swing would land.

**Process lesson.** Before pre-registering, run a simulated calibrated market through the whole pipeline (it must return b ≈ 1), and check whether one existing number already answers the question.
