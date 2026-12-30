# crowd_beliefs testbed: findings

Working notes and results. Scripts are in this folder. Raw API caches go in `data/`, which is gitignored. Run with `../../remaining_vote/instinct_testbed/.venv/bin/python <script>`. Which script does what: [`SCRIPTS.md`](SCRIPTS.md).

## How to read this file

> **Correction (29 December 2026).** Several sections below cite remaining_vote's election-night result as "late states absorb only about a third (or 40–45%) of the national swing". That figure is withdrawn; see the note at the end of this file. The results of this project's own tests (Q1, Q2, Q3 and the two-habits test) are unaffected. Only the link to election night is weaker.

Sections are in the order they were written. Two of them are superseded and kept for the record. In order:

1. **Original Question 1: calibration of all political markets** (`calibration.py`; checks in `robustness.py`). *Why:* election night showed favourites underpriced; is that general? → *Abandoned before write-up:* a contrarian review ([`REVIEW.md`](REVIEW.md)) found the question already answered (Le 2026; Bürgi, Deng & Whelan 2025) and the horizon test unable to separate psychology from plumbing.
2. **Redesigned Question 1: is partisanship the cause?** (`partisan.py`). *Superseded by 3.* It said foreign elections were as timid as US general elections, so partisanship looked ruled out.
3. **Correction: the timing anchor was biased.** A second review showed the anchor made even a perfectly calibrated simulated market look timid. → **Corrected: primaries and foreign elections are calibrated; only US general elections are timid, and the 2026 miss follows the national swing.** Partisanship and the shared swing can't be separated in this design.
4. **Question 2: do traders neglect that races are linked?** *Why:* the miss follows a shared swing. → **No: the national seat ladder is about 3 times wider than independent races would give.** The crowd got *where* the swing landed wrong, not the fact that races are linked. → Leads to Question 3 (does national news reach linked markets late?), designed in [`../README.md`](../README.md) and not yet run.

## ~~Question 1 (original): how do real-money crowds price political probabilities?~~ ABANDONED: already answered in the literature (see `REVIEW.md`)

*`calibration.py` was run on this design, but its output was never written up as a result: a review found the question already answered and the test unable to separate its two explanations. The pre-registered checks (`robustness.py`) were not reported. The design is kept because the redesigned Question 1 below reuses its market universe and 3–97¢ rule.*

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

**So what.** "Political crowds are timid" is too broad: the timidity is confined to the one group whose races share a national swing. The next question asks whether traders see that link (Question 2).

## Question 2 (correlation neglect): answered by one number, so not run as designed

**Why this step.** The corrected Question 1 found that general-election miscalibration follows a swing shared by all races. A natural explanation about people is that traders price each race as if it were independent (correlation neglect, a documented lab bias). That can only be seen in contracts about many races at once, such as seat counts.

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

**So what.** Together with Question 1, this narrows the timidity to how big the shared swing turns out to be. Question 3 asks whether that is because national news reaches linked markets slowly (design in `../README.md`).

**Process lesson.** Before pre-registering, run a simulated calibrated market through the whole pipeline (it must return b ≈ 1), and check whether one existing number already answers the question.


---

## Q3 step 0: simulated null for the news-diffusion test (`diffusion_sim.py`)

**Why this step.** Q1's first timing rule made a calibrated fake market look timid. So before touching real data for Q3, we ran the planned measurement on synthetic markets where the true answer is known.

**Setup.** 300 simulated studies, each with 25 events and 20 linked markets. In each:
- a national swing moves as an hourly random walk, with a jump at each event;
- linked and headline prices are exact win probabilities, so they are up to date by construction;
- prices move in 1¢ ticks, and thin markets print a candle in only 15% of hours.

| Scenario | Quick measure (forward-filled prices) | Clean measure (printed prices only) |
|---|---|---|
| A: up to date, perfect data | γ = −0.00 | γ = −0.00; false alarms 2% |
| B: up to date, thin markets | **γ = 0.61** (false alarms 100%) | **γ = −0.00**; false alarms 5% |
| C: half the news arrives late (true 0.5) | γ = 0.78 | **γ = 0.46**; detected 100% |

**So what.**
- Without this check, Q3 would almost certainly have "found" slow diffusion that was purely an artefact of thin markets not trading every hour.
- The clean measure has the right false-alarm rate and enough power with about 25 events.
- The H0 threshold was loosened from 0.15 to 0.20 before any real data, because 0.15 left a truly up-to-date market inconclusive about 40% of the time.
- The 4 Nov 2025 puzzle survives the clean measure: post-news drift of +0.026 probit, against +0.027 with the quick measure, across 9 linked markets with at least two traded hours.

**Next.** Build the timestamped event list, then pull hourly candles around each event.

## Q2 reproducibility (`q2_ladder.py`)

Q2's numbers now come from a script in the repo:
- The ladder implies a mean of 238 seats with an SD of 14.2.
- The 334 priced districts, treated as independent, imply an SD of 4.3.
- The variance ratio R is **11** with a fitted normal, consistent with the ≈10 reported above.


---

## Q3 result: news diffusion across linked markets (`q3_diffusion.py`)

**Why this step.** Election night showed partial pass-through of the national swing in three years. Q3 asked whether national news in the months before an election reaches thin linked markets (68 statewide 2026 Senate and governor races) at once, or drifts in over days.

**What happened.** The test ran as committed: 9 events, 8 in the primary sample, after the 3 events with inferred dates were dropped before any results were seen. But the headline markets (House and Senate control) barely moved on most nights:

| Event | House control move (¢ near 50¢) | Senate control move |
|---|---|---|
| 4 Nov 2025 (NJ/VA governor, Prop 50, NYC) | **+12.5** | +3.5 |
| TN-7 special (Dec 2025) | +1.3 | +3.4 |
| GA-14 first round (Mar 2026) | 0.0 | +2.0 |
| NJ-11 primary (Feb 2026) | 0.0 | +1.1 |
| GA-14 runoff + WI Supreme Court (Apr 2026) | −0.6 | −0.4 |
| WI Supreme Court + FL specials (Apr 2025), AZ-7, TX-18, NJ-11 special | 0.0 | 0.0 |

**Pre-registered verdict: inconclusive.**
- Primary γ = −0.26 [−0.50, −0.02]. It doesn't meet H1, and it doesn't meet H0's bound.
- The negative sign comes from linked markets drifting on nights when the headline was flat (e.g. Wisconsin April 2025: the headline didn't move and linked markets rose ~0.1 probit over the week). With almost no variation in the news, the slope is not meaningful.
- The placebo and tradeable versions blow up for the same reason: spread costs divided by near-zero news.

**So what.** Off-cycle elections in 2025–26 were mostly not surprises, consistent with Kalshi's special-election markets pricing them close to the result. They therefore can't show how surprises are absorbed. Q3 stops here rather than being stretched; a valid test would need a period with more genuine surprises. The project's robust result remains the election-night partial pass-through, which held in 2022, 2024 and 2026.


---

## Design (written before running): is the general-election mispricing just one unpriced national swing? (`unify.py`)

**Why this step.** Two results are significant. On election night, late states absorb only about a third of the national swing (remaining_vote, pooled over three years). Before election day, only US general elections are mispriced (b = 1.74 against 0.92 for primaries), and the 2026 miss ran toward the swing party. If these are one habit, the pre-election mispricing should be *nothing but* a shared swing the market didn't price.

**Real-world grounding.** A week before the 2026 election, Democratic favourites won 12 points more often than their prices said, and Republican favourites fell 6 points short. That is what one unpriced Democratic swing looks like.

**Test.** For general-election contracts a week before election day (Democrat side; corrected panel), regress whether the Democrat won on the Democrat's price, on the probit scale, **with one shift per election year** (the national swing the market missed):
P(D wins) = Φ(c_year + b · Φ⁻¹(price)).
- **H0 (one habit):** once each year's shift is allowed, b = 1. Prices were right except for a single shared swing. The pre-election miss and the election-night under-reaction are the same thing.
- **H1 (two things):** b > 1 even after the shift. On top of the swing, general-election prices are squeezed toward 50/50. That is a second, separate habit, the "underconfidence" the literature reports.
- **Decision rule:** H0 if the 95% event-cluster bootstrap interval for b includes 1. H1 if it lies above 1. The 1-month horizon must agree.
- **Simulated null first:** generate prices that are right except for a shared yearly shift. The fit must return b ≈ 1.
- **Caveat:** 2024 contributes only ~27 races. The test is effectively about 2026.


### Result: not one habit; there are two (`unify.py`)

| Horizon | b without a year shift | b with one shift per year | 95% interval (with shifts) |
|---|---|---|---|
| Simulated null (truth b = 1) | | 1.02 | 0.86–1.18 |
| 1 week before election day | 1.77 | **1.99** | 1.55–3.22 |
| 1 month before | 2.12 | **2.94** | 2.46–3.83 |

**Verdict: H1.** The interval lies above 1 at both horizons.

**What the numbers mean, grounded.** A week before the 2026 election:
- Republican favourites were priced at about 86% and won 80%.
- Democratic favourites were priced at about 87% and won 99%.

A single Democratic swing big enough to explain the Democratic side (shift ≈ +1.1 on the probit scale) would have made a Republican favourite priced at 86% roughly a coin flip. Yet 80% of them still won. So the swing hit the competitive races, while safe seats on *both* sides were safer than their prices said.

**So what.** Two separate things are happening in general-election prices:
1. **One unpriced national swing**, the same as the election-night finding that markets absorb only about a third of it.
2. **On top of that, prices squeezed toward 50/50**: favourites of both parties were more secure than priced. This is the "underconfidence" the literature reports, and here it appears in general elections but not in primaries or foreign races.

**Open question.** *Why* general elections alone are squeezed. Partisanship can't be separated from the shared swing here; both are present only in general elections. One reading that fits both habits: traders treat the national swing as a big, uncertain risk to every seat beforehand (so safe seats look less safe), then under-react when the swing actually arrives. That is an interpretation, not a test.

**Caveat.** 2024 contributes about 27 races, so the year shifts are effectively one 2026 shift plus a small 2024 one.


---

## Correction (29 December 2026): the election-night "third of the swing" is withdrawn

Sections above (Q1 point 3, Q3's "Why" and "So what", and the two-habits design and result) lean on remaining_vote's claim that on election night late-closing markets absorbed only about a third of the national swing, with full absorption rejected in each of 2022, 2024 and 2026. That claim is withdrawn (details in [`../../remaining_vote/instinct_testbed/FINDINGS.md`](../../remaining_vote/instinct_testbed/FINDINGS.md), correction of the same date). In short:
- the share divided each race's pre-close move by the move to the final 0/1 result, but an efficient market at poll close should not know that result, so a share below 1 is expected even when pricing is efficient;
- the direction of the swing was set from final outcomes;
- late races in one year share the swing still to be revealed, so the race-level p-values overstate the evidence; there are about three observations, one per year.

**What still holds from election night.** Late markets react to other states' results before their own count: they moved toward the year's swing in 48 of 56 races with a clear move, a median of about 5 points. Whether they moved far enough is open.

**What this changes here.**
- The pre-election results are unaffected: only general elections are mispriced, and b is about 2 after one shift per year (interval 1.55–3.22).
- "Habit 1" (a shared national swing the market did not price) still describes the pre-election data, through the year shifts. It can no longer be called "the same as the election-night finding", because election night no longer shows that the swing was under-priced.
- The reading "traders under-react when the swing arrives" is now an untested idea, not something election night shows.
