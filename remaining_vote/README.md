# remaining_vote

![Mississippi Senate 2026, election night: public models vs Kalshi at each count update](plots/ms_models_vs_kalshi.png)

*Mississippi Senate 2026, election night. Green: Kalshi's chance that Colom wins. Other lines: three public models' P(Colom wins), recomputed at every count update (ticks) from what was public then; stars: NYT's live model as published (*these two stars show the Hyde-Smith side by mistake; NYT's own P(Colom) was about 25% and 38%, see the close-race section of [`instinct_testbed/FINDINGS.md`](instinct_testbed/FINDINGS.md)*). Background bars: each candidate's share of votes counted. Made by [`models.py`](models.py) (see part 9 below). The raw data view is [`plots/ms_data_overview_night.png`](plots/ms_data_overview_night.png), made by [`data.py`](data.py).*

How much of a single market's election-night confidence comes from public information (the structure of the uncounted vote), and how much comes from information beyond it?

*A project in the Sethi lab. Thanks to Andrew Gelman for early discussion of the idea.*

## Where this ended up (status: finished)

This README is the original design plus the first Mississippi steps. The project then went broad (143 races, two years) and finished. In brief:

- **Why:** a 65-vote lead priced at about 90% looks like either clairvoyance or overconfidence. Prediction markets let us test which, because on election night the outcome is already fixed, prices are timestamped to the minute, and what the public count implied can be computed at every update.
- **What we found:** election-night markets **beat the official call by hours, but were slow to use information that isn't on the scoreboard, and underpriced favourites.**
  - *Beating the call (and a county-level model):* a public county model catches up to the market (40% of the gap closes within 15 minutes, 86% within 2 hours), not the other way round. In liquid 2026 markets, prices settle a median of about 2 hours before the AP call.
  - *Reacting to other states:* before their own count starts, late-closing markets move toward the national swing that earlier states show. Across 74 races in 2022, 2024 and 2026, the median move was about 5 points, and 48 of the 56 races that moved more than 2 points moved the right way. Whether they moved far enough is not established. An earlier version said they moved only 40–45% of the way; that compared the move with the final result, which a market cannot know at poll close, so it is withdrawn (correction of 29 December 2026 in [`instinct_testbed/FINDINGS.md`](instinct_testbed/FINDINGS.md)).
  - *Slow and underpriced* covers two separate observations, each resting on about two independent cases:
    1. Favourites win more often than their prices say (2024 and 2026).
    2. Information that takes work to use is priced late. In Pennsylvania 2024, a simple model that knew which ballots were left (mail vs. Election Day) called the race 1.5–3 hours before the markets. In Mississippi, the market priced about a fifth of the late-ballot shift. Both races were studied after the result was known.
  - *For someone reading the price on election night:* a 70–90% favourite is a little safer than it looks, and a late-closing state's price already reflects some of what the early states show.
- **What we did not show:** any private information. Nothing observed requires it.
- **Not done:** the hypotheses and decision rules were not written down before the data were examined, and no simulated "no-effect" check was run. That is why the later work drifted into model building ([`instinct_testbed/POSTMORTEM.md`](instinct_testbed/POSTMORTEM.md)).
- **What it led to:** do political prices understate favourites in the months before an election too, where most people see them? That is [`../crowd_beliefs/`](../crowd_beliefs/).

**Where to read:** [`../STORY.md`](../STORY.md) (plain-language arc), [`report/report.pdf`](report/report.pdf) (short paper), [`instinct_testbed/FINDINGS.md`](instinct_testbed/FINDINGS.md) (every step, with an arc map at the top), [`instinct_testbed/SCRIPTS.md`](instinct_testbed/SCRIPTS.md) (which script does what).

**What already exists.** Most tests of prediction-market accuracy compare prices with outcomes weeks or months later (Wolfers & Zitzewitz 2004; Snowberg & Wolfers 2010; Page & Clemen 2013). Election night is different: the state of the world already exists, and the benchmark can be computed at every count update.

## Background

The day after the election this year, the Mississippi Senate race was still as close as a race gets. With 95.6% of the vote counted, Scott Colom had 462,857 votes and Cindy Hyde-Smith had 462,792, a gap of 65 votes out of more than 925,000. Roughly 40,000 votes were still uncounted, hundreds of times the margin. News trackers called it too close to call. Kalshi had Colom at about 90% (89% at the 12:42pm ET update; it had reached 92% that morning).

At first glance, those two views contradict each other. If you treat the remaining 40,000 votes as a random handful from the state, they should split almost exactly like the votes already counted, and a 65-vote lead is a coin flip. So why would anyone pay 92 cents for a Colom win?

## The key observation

The remaining votes aren't a random handful. Votes are counted in a structured order. Some counties report faster than others. Mail ballots, early votes, and same-day votes are often counted at different times, and they lean differently because different kinds of voters use each method. Within a county, some precincts come in later than others. So by 95.6% counted, the uncounted 4.4% is a specific set of ballots from specific places, and those places have known voting patterns.

If the outstanding ballots came mostly from counties that had been voting heavily for Colom, a 65-vote lead was really a lead of several hundred or a few thousand once those ballots were in. The easily accessible trackers may have been showing the current count, but the market, in line with Gelman's research on smart money, may have been pricing the projected final count.

## The question

Is the market's confidence on election night explained by the structure of the remaining vote, meaning which ballots were still uncounted and how those places had voted? Or was the market using information beyond the public count?

The question matters because the two answers say very different things about markets. If a careful model of the remaining vote also reaches about 92%, the market wasn't doing anything mysterious. It was doing public arithmetic faster than the people reporting the count, and the "information aggregation" was mostly speed. If the model says something like 65% while the market says 92%, then either the market knew something the public count didn't show, or it was overconfident. Telling those two apart is a second step.

It's also a question at the center of Gelman's work: drawing conclusions about a whole population from a sample that isn't random, while being honest about how uncertain the answer still is.

### The core hypothesis (smart money = public information)

Gelman distinguishes smart money from dumb money. The clearest smart-money trader on election night watches the live county counts, knows how those counties have voted before, and runs the numbers through an established public model to get a P(win). If the market's confidence comes from that kind of trader, then **at every count update, Kalshi's price should be close to one-to-one with what a good public model gives from the published count**, allowing a short lag for traders to react. Persistent gaps that public models can't close point to information beyond the count, frictions, or overconfidence. Everything below is a way of testing this one claim.

## Methodology

The methodology is built from five basic components. Each one can be done crudely first and refined later, and each answers a different sub-question:

1. **Public benchmark.** What would a careful observer with only public information believe at each moment? We answer this with a set of models of the remaining vote.
2. **Data.** Can we reconstruct the night? We need the count, the public forecasts and the market price, all on one shared clock.
3. **Comparison.** How closely did the market track the public benchmark, and who moved first?
4. **Interpretation.** If the model says X and the market says Y, what does the gap mean, and how much of it is private information?
5. **Market structure.** When *should* a market track public information at all, and does that depend on how big the market is?

Component 6 repeats everything across many races, because one race is an anecdote.

### 0. Framing: nowcasting, not forecasting

It helps to be precise about what's uncertain on election night. A normal election forecast predicts a future event: how people *will* vote. On election night the outcome is already fixed, because the votes have been cast and are sitting in ballot boxes and mail trays. The only uncertainty is about *what's inside the ballots that haven't been counted yet*. That's a nowcasting problem: estimating a quantity that already exists but hasn't been fully observed.

This framing makes "private information" concrete. On election night it can only be one of two things:

- **Knowledge of uncounted ballots.** Some people see parts of the remaining vote before it's published: campaign precinct watchers, county election officials, local reporters at counting centers, and campaigns with their own tabulations.
- **Better processing of public data.** Others see nothing private but do better arithmetic on what's public. They might use precinct-level detail instead of county totals, know which vote types are still out, or simply compute faster than the trackers.

In the price, both look the same: the market is "ahead" of the public models. Separating them is part of component 4. A good benchmark (component 1) shrinks the second category, because the more carefully we process public data, the less of the gap can be explained by better processing.

### 1. The public benchmark: models of the remaining vote

The goal is a *set* of models, each using only information that was public at the time, that output P(win) at every moment of the night. We use several models rather than one for two reasons. First, no single model is "the" public view. Second, the spread between reasonable models measures how much the public information itself was open to interpretation. If careful models disagree by ±10 points, a market 5 points away from one of them tells us nothing.

The models come in three tiers, from simplest to most sophisticated.

**Tier 1: simple baseline (ours).** A transparent, almost mechanical rule built from the last couple of elections. For each county:

- **remaining votes** = expected turnout (past turnout, scaled to this year's registration or early vote) − votes counted so far;
- **remaining lean** = the county's share so far, or its last-election share shifted by the statewide swing observed so far tonight.

Multiply and add across counties to get a projected final margin. Take the uncertainty from how wrong this exact rule was when it was applied to past elections. This tier is roughly what a "naive public" trader with a spreadsheet could have computed. If the market matches even this, the market's confidence needs no explanation at all.

**Tier 2: hierarchical model (ours, Gelman-style).** The careful version, built in three parts.

- *Remaining ballots R<sub>c,t</sub> per county c at time t.* We run this in two modes and keep them separate.
  - **Real-time mode** estimates turnout from past elections, registration, and early-vote/mail-return data available that night. This is what a trader could actually have known.
  - **Oracle mode** uses final certified totals, so R = final − counted. This removes turnout uncertainty and isolates how much the *lean* mattered. It checks the method rather than predicting in real time.

  The gap between the two modes shows how much of the uncertainty is about *how many* ballots remain versus *how they lean*.
- *Remaining lean.* We model the remaining share for one candidate as the share so far plus a late-vote shift:

  logit(*p<sub>c,t</sub><sup>rem</sup>*) = logit(*p<sub>c,t</sub><sup>counted</sup>*) + δ<sub>c</sub> + ε<sub>c,t</sub>

  - δ<sub>c</sub> is the typical early-to-late shift, learned from past elections. Where ballot-type data exists, it's modeled per type (mail, early, election day) and weighted by the mix still outstanding.
  - **Partial pooling.** County parameters are pooled across similar counties (grouped by region, urbanicity, past partisanship and ballot-type mix). A county with only a sliver reported has a noisy share so far, so it borrows strength from its neighbors instead of being trusted on its own numbers. This is the core Gelman technique and where most of the modeling care should go.
  - **Unreported counties** get the previous comparable race's result shifted by tonight's observed swing.
- *Simulation.* Draw turnout and lean from their uncertainty ≥10,000 times. For each draw, add the simulated remaining votes to the current count and record the winner. The share of draws a candidate wins is the model's probability.

  **Errors must be correlated.** If each county's error is drawn independently, the errors cancel out across counties and the model becomes badly overconfident. In reality, late ballots tend to miss in the same direction everywhere (for example, if mail ballots are bluer than expected, they're bluer everywhere). So the simulation needs a shared shock at the statewide, regional or ballot-type level. That choice can move the final probability a lot, so we report results under several correlation assumptions rather than pick one.

**Tier 3: existing state-of-the-art live models.** Professional newsrooms already build election-night models, and they are the strongest public benchmark. We won't train a new model from scratch: it isn't the research question, and it's unlikely to beat models refined over many cycles. Instead we either rerun open-source models on historical count snapshots or use their archived outputs. We'd retrain something only if a race type has no existing model. Candidates (whether code and archives are available is still to be verified):

- **NYT Needle.** Precinct-level, with published methodology. It's the best-known public probability on election night, so it's the most natural "what the public was told" series.
- **Washington Post election-night model.** Open source, I believe (`elex-live-model`). If so, it can be rerun on any snapshot of the count, which means we wouldn't depend on archived outputs at all. That would make it the most useful benchmark for historical races.
- **Decision Desk HQ.** Publishes projections and race calls.
- **AP and the network decision desks.** These give race *calls*, not probabilities. They're still useful as event timestamps: "at time *t* the public was told it's over." The market's behavior just before a call is especially informative.

**Is the county the right unit?** The default plan works county by county, because county totals are what is reported and archived most reliably. But that may be the wrong level of detail, and the choice isn't neutral. Finer units are:

- **county × vote type** (mail / early / election day). Different kinds of voters use each method, and they're counted at different times, so this is often the biggest driver of late shifts (the "red mirage / blue shift" pattern).
- **precinct or reporting unit.** This is what the NYT Needle uses. Within a county, the precincts still out may be very different from those already in.

A coarse model hides exactly the structure that makes the remaining vote predictable, so a county-only model may *understate* what was publicly knowable. In that case we would wrongly credit the market with private information when it was just using finer public data. To test this, run the models at different levels of detail. If the finer models move toward the market, part of the apparent "private" gap was an artifact of the coarse model.

### 2. Data: three series on one clock (likely the bottleneck)

The analysis needs three time series that line up minute by minute. Finding them, especially for past races, is probably the hardest practical part of the project.

| Series | Role | Sources |
|---|---|---|
| Raw counts (county, ideally × vote type / precinct) | Input to our models | State Secretary of State feeds, archived tracker snapshots, Wayback Machine captures |
| Public forecasts | Benchmark | Archived Needle/DDHQ outputs, or recomputed by rerunning open-source models on count snapshots |
| Market prices | Object of study | Kalshi export (trades, bid/ask, volume); Polymarket as a second market where it exists |

- **Alignment.** Stamp every update with when it became *publicly visible*, not the time printed in the feed. These can differ by minutes, and minutes are exactly the scale at which we'll measure whether the market "led." Then resample everything to a common grid (e.g. 1 minute) and carry the last value forward. Counts and forecasts update in jumps while prices move continuously, so record when each jump happened. Those moments are the events in the event study in component 3.
- **Resolution rules.** Record exactly how each contract settles: certification, the outcome of a recount, or a named outlet's call. In a 65-vote race, part of the price may reflect recount or litigation risk rather than the count itself, and a contract that settles on certification can't be compared directly with a model of election-night totals.
- **Coverage risk.** Live result pages overwrite themselves, so snapshots from past nights may not exist for many races. If that's the case, part of the project becomes *prospective*: building scrapers that are ready to record counts, forecasts and prices on upcoming election nights. That's slower, but it gives cleaner data than anything reconstructed.

### 3. Comparison at each timestamp

At each time *t*, compare the market price with each model and with the ensemble of models.

**Hypothesis.** If election-night information is essentially public, the market should track the public models closely. A visible "blue wave" across the counties that have reported, for example, is something every trader and every model can see at once. This should hold especially when the market is large and widely traded, so that the price reflects many participants rather than a few people with inside knowledge. A tight match supports the idea that market "information aggregation" on election night is mostly speed at public arithmetic.

Metrics:

- **Correlation, with care.** Price and model both converge to 0 or 1 as the count finishes, so correlation in raw levels is inflated: almost any two sensible series look highly correlated by the end of the night. To avoid fooling ourselves, compute correlation on the logit scale, on *changes* rather than levels, and only in windows before the race is effectively decided.
- **Gap.** The mean and absolute gap, market − model, in logit space. The mean says whether the market is systematically more confident; the absolute gap says how far apart the two typically are.
- **Lead/lag.** Two ways of asking who moved first:
  - an *event study* around each count update: did the price move *before* the update (anticipation, suggesting the market knew what was coming) or *after* it (fast processing of public news)?
  - *cross-correlation* of the two series, finding the time shift at which they agree best.
- **Accuracy.** Once outcomes are known, compute Brier score and log loss (two standard error scores for probability forecasts; lower is better) for the market and each model as a function of time before the race is called. This shows who was right and when.

Before any of this, clean the price. Fees, the bid-ask spread, the favorite-longshot bias (long shots tend to be overpriced, favorites underpriced) and thin late-night liquidity all push the price away from a pure probability. Use the mid-price and carry the spread as an uncertainty band.

### 4. Interpretation: the model says X, the market says Y

This is the second half of the picture. Suppose the county model says 70% and Kalshi says 92%. A gap does **not** automatically mean private information. There are at least six possible sources:

1. **Private information.** Someone knows what's in the uncounted ballots.
2. **Better public processing.** Traders use finer detail or faster arithmetic than our models (see "Is the county the right unit?").
3. **Model error or disagreement.** Our models are simply wrong, or they disagree among themselves.
4. **Market frictions and biases.** Fees, spread, favorite-longshot bias, risk aversion, limits to arbitrage (traders who see a mispricing may not have the capital or appetite to correct it), and thin liquidity.
5. **Resolution and recount risk.** The contract settles on something other than the election-night count.
6. **Overconfidence or noise.** Traders are simply too sure.

The job is to separate these. Ways to quantify private information:

- **Public envelope.** Shade the range spanned by the reasonable public models. If the market sits inside it, there's no evidence of private information: the market just picked a point within the public range.
- **Encompassing test** (does one forecast add anything once you know the other?). Regress the outcome on logit(model) and logit(market) together, pooled over races and timestamps with errors clustered by race (in the style of Fair–Shiller). If the market gets weight beyond the model, it contains information the public models don't. If all the weight goes to the model, the market's deviations were noise.
- **Information in bits.** Compute the market's log score minus that of the best public model, averaged over races. This turns "how much private information" into a number: bits of extra information per race. It's a natural unit for comparing races and markets.
- **Does the gap predict the next batch?** If the market − model gap at time *t* predicts which way the next count update leans, the market knew something about the ballots before they were published. If it doesn't, the gap is noise.
- **Information vs. overconfidence.** When the market is more confident than the model, does the favorite win at the *market's* implied rate or at the *model's*? Pooled across races, this is a calibration test on Δ = market − model. Winning at the market's rate means the extra confidence was earned; winning at the model's rate means it was overconfidence.

**Is "they should be close" even the right assumption?** The comparison in component 3 assumes the price equals the consensus belief built from public data. That assumption can fail in both directions:

- The two can be *far apart with no private information*, because of frictions (source 4) or because traders use better public models than ours (source 2).
- They can be *close despite private information*, if that information is small relative to what's already public, or if public models and insiders happen to agree.

So closeness is neither necessary nor sufficient to rule private information in or out. Correlation alone can't answer the question, which is why the encompassing and predictive tests above carry the real weight.

### 5. Market structure: when should a market track public information?

Whether a market *should* match public models may depend on what kind of market it is.

**Hunch.** Some markets are thin, or their outcome is decided by a few people, for example "what word will a CEO say on stage." There, public forecasts are a poor guide: a handful of people know or control the answer, and a few informed traders can set the price. Deep markets are different. With tens of millions of dollars and many participants, any one trader's quirks or outlier bets should average out over the larger population, and the price should sit near the public consensus. An election-night market is the second kind: millions of voters decide the outcome and the market is large.

**Counterpoint.** Averaging cancels *noise*, not *information*. Idiosyncratic errors wash out in a big market, but a trader who actually knows something has the most reason to bet heavily precisely where liquidity is deep. A deep market may therefore still contain private information; it just gets priced in faster. So depth plausibly shrinks noise-driven gaps while leaving information-driven gaps in place, or even making them sharper.

**Test.** Across races, plot the gap size, the encompassing weight and the bits of extra information against market volume, open interest and number of traders. If gaps shrink with depth, depth mostly removes noise. If the information measures *grow* with depth, informed traders are concentrating where the money is. As an extension, contrast elections (millions of voters decide, and private information can only be about the *count*) with few-decider markets (private information is about the *decision itself*).

### 6. Repeat across many races

One race can't settle any of this. With dozens of close races across several election nights (House, Senate, governor, and ballot measures where markets exist), every metric above becomes an average with honest uncertainty around it.

- **Race selection.** Choose races using a rule that was knowable in real time (e.g. margin < X% with ≥ Y% counted), not "races that turned out close." Selecting on the final result builds the answer into the sample.
- **Results by market size.** Break every result down by depth bucket, so the component 5 question gets answered along the way.

## What results look like

1. **Race timeline.** For each race: Kalshi price with a band for the bid-ask spread, each model's probability as its own line, count updates as ticks along the time axis, and a vertical line at the AP call. This is the headline figure; you should be able to see at a glance whether the market ran ahead of the models.
2. **Gap timeline.** Market − ensemble in logit space over the night, with the public envelope (the spread of the models) shaded. Periods where the market leaves the envelope are the interesting ones.
3. **Model comparison table.** One row per model (Tier 1, Tier 2 at each level of detail, each Tier 3 model) plus the market. Columns: Brier score, log loss, calibration, mean |gap| to Kalshi, correlation with Kalshi (on logit changes) and lead/lag.
4. **Correlation matrix.** All models plus Kalshi, computed on logit changes. It shows whether the market clusters with the sophisticated models, the simple ones, or neither.
5. **Event-study plot.** Average price move in windows before and after count updates. A rise *before* updates is the signature of private information.
6. **Calibration of Δ.** Realized win rate vs. the market's and the model's probabilities, binned by how far the market and model disagree. This answers "information or overconfidence."
7. **Cross-race scatter.** Gap size or bits of extra information vs. market volume or trader count. This answers the market-structure question.

## Progress so far (Mississippi)

*These are the first steps, on one race. Everything after part 9 is in [`instinct_testbed/FINDINGS.md`](instinct_testbed/FINDINGS.md).*

**1. Finding the data.**
- **Counts:** [civicAPI](https://civicapi.org) has 175 county-level snapshots from 9:52pm Nov 3 to Nov 16. Each time is when civicAPI first saw a change, 0–5 min after the source.
- **Prices:** Kalshi's public API has 1-minute prices until the market closed on Nov 11.
- **Cross-checks:** NYT captures on the Wayback Machine (16) and the elex-night archive (19). They agree with civicAPI on almost every count.
- **Dead ends:** DDHQ, the MS Secretary of State, AP and county sites (paywalled, blocked, or no history).

[`data.py`](data.py) pulls all of this and draws the graph at the top.

**2. One clock.**
- Everything is joined on a 10-minute grid, using only values already public at each time.
- The "Colom +65, 95.6%, Kalshi 92%" moment is real, but it came at **2:16pm ET on Nov 4**, not on election night. Overnight the count stopped at Colom +43, with Kalshi around 78–85%.

**3. What the data shows.**
- **Kalshi priced the uncounted vote, not the current margin.** It rose to about 40% with Colom still down 11–15k, then hit 80–87% minutes before the count showed him ahead.
- **Lead or lag can't be told apart yet.** The moves fall within civicAPI's 0–5 min lag.
- **NYT's live model froze at 3:08am ET with Colom at 38%.**

**4. First model: Tier 1, county by county.**

| Time (ET) | Kalshi | County model | Same model, given the true number of ballots left |
|---|---|---|---|
| 10pm–12:50am, Colom behind | 4–15% | 25–58% | ~50–70% |
| 1am–1pm, Colom +28 to +65 | ~84% | ~21% | ~66% |

- **Before Colom took the lead, the market lagged** the county arithmetic. **After, it ran far ahead** of every county model.
- **The late ballots explain the gap.** 27k ballots were counted after 3am, almost all in counties already showing "100% reporting". They broke 64% Colom, against 51% on the night in the same counties, taking the margin from +43 to +8,031.
- **Kalshi underpriced the shift.** Its price implied late ballots about 5 points bluer than county shares; they turned out about 25 points bluer.

**5. So far:** in MS the market–model gap comes from **ballot type and timing** (absentee, affidavit and cured ballots counted after "100%"), not county arithmetic. **Next:** estimate from past MS elections how large and how blue the post-election-night tail usually is. If public history says at least about 5 points bluer, Kalshi was processing public data. If not, the private-information question reopens.

**6. The public prior: Mississippi Senate 2020 (same seat, Hyde-Smith vs Espy).**
- NYT results captured on the Wayback Machine show how each county's count changed after it reached "all precincts reporting".
- Ballots added after that point were **17 points bluer (+0.172 in margin share) than that county's count at the time**. This held in 66 of 73 counties, and the 2020 presidential race showed +0.20.
- So a blue late-ballot lean was public before 2026, and it was larger than the ~5 points Kalshi implied.
- **Caveat:** in 2020, a COVID year, late ballots were 16.6% of the count, against 2.9% in 2026. The lean carries over; the size does not.

**7. First direct test of the hypothesis.** At every count update, compare Kalshi with a public model: Tier 1 plus late ballots that lean 2020-style. The late-ballot size can't be known in advance, so it is swept.

| When (ET) | Count | Kalshi | No late ballots | Late ballots = 1% of count | 2% | 3% |
|---|---|---|---|---|---|---|
| 12:56am | Colom +28 | 60% | 20% (proj. −1,074) | 64% (+554) | 86% (+2,181) | 92% (+3,808) |
| 3:03am | Colom +43 | 78% | 21% (−1,059) | 65% (+569) | 86% (+2,197) | 92% (+3,824) |
| 12:42pm | Colom +65 | 89% | 21% (−1,037) | 65% (+591) | 86% (+2,219) | 92% (+3,847) |

The actual result was Colom +8,031.

- **How to read the cells.** Each is the model's **P(Colom wins)**, in the same units as Kalshi: the contract pays $1 if Colom wins, so 60¢ means about a 60% chance. Kalshi's price says nothing about the size of the win.
  - The model first projects a final margin M (in parentheses), with an uncertainty sd. Then P = Φ(M/sd), the chance that a normal error of that size leaves the margin above zero.
  - With no late ballots, the votes still out in partly counted counties lean Republican, so the model projects a narrow Colom loss.
  - Even 1% of late ballots at the 2020 lean flips the projection.
- **After Colom leads:** matching Kalshi needs late ballots of only 0.9–2.3% of the count. The real figure was 2.9%, so the market was, if anything, cautious.
  - This is weak evidence. A single free knob fitted to a few points will match almost anything, and the right size is only known in hindsight.
- **Before Colom leads (9:52pm–12:55am, 79 of 84 updates):** Kalshi was about 14% while the model said 47–60%. Late ballots barely matter this early, so this is the cleaner test, and it fails.
  - There are three possible explanations:
    1. Our model is a poor public model (remaining votes don't lean like counted votes; its uncertainty settings are hand-picked).
    2. The market followed a different public model (for example NYT's).
    3. The market was wrong or slow.
  - Only (3) says something about markets, so (1) and (2) must be ruled out first.

**8. Next.**
- **Make the test one-to-one.** *(Done, with more rigorous models: see part 9.)* Output **one** P(Colom wins) per update, with settings fixed before looking at Kalshi; regress Kalshi on the model in log-odds (the hypothesis predicts slope ≈ 1, intercept ≈ 0, allowing a few minutes of lag).
- **Explain the pre-flip gap.**
  - (a) Compare Kalshi with NYT's own published forecast through the night.
  - (b) Break down by county which counties drive the model's ~50%, and check whether early votes in each county leaned differently from later ones.
  - (c) Replay 2020 to calibrate the model's uncertainty, if the captures cover enough of the count night.

**9. One-to-one test with three public models** ([`models.py`](models.py), the graph at the top).

At every count update (and whenever AP's expected total vote changes), each model gives **one** P(Colom wins), using only what was public then. Nothing is tuned to Kalshi or the result.
- **Shared by all three: turnout and late ballots.**
  - Turnout is tied to AP's expected total vote.
  - Until Nov 6, ballots arriving after a county shows 100% are the gap between AP's total and the model's count. Only the part in counties already at 100% counts as late ballots; the rest is turnout still to come elsewhere.
  - From Nov 6, civicAPI reports each county's expected-vote share, so each county's late ballots are read directly.
  - Late ballots lean 2020-style (+0.17 bluer than the county's count).
- **The three models:**
  1. **Simple county model:** what is left in a county leans like what has been counted there.
  2. **Hierarchical Bayesian swing model:** multilevel, with partial pooling. A county's partial count is a noisy reading of its final share, so it is shrunk toward a regression on 2024 and 2020 results. The noise size is fixed from 2020; the county spread is estimated from the data at each update (empirical Bayes).
  3. **Conformal regression, the Washington Post live model's approach:** it learns from fully counted counties, predicts the rest as whole counties, and sizes its errors from how wrong it is on each counted county when that county is left out of the fit.

Average P(Colom wins) at each update, against Kalshi five minutes later:

| | Colom behind, 9:52pm–12:56am (81 updates) | Colom ahead, 12:56am–6pm Nov 4 (5 updates) |
|---|---|---|
| Kalshi | 16% | 84% |
| Simple | 47% (gap 32 pts) | 70% (gap 14) |
| Hierarchical | 25% (gap 14) | 70% (gap 13) |
| Conformal (WaPo-style) | 80% (gap 65) | 76% (gap 8) |
| NYT live model, as published | 79% and 75% (10:28pm, 10:50pm)† | 62% (last run, 3am)† |

† *Later correction: these NYT figures are the Hyde-Smith side. NYT's own P(Colom) was about 21–25% before the flip and 38% at 3am (FINDINGS, close-race section). The NYT comparisons in the bullets below should be read with that in mind; the three models and Kalshi are unaffected.*

- **There is no single "public model".** On the same counts, the models differ by up to 60 points before the flip, far more than the resampling bands. So a one-to-one test depends on which model smart money is assumed to use.
- **Before the flip, Kalshi sat near the most cautious model (hierarchical) and far below the NYT's live model,** which had Colom around 77% while Kalshi had him around 10%.
- **During the flip (12:30–1am), Kalshi moves with the count updates.** This is the clearest stretch of the market processing public counts.
- **Overnight (1am–1pm), Kalshi was about 20 points above every public model, with no new counts.**
  - At 3am every model said 59–67%, and so did NYT's (62%). Kalshi said 78%.
  - Kalshi jumped to 92% around 10:30am. The models only reached about 85% when AP's higher expected vote shows up in our data, at 2:16pm, the time it was captured.
  - This is the best candidate for information beyond the count, or a better read of Mississippi's late ballots than AP's figure. It turned out right (+8,031).

**Caveats.**
- This is one race.
- The late-ballot lean comes from 2020, a COVID year. The 2% uncertainty on AP's expected vote is a judgment call.
- Bands show only how much P moves when counties are resampled, not uncertainty about which model is right. The conformal band is a 50% range, as noted on the graph.
- civicAPI's first snapshot already shows 41% counted, so 8–10pm is not covered.
- Count times can trail the source by up to 5 minutes.

**Next:**
- Find when AP's expected vote actually changed on Nov 4, and whether it lines up with Kalshi's 10:30am jump.
- Find an earlier count source for 8–10pm.
- Then more races.

Testbed code and full notes are in [`instinct_testbed/`](instinct_testbed/) (`FINDINGS.md`; earlier models are `model_tier1.py` and `hypothesis_test.py`).

## Open questions / to do

*The original to-do list, kept for the record. Most items were done or dropped; see the arc map in [`instinct_testbed/FINDINGS.md`](instinct_testbed/FINDINGS.md).*

- [ ] Survey live election-night models and confirm which publish code or archived outputs (Needle, WaPo, DDHQ).
- [ ] Find timestamped county × vote-type results for Mississippi 2026, and check whether any archive has precinct-level data.
- [ ] Pull Kalshi trade and order book history for the MS Senate market; check whether Polymarket had a market on it.
- [ ] Build the Tier 1 baseline on MS as a first end-to-end pass, even if crude.
- [ ] Assemble the list of candidate races (2026 and earlier cycles that had markets), with volume data.
- [ ] Decide how to handle recount and resolution risk in the price.
- [ ] If archives are thin: set up scrapers for upcoming election nights.
