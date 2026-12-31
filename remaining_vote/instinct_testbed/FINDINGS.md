# remaining_vote testbed: findings

## How to read this file

This is a lab notebook, written in order as each step finished. It keeps every number. Other files tell the story more briefly:
- [`../../STORY.md`](../../STORY.md): the plain-language arc in five minutes.
- [`../report/report.pdf`](../report/report.pdf): the short paper ("fast but timid").
- [`POSTMORTEM.md`](POSTMORTEM.md): why the later sections drifted into model building.
- [`SCRIPTS.md`](SCRIPTS.md): which script makes which section's numbers.

> **Correction (29 December 2026).** The "share of the national swing absorbed" figures (about 45% in Round 11, 40–45% in Round 12, 22% for 2022, and the pooled 0.32 with its "full absorption rejected" p-values) do not measure what an efficient market should have done. The note at the end of this file explains why and gives the replacement result. What survives: markets moved toward the year's swing before their own count in 48 of 56 races with a clear move. Whether they moved far enough is an open question.

The work falls into three phases. **Phase 2 holds most of the findings about markets.** Phase 3 is mostly a detour, but its last two results (the 7-race lead-lag and the Pennsylvania ballot-type model) are the ones in the report.

### Arc map

Each line gives the reason for the step, then the result, then what happened next. **Bold** = a result that survives into the report or STORY. *Superseded* = replaced by a later section; read that one instead.

**Phase 1: data hunting, one race (Mississippi Senate 2026)**
1. **Round 1, data feasibility.** Can we get prices, counts and a live model for free? → Kalshi prices yes; the WaPo model runs; no timestamped county counts yet. → Keep looking for counts.
2. **Rounds 2–3, count series.** We need county counts over the night. → civicAPI has 175 MS snapshots. The "65 votes, 92%" moment was midday Nov 4, not election night. → Build the MS dataset.
3. **Round 4, first plot.** Look before modelling. → Kalshi priced the uncounted vote, not the current margin. Who moved first can't be resolved inside the feed's 0–5 minute lag. → Align the data.
4. **Round 5, 10-minute grid.** Infrastructure: one table on one clock.
5. **Round 6, cross-checks.** Is civicAPI trustworthy? → It matches NYT/AP captures. NYT's live model froze at 3:08am.
6. **Round 7, first county model (Tier 1) vs Kalshi.** → Before Colom took the lead the market lagged county arithmetic; after it, the market ran far ahead. **Late ballots counted after "100% reporting" explain the gap, and Kalshi priced only about a fifth of their shift.** → Find a public prior for late ballots.
   - *Between Rounds 7 and 8:* the 2020 late-ballot prior and the three public models (`../models.py`) are written up only in [`../README.md`](../README.md), parts 6–9.
7. **Round 8, lead/lag per count update.** → On average Kalshi follows the count by a few minutes. Its only clear lead is the flip, by about 3 minutes.
8. **Round 9, calibrating the county model on 2020.** The models' error sizes were hand-set. → They were badly overconfident. Calibrated, the public model justifies most of Kalshi's overnight confidence. → One race is an anecdote, so go broad.

**Phase 2: broad questions, 67–143 races (the main findings)**

9. **Round 10, do markets resolve before the AP call?** → Yes, a median ~2 hours early in 2026. **Favourites were underpriced.** Deeper markets did not resolve faster.
10. **Round 11, do markets learn from other states?** → Yes, in the right direction. *It also reported "only ~45% of the way"; that figure is withdrawn (see the 29 December 2026 correction).*
11. **Round 12, replicate on 2024 (a Republican year).** → **Favourite underpricing replicates, and markets again move toward the swing before their own count.** *The "~40–45% under-reaction" figure is withdrawn (see the correction).* Early resolution is weaker in thin 2024 markets.
12. **Round 13, is favourite underpricing free money?** → About 3.6¢ per contract survives fees (p ≈ 0.06). Above 95¢ it is a limit to arbitrage: too small to be worth correcting.
13. **Round 14, momentum inside each market?** → None. Each market absorbs its own news; the errors are *across* markets.
14. **Round 15, can a public swing rule beat the market?** → The under-reaction coefficient is stable across years, but the forecast gain is small and not significant.
15. **Round 16, Kalshi vs Polymarket.** → They agree within ~0.35 points with no leader; both underprice favourites.
16. **Round 17, margin-of-victory markets.** → Coherent with winner markets; width calibrated; centre off by the national swing.
17. **Round 18, turnout markets.** → The MS turnout market underestimated the remaining vote by about a quarter, while AP's public figure was right.
18. **Summary of Rounds 9–18.** The five takeaways. *This is where the project should have broadened; see POSTMORTEM.md.*

**Phase 3: model engineering, 1–12 races**

19. **Close-race comparison (10 races).** Does the MS model-vs-market gap generalise? → Two regimes: public models beat Kalshi in 6 races and were confidently wrong in 4, where reporting order is structured by ballot type. Also corrects the NYT stars in the MS plot.
20. **Ticker strip.** Plotting infrastructure only.
21. **PA 2024, state level (`diffyear.py`).** *Superseded by 22.* A different year. → Naive state models were fooled by mail-first counting; Kalshi was best.
22. **PA 2024, county models (`pa2024_robust.py`).** *Superseded by 23.* → The conformal model "beat Kalshi", but by overconfidence that happened to point the right way.
23. **Fixing conformal overconfidence (12 races).** → With honest uncertainty, the "model beat Kalshi" headline in PA disappears; Kalshi is at least as good everywhere except MS.
24. **Partial pooling.** Fixes the projection bias. → Narrows the gap to Kalshi but doesn't close it.
25. **Encompassing test (final margin).** → The public model carries the margin information. *Later judged to favour the model by design; not cited as evidence.*
26. **Two-way lead-lag, 7 races.** Who catches up to whom? → **The public model closes 40% of its gap to Kalshi within 15 minutes and 86% within 2 hours. Kalshi does not move toward the model.** → Is the market's edge a better reading of public data, or private feeds?
27. **Ballot type, PA 2024.** The main public input the county models ignore. → **A ballot-aware public model fell below 5% Harris at 10:12pm; Kalshi got there at 1:20am.** Before 9:40pm the model was badly wrong. One race.
28. **Write-up and diagnosis.** → The PA lag was market-wide (Polymarket and NYT lagged too). PA is presented as an illustration, not a measured market failure. **Stop: remaining_vote is finished** (POSTMORTEM.md). The thread continues in [`../../crowd_beliefs/`](../../crowd_beliefs/).
29. **Round 29, how fast do waiting markets follow the counting states?** The README's "Next up" question, minute by minute. → **Two nights cannot answer it.** A power check with the real noise never detects a known response, even one twice the size of the news. Stopped by the decision rule.
30. **Round 30, the simple version: one dot per stretch between poll closings.** → **Waiting markets moved the same way as the counting states in 9 of 13 stretches, about two-thirds as far** (2026, 8pm: counting +7.9, waiting +5.2). Small moves don't carry over cleanly; two nights, so suggestive.
31. **Round 31, the same question on each race's own first-vote clock (2026 main).** → **18 of 22 markets had already moved the way the reporting states leaned before their own first votes, about half as far** (corr +0.43, p = 0.045). civicAPI times lag first county reports by 5–10 min, which is corrected for. 2024 is weaker.

### Recurring terms

- **Tier 1 / simple county model:** each county's uncounted votes lean like its counted votes.
- **Hierarchical (Bayesian swing) model:** shrinks a county's noisy partial count toward what similar counties and past results predict (partial pooling).
- **Conformal regression (WaPo-style):** learns from fully counted counties and predicts the rest. Its error bands come from how wrong it was on counties it left out.
- **Brier score / log loss:** the error of a probability forecast against what happened; lower is better.
- **Logit / log-odds:** log(p / (1 − p)). It stretches probabilities near 0 and 1 so that changes there count fairly.
- **Lead-lag:** who moves first, the price or the model.
- **Wild cluster bootstrap:** a way to get honest p-values when there are only a few independent groups (here, 7 races).
- **PIT:** where the actual result fell in the market's own forecast distribution. Calibrated forecasts spread these evenly.
- **Martingale:** a price whose past moves don't predict its next move.
- **AP expected vote:** AP's live estimate of the final total vote, i.e. the denominator of the remaining vote.
- **"The flip":** 12:56am ET, when Colom first led in the MS count.

---

# Data feasibility testbed (2026-11-23)

> **Housekeeping (2026-12-27).** To keep the repository small:
> - Per-race plots and superseded model-version plots were removed (`xclose_<race>`, early `ms_*` versions, `diffyear`, `pa2024_robust`, `conformal_fix`, `partial_pool`).
> - Per-update tables are kept locally but no longer committed (listed in `.gitignore`).
> - Remaining charts were re-saved as 256-colour PNGs.
>
> Every script is still here, and each section names the script that regenerates its outputs. References below to removed files point to that script's output.

**Why this step.** The project needs three series on one clock: the count, a public forecast and the market price. Before any analysis, check which of them can be had for free.

No auth, no keys, no sign-ups. Everything below was measured from this machine.

## 1. WaPo `elex-live-model`: usable

- Shallow clone took 0.5 s (6.0 MB). It needs **Python ≥3.10**; system 3.9 is too old, so it uses a Homebrew 3.12 venv in `.venv/` (410 MB). `pip install -e` took 45 s, and cmake was not needed.
- Tests: **157 passed, 1 failed** (`test_sample_overweight`: `ValueError: weights sum to zero`, a sampling test, not core modeling).
- CLI out of the box fails with `NoCredentialsError` because it reads from S3. With `config/` and `data/` symlinked to `tests/fixtures/`, `elexmodel 2017-11-07_VA_G --estimands=dem --office_id=G --geographic_unit_type=county --percent_reporting 40` runs in 1.7 s (133 VA counties).
- **Inputs it needs:** one CSV per unit with `results_*` (current count) and `baseline_*` (prior race) columns plus optional covariates (ACS / L2). It also needs a config JSON (office, states, features, fixed_effects, baseline_pointer). For MS we must build: 82-county baseline (e.g. 2020 Senate, MEDSL) + ACS covariates + count snapshots. Fixture `2024-11-05_USA_G/S/versioned_*.csv` shows the format for replaying a night snapshot by snapshot.
- The model outputs estimates and prediction intervals for the outstanding vote, **not a win probability**. We would need to turn its intervals into a P(win).

## 2. Kalshi public API: usable, best source

- Base `https://api.elections.kalshi.com/trade-api/v2`, no auth. Event `SENATEMS-26`, markets `SENATEMS-26-D` (Colom, settled yes) and `-R`. Opened 2024-12-03, closed 2026-11-11 23:04 UTC.
- **Candlesticks** `/series/SENATEMS/markets/{tk}/candlesticks?period_interval=1|60|1440`: HTTP 200, 0.4 s. A 48 h window at 1-minute resolution gives **2,530 candles, 1.1 MB**, with OHLC of last price **and yes_bid / yes_ask**, volume and open interest. Example at 2026-11-05 07:03 UTC: bid 0.960 / ask 0.961, OI 4.28M. *(Corrected in round 3: an earlier version mislabeled this as Nov 4 ~05:03 UTC.)*
- **Trades** `/markets/trades?ticker=…&limit=1000&cursor=…`: per-trade timestamps (µs), price, size, taker side. Colom contract: **79,607 trades (18.6 MB)** back to 2026-09-16; **42,342 trades / 8.87M contracts on election night** (Nov 3 18:00 to Nov 4 07:00 ET).
  - *Resolved in round 3:* trades before the cutoff `GET /historical/cutoff` → `trades_created_ts 2026-09-24` are served only by `/historical/trades`. `pull_kalshi_historical.py` merges both, deduped on trade_id. The `-R` pull was also redone with backoff. Full counts are in round 3 below.
- **Rate limit** (headers): `x-ratelimit-limit: 600`, trades call `cost: 50`, reset about 3 s. That's about 12 trade pages per window; without backoff you get HTTP 429. `pull_kalshi.py` now sleeps on 429. 40 sequential single-market GETs gave 40 × 200.
- No order-book history (only bid/ask in candles).

## 3. DDHQ: not freely reachable

- `ddhq.io` home is 200 (marketing). `decisiondeskhq.com/data` and `ddhq.io/data/vote-history` are 404. The results site redirects to `votes.decisiondeskhq.com`, which returned **429** (bot-blocked). `data.ddhq.io` timed out (404 after 20 s). `api.decisiondeskhq.com` and `elections.ddhq.io` don't resolve.
- Vote history/API is a paid/licensed product. **Not usable** under no-signup rules.

## 4. Wayback / NYT JSON: county-parseable, but too few election-night snapshots

- `static01.nyt.com/elections-assets/pages/data/2026-11-03/results-mississippi.json`: **only 2 Wayback captures** (Nov 14, Nov 16). The URL is **still live** (200, 361 KB, last updated 2026-11-17).
- It **parses into counties**: 82 county units, each with `total_votes`, `eevp`, **`eevp_by_vote_type` / `expected_vote_by_vote_type`**, precincts reporting/total, per-candidate votes, and **NYT model estimates** (`votes_estimated`, baseline/benchmark shares). This is exactly the structure we need, but only at the final count.
- Statewide summary `generated-res-…-ms-g-s-2026-11-03.json`: 9 captures, and **only one on election night** (2026-11-04 03:28 UTC = 10:28 pm ET). The rest are Nov 5 to Nov 11, roughly daily. It is gzipped JSON (4.6 KB) with the state level only.
- Whole `pages/data/2026-11-03/*` prefix: 275 captures, 73 on Nov 4 UTC, spread across many states' files. Spacing is far too sparse for a minute-level replay of any single race.
- Contrast: in 2020, the NYT MS state-page JSON has **78 captures**, so earlier cycles may be more reconstructable.
- CDX for the `nytimes.com/interactive/...` page returned 503 (archive temporarily offline). Retry later.

## Bottom line

| Source | Usable? | Notes |
|---|---|---|
| Kalshi | **Yes** | Minute-level price + spread for election night, no auth |
| WaPo model | **Yes, with data prep** | Runs; needs baseline/covariate CSVs + snapshots; outputs intervals, not P(win) |
| DDHQ | No | Paid |
| Wayback NYT (MS 2026) | Final county data yes; night time series **no** | One election-night capture |

**Main gap (round 1; superseded, see civicAPI below):** we have no timestamped county count series for MS 2026. Options are the MS SOS feed archive, AP data requests, older cycles that have dense Wayback coverage (2020: 78 captures), or prospective scraping (next cycle).

Files: `kalshi/` (29 MB raw JSON), `wayback/` (CDX listings + snapshots), `ddhq/` (probe pages), `pull_kalshi.py`.

---

# Rounds 2–3: election-night county count series for MS and AK Senate 2026 (2026-11-23)

**Why this step.** Round 1 found prices but no timestamped county counts, and without counts there is nothing to compare the price with.

Same rules: no auth/keys/sign-ups, no git. All times are UTC unless marked ET (ET = UTC−5; AKST = UTC−9). MS polls closed 01:00 UTC. Raw pulls are in `probe2/` and `kalshi/`. Scripts: `pull_civicapi.py`, `pull_kalshi_generic.py`, `pull_kalshi_historical.py`.

## A. Verdict: civicAPI is the source to use

civicAPI (`https://civicapi.org/api/v2`) is free with no key. No rate-limit headers were seen, and 193 snapshot GETs had zero errors. We found it through SignalData, whose live files say "Count via civicAPI".

| | MS US Senate | AK US Senate |
|---|---|---|
| civicAPI race ID | **81004** | **86916** |
| Snapshots (total) | **175** (2026-11-04 02:52 → 11-17 03:42) | **20** (one primary-era 2026-08-21, then 11-04 05:54 → 11-19 02:23) |
| Election night | **81** (02:52–08:04 UTC = 9:52 pm–3:04 am ET), median gap ~4 min, max 127 min (05:56→08:03) | **7** (05:54–11:43 UTC), every 0.6–1.6 h |
| After the night | 94 more, densest Nov 11–13 | ~1 per day: Nov 5, 10 (×2), 11, 12, 13, 14 (×2), 15, 17, 18, 19 |
| Granularity | 82 counties (FIPS, % reporting, candidate votes); county sums = state in 100% of snapshots | 40 House Districts + 30 boroughs + overseas (mixed types, so no clean partition) |
| Vote type | none | none |
| Files | `probe2/civicapi/snap_81004/` (8.9 MB), `series_81004.csv` (43,575 rows) | `snap_86916/` (1.1 MB), `series_86916.csv` (5,552 rows) |

Endpoints: `GET /race/{id}/history` lists snapshot timestamps. A trailing slash returns 404 `snapshot not found!`. `GET /race/{id}/history/{timestamp}` returns the full race JSON at that time. `GET /race/search?startDate=2026-11-03&endDate=2026-11-03&query=Senate&country=US&province=MS` finds IDs.

**AK across the count:** the snapshots run from election night to 2026-11-19 at about one a day. They cover the Nov 18 date, but they are **first-choice totals only**. No RCV round appears in civicAPI: the last snapshot is 99% reporting, Peltola +12,521. Peltola − Sullivan by snapshot: +7,384 (22.5%) → −2,551 (69.2%) → +535 (73.7%, 11:43) → +2,439 (Nov 10) → +10,412 (Nov 14) → +12,458 (Nov 18). Aligned with Kalshi in `probe2/aligned_ak_civicapi_kalshi.csv`.

## B. What civicAPI's MS timestamps mean (and the "65-vote" moment)

1. **Fields.** A history snapshot is `{timestamp, data}`. `data.last_updated` equals `timestamp` to within about 1 s. There is **no separate source "as of" field** (other time fields are only `election_date`, `polls_open`, `polls_close`).
2. **`last_updated` is civicAPI's poll time, and history records content changes.** A Wayback capture of the live endpoint at 2026-11-05 00:02:11 shows `last_updated` 00:01:44, which is **not** in the history list. Its counts equal the 23:21:14 history snapshot. So civicAPI re-polls and bumps `last_updated` even when nothing changes, and history stores a snapshot only when the content changes, stamped with the poll time when it saw the change. **A history timestamp is "first seen by civicAPI"**: an upper bound on when the source published, with a lag of up to one poll interval.
3. **Lag against an independent clock: about 1 minute or less at the one point we can test.** The only NYT JSON captured on election night (Wayback 2026-11-04 03:28:38, `provider_updated_at` **03:27:44**, `nyt_updated_at` 03:22:35) shows HS 320,308 / Colom 303,091 / Pinkins 13,717. civicAPI recorded **identical counts at 03:26:46.870**, about 1 min *before* NYT's provider stamp.
4. **jayDesai101/elex-night corroborates this** (47 replay folders, `web/public/replay/<ts>/map__office-senate.json`; county `total_votes`, `margin_pp`, `pct_reporting`).
   - Every MS total in its folders matches a civicAPI snapshot total exactly, and always one civicAPI had already recorded. Example: folder 06:00 = 945,464 = civicAPI 05:56:37.
   - Its folders are coarser: 10-min grid until 04:00, then 30 min, then irregular (12:26, 15:55, 20:00).
   - It sometimes runs stale: it held 640,861 from 03:40 to 05:30 while civicAPI moved from 724k to 924k, and its first MS data appears at 03:40.
   - Use it only as an audit, not as the series.
5. **The 65-vote count was not posted on election night by this feed.**
   - civicAPI's night ends at Colom +28 (05:56) and +43 (08:03). The next change is **Colom 462,857 / Hyde-Smith 462,792 (+65) at 17:42:58 UTC (12:42 pm ET, Nov 4)**.
   - elex-night independently still shows the +43 total (945,534) at 08:30, 09:00, 12:26 and **15:55** UTC, and first shows the +65 total (945,587) in its 20:00 folder.
   - So two separate archives agree the +65 count went up between 15:55 and 17:43 UTC on Nov 4, not overnight.
   - civicAPI shows 97.3% reporting at that point, not 95.6%. We could not verify "95.6%", which may be another outlet's expected-vote measure.
6. **The Kalshi price at that moment was not 92%.**
   - Colom mid was 0.605 at +28 (05:56), 0.775 at +43 (08:03), about 0.915 at 17:00 and **0.885 at the +65 snapshot (17:42)**, then 0.937 at +1,751 (22:52).
   - The README's "65 votes, Kalshi 92%" pairing therefore fits **late morning to midday ET on Nov 4**, not election night. The project README should be re-anchored.
   - Earlier that night Colom traded as low as about 0.04 (04:53, down 16,743) and rose to 0.345 at −4,597 (05:51), before the deficit closed.

**Can the MS civicAPI series be aligned to Kalshi's minute series? Yes, with caveats.** `probe2/aligned_ms_civicapi_kalshi.csv` matches each of the 175 snapshots to the last 1-min Kalshi candle (bid, ask, mid, volume) at or before it. All 81 night snapshots have a price. Caveats:

- (a) The timestamp is civicAPI's first-seen time. It is about 1 min or less behind AP/NYT at the one tested point, but the lag isn't measured elsewhere. Treat it as source time + 0 to ~5 min, so sub-5-minute lead/lag claims aren't identified.
- (b) There's no coverage from poll close to 9:52 pm ET (first snapshot already at 41.2%).
- (c) There's a 127-min hole from 05:56 to 08:03, and 9.6 h with no change from 08:03 to 17:42.
- (d) There are no vote-type splits.
- (e) The statewide total decreases twice (corrections).
- (f) AP/NYT and the SoS may post at different times. civicAPI's upstream isn't documented, but the exact match with NYT's AP-provider counts suggests an AP-like feed.

## C. Kalshi, Alaska Senate (and completed MS pulls)

- **Ticker:** event **`SENATEAK-26`** ("Alaska Senate winner?"), markets **`SENATEAK-26-D`** (Peltola / Democratic party, **settled YES**) and **`SENATEAK-26-R`** (settled NO). Opened 2024-12-03 15:00. **Closed 2026-11-18 03:29:12 UTC** (= Nov 17 6:29 pm AKST). Volume: D 15.5M, R 44.2M contracts.
- **Trades** (live `/markets/trades` + `/historical/trades` merged; the historical cutoff is 2026-09-24):

| Ticker | Trades | Span | Night (Nov 3 6 pm–Nov 4 11 am ET) | Nov 17–18 |
|---|---|---|---|---|
| SENATEAK-26-D | 46,508 | 2024-12-03 → 2026-11-18 03:28 | 13,863 trades / 3.07M contracts | 293 |
| SENATEAK-26-R | 60,413 | 2024-12-03 → 2026-11-18 03:27 | 13,445 / 3.64M | 549 |
| SENATEMS-26-D | 80,326 | 2024-12-20 → 2026-11-11 23:04 | 48,388 / 9.79M | – (closed) |
| SENATEMS-26-R | 78,172 | 2025-03-26 → 2026-11-11 23:04 | 32,966 / 8.62M | – |

- **Candles** (bid/ask/price OHLC, volume, OI) per ticker: `night_1m` (Nov 3 18:00 → Nov 5 12:00, about 2,340 rows, 1.1 MB), `nov10_19_1m` (AK about 7,900–8,050 rows to close; MS to Nov 11 close), `life_60m` (about 11,000 AK rows), `life_1d`. Files are `kalshi/candles_{ticker}_{window}.json`.
- **Coverage:** election night is **fully covered** at 1-min. The **Nov 18 RCV tabulation window is not**: Kalshi closed at 2026-11-18 03:29 UTC, before the Division of Elections' RCV release on Nov 18 (AK daytime). The market resolved on first-choice counts and calls. The last civicAPI AK snapshot before close (11-18 03:15, 99%, Peltola +12,458) had Peltola mid 0.9985. Price rows after close are not meaningful (the 11-19 row shows 0.5).
- AK night price path: Peltola mid 0.92 (05:54, +7,384) → 0.98 (06:35) → 0.855 (07:20, −2,551) → 0.865 (11:43, +535) → 0.93 (Nov 5) → 0.98+ from Nov 10.

## D. Wayback: Alaska Division of Elections files (official, precinct × vote type)

| URL | Captures (Nov 3–23) | Election night | Notes |
|---|---|---|---|
| `https://www.elections.alaska.gov/enr/26GENR/results/GA_ENR_Precinct_State_of_Alaska.csv` | **4**, all distinct: 20261104065603, 20261104090144, 20261112053759, 20261117142510 | **06:56 and 09:01 UTC** (1:56 am / 4:01 am ET) | Parses: contest `U.S. Senator`, 523 precincts × Election Day / Absentee / Early / Question / Remote. 06:56: Peltola 79,017 / Sullivan 78,719. 09:01: Sullivan 100,751 / Peltola 99,074. Live copy (Nov 18): Peltola 144,583 / Sullivan 132,022. Saved as `probe2/ak/wb_enr_*.csv` |
| `https://www.elections.alaska.gov/enr/26GENR/results/ElectionSummaryReportRPT.pdf` | **27** captures / **13** distinct digests: 20261104053749, 20261104225613, 20261106001501, 20261106042823, 20261106045440, 20261107073507, 20261108105025, 20261108191910, 20261108203629, 20261109193801, 20261110050503, 20261111210015, 20261111230233, 20261112220638, 20261113060216, 20261113232623, 20261114011708, 20261114070012, 20261114102402, 20261115061331, 20261115065419, 20261116043306, 20261116075538, 20261117171427, 20261117213026, 20261118060150, 20261119060229 | 05:37 UTC Nov 4 | Statewide first-choice summary; not downloaded/parsed yet |
| `https://www.elections.alaska.gov/election-results/e/?id=26genr` | 1 (20261111203342) | – | Results index page |

The live Division of Elections site has **only the current files** ("page last updated Nov 18, 2026 5:59 pm"). There is no numbered/dated update archive, `/enr/26GENR/results/` gives 404, and WP posts since Nov 1 are 2 lawsuit press releases. Wildcard CDX for `elections.alaska.gov/*` returned 503/504, so the per-URL queries above were needed.

## E. Dead ends (measured)

| Source | URL(s) checked | Result |
|---|---|---|
| SignalData | `signaldata.org/elections/2026/ms/results/` 200; `/api/results/{ms,ak}/latest.json` 200; `/api/results/ms/{history,snapshots,index}.json` 404 | Latest only, data is civicAPI's, county field empty; `ballot.json` says MS `"feed": false, "no machine-readable count found yet"`; `?replay=1` is a dry-run test feed |
| MS Secretary of State | `sos.ms.gov/elections/electionresults_aspx/` | **403 Cloudflare challenge**; 2026 general results page has no files; Wayback: 81 captures Nov 3–9 (31 overnight), all HTML landing pages |
| People's Tally | `/data/results.json` (generated 2026-11-06, 0 races/0 counties; AK fetch hit an SSL error), `/api/live` (MS/AK null), `/data/updates.json` (empty) | No MS/AK data, no history; Wayback has 307 captures but its results.json copies are 1.2 KB empty |
| Pushbuild | `api.pushbuild.com/election-night-results/run` GET 405, POST **401 "Send your key in the X-API-Key header"**; repo `pushbuild/us-2026-election-results` | Key required. Repo has 3 data commits (Nov 4 12:11 pm ET, Nov 6 10:02 am ET, Nov 6 11:32 pm ET), **no ms.csv**, ak.csv by House district from the AK ENR CSV |
| MS county sites | Clarity `results.enr.clarityelections.com/MS/{Hinds,DeSoto,Harrison,Madison,Rankin,Jackson,Lee,Forrest,Lauderdale,Lowndes}/` all 404; Wayback CDX Clarity MS = 0; Hinds 403, Harrison 403, Rankin 404, DeSoto redirects off-topic, Madison empty | None |
| AP / NYT on Wayback | `apnews.com/projects/election-results-2026/*` 1 capture (404 page); apnews MS/AK 0; NYT MS state page 2 captures (Nov 14/16) | Only the single NYT 03:28 capture is useful (used above as a clock check) |
| DDHQ | (round 1) | Paid |
| Reddit search | `reddit.com/search.json` | 403 to scripts |

## F. jayDesai101/elex-night (GitHub)

`github.com/jayDesai101/elex-night`: "civicAPI archiver, dbt warehouse … county projection model", pushed 2026-11-21. It has 47 replay folders, 2026-11-03 23:00 → 11-05 11:59 plus 11-20, with county `fips`, `total_votes`, `margin_pp`, `pct_reporting` and `baseline_margin_pp` for all states. Its archiver (`src/elex/ingest/archive.py`) stores each civicAPI payload on content-hash change with `fetched_at` and `source_last_updated`. The raw `.json.gz` archive is **not** in the repo. Verdict: **derived from civicAPI, coarser, sometimes stale**. Use it as an independent check of civicAPI timing (section B4), not as a primary series.

## Bottom line

- **MS:** civicAPI 81004 + Kalshi `SENATEMS-26-D` 1-min candles, already merged in `probe2/aligned_ms_civicapi_kalshi.csv`. It's usable for event-level work at ≥5-min resolution from 9:52 pm ET onward, with the gaps in section B.
- **AK:** civicAPI 86916 (7 night snapshots, then about 1/day to Nov 19), plus 2 official precinct × vote-type ENR captures on the night, plus 13 summary-PDF versions, against Kalshi `SENATEAK-26-*` (closed before the RCV release).
- **Fix needed:** re-anchor the README's "65 votes / 95.6% / Kalshi 92%" to midday Nov 4 ET (Kalshi 0.885–0.915). That count does not appear on election night in either archive.

---

# Round 4: first MS election-night plot (2026-11-23)

**Why this step.** With counts and prices in hand, look at the night before modelling anything.

**File:** `plots/ms_count_vs_kalshi.png`, made by `plot_ms_night.py` (matplotlib 3.11.2, installed into the existing `.venv` from PyPI with no key). Event-study output is in `plots/ms_event_study.csv`.

**Layout:** three stacked panels sharing an ET axis, 8 pm to 4 am:
1. civicAPI Colom lead (step line; each dot is a civicAPI snapshot).
2. civicAPI % reporting.
3. Kalshi `SENATEMS-26-D` 1-min mid with a bid–ask band, plus a rug tick at every count update.

The request was two panels, but margin and % reporting have different scales, so they get separate panels instead of a dual y-axis. Orange dots mark 12:56 am (+28, Kalshi 60¢) and 3:03 am (+43, 78¢). The grey band is the 127-min gap with no civicAPI update.

**What it shows**
- **Kalshi priced the *uncounted* vote, not the current margin.**
  - Colom hit about 4¢ around 11:53 pm while trailing by about 16,700.
  - The deficit was still 11k–15k at 12:23–12:36 am, yet the price had climbed from about 15¢ to about 40¢.
  - The price was about 30–35¢ at −7,140 (12:49) and −4,597 (12:51), spiked to 80–87¢ in the minute ending 12:54, and was 60¢ when civicAPI recorded the flip to +28 at 12:56:37.
  - Through the 127-min gap it held 72–86¢ with no new count, and it was 78¢ at +43.
- **Before or after the count?** Within the +0–5 min timestamp caveat, this can't be decided.
  - Around the 80 civicAPI updates (direction signed by the update's raw margin change), the mean Kalshi move is +2.2¢ in the 5 min **before** civicAPI's timestamp (68% of events positive). It is +0.7¢ in the 5 min after (44% positive), and about 0 or negative further out.
  - Because a civicAPI timestamp can trail the source by up to ~5 min, a move in [−5, 0] is consistent with the market reacting to the source's publication. It isn't evidence of anticipation.
  - The 12:56 flip is the clearest case: the price spike came about 2.5–3.5 min before civicAPI recorded it, again inside the lag window.
  - Minute-level cross-correlation of Δmargin and Δprice is weak at every lag from −6 to +6 min (|r| ≤ 0.21). Raw margin changes are a poor "news" measure, because much of each batch was predictable from where it came from.
- **What would settle it:**
  - The source's own publish times (SoS or AP timestamps), to remove the 0–5 min ambiguity.
  - A remaining-vote model (Tier 1/2), so price moves can be tested against count *surprises* (actual minus expected batch) rather than raw margin changes.

## Round 5: aligned 10-minute table for MS (model-ensemble input)

*Why this step: Round 4 compared series with different clocks by eye. Models need one table where every row holds only what was public at that time.*

- **File:** `probe2/ms_grid_10min.csv`, built by `build_ms_grid.py` from data already on disk (no network calls).
- **Size:** 385 rows × 346 columns, every 10 min from 2026-11-04 01:00 UTC (8pm ET) to 2026-11-06 17:00 UTC.
- **Join rule:** each row takes the latest civicAPI snapshot first seen at or before *t*, and the Kalshi SENATEMS-26-D 1-min candle ending at or before *t*.
- **County data is present.** Every snapshot has all 82 counties × 3 candidates plus county % reporting. The county sums match the state totals in all 175 snapshots.
- **Not in civicAPI:**
  - a vote-type split (mail / early / election day);
  - precinct-level results;
  - expected turnout or ballots outstanding (only "% reporting", whose definition civicAPI doesn't document);
  - any pre-election baseline, such as past county results or registration.
  The models will need the baseline data from elsewhere.
- **Gaps:**
  - The first 12 rows (8:00–9:50pm ET) come before civicAPI's first snapshot, so they have no count.
  - No Kalshi candle exists from 3:20 to 5:00am ET on Nov 5 (`kalshi_age_min` reaches 116).
  - Statewide % reporting goes to 100 on Nov 6 10:10 UTC, but later snapshots show 99. That is a source quirk, kept as is.
- **Timestamp slop:** count timestamps still have the 0–5 min first-seen lag.

## Round 6: NYT/AP Wayback anchors, Kalshi through close, anchor comparison

*Why this step: every result rests on civicAPI's counts and timestamps, so check them against an independent source (NYT/AP captures) first.*

- **Anchors:** all 12 Wayback captures fetched with HTTP 200 and parsed (raw JSON in `probe2/wayback/anchors/`). Every sanity value matches.
- **Exact matches with civicAPI:** 5 of 12 anchors equal civicAPI vote-for-vote: Nov 4 22:28 ET, 22:50 ET and 14:16 ET; Nov 13; and the Nov 16 final.
  - Nov 3 10:28pm ET capture: civicAPI first saw the same values 58 s before NYT's internal `updated_at`.
  - Nov 4 2:14pm ET capture (+65): civicAPI had the same values 92 min before NYT's `updated_at`.
- **Disagreement 1, a fixed offset:** all 7 statewide embed anchors from Nov 5–11 are below civicAPI by exactly Colom −102, Hyde-Smith −31, Pinkins −16 (margin −71). The offset stays constant while both series move, so it is a batch one source has and the other doesn't, not timing. No embed value appears anywhere in civicAPI's history. By the Nov 13 state-page capture the two agree exactly again.
- **Disagreement 2, a lag:** NYT had the final count (+8,031) by 16:02 ET Nov 16. civicAPI stayed at +7,587 until it first saw the same final values at 03:42 UTC Nov 17, about 6.7 hours after NYT's internal time. The county diffs for that capture are in 6 counties: Lauderdale, Adams, Leflore, Clarke, Tallahatchie and Claiborne.
- **The NYT live model froze at 3:08am ET Nov 4,** at Colom 38.1% / Hyde-Smith 61.9%. That value then appears unchanged in every later capture through Nov 16. Kalshi was at about 80% at 3:08am and 92% at the +65 capture.
- **AP called the race for Colom** at 2026-11-11 22:59:11 UTC (from `outcome.winner_accepted_at`).
- **Kalshi:** the market closed 23:04:39 UTC Nov 11 and settled YES at 23:34. A fresh pull of 1-min candles via the public API gave 8,780 candles from Nov 4 05:00 UTC to close. The only gap over 30 min is 118 min before dawn on Nov 5. The pull is identical to the local files on 6,119 overlapping minutes.
- **Outputs:**
  - `probe2/nyt_ap_anchors.csv` and `probe2/nyt_ap_anchors_county.csv`;
  - `probe2/kalshi_10min_extended.csv`;
  - `probe2/ms_grid_10min.csv`, now 1,897 rows × 361 columns with anchor columns;
  - `probe2/anchor_vs_civicapi_vs_kalshi.csv`;
  - `probe2/plots/ms_anchors_civicapi_kalshi.png`.

**So what.** civicAPI can be trusted as the count series, so the next step is the first model comparison.

## Round 7: Tier 1 county model vs Kalshi, the first end-to-end comparison

**Why this step.** The data are aligned. The first real test is the project's core question: does a simple public model of the remaining vote reach the market's price?

**Setup:**
- Script: `model_tier1.py`. Outputs: `probe2/model_tier1_vs_kalshi.csv` (one row per 10-min grid time), `probe2/model_tier1_summary.csv` and `probe2/plots/ms_tier1_vs_kalshi.png`.
- Baseline: 2024 county presidential results from a public GitHub CSV (`fetch_baseline.sh`).
- Error sizes are assumed, not yet calibrated: a shared statewide lean error with sd 5, 10 or 20 points, plus a 15-point county error.

**How civicAPI's "% reporting" behaves:**
- In partly reported counties, counted ÷ % reporting lands within 0.2% of the county's final total (median), so it works as an expected-vote share.
- "100%" is not final. Counties marked 100% gained about 1.8% more votes afterwards (median), and up to 28% (Clay).
- The figure can go *down*: on Nov 7, DeSoto, Washington, Pearl River and George dropped from 100 to between 81 and 96.

**Results:**

| Window (ET) | Kalshi mean | Tier 1 real-time mean | Tier 1 oracle-turnout mean | Kalshi above model's upper band |
|---|---|---|---|---|
| 9:50pm–3am | 0.38 | 0.31 | 0.62 | 47% / 13% of rows |
| 3am–1pm (gap, then +65) | 0.84 | 0.21 | 0.66 | 100% / 92% |
| 1pm Nov 4 → close | 0.98 | 0.53 | 0.90 | 95% / 22% |

- **Before the flip, the market lagged public arithmetic.** At 11pm Colom trailed by 27k, with Hinds only 57% in and about 33k uncounted votes there at +66 Colom. Tier 1 projected a Colom margin of +4.0k (58%); Kalshi had 12%. At 11:50pm it was Tier 1 26% vs Kalshi 4%.
- **After the flip, the market ran far ahead of every county model.**
  - From 1am to 1pm, "% reporting" left only 7.3k votes outstanding, in Republican-leaning partly reported counties (mostly Jackson County at 83.2%). Tier 1 real-time projected −1.0k and about 21%. NYT's frozen model gave 38%, and Kalshi gave 60–92%.
  - With the *true* 27.5k remaining ballots (oracle), Tier 1 still projects only about +1.2k and 66%.
- **The late tail decides it.** From 3:03am to the final count:
  - 27,210 ballots were added, for a net Colom gain of +7,988.
  - Essentially all of that margin came from counties already at 100%. The largest were Hinds +1,290, DeSoto +815, Clay +781, Warren +726 and Lauderdale +709.
  - Those ballots broke 63.7% Colom, against 51.1% for election-night ballots in the same counties. The realized late lean was +0.291 in margin share, against the +0.042 that county shares predict.
- **Kalshi-implied late shift.** I asked how much extra Colom lean on the remaining ballots (with the true counts) makes the oracle model equal Kalshi. The answer is a median of +0.054 (range −0.02 to +0.11) from 1am to 1pm, against about +0.25 realized. Kalshi priced the *direction* of the late blue shift, but only about a fifth of its size.

**Takeaway:** in MS, the disagreement between market and models is about late ballot type and timing (absentee, affidavit and cured ballots counted after "100%"), not county arithmetic. Two consequences:
1. A county-level public model can't explain Kalshi's post-flip confidence.
2. A vote-type-aware public model might. If public MS history implies late ballots run at least about 5 points bluer than election-night ballots in the same county, Kalshi's price is explained by public processing. If not, the private-information question reopens.

**Next step:** build that prior from past MS elections (election-night vs certified counts).

**Caveats:**
- The error sizes are assumed.
- The 2024 baseline is used only for counties that haven't reported (mostly before 11:30pm).
- Oracle mode uses civicAPI's final snapshot, which equals NYT's final.
- Count times still have the 0–5 min first-seen lag.

## Round 8: lead/lag, Kalshi vs each count update (`leadlag.py`)

**Why this step.** Round 7 and the README's parts 7–9 compare price *levels*. The core hypothesis also says the market should react to each count a few minutes later, not before it, so test the timing.

**Question:** for each civicAPI count update on election night (9:45pm–1:30am ET, 80 updates), did Kalshi move before or after it, and by how many minutes?
- **"News" in an update:** how much it moved the public models' P(Colom). This is the change in the average of the three models in `../models.py` since the previous update. Raw margin change is the robustness check.
- **Kalshi prices:** 55k individual trades, timestamped to the second, plus 1-minute mid prices.
- **Plot:** `probe2/plots/ms_leadlag.png`.

**Timing first.**
- **civicAPI polls about every 27.5 s.** Gaps between snapshots are multiples of that. So a snapshot is at most ~30 s after civicAPI's upstream published it, which is tighter than the 0–5 min assumed in earlier rounds.
- **Against NYT's internal update stamp,** at the two night points where it can be matched, civicAPI saw the same count 1.0 min before and 0.7 min after.
- **Neither tells us when counties posted.** County sites and other feeds can be ahead of both.

**Results.**
1. **Distributed-lag regression** (the main estimate; it handles updates arriving 30 s to 2 min apart):
   - Kalshi's cumulative move per point of model news was **0.27 in the 10 min before** civicAPI saw the count and **0.70 in the 10 min after**, so about 70% came after.
   - The 95% bands are wide (before −0.21 to 0.82; after −0.04 to 1.26).
   - The hierarchical model alone and raw margin give the same pattern: after 0.35 vs before 0.08; after 0.28 vs before 0.04.
   - Even 10 minutes on, Kalshi had moved less than one point per point of model news.
2. **Cross-correlation:** it peaks at positive lags (Kalshi after), at +3 to +8 min. No lag clears the random-timing 95% band (|r| ≈ 0.17). Model news is a noisy signal.
3. **Kalshi's 9 biggest 2-minute moves (≥ 8 pts):**
   - 5 came within 2 min after a count update, 4 of them in the same direction as that update's news. A random moment has an update within 2 min 42% of the time, so 5/9 is not clearly above chance.
   - 3 (12:42am −16, 1:03am +13, 1:10am −14) had no count update within 2 min before or 5 min after: churn with no new count.
   - **1 led: the flip.** Kalshi went from about 35% to 77% between 12:51 and 12:54am, peaking about 2.7 min before civicAPI first showed Colom ahead (12:56:37; half-move −3.5 min). The climb began at the 12:51:31 update (−4,597), but the spike came before the +28 count reached civicAPI. That is more than civicAPI's 30 s polling explains. Either the batch showed up somewhere else first (a county site, AP), or traders extrapolated the last batch.
4. **The biggest isolated update (12:30:07am, +19.8 pts of news):**
   - Kalshi's half-move came 2.2 min after civicAPI saw it.
   - Its rise began ~6 min earlier, exactly at the previous update (12:23:57). The models scored that update as almost no news, but the market moved on it.

**So far:**
- On average Kalshi follows the count by a few minutes, and under-reacts relative to the models.
- The only clear lead is the flip, by ~3 min. Without county-site timestamps we can't tell whether that was faster public information or private.

**Caveats:**
- It's one race, with 80 updates in under 4 hours. The updates overlap, so per-update lags are noisy.
- "News" is our models' view. Traders may react to other things, such as the sign of the lead or which counties are left.
- civicAPI's upstream timing relative to counties is unknown.
- Mid prices are 1-min candle closes. Trade prices bounce between bid and ask.

## Round 9: calibrating the Tier 1 baseline on 2020 (`calib2020.py`)

**Why this step.** Every error size in our public models was set by hand (Tier 1: 0.10 statewide, 0.15 per county). The models also disagree by up to 60 points before the flip. So we can't yet say which public model is honest, and that leaves the one-to-one test against Kalshi ill-defined. The README's Tier 1 spec says to take the uncertainty "from how wrong this exact rule was when it was applied to past elections". This round does that.

**Data.**
- **Source:** NYT 2020 state-page JSON on Wayback. 10 Southern states (MS, AL, LA, AR, SC, TN, GA, KY, NC, OK), president + Senate, 21 races.
- **Snapshots:** every capture from Nov 4 to Nov 12 (thinned to one per 40 min, unchanged counts dropped), plus a late capture (Nov 24–Dec) as the final count.
- **What each capture has:** each county's votes, precincts reporting, and **Edison's expected total vote** for the county at that moment. That's the 2020 counterpart of AP's expected vote.
- **Baseline:** 2016 presidential county results.
- **Size:** 299 test points with Edison expected-vote turnout and 247 with precinct extrapolation. The raw captures (~300 files) are in `probe2/wayback/calib2020/` (gitignored).

**The rule.** Exactly Tier 1:
- remaining votes = expected total − counted;
- remaining lean = each county's counted share;
- projected final margin = counted margin + Σ remaining × lean.

**Error model.** err = final − projection ~ N(β·R, σ_S²R² + σ_C²ΣR_i²). It's fit by maximum likelihood, with each race weighted once, and tested leave-one-state-out.

| Turnout input | Bias β (margin per remaining vote) | σ_S (shared) | σ_C (county) | Hand-set coverage 50% / 90% | Calibrated, leave-one-state-out, 50% / 90% |
|---|---|---|---|---|---|
| Edison expected vote | **+0.14** | **0.20** | ≈0 | **22% / 56%** | **48% / 87%** |
| Precinct extrapolation | +0.15 | ≈0 | 0.90 | 23% / 44% | 56% / 89% |

1. **The hand-set errors were badly overconfident.** Their 90% intervals contained the real result only about half the time.
2. **The miss is systematic, not noise.**
   - What was still uncounted leaned about 14 points (margin per remaining vote) more Democratic than the rule assumed. That was the median in 8 of 10 states; AR and NC went the other way.
   - The shared error is about 0.20 per remaining vote, twice the hand-set 0.10. County-level noise adds almost nothing once the shared term is in.
3. **A rule calibrated this way holds up out of sample.** Fit on 9 states, its intervals cover 48% / 87% in the 10th, close to the 50% / 90% targets.
4. **By how far the count had got:**

   | Share of final vote counted | Points | Races | Hand-set coverage 50% / 90% | Calibrated coverage 50% / 90% |
   |---|---|---|---|---|
   | Under 90% | 33 | 11 | 24% / 77% | 74% / 100% |
   | 90–98% | 75 | 15 | 34% / 79% | 66% / 94% |
   | 98%+ | 191 | 21 | 19% / 47% | 43% / 91% |

   - Most points come from late in the count, so the calibration mostly describes the "late ballots" phase.
   - Early in the night the calibrated intervals are, if anything, too wide.

**Applied to MS 2026.** Tier 1 with AP-anchored turnout, average P(Colom) at each update against Kalshi 5 min later:

| | Kalshi | Hand-set | Calibrated spread, no bias | Calibrated spread + 2020 bias |
|---|---|---|---|---|
| Colom behind (79 updates) | 16% | 43% | 46% | 73% |
| Colom ahead, to 6pm Nov 4 (4) | 81% | 38% | 43% | **70%** |
| Nov 5 to close (42) | 99% | 54% | 52% | 78% |

- **The 2020 bias does most of the work after the flip.** Without it, Tier 1 assumes the outstanding ballots lean like the counted county shares, slightly Republican overall, so it projects roughly a tie. With the bias it reaches 70%, against Kalshi's 81%. A trader who knew how late ballots behaved in 2020 could have justified most of Kalshi's overnight confidence from public information.
- **Before the flip the calibrated rule moves further from Kalshi** (73% vs 16%). Now three independent public views say Kalshi was too pessimistic before the flip: this calibrated rule, NYT's live model (~77%) and the WaPo-style conformal model (~80%). That's no longer "our model is miscalibrated".
  - *Later correction (close-race section below): the ~77% NYT figure is the Hyde-Smith side. NYT's own P(Colom) was about 21–25% at those times, so NYT was not one of the three. The other two views stand.*
- **Still not one-to-one.** Even calibrated, Tier 1 stays below Kalshi from Nov 5 on (78% vs 99%). The 2020 spread is wide, and much of it is COVID-era mail.

**Caveats.**
- 2020 is one cycle, and a COVID mail year. The bias and spread are larger than in a normal year. Applying the 2020 bias to the early-night 2026 remaining vote, which is mostly Election Day ballots plus Hinds, probably overstates Colom's chances before the flip.
- Points within a race are correlated. Weighting each race once and testing leave-one-state-out reduces this but doesn't remove it.
- The final count is the latest capture that parses (Nov 24 for AL, AR, TN and KY, which may predate certification).
- Edison's expected vote in 2020 and AP's in 2026 are similar but not the same product.

**So what.** Calibrated, a public model explains much of Kalshi's confidence after the flip, but the comparison still rests on one race. The next step therefore goes broad (Round 10) instead of refining the model.

**Next** (as written at the time; not done).
- Repeat the calibration on a non-COVID cycle (2022 midterms or 2018, if NYT captures exist) to separate a normal late-ballot lean from 2020's mail effect.
- Then rerun the hierarchical and conformal models with calibrated errors.

## Round 10: beyond Mississippi: do election markets resolve before the call? (`xrace.py`)

**Why this step.** Every finding so far rests on one race. The project's goal is *early resolution*, and that's a claim about election markets in general: the price settles before the official call, and its certainty can be trusted. Kalshi's public API has every 2026 Senate and governor market (67 settled races), with 1-minute candles. NYT's results JSON has AP's call time for the Senate races and each state's last poll-closing time. So we can test the claim across all 67 races instead of one.

**Data.**
- Price = mid of the best bid and ask for the eventual winner, every minute (last trade if the book is one-sided).
- Call = AP's call for Senate races. For governors (and the two special Senate races), Kalshi's close time, which runs a median **6.7 min after AP** on the 31 Senate races where both exist (IQR 4–12 min). Governor leads are therefore overstated by about 7 min.
- Raw candles are cached in `kalshi/xrace/` (gitignored).

**H1: the market resolves well before the call. Supported.**
- 35/67 races were already ≥ 95% for the eventual winner when polls closed.
- For the other 32, the price rose to ≥ 95% *and stayed there* a median **142 min before the call** (IQR 87–194), and to ≥ 99% a median 48 min before.
- The median call came 209 min after polls closed, so the market had resolved about **two-thirds of the wait** before AP called it.
- Mississippi is the extreme case: lasting 95% about 7 days before the call. Alaska (ranked choice) is the other multi-day one.

**H2: election-night certainty can be trusted (no favourite–longshot bias). The prices were, if anything, *underconfident*.**

| Favourite's price (5-min samples, poll close −1 h to call) | Races | Implied | Favourite actually won |
|---|---|---|---|
| 50–70% | 14 | 64% | 61% |
| 70–80% | 16 | 74% | 94% |
| 80–90% | 26 | 86% | 99.7% |
| 90–95% | 33 | 93% | 99.9% |
| 95–99% | 63 | 98% | ≈100% (1 upset: MS) |
| 99%+ | 65 | 99.5% | 100% |

- Pooled samples within a race are highly correlated, so the robust version counts races: upsets the prices implied vs upsets that happened, among races not yet called.

  | Checkpoint | Races | Expected upsets | Actual | P(this few, if prices right) |
  |---|---|---|---|---|
  | 8am ET, election day | 67 | 7.0 | 3 (TX gov, MS Sen, SC Sen) | 0.05 |
  | Poll close | 66 | 5.6 | 3 | 0.16 |
  | +1 h | 44 | 2.4 | 1 (MS) | 0.28 |
  | +2 h | 38 | 1.5 | 1 | 0.55 |
  | +3 h | 31 | 0.5 | 1 | 0.90 |

- **Reading.** Before and at poll close, favourites won more often than their prices said. This is the classic favourite–longshot bias: underdogs priced too high. It's borderline at the race level (p = 0.05 at 8am, 0.16 at poll close). Once counting starts, the gap closes and prices look about right.
- **Mississippi is the one race where the market was confidently wrong after polls closed.** The eventual winner was below 20% for hours; no other race went below 28%. That makes MS the outlier in the sample, which is why the "was the information public?" question matters.
- **Caveat: one cycle.** Races share a national swing, so these 67 are not 67 independent tests. A uniform error would move all the upsets together. The underconfidence result needs 2022/2024 Kalshi or Polymarket data before it's a general truth.

**H3: deeper markets resolve faster. Not supported.**
- Across the 31 races open at poll close, more night volume goes with *later* lasting certainty: Spearman +0.36, p = 0.05.
- Controlling for how close the race was at poll close, the volume effect is +0.11 on log hours (90% CI −0.06..+0.30), i.e. no effect.
- Volume follows uncertainty (close races attract traders); it doesn't buy speed. Depth may still reduce noise. That's a separate test, e.g. price variance per minute vs volume.

**What this means for the project.**
1. "Early resolution" is real and large in general: about two hours ahead of AP in a typical uncalled race.
2. Election-night prices don't overstate certainty; if anything they understate it. A calibrated public model that agrees with the market adds little in the typical race.
3. The interesting cases are the outliers where market and public models disagree, like MS before the flip. MS is the only race in 67 where the market was confidently wrong, so it's the natural place to test the public-information question. Rounds 6–9 are the right focus.

**Next.** Run the same 67-race panel against NYT's live-model P(win) where the needle ran. Did the market lead or lag the public model in races *other* than MS? That turns the one-race smart-money test into a panel.

## Round 11: do markets resolve on *other states'* votes before their own count starts? (`xnational.py`)

**Why this step.** Round 10 showed markets settle about two hours before AP. That's from *local* returns, but polls close in waves from 7pm to midnight ET. A market for a 9pm state watches two hours of other states' results before any of its own votes are counted. If outcomes share a national swing, a working market should:
- move before its own polls close;
- move the right way;
- pick up the news from states already counting quickly.

This is a general claim about prediction markets: they price correlated outcomes and learn across markets. It also matters for Mississippi, since part of any market move could come from other states rather than MS's own count. Data: the same 67 Kalshi markets (1-min candles, cached locally) and NYT poll-closing times.

**Data fix.** NYT's feed lists Alaska's poll close as Nov 3 05:00 UTC, a day early. `xrace.nyt_meta` now moves any pre-election-day time forward 24 h. Rerunning Round 10 changes only the Alaska row and the depth test:
- Spearman +0.40, p = 0.02.
- Volume coefficient +0.22 (90% CI −0.02..+0.43), controlling for closeness.
- The conclusion stands: volume doesn't speed resolution, if anything the reverse.

**H1: markets resolve part of the race before a single local vote. Supported.**
- Uncertainty = log loss of the winner's price at 6pm ET.
- Between 6pm and the state's own poll close, markets resolved **21%** of it, for the 54 races closing at 8pm or later. A placebo window of the same length ending at 6pm resolved −1%. Difference 90% CI +0.40..+3.24 (race bootstrap).
- The later the close, the more was resolved before it: **34%** for states closing at 9pm or later (CI wide, n = 27).

**H2: the move pointed the right way, but only partly far enough. Supported, with a twist.**
- **All in one direction.** All 18 competitive two-way races (Democratic price 5–95% at 6pm) moved toward the Democrat before their own polls closed, a mean of +10 points. None moved toward the Republican, and 14 moved by 2 points or more.
- **Mostly right.** Democrats then beat the 6pm prices across the board: 15 wins against 10.95 expected. The pre-close move pointed at the winner in 13 of 14 races. The exception is Nebraska governor, which went from 12% to 36% Democratic and the Republican won.
- **But only part of the way.** Before their own count, the markets closed **45%** of the gap between the 6pm prices and the Democratic seats actually won (90% race bootstrap 26–80%).
- **Reading.** Markets read the national swing from early states and spread it across later ones, in the right direction but not fully. That fits Round 10's finding that favourites were underpriced: markets under-react to correlated news.
- **Caveats.**
  - This is one national shock, so "14 of 14 moved toward the Democrat" is closer to one observation than 14.
  - "Right direction" partly just restates that 2026 was a Democratic year.
  - Some of the pre-close move may come from turnout reports or exit polls, not other states' counts. The placebo rules out ordinary daytime drift but not those.

**H3: news spreads between markets within 5 minutes. Not determined.**
- I regressed each waiting market's 5-minute Democratic price change on the average change in markets already counting, at the same bar and one and two bars later.
- Same bar +0.05, 5 min later +0.09, 10 min later +0.00, with every 90% CI covering 0 (411 race-bars, 29 markets).
- At 5-minute resolution the signal is too noisy. Most of the cross-market learning shows up as a slow drift (panel 1), not sharp co-moves.

**Mississippi.** MS moved only from 14% to 16% for Colom before its 8pm close, among the smallest moves of the competitive races. The national Democratic swing barely reached the MS market. That fits an MS market whose pessimism didn't respond to public news, the same pattern Rounds 6–9 found against the public models.

**What this adds.** Early resolution has two sources: the state's own count, and the national swing read from other states. The second is real (about a fifth of the uncertainty is resolved before the count) and points the right way, but markets apply it only partly. A simple trading rule follows, to test out of sample on 2022/2024 data: push late-closing markets further along the early-state swing.

**Next.** Use pre-2026 cycles (Kalshi/Polymarket 2024, PredictIt 2022, if the price history can be pulled) to check whether under-reaction to the national swing and favourite underpricing repeat, since 2026 alone is one national draw.

## Round 12: out-of-sample replication on 2024, a second national draw (`xreplicate.py`)

**Why this step.** Rounds 10–11 rest on one national shock: 2026 was a Democratic year, so its 67 races aren't 67 independent tests. Kalshi's `/historical/` API still serves the settled 2024 markets: president by state, Senate and governor. NYT's 2024 results JSON on Wayback has AP's call times and the poll-closing times. 2024 swung the other way, toward Republicans, so a general market pattern should reappear with the partisan sign flipped. Both years run through the same code.

**Panel.** 2024 has 76 races (49 presidential states, 17 Senate, 10 governor); 2026 has the 67 from Round 10. 2024 drops states with two Senate races and races without an AP call in the NYT file.

**Big difference between years: liquidity.**
- Kalshi's 2024 state markets were new (election contracts launched Oct 2024) and thin: median 10k contracts on election day, against 247k in 2026.
- They were active in a median of 19 minutes between 6pm and the call, against 166 in 2026.
- Historical candles exist only for minutes with activity, and many safe-state markets sat at a 0.92–0.96 bid against a 1.00 ask.

| Test | 2026 | 2024 | Replicates? |
|---|---|---|---|
| R1: races open at poll close holding 95% before the call (median) | 142 min, 66% of the wait | 21 min, 15% (deepest third: 77 min, 20%) | **Weaker.** 2024 calls came fast and thin books rarely quoted ≥ 95% |
| R2: upsets implied vs actual at poll close | 5.7 vs 3 (p = 0.15) | 7.7 vs 2 (**p = 0.009**) | **Yes.** Pooled: 13.4 implied vs 5 actual, **p = 0.004**; 8am: 13.2 vs 6, p = 0.01; +1 h: 8.3 vs 3, p = 0.02 |
| R3: share of 6pm uncertainty resolved before own close (placebo) | +21% (−1%) | +0% (−1%) | **No** |
| R4: competitive races moving toward the overperforming party before own close | 14 toward, 0 against; 44% of the gap closed (26–77%) | 13 toward R, 3 against; 42% closed (15–119%) | **Yes, sign flipped.** Same direction, same under-reaction |
| R5: favourite underpricing concentrated in thin markets? | | | **No** |

**R5 detail.** Pooled across both years and split into thirds by election-day volume, prices implied 4–7 more upsets per 100 races than happened in every third:

| Volume third | Median contracts | Implied minus actual upsets per 100 races, at poll close |
|---|---|---|
| Thin | 2.6k | 4 |
| Middle | 73k | 7 |
| Deep | 1.1M | 6 |

Deep markets underprice favourites as much as thin ones, so this isn't just illiquid books stuck below $1.

**Reading.**
1. **Favourite underpricing is the robust finding.** It shows up in both years, both partisan directions, and every liquidity third. Pooled over 141 races at poll close, favourites lost 5 times where prices implied 13; that few would happen by chance about 0.4% of the time. On election night, Kalshi prices sit closer to 50% than the outcomes justify. That's the classic favourite–longshot bias, and here it doesn't come from thin markets.
2. **Under-reaction to the national swing also replicates.** In both years competitive late-closing markets moved toward whichever party was overperforming before their own count, and closed only about 40–45% of the gap.
3. **R3 doesn't replicate.** In 2024, late-closing markets as a group didn't resolve uncertainty before their own count. One reason may be that most of 2024's late-closing races were safe states sitting in thin books. Round 11's "about a fifth resolved before the local count" should be treated as 2026-specific.
4. **Early resolution (R1) is weaker in 2024.** In 2024 AP called many states within an hour of poll close, and the thin books rarely quoted ≥ 95%. The "two hours ahead of AP" figure is a 2026 / liquid-market number, not a general law.

**For Mississippi.** If favourites are systematically underpriced, a confident market is *more* trustworthy than its price suggests. Before the flip, Kalshi had Colom at about 15%. Read as a favourite (Hyde-Smith about 85%), this pattern says the market would usually be right. MS is one of the handful of upsets in 141 races, so its pre-flip pessimism looks less like a systematic bias than a rare miss. The open question stays whether public models had the information to avoid it (Rounds 6–9).

**Caveats.**
- Two national draws is still small. Pooled upset counts assume the two years are independent, but races within a year are not.
- 2024 data is thin, and the historical candles are sparse.
- 2024 and 2026 cover different offices: 2024 is mostly presidential states.

**Next.** A trading-rule backtest: buy favourites at poll close in both years and see whether the underpricing survives the spread and Kalshi's fees. If it doesn't, the bias may be the cost of locking up capital in near-certain contracts rather than a mistake.

## Round 13: is the favourite underpricing free money, or a limit to arbitrage? (`xbacktest.py`, historical only, no orders)

**Why this step.** Round 12's most robust result was that election-night favourites are underpriced in both years and every liquidity third. A broad question about prediction markets follows: is that a *mistake* (money left on the table), or the *price of trading* (spread, fees, capital tied up until settlement)? In the second case, a well-functioning market shows the bias without anyone being able to profit from it. Kalshi's 2024 and 2026 contracts make a natural test:
- Same exchange and fee, quadratic: 0.07 × P × (1 − P) per contract.
- 2024 markets settled at state certification, about **62 days** after election night; 2026 markets settled at the call, within **hours**.

**Backtest.**
- At each checkpoint (8am ET, poll close, +1 h, +2 h), buy one contract of the favourite in every uncalled two-way race with a fresh two-sided quote (≤ 60 min old). That's 126 races at poll close across both years.
- Price paid is the **ask**: the winner market's yes ask, or 1 − its yes bid when the favourite is the other side. The fee is added.
- Hold to settlement. For 2024 there's also an "exit" variant that sells at the bid 1 h after the call; 2026 has no book after its close.
- **Inference.**
  - The race bootstrap can't see losses that didn't happen: all 69 favourites priced 95¢ or more won.
  - So the main test simulates outcomes as if ask + fee were the fair probability, and asks how often buying everything earns at least what it did ("p if ask fair").

| Entry at poll close | Races | Edge at mid | At ask | **Net of fee** | p if ask fair | Return per $ | Held |
|---|---|---|---|---|---|---|---|
| 2024 | 67 | +8.0¢ | +5.3¢ | **+4.9¢** | 0.07 | 5.3% | 62 days (≈36%/yr) |
| 2026 | 59 | +3.2¢ | +2.7¢ | **+2.2¢** | 0.35 | 2.4% | 0.5 days |
| Both | 126 | +5.8¢ | +4.1¢ | **+3.6¢** | **0.06** | 3.9% | |
| Both, 8am ET entry | 102 | +6.3¢ | +5.8¢ | **+5.2¢** | **0.045** | 5.8% | |

Average spread is 5.4¢ in 2024 and 1.1¢ in 2026; the fee averages about 0.4¢.

By the favourite's price, pooled, poll close:

| Favourite's price | Trades | Won | Net per contract | Return per $ | p if ask fair |
|---|---|---|---|---|---|
| 50–80¢ | 21 | 81% | +8.9¢ | 12% | 0.26 |
| 80–95¢ | 36 | 97% | +5.1¢ | 5.5% | 0.21 |
| 95–100¢ | 69 | 100% | +1.3¢ | 1.3% | 0.40 |

**Results.**
1. **Costs take about a third of the edge, not all of it.**
   - The spread and fee take 1.7–2.2¢ of a 5.8¢ mid edge (pooled, poll close; up to 3¢ of 8¢ in 2024's wide books).
   - A net edge of about **+3.6 to +5.2¢ per contract** survives in both years, at borderline significance (pooled p ≈ 0.05–0.06).
   - So the bias is *not* fully a spread/fee artefact.
2. **At the top end the bias is a limit to arbitrage.**
   - Favourites priced ≥ 95¢ return 1.3¢ per contract.
   - 2024: that's 1.5% for 62 days of locked capital (~9.5% a year), and **negative (−3.9¢) if you need to sell after the call**, since thin post-call bids sit below 99¢.
   - 2026: ~1% overnight, but there's only a 1–2¢ margin before one loss (−97¢) wipes out 60 wins.
   - Nobody rational corrects these prices. That is the classic explanation of the favourite–longshot bias.
3. **The money, if any, is in the competitive middle (50–95¢)**, at 5–12% per dollar.
   - That's where Round 12's extra upsets were implied, and where the race is still being counted.
   - Individually, each band's evidence is weak: 21 and 36 trades, p ≈ 0.2–0.3.
4. **Capital lock-up doesn't explain 2024.** ~36% a year over two months is far above any interest rate. The 2024 edge in the middle bands looks more like a mistake (or risk aversion over a correlated national bet) than a capital cost.

**Caveats.**
- **Capacity unknown.** Candles give the top-of-book price, not size. In 2024's thin books (median 10k contracts on the day) only a few hundred contracts were probably available at the ask, so the dollar opportunity is small.
- **Correlated risk.** Within a year, favourites lose together when the national swing surprises: two years, two wins. A year where the swing broke against the favourites (e.g. a 2016-style polling miss) would show large losses. Some of the "edge" is plausibly a premium for that correlated tail.
- 2024 historical quotes are sparse, and ≤ 60-min staleness is still stale. 2026 governor "calls" are Kalshi close times.
- **Fees.** Takers only, rounding ignored. Makers pay less but wouldn't get filled at the ask.

**For the project.**
- Election-night Kalshi prices at the extremes (≥ 95¢) can be read almost literally: the remaining gap is a capital and tail-risk cost, not information.
- In the competitive middle, the price understates the favourite by a few points, consistently across years.
- For MS, Kalshi's ~85% on Hyde-Smith before the flip was a middle-band favourite: by this evidence, if anything an *understatement* of the market's confidence. Colom's win was the rare upset, not a sign that the market was systematically overconfident.

## Round 14: under-reaction inside each market? Momentum vs reversal on election night (`xmomentum.py`, historical only)

**Why this step.** Rounds 11 and 13 found two cross-market pricing errors: markets moved only ~45% of the way on the national swing, and favourites stay underpriced. If under-reaction is *how* these markets absorb news, it should also show inside each market's own price path as **momentum**: after a move, the price keeps drifting the same way. If prices are the best forecast available (a martingale), past moves shouldn't predict future ones. Noise trading would show **reversals**. This is the standard weak-form efficiency test in finance, applied to election night.

**Data and method.**
- Panel: 143 races (76 Kalshi 2024, 67 Kalshi 2026). Price is the bid/ask mid on a 5-min grid.
- Window: election night is 6pm ET until the AP call. The control is election day 8am–6pm ET, when there's little news.
- Moves are measured in probability points, oriented on whoever is the favourite at the time (no look-ahead). Settled markets (≥ 97¢) are dropped.
- I regressed each later change on the earlier change, with a race-cluster bootstrap.
- Big-move event study: every move of ≥ 10 points in 30 min on election night (171 events, 43 races).

**H1: momentum. Not found.**

| Past → next (pooled, election night) | Slope | 90% CI |
|---|---|---|
| 10 min → 30 min | −0.09 | −0.27..+0.08 |
| 30 → 30 | +0.00 | −0.09..+0.08 |
| 30 → 60 | −0.11 | −0.26..+0.06 |
| 60 → 120 | +0.13 | −0.08..+0.32 |

- No horizon shows significant momentum in either year, and the daytime control looks the same.
- One of 24 year-by-horizon slopes excludes 0 at 90%: 2026, 30 → 60, −0.26, a mild reversal. That's about what chance gives across 24 tests.

**H2: big moves stick. Yes, no continuation and no reversal.**
- After a ≥ 10-point move in 30 min, the price moved a further −0.9 / −0.6 / +0.3 points over the next 30 / 60 / 120 min (pooled). Every interval covers 0.
- These moves pointed at the eventual winner 66% of the time. That's expected of informative news and isn't itself an efficiency test.

**H3: a thin-market effect? No momentum anywhere.**
- 2024 thin-trading windows −0.25 (−0.67..+0.01), active +0.04.
- 2026 thin −0.36 (very wide), active −0.27 (−0.56..−0.03).
- If anything, there's slight over-reaction and reversal, not under-reaction.

**Reading: a broader point about how these markets go wrong.**
- **In time, each market is about efficient.** Election-night Kalshi prices behave close to a martingale: a move is all of the news, with no predictable continuation. A trader who just follows price moves can't profit.
- **The errors from Rounds 11–13 are cross-sectional instead.**
  - They're in the price *level* relative to outcomes: favourites a few points too low.
  - And in how far news *carries between related markets*: a late-closing state moving only about halfway on early states' swing.
- Each market fully absorbs its *own* news flow, but the market as a system under-uses *correlations across markets* and keeps a persistent level bias.
- This matches the finance pattern where single prices are weak-form efficient while cross-asset links (lead–lag between related assets) and risk premia (here, the favourite–longshot gap) persist.
- **For early resolution:** the useful signals are not a market's own momentum but (a) other markets' moves before a state's count starts, and (b) a de-biasing of the price level.

**For Mississippi.** The post-flip drift from about 80% to 99% over days isn't evidence of general sluggishness. Across 143 markets, big moves neither continue nor reverse on average. The MS drift fits new count information arriving over those days.

**Caveats.**
- 2024 candles are sparse, so forward-filled stale stretches add zero changes. They bias slopes toward 0, but they're why 2024 is reported separately and why 2026 (dense) is the cleaner test.
- Overlapping windows within a race are handled by the race bootstrap. The event-study CIs (panel 2) treat events as independent and are only approximate.
- Some of the short-horizon reversal could be mid-price noise as the spread widens and narrows.

**Next.** Turn the cross-market finding into a test of a forecasting rule:
- predict a late-closing market's move from the price moves in already-counting markets;
- check whether that prediction beats the market's own price at the state's poll close, out of sample across years.

## Round 15: can a public cross-market rule beat the market at a state's poll close? (`xswing.py`, historical, out of sample)

**Why this step.** The one market inefficiency that replicated across 2024 and 2026 is under-reaction to the national swing: competitive markets close only about 40–45% of the gap before their own count. Round 14 showed single markets are otherwise efficient in time. So the obvious early-resolution question is practical: does a simple *public* rule that pushes a late-closing market further along the swing already visible in counting markets forecast better than the market's own price? The out-of-sample test is fitting on one year and scoring on the other. A year where the market rule works in both directions (D in 2026, R in 2024) is the cleanest test available.

**Rule (one parameter, specified before looking at scores).**
- S(t) = mean change since 6pm ET in logit Democratic price across "signal" markets: two-way races, competitive at 6pm (5–95%), whose polls closed at least 15 min before t.
- At a target race's poll close (two-way, competitive at 6pm, closing 8pm ET or later): logit f = logit(market price) + k · S.
- Targets: 24 in 2024, 18 in 2026. Each target is scored on its own outcome.

**Results.**

| | Value |
|---|---|
| In-sample k, 2024 / 2026 / pooled | **+1.11 / +0.85 / +0.95** |
| Out of sample, test 2024 (k = 0.85 from 2026) | log loss 0.277 → 0.266 (improvement +0.011, 90% CI −0.015..+0.038) |
| Out of sample, test 2026 (k = 1.11 from 2024) | 0.269 → 0.255 (+0.015, CI −0.060..+0.069) |
| Pooled out of sample (42 races) | +0.013 (CI −0.021..+0.042, p ≈ 0.23); rule closer to the outcome in **30 of 42** races; Brier unchanged (0.080 → 0.080) |
| Benchmark: market 1 h after its own poll close | log loss 0.18 |

1. **The under-reaction coefficient is stable across years with opposite swings.**
   - The best k is about 1 in both a Democratic year and a Republican year.
   - So at its poll close, a late market should have moved about one more "swing unit" than it did.
   - That's a consistent, signed, cross-year regularity, matching Rounds 11–12's "about halfway".
2. **Out of sample, the rule helps a little and in the right direction in both years, but not significantly.**
   - About 1.3% lower log loss; closer to the outcome in 30/42 races.
   - The gain is about **an eighth** of what one hour of the state's own count adds (0.27 → 0.18).
   - It's also concentrated in safe-ish races being pushed toward certainty. The biggest single miss is Nebraska governor 2026: pushed from 35% to 65% Democratic, and the Republican won.
3. **Effective sample is tiny.** All targets closing at the same hour share the same S, so each year contributes only about 3–4 distinct signal values. The stability of k across two years is more convincing than any p-value here.

**Reading.**
- Cross-market under-reaction is real and stable enough to estimate (k ≈ 1), but it's worth only a little forecast accuracy before the local count begins.
- Prediction markets largely, but not fully, price correlation between related contracts, and the leftover is small next to the state's own count.
- For early resolution, a cross-market adjustment is a modest prior correction. Most of the gain still comes from the local count.

**For Mississippi.** The rule would have moved Colom from 15.5% to 19% at MS's 8pm poll close: the right direction, far too little. The 2026 national swing at 8pm was still small (S = 0.25), and MS's later surprise came from its own count. That brings the question back to whether public count-based models had the information (Rounds 6–9).

**Caveats.**
- Two years, 42 targets, and few distinct signal values.
- The signal includes markets that have already partly resolved; their logit is clipped at 1–99%.
- The swing signal uses Democratic logit moves, while 2024 is mostly presidential states and 2026 is Senate/governor.
- Historical analysis only.

## Round 16: two venues, one event: Kalshi vs Polymarket on election night (`xvenue.py`, historical)

**Why this step.** Every result so far comes from one exchange. The law of one price is a basic claim about prediction markets: two venues trading the same event should agree up to trading costs, and arbitrage should close gaps fast. If they disagree, "the market's view" isn't one number, and anything we've said about "Kalshi's confidence" in MS could be one crowd's quirk. Polymarket's public API has the same 2026 races ("{state}-senate-election-winner", "{state}-governor-winner-2026") with 1-minute price history. Raw pulls are cached in `kalshi/xvenue/` (gitignored).

**Data correction (affects Rounds 10–15).** Kalshi's `SENATELA-26` event is the **Kentucky** Senate race (titled "Kentucky Senate winner?", Barr v Booker). It had been given Louisiana's 9pm poll close; Kentucky's is 7pm.
- Fixed at the source: `xrace.STATE_FIX`. All six downstream scripts were rerun.
- It's a safe race (97% at 6pm). The headline figures are unchanged at the reported precision, except for last-digit shifts:
  - Round 10: 33 races open at poll close (was 32), lasting 95% a median 142 min before the call.
  - Round 11: 21% resolved before own close; gap closed 45%.
  - Round 12: pooled upsets unchanged.
  - Round 13: net edge 3.66¢ (was 3.64¢).
  - Round 15: unchanged.
- No other 2026 event title disagrees with its ticker. 2024 events are joined to NYT by state, so a mislabelled 2024 ticker would have been dropped, not mismatched.

**Panel.** 54 of 59 two-way 2026 races matched on both venues: 26,450 race-minutes on election night (6pm ET to the AP call). Kalshi = bid/ask mid (and last trade); Polymarket = its reported price.

**H1: law of one price. Holds tightly.**
- Median |gap| **0.35 points**. The gap exceeds 5 points in 0.4% of minutes and 10 points in 0.1%.
- Gaps decay with a median half-life of **3 minutes**.
- At poll close no race differed by more than 5 points. Mississippi: Colom **15.5% on Kalshi, 16.0% on Polymarket**. The median gap through the MS night was 0.3 points, and the two paths are on top of each other through the flip.
- **So Kalshi's pre-flip pessimism on MS was shared by the deeper Polymarket crowd ($6.7M volume).** It was the market's view, not one venue's.

**H1b: a small, systematic level gap.**
- Kalshi prices the favourite **0.6 points lower** than Polymarket (race average −0.59, 90% −0.77..−0.39), lower in **28 of 33** races. By band: 50–80¢ −0.4, 80–95¢ −0.8, 95–97¢ −0.6 points.
- That's about the size of Kalshi's taker fee for buying a favourite (0.07·P·(1−P), ≈0.6–1¢ at 80–95¢). Polymarket charges mostly no trading fees. Kalshi's favourite price looks shaded by its own fee.
- **But this explains little of Round 12's favourite underpricing.** On these 54 races at poll close, Kalshi prices implied 4.5 upsets and Polymarket's 4.2, against 3 actual. Both venues underprice favourites; the fee wedge is about 0.2 of the ~1.3 missing upsets.

**H2: price discovery. No leader once timestamps are aligned.**
- Raw, Polymarket appears to follow Kalshi: lag coefficients sum to 1.8, whether Kalshi is the mid or the last trade.
- But the cross-correlation of 1-min changes is **0.83 at exactly +1 minute** and about 0 elsewhere (0.20 at 0, 0.20 at +2). An exact one-minute offset is a timestamp convention, most likely Polymarket stamping the start of each minute. Polymarket's trade endpoint is gone (HTTP 410), so I couldn't confirm against raw trades.
- Aligned by one minute: same-minute correlation 0.83, and each venue partly follows the other's last 5 minutes (Kalshi 0.61 [0.23..0.95], Polymarket 0.75 [0.46..1.09]). That's **two-way error correction with no clear leader**.
- First to lasting 95% among the 24 open races: Polymarket in 11, Kalshi in 6, within a minute in 7; median difference 0 min.

**H3: accuracy.**
- At poll close Polymarket scored slightly better: log loss 0.137 vs Kalshi 0.146 (difference 0.009, 90% 0.004..0.013). This is mostly the same favourite-level gap: Polymarket's favourites are a little closer to their (high) true win rate.
- The two-venue average (0.141) is not better than Polymarket alone. The crowds carry almost no independent information at that moment.

**Reading: a broad point about prediction markets.**
- Across venues, election-night prices are **one market**: they agree within about a third of a point, gaps close in minutes, and news shows up on both within the same minute.
- The remaining differences are *structural*: fees shading the favourite on Kalshi. They aren't informational.
- So the inefficiencies from Rounds 11–15 (favourite underpricing, under-reaction to the national swing) are properties of election prediction markets *as a whole*, not of one exchange. Polymarket underprices favourites as well.

**For Mississippi.** Both venues had Colom at about 15–16% before the flip and moved together through it. Whatever the pre-flip pessimism reflected, it was the consensus of both crowds. The question of whether public count-based models had information the market lacked (Rounds 6–9) now applies to "the market", not to Kalshi.

**Caveats.**
- Polymarket's reported price may be last-trade or a mid, and its timestamp convention is inferred from the data, not documented.
- One cycle (2026). Polymarket's 2024 state markets could repeat this, but its US access and contracts differed in 2024.
- Lifetime event volume is used as a rough size measure; election-night volume per venue isn't compared.

## Round 17: beyond who wins: margin-of-victory markets, coherence and distributional calibration (`xmargin.py`, historical)

**Why this step.** Every test so far used one contract type: who wins. Polymarket also lists a margin-of-victory market for most 2026 races (`{state}-{senate|governor}-margin-of-victory-2026`; buckets such as "Republican by 3%–6%"). That prices the full distribution of the D-minus-R margin. Two general questions about prediction markets follow:
- Are different contracts on the same event **coherent**?
- Do markets get the **shape** of uncertainty right, not just the winner? Rounds 12–16 found winner prices *underconfident*, so the natural prediction was margin distributions that are too *wide*.

**Method.**
- 41 races where a margin market resolved (one bucket settled at, or is stuck near, $1). Prices are taken at 8am ET election day, the state's poll close, and +1 h. Placeholder contracts ("Person A", "Other") are dropped.
- **Coherence:** P(D wins) implied by the margin buckets (normalised) vs the winner market's price at the same moment.
- **Calibration:** the randomised PIT, i.e. where the actual margin fell in the market's own cumulative distribution. A calibrated market gives uniform PITs:
  - a hump in the middle means too wide;
  - a U shape means too narrow;
  - a tilt means the centre was in the wrong place.
- The raw minute histories are cached in `kalshi/xmargin/` (gitignored).

**H1: coherence. Holds.**
- The margin-implied P(D) is within a median **1.2 points** of the winner market at every checkpoint (1.3–2.2 among well-formed markets).
- It runs a little below the winner market at poll close: −0.9 points on average, and the favourite is 0.3–0.6 points less likely.
- Bucket prices sum to about 1.01 at 8am, but to 1.12–1.24 later. Several thin markets (e.g. WY, HI and NM governor) sum to 1.9–2.0, with stale or empty-book quotes on buckets nobody trades.
- So the thin derivative market tracks the deep winner market closely, but its individual bucket prices are noisy.

**H2: width. Calibrated, not too wide.**
- At 8am and at poll close, **51%** of realised margins fell inside the central 50% of the market's distribution (target 50%), and **83%** inside the central 80% (target 80%). +1 h: 59% / 89% of 27 races, binomial p = 0.44 / 0.34.
- Limiting to well-formed markets (bucket sum ≤ 1.25) gives 50% / 82%.
- **So the underconfidence found in winner prices does *not* show up as margin distributions that are too wide.**

**H2b: location. Off by the 2026 national swing, and the market learns it through the night.**

| Checkpoint | Races | Mean PIT (0.5 = centred) | PITs above 0.5 |
|---|---|---|---|
| 8am ET | 41 | **0.67** (p < 0.001) | 34 / 41 |
| Poll close | 41 | 0.64 (p < 0.001) | 30 / 41 |
| +1 h | 27 | 0.60 (p = 0.03) | 18 / 27 |

- Margins came in more Democratic than the markets' medians in most races. The tilt shrinks over the night as counts arrive, but much of it is still there at poll close.
- That's the same under-reaction to the national swing as Rounds 11–12 and 15, now in the full margin distribution.
- The p-values treat 41 races as independent. They share one national shock, so the honest summary is **one** location miss (the 2026 Democratic swing) that was not priced, not 41.

**Reading: a broad point about prediction markets.**
- Different contracts on the same event are coherent to about a point.
- The *width* of the uncertainty is about right. What's wrong is the *centre*, by a common, correlated error.
- That narrows down the winner-market "underconfidence" of Rounds 12–13. Markets don't spread probability too thinly within a race. Their mistakes are:
  - a shared directional miss in a given year;
  - favourite prices held a few points below their win rate (shown across both years in Round 12, where the swing pointed in opposite directions, so it's not just this location effect).
- For early resolution, a margin market contributes about the same information as the winner market, plus a usable distribution of the margin.

**For Mississippi.** The MS margin market created before the election (`...-first-round-…`) is still unresolved. The settled one (`mississippi-senate-election-margin-of-victory`, ±1.5% buckets) was listed during the count, so neither enters this panel. Polymarket's MS **turnout** market (open on election night, $19k) is a direct market estimate of total votes, the "remaining vote" denominator. Comparing it to AP's expected vote (948k → 964k → 989k) is a natural next test of whether the market's turnout belief explains its pre-flip pessimism.

**Caveats.**
- One cycle and one national swing.
- Thin margin markets with stale quotes; their reported price may be a midpoint across a wide spread.
- The randomised PIT inside wide catch-all buckets (e.g. "Democrat wins", "by 21% or more") adds noise.
- Resolution for unclosed events is inferred from prices stuck at ≥ 95¢.

## Round 18: does the market know the denominator? Turnout markets vs AP's expected vote (`xturnout.py`, historical)

**Why this step.** The remaining-vote question rests on one number: how many votes there will be in total. AP publishes an expected total during the count, and NYT's live model publishes a turnout range. Polymarket ran election-night turnout markets for 35 Senate races (`{state}-senate-election-turnout`, buckets of total votes; trading closed at midnight ET). That gives a test of how markets use *public numerical estimates*, and a direct look at what the market believed about Mississippi's remaining vote.
- Truth: NYT's Nov 15 capture (`total_votes`).
- Comparison point: NYT's 03:50 UTC capture (10:50pm ET), inside the trading window. It has AP's `total_expected_vote` and NYT's `turnout_quantile` for every race.
- Raw Polymarket histories are cached in `kalshi/xturnout/` (gitignored).

**H1: is the market anchored to AP's expected vote? No. It does better than AP, but worse than NYT's model.**

| Estimate | Median \|error\| vs final | Mean error | Too low in |
|---|---|---|---|
| NYT model median, 10:50pm | **1.6%** | −0.6% | 43% |
| Market median, 8am ET | 2.6% | +1.5% | 37% |
| Market median, 10:50pm ET | 3.6% | +2.6% | 31% |
| AP expected vote, 10:50pm | 5.1% | **+4.6%** | 14% |

- AP's expected vote at 10:50pm ran **high**: it overstated the final in 30 of 35 races, by 4.6% on average (up to 12–13% in AL and ME).
- The market sat below AP in 23 of 35 races. Its errors only weakly track AP's (Spearman +0.36). Its |error| is smaller than AP's, but not significantly (Wilcoxon p = 0.14).
- The market **drifted away from the truth** between 8am and 10:50pm (2.6% → 3.6%), partly toward AP's high numbers.
- NYT's model, which combines AP's expected vote with its own turnout model, was clearly best.

**H2: is the market's turnout distribution calibrated? Too wide.**
- The final total fell inside the market's central 50% in **83%** of races at 8am (80% at 10:50pm), where 50% is the target (p < 0.001). It fell inside the central 80% in 97% (target 80%, p = 0.009).
- Caveat: these markets are thin. Buckets sum to a median of 1.4, with stale quotes on unlikely buckets, and the buckets are coarse. Both mechanically fatten the tails, so part of the "too wide" result is market microstructure, not belief.

**H3: Mississippi. The market expected too few remaining votes.**

| At 10:50pm ET (765,064 counted; Colom behind by 30,398) | Expected total | Implied remaining | Colom's needed margin among remaining votes* |
|---|---|---|---|
| Market median | 914,785 (8am: 835,338) | **149,721** | **≈ 20.3 points** |
| AP expected vote | 964,292 | 199,228 | ≈ 15.3 points |
| NYT model median | 942,460 | 177,396 | ≈ 17.1 points |
| **Actual** | **971,660** | **206,596** | **≈ 14.7 points** |

\*Deficit ÷ remaining votes, ignoring the third-party candidate's ~2%.

- MS was one of the two biggest turnout *under*-estimates among the 35 races (−5.9% at 10:50pm; −14% at 8am). AP was nearly right (−0.8%).
- A trader using the turnout market's denominator would have thought Colom needed to win the outstanding vote by about 20 points. With AP's (correct) expected vote he needed about 15. This is a concrete, *public-information* reason for the market's pre-flip pessimism: it underestimated the remaining vote by about a quarter.
- AP's figure was public all night. So this points to **the market failing to use a public number**, not to private information.
- Caveat: the MS turnout market was thin ($19k lifetime), and the main winner markets may not have shared its denominator. This is suggestive evidence, not proof that winner-market traders held the same turnout belief.

**Reading.**
- Markets don't simply copy public estimates. Here they beat AP's (biased-high) expected vote but lost to a model that used it carefully.
- Their distributions over a numerical quantity are too wide when the market is thin.
- For early resolution, the denominator is a weak point. The largest single public-information lever in the MS case was a turnout number the market underused.

## Summary of Rounds 9–18

**Five most important takeaways (early resolution and how prediction markets work).**
1. **Election markets do resolve early, and that's mostly local-count information absorbed efficiently** (R10, R14, R16).
   - In liquid 2026 markets the winner was priced at ≥ 95% a median ~2 h before AP's call, about two-thirds of the wait. That was much less in thin 2024 markets.
   - Within each market, price moves are martingale-like: no momentum, no reversal.
   - Kalshi and Polymarket agree within ~0.35 points and correct each other within minutes, with no leader. Election-night prices are effectively **one market**.
2. **The robust inefficiency is favourite underpricing** (R12, R13, R16). Favourites lost about a third as often as prices implied:
   - in both 2024 and 2026, with opposite partisan swings;
   - in every liquidity third, and on both venues;
   - about 3.6¢ per contract survives the spread and Kalshi's fee (pooled p ≈ 0.06).

   Above 95¢ it's a limit to arbitrage, too small to be worth correcting. Between 50¢ and 95¢ it looks like a real, modest mispricing.
3. **Markets under-react to the national swing across related markets** (R11, R12, R15, R17).
   - Before their own count, late-closing races move only ~40–45% of the way toward the year's swing.
   - The under-reaction coefficient is stable across years (k ≈ 1), but a public rule exploiting it out of sample improves forecasts only slightly.
   - Margin markets show the same thing as a *location* miss, while their width is calibrated.
4. **Different contract types are coherent; derivative markets are noisy** (R17, R18). Margin markets match winner markets within ~1 point. Thin turnout and margin markets carry stale quotes and too-wide distributions, and they don't track public estimates closely.
5. **Mississippi was a rare consensus miss with a public-information explanation** (R9, R16, R18).
   - Both venues had Colom at ~15–16% before the flip, one of the few confident misses among 141 races.
   - Calibrating the public Tier 1 model on 2020 already favoured Colom much more than the market.
   - The turnout market implied ~150k remaining votes where AP's public number implied ~199k (actual 207k). That's an underestimate of the denominator of about a quarter, enough to turn a ~15-point needed margin into a ~20-point one.
   - The market's error looks like underuse of public information, not a lack of it.

*What happened next (2026-12-27 note): the sections below followed the model-rebuilding items in this list rather than broadening the five takeaways above. POSTMORTEM.md explains why that was a drift. Of what follows, only the 7-race lead-lag and the PA ballot-type results reach the report.*

**With more cycles I would:**
- **Rebuild the MS winner-market test as a two-input model.** Write P(Colom) as f(turnout belief, remaining lean), and estimate what turnout figure the winner price *implied* at each update. Then check whether it matched the turnout market or AP. That directly tests "the market priced in a low denominator".
- **Extend turnout and margin calibration to the 2024 and 2022 Polymarket markets**, separating microstructure (overround, stale quotes) from belief with order-book snapshots where available.
- **Run a cross-cycle backtest of a combined public signal** (AP expected vote, NYT model turnout, the national-swing adjustment, favourite de-biasing) against market prices at each count update. This measures how much earlier a disciplined public model resolves races than the market.
- **Test the 2020-calibrated Tier 1 on a non-COVID cycle (2022)**, to separate a normal late-ballot lean from the 2020 mail effect (Round 9's open caveat).

## Close-race comparison: the Mississippi methodology on the 10 closest contested races (`xclose.py`, historical)

**Why this step.** Rounds 9–18 tested market behaviour broadly. The project's original question, whether the market leads a public county model, still rested on Mississippi alone. This section runs the same three MS models, unchanged, on the 10 closest 2026 races.

### Step 1. Shortlist and swaps

**Shortlist from knowledge (2024 to now, close, real contests, mostly semi-large or large states):**

| # | Race | Margin (approx.) | Status |
|---|---|---|---|
| 1 | PA Senate 2024 (McCormick over Casey) | 0.2 | swapped out: no county time series |
| 2 | MI Senate 2024 (Slotkin over Rogers) | 0.3 | swapped out |
| 3 | WI Senate 2024 (Baldwin over Hovde) | 0.9 | swapped out |
| 4 | WI President 2024 | 0.9 | swapped out |
| 5 | MI President 2024 | 1.4 | swapped out |
| 6 | PA President 2024 | 1.7 | swapped out |
| 7 | NV Senate 2024 (Rosen) | 1.7 | swapped out |
| 8 | GA President 2024 | 2.2 | swapped out |
| 9 | AZ Senate 2024 (Gallego) | 2.4 | swapped out |
| 10 | AK Senate 2026 (Peltola over Sullivan) | 4.4 | swapped out: not feasible |

- **2025:** NJ and VA governor were 13–15-point races, not close.
- **2026:** My knowledge ends mid-2026, so the 2026 races were ranked by final margin from civicAPI and NYT results.

**Why the 2024 races were swapped out.** The method needs county counts at every update, and no public 2024 source has them:
- **NYT 2024 on Wayback:** the election-night captures are national/state-level files (`results-president.json`, 571 captures; state level only). The per-state pages have 0–1 captures on the night.
- **`alex/nyt-2024-election-scraper`:** presidential and state-level only, starting at 11:24pm ET.
- **civicAPI:** keeps no 2024 history (AZ Senate: 0 snapshots; PA, MI and WI Senate: not found).
- **Kalshi:** its 2024 Senate markets were also thin (Round 12).

**Why the other two were swapped out.**
- **Alaska 2026:** only 21 civicAPI snapshots. Its units (house districts and boroughs) don't match county baselines, and the result waited on ranked-choice tabulation (market closed Nov 18).
- **Louisiana 2026 Senate (1.8 pts):** no Kalshi market. `SENATELA-26` is the Kentucky race.

**Final 10.** All are 2026 Senate or governor races with a Kalshi market and a full civicAPI county history. Ranked by margin:

| # | Race | Winner, margin | civicAPI id (snapshots) | Kalshi | Night volume ($) |
|---|---|---|---|---|---|
| 1 | Florida Governor | Donalds (R) +1.3 | 87069 (278) | GOVPARTYFL-26 | 9.7M |
| 2 | Florida Senate special | Moody (R) +2.9 | 87068 (267) | SENATEFLS-26 | 1.6M |
| 3 | Iowa Senate | Turek (D) +4.2 | 87151 (104) | SENATEIA-26 | 2.2M |
| 4 | South Carolina Senate | Andrews (D) +4.5 | 87409 (139) | SENATESC-26 | 3.8M |
| 5 | Ohio Senate special | Brown (D) +4.8 | 87527 (143) | SENATEOHS-26 | 1.8M |
| 6 | Kansas Senate | Hamilton (D) +5.1 | 87162 (170) | SENATEKS-26 | 1.2M |
| 7 | Nebraska Senate | Ricketts (R) +5.7 over Osborn (I) | 87254 (83) | SENATENE-26 | 3.2M |
| 8 | Maine Senate | Jackson (D) +6.1 | 87188 (171) | SENATEME-26 | 3.6M |
| 9 | Michigan Senate | El-Sayed (D) +7.0 | 87214 (153) | SENATEMI-26 | 9.3M |
| 10 | Texas Governor | Hinojosa (D) +7.2 | 55857 (279) | GOVPARTYTX-26 | 12.3M |

Mississippi (Colom +0.8) is kept as the reference, from `../data/ms_models_by_update.csv`.

### Method (the three MS models from `../models.py`, imported unchanged)

Kept as for Mississippi:
- civicAPI county counts at each update;
- the 2024 presidential county baseline;
- AP's expected vote as the turnout anchor;
- the late-ballot lean;
- bootstrap B = 100.

Differences, fixed in advance:
- **Second regressor:** the 2020 *presidential* county share. MS used its 2020 Senate race, the same seat.
- **Late-ballot lean and partial-count noise:** pooled from 2020 presidential counts in the 10 states cached for Round 9 (delta +0.121, omega 0.033). MS alone gave +0.174 and 0.12.
- **AP's expected vote:** used only from the first NYT capture we hold (10:50pm ET). Governor races use the same state's Senate race figure, since they share a ballot.
- **Zero-vote guard:** a county that civicAPI shows at "100%" with zero votes is treated as not reporting.
- **NYT's model:** the per-candidate `win_probability` is shown.

**Data correction affecting the existing MS plot (left as is).** NYT's `margin_quantile` is the margin of NYT's *ranking-1* candidate, not Colom's.
- NYT's own per-candidate `win_probability` for Colom was **0.2465** at 10:50pm ET and **0.381** at its last run (3am).
- `../models.py` (`nyt2026`) reads the median as Colom's margin, so the NYT stars in `../plots/ms_models_vs_kalshi.png` show about 75% and 62%: the Hyde-Smith side.
- The model lines and Kalshi in that plot are unaffected. Only the two NYT stars are flipped. Per instructions, the main-folder plot is unchanged.

### Steps 2–4. Data, runs and plots (all 10 races done)

**Data.**
- **Kalshi:** 1-minute candles (`kalshi/xrace` caches) and the night's trades from the public API (`kalshi/xclose`, gitignored). There were 6k–27k trades and $1.4M–13M of contracts per race between 5pm ET and market close, so all 10 markets were liquid.
- **County counts:** civicAPI race histories, 83–279 snapshots per race (`probe2/civicapi/snap_*`, gitignored).
- **Turnout and NYT model:** AP's expected vote and NYT's model from the local NYT captures.
- **Outputs:**
  - `probe2/xclose_by_update.csv` (one row per update per race) and `probe2/xclose_summary.csv`;
  - one plot per race, `probe2/plots/xclose_<race>_models_vs_kalshi.png`, in the style of the MS plot;
  - an overview, `probe2/plots/models_vs_kalshi_all_races.png`.

**Results.** Kalshi is compared 5 minutes after each count update, up to the market's close. "95% time" is when P(winner) first reached 95% and stayed there.

| Race | Winner, margin | Kalshi P(winner) at first count | Kalshi max P(loser) | Simple model: mean \|gap\|, highest P(loser), 95% time vs Kalshi | Hierarchical model: same three |
|---|---|---|---|---|---|
| FL Gov | Donalds R +1.3 | 0.71 | 0.25 | 34.5 pts, **0.81**, +49 min | 36.0 pts, **1.00**, −10 min |
| FL Sen | Moody R +2.9 | 0.90 | 0.13 | 25.4 pts, **0.70**, +21 min | 27.4 pts, **1.00**, −12 min |
| IA Sen | Turek D +4.2 | 0.76 | 0.25 | 5.9 pts, 0.23, +27 min | 5.2 pts, 0.00, **−91 min** |
| SC Sen | Andrews D +4.5 | 0.36 | 0.62 | 13.1 pts, 0.08, **−34 min** | 13.7 pts, 0.62, **−79 min** |
| OH Sen | Brown D +4.8 | 0.88 | 0.13 | 3.4 pts, 0.06, **−46 min** | 4.1 pts, 0.58, **−44 min** |
| KS Sen | Hamilton D +5.1 | 0.84 | 0.17 | 2.4 pts, 0.14, **−29 min** | 4.6 pts, 0.64, **−39 min** |
| NE Sen | Ricketts R +5.7 | 0.61 | 0.38 | 42.2 pts, **0.88**, +182 min | 50.9 pts, **1.00**, +87 min |
| ME Sen | Jackson D +6.1 | 0.90 | 0.13 | 35.7 pts, **0.64**, +76 min | 36.0 pts, **1.00**, +23 min |
| MI Sen | El-Sayed D +7.0 | 0.91 | 0.10 | 13.6 pts, 0.35, +100 min | 2.2 pts, 0.15, **−125 min** |
| TX Gov | Hinojosa D +7.2 | 0.78 | 0.31 | 2.2 pts, 0.31, −11 min | 5.8 pts, 0.31, **−82 min** |

- **Kalshi's mean Brier score** before close was 0.001–0.007 in nine races and 0.05 in SC.
- **The conformal model needs 10 fully counted counties.** It had none before the market closed in FL, OH, ME and TX, so it gives no comparison there (`NaN` in the summary).

**Reading.**
1. **Two regimes.**
   - *Models match or beat Kalshi (6 races: IA, SC, OH, KS, MI, TX).* At least one public model tracked Kalshi within ~2–6 points on average and reached 95% for the winner **30–125 minutes before Kalshi**. This is the Mississippi pattern: public county-level information pointed to the winner before the price did. Kalshi still never gave the eventual loser much (≤ 0.31, except SC at 0.62 before the count).
   - *Models fail confidently (4 races: FL Gov, FL Sen, NE, ME).* The models sat on the wrong side for 18–45 updates while Kalshi was ≥ 80% for the eventual winner. The hierarchical model reached P(loser) = 1.00 in all four. Kalshi was right throughout (max P(loser) 0.13–0.38).
2. **The failures are about the count order, which the market knows and these models don't.** All three models assume a county's uncounted votes lean like its counted votes, adjusted for 2024 and 2020.
   - **Florida** reports early and mail votes first. They leaned Democratic, and Election Day votes came in Republican, so the models read Jolly and Nixon leads that the market discounted at once.
   - **Nebraska:** Osborn is an independent, so the 2024 presidential baseline is a poor prior. Large urban counties also report early.
   - **Maine:** has 16 "counties" in civicAPI aggregating ~500 towns that report unevenly, so county "% reporting" says little about the vote mix.
   - These mechanisms are likely, not tested here. Testing needs vote-mode data (early/mail/Election Day) per county.
3. **Mississippi in context.**
   - MS sits in the first regime: the models favoured Colom well before Kalshi did, and were right.
   - In 4 of 10 comparable races the same models were confidently wrong where the market was not, so an MS-style model–market gap is *not* in itself evidence that the market ignored public information.
   - What distinguishes the regimes ahead of time is whether a state's reporting order is structured by vote mode (FL), whether the baseline fits the candidates (NE), and whether the county units are meaningful (ME).
   - MS (Election Day first, late absentee tail) is a state where the county-lean assumption roughly holds. That makes its model–market gap more informative than the gaps in FL, NE or ME.
4. **Data latency.** In TX, Kalshi moved from 40% to 77% about 10 minutes *before* civicAPI's first count. civicAPI lags AP's feed, so these comparisons slightly flatter the market.

**So what.** A gap between model and market is not evidence by itself, because the models fail where counting order is structured by ballot type. That points to a race where ballot type is visible, and to a year other than 2026.

### Information-update ticker strip (`ticker.py`, `ms_ticker.py`, `xclose.py`)

Every models-vs-Kalshi plot now has a thin strip under each probability panel. It marks each time new public information entered the models (or was published alongside them), one row per source:
- `|` black: **county count snapshot** (civicAPI).
- `|` teal, thick: **late / mail / provisional batch.** This is a count snapshot where at least half of the new votes came from counties already showing 100% of precincts, or any snapshot in the expected-vote era.
- yellow square: **AP expected total vote changes.**
- yellow star: **NYT live model run published.**
- red triangle: **AP race call.**

The strip replaces the small update ticks that sat at the bottom of each panel. Kalshi stays the continuous line. The per-race plots show only the rows with events in the plotted window. The overview uses all five rows in every panel, so they line up across panels.

**Timestamps: what is real, and what has none.**
- **Count snapshots:** civicAPI's *first-seen* time, not the official release time. In Texas, Kalshi moved about 10 minutes before civicAPI's first count, so the true release can be earlier.
- **AP expected vote:** timed only by the **NYT capture** in which a change first appears (Wayback/local captures, 6–8 on the night). The change happened at or before that time; its exact time is unknown.
- **Late/mail/provisional ballots:** our data has **no timestamped news feed** of batch announcements (county press releases, AP advisories). These ticks come from the civicAPI counts by the rule above, so they mark when such a batch showed up in the count, not when it was announced.
- **NYT model runs and AP calls:** NYT's `model_settings.end_time` (capped at the capture time) and `outcome.winner_accepted_at`. They exist only for Senate races: NYT's governor results file wasn't captured on the night, so the FL and TX governor plots have no NYT or call ticks. The Mississippi call (Nov 11) falls outside the election-night window.
- **No timestamp (static inputs, fixed before polls closed):** the 2024 and 2020 county baselines, and the 2020 late-ballot lean and partial-count noise.

**NYT stars fix.** In the new plots the NYT stars show NYT's own per-candidate `win_probability` for the Democratic-side candidate. `xclose.py` already did this.
- **Mississippi corrected:** 21.0% (11:28pm ET), 24.6% (10:50pm capture) and 38.1% (3am), against about 75% and 62% in the main-folder plot.
- **Where the fix lives:** in `../models.py` it is a short change in `nyt2026` (take `win_probability` of `colom-s` instead of Φ(`margin_quantile` median / sd)). That file sits in the main folder, outside the testbed.
- **What I did instead:**
  - left `../models.py` and `../plots/ms_models_vs_kalshi.png` unchanged, as instructed;
  - redrew the MS figures in the testbed from the saved model output (`../data/ms_models_by_update.csv`, read only) with the fix and the ticker: `probe2/plots/ms_models_vs_kalshi_ticker.png` and `probe2/plots/ms_model_simple_vs_kalshi_ticker.png`.

## A different year: Pennsylvania president 2024, models vs Kalshi (`diffyear.py`, historical, state-level only)

*Superseded by the next two sections, which use county counts. Kept because it first showed the mail-first failure in PA.*

**Why this step.** All 10 close races are from 2026, one national draw, and the failures point to ballot-type order. Pennsylvania 2024 is a different year and the textbook mail-first state.

**Is an honest non-2026 version possible?** Yes, at **state level**. No public 2024 *county* time series exists (see the close-race shortlist above), but a timestamped state count feed does.
- **Correction (2026-12-03):** a 2024 county time series does exist for PA: Wayback captured the PA Dept. of State results API (`GetCountyBreak`, President) 51 times on election night. The county-model test using it is in the next section.
- **Count feed:** NYT's 2024 `results-president.json`, from 204 usable Wayback captures from 8pm ET onward plus 70 snapshots in the `alex/nyt-2024-election-scraper` git history (11:24pm–11:40am ET). Each snapshot has PA's AP count, AP's expected total vote, NYT's live-model win probability, and **AP's own update time** (`provider_updated_at`). This is a real release time, not a first-seen time; captures saw it a median 1 minute later (90th percentile: 3 minutes). That gives 155 distinct updates from 8:02pm to 11:36am ET.
- **Market:** Kalshi had 2024 state presidential markets. `PRESPARTYPA-24` was the most traded on the night: ~$1.7M of contracts from 6pm ET to noon, with 1-minute candles in about half of all minutes.
- **Why PA:** the closest state with the most liquid market among those with this feed. WI (+0.9) was closer, but its market was a quarter the size.

**What differs from the 2026 plots.**

| | 2026 plots | PA 2024 plot |
|---|---|---|
| Count granularity | County, from civicAPI snapshots (first-seen times) | **State totals only**, timed at AP's update time |
| Models | Simple county, hierarchical Bayesian, conformal (`../models.py`, unchanged) | **Two state-level remaining-vote models** (below); the county models cannot run without county counts |
| Uncertainty bands | 90% county-bootstrap range | **None** (no counties to resample) |
| NYT model | Stars at the few runs captured | A **line**: NYT's win probability at every snapshot (113 runs on the night) |
| Ticker rows | counts, late/mail, AP expected vote, NYT run, AP call | counts, AP expected vote, NYT run, AP call. **No late/mail row:** state totals can't separate mail or late batches |
| Kalshi | 1-min mid, to market close (Nov 2026) | 1-min mid or last trade; 2024 candles are sparser (the line holds between trades). The market stayed open to certification, but trading thinned after the 2:29am ET call |

The two state-level models:
1. **State remaining-vote model.** Remaining votes = AP expected total − counted. They lean like the votes counted so far, with statewide sd 0.10 × remaining (the MS simple model's statewide term).
2. **The same plus the 2020 late-ballot lean** (+0.121 toward the Democrat, sd 0.08).

**Result (8pm ET to the AP call at 2:29am ET, 131 updates).**

| | Mean \|gap\| vs Kalshi (+5 min) | Brier vs outcome | Highest P(Harris) | Last above 5% (ET) |
|---|---|---|---|---|
| **Kalshi** | — | **0.093** | 0.45 | 1:22am |
| State remaining-vote model | 35.4 pts | 0.540 | 1.00 | 11:31pm |
| Same + 2020 late-ballot lean | 44.2 pts | 0.628 | 1.00 | 12:58am |
| NYT live model (published) | 11.0 pts | 0.159 | 0.50 | 1:09am |

**Reading.**
- Pennsylvania counts mail ballots first, and in 2024 they ran heavily for Harris (about 70%+ of the first counts).
- The naive state models read that as a Harris landslide and sat near 100% for her until ~9:30–10:30pm ET. This is the same **reporting-order failure** as Florida in 2026.
- Kalshi discounted the mail-first count from the start (≤ 45% Harris) and led NYT's model, which does model vote type, throughout the evening. It beat every public model on Brier score.
- The naive model dropped below 5% Harris earlier than Kalshi (11:31pm vs 1:22am), but only after being confidently wrong for two hours. It isn't a usable early signal.
- **Caveat 1:** these are deliberately simple state-level stand-ins, not the 2026 county models. A fair county-level 2024 comparison would need a county time series, and none is public.
- **Caveat 2:** 2024 Kalshi candles are sparse, so short price moves between trades are not visible.

**Outputs.** `plots/diffyear_PA-P-2024_models_vs_kalshi.png` and `probe2/diffyear_PA-P-2024_by_update.csv`. Raw captures and snapshots stay local in `kalshi/diffyear/` (gitignored).


## PA 2024 with the county models: is the conformal edge over Kalshi real? (`pa2024_robust.py`, historical)

*Superseded: the next section shows the conformal edge here was overconfidence.*

**Why this step.** The state-level PA test couldn't run the county models. A county time series then turned up on Wayback, so the county models could be tested in a different year.

**Data.** The PA Dept. of State results site was archived by the Wayback Machine 51 times on election night, from 7:45pm to 3:47am ET. That gives 47 captures with new numbers, each with every county's votes per candidate. The site gives **no % reporting** and no update time. So:
- a county's expected total is its 2020 turnout scaled to AP's expected statewide vote at that time;
- a county is "fully counted" at 98% of that;
- times are Wayback first-seen times.

The models are `../models.py`'s Hierarchical Bayesian swing model and Conformal regression, copied unchanged into `../pa2024_trump_graph.py`. Their baselines are 2020 and 2016 presidential results by county. This script imports that file read-only.

**Headline at default settings, 10:24pm to the AP call at 2:29am ET.**
- **Conformal regression:** Brier 0.001, vs Kalshi 0.010 at the same times. Its highest P(Harris) was 11%, while Kalshi sat at 15–30% until about midnight.
- **Hierarchical Bayesian swing model:** Brier 0.607, vs Kalshi 0.069. It gave Harris ~100% until 11pm because PA counts mail ballots first: a county's partial count is a heavily Democratic mail batch, and the model trusts partial counts.

**Sensitivity (72 settings for conformal).** Settings vary the fully-counted cutoff (95/97/98/99%), whether expected totals are AP-scaled or plain 2020 turnout, a capture-time lag (0/10/20 min), and the minimum number of trained counties (10/15/20).
- Conformal's Brier beats Kalshi's in **all 72**.
- It drops below 5% for Harris for good before Kalshi does in 66 of 72, by a median of ~2.5 hours.
- The 98%/99% AP-scaled cutoffs produce one wobble each, up to 11–14% around 12:15am and 1am. In those settings, counties drop out of the "full" set when AP raises its expected vote.
- The hierarchical model loses to Kalshi in all 24 of its settings.

**But conformal's edge is mostly overconfidence that happened to land on the right side.** Its projected final margin (Harris − Trump) against the actual certified result of −120k:

| ET | Counties trained on | Projected margin | sd | z |
|---|---|---|---|---|
| 10:24pm | 10 | −128k | 53k | −2.4 |
| 10:45–11:00pm | 16–19 | −76k to −83k | 36k | −2.2 |
| 11:08pm–12:26am | 24–34 | −183k to −224k | 36–44k | −4.6 to −6.2 |
| 12:35–1:26am | 17–18 | −81k to −139k | 60–66k | −1.2 to −2.1 |
| 1:33–2:37am | 38–48 | −214k to −223k | 32–39k | −5.7 to −6.7 |

- The **first** projection was nearly exact (−128k vs −120k).
- For most of the night it overshot Trump's margin by ~100k with an sd of ~35k. That is a **~2.5–3 sd miss**: its 90% intervals did not cover the truth.
- The rural counties that finish first swung harder toward Trump than the rest of the state. The regression extrapolates that swing to Philadelphia and its suburbs, which still had votes out.
- It was right about the **direction** much earlier than Kalshi. Its near-0% probabilities are not calibrated, and Brier rewards that only because the direction was right.
- One race cannot separate skill from luck. The honest claim is "**the public county data pointed clearly to Trump by ~10:30pm while Kalshi still had Harris at ~25%**", not "conformal is better calibrated than Kalshi".

**Lead-lag: did Kalshi follow the public models?** The test regresses Kalshi's change over the next 30 min on (model − Kalshi) at each update, up to the AP call, with 90% bootstrap intervals.

| Model | n | Slope | 90% CI |
|---|---|---|---|
| Conformal regression | 23 | +0.085 | −0.011 to 0.201 |
| NYT live model | 131 | +0.056 | −0.019 to 0.138 |
| Hierarchical Bayesian swing | 46 | −0.045 | −0.067 to −0.024 |
| Statewide counted-share | 131 | −0.032 | −0.051 to −0.013 |

Kalshi moved only weakly toward the conformal and NYT models: ~5–9% of the gap closed per 30 min, and the intervals include 0. It moved slightly **away** from the two models fooled by the mail-first count, which is the right call.

This is consistent with the core hypothesis in a weak form. In PA 2024 the market ignored public models that were wrong about reporting order. It did not fully price the county-level signal that turned out right, possibly because that signal was overconfident and noisy.

**Caveats.**
- Wayback capture times are later than the real release times. Any true lag makes the models look *later* than they were, so the lead estimates are conservative. The +10/+20 min shifts don't change the result.
- "Fully counted" is a cutoff rule, not reported data.
- With n = 23 captures the lead-lag slopes are rough.
- This is one race.

**Outputs.**
- `plots/pa2024_robust.png`: conformal under each cutoff vs Kalshi and NYT; Brier for every setting.
- `probe2/pa2024_robust_grid.csv` and `probe2/pa2024_leadlag.csv`.


## Fixing the conformal model's overconfidence, tested on 12 races (`conformal_fix.py`, historical)

**Why this step.** In PA the conformal model's 90% intervals missed the truth for most of the night. Before reading anything into "model beat Kalshi", its uncertainty had to be made honest.

**Diagnosis.** Conformal regression's sd had two parts:
1. county-level noise, from conformal leave-one-out residual quantiles;
2. regression error, taken as (uncounted expected votes × residual sd / √k)², an **intercept-only** term.

The counties that finish first (small, rural) are not like the ones still out (big, urban). Predicting the rest is an extrapolation, and an error in the fitted slopes moves **every** uncounted county the same way. Part 2 misses this, so the model is overconfident exactly when the early counties are unrepresentative. That is PA 2024: Trump +214k ± 32k at 1:46am, against an actual +120k.

**Fix: "Conformal regression + shared coefficient error".** Part 2 is replaced by g′ Cov(β̂) g, where g = Σ over uncounted counties of Eᵢxᵢ. Cov(β̂) is the HC3 sandwich, applied to both the vote-share and the turnout regressions. Projections are unchanged; only the sd changes. `../models.py` is untouched, and the fix lives in `conformal_fix.py`.

**Test.** Every race with county counts: PA 2024 (PA Dept. of State captures) plus MS and the 10 close 2026 races (civicAPI, `xclose.py` pipeline unchanged, no bootstrap). The question is how often the 90% range contains the final margin. Kalshi comparisons use only updates where Kalshi was still trading. TX-G never had 10 fully counted counties, so conformal never ran there.

| Race | Updates | 90% coverage, original | 90% coverage, fixed | Median sd ratio | Brier orig / fixed / Kalshi |
|---|---|---|---|---|---|
| PA-P-2024 | 23 | 52% | 74% | 2.4× | 0.001 / 0.028 / 0.010 |
| MS-S | 85 | 95% | 95% | 1.5× | 0.090 / 0.126 / 0.688 |
| MI-S | 81 | 65% | **96%** | 1.8× | 0.084 / 0.098 / 0.000 |
| NE-S | 67 | 79% | **100%** | 2.2× | 0.109 / 0.102 / 0.003 |
| IA-S | 57 | 96% | 100% | 1.3× | 0.050 / 0.066 / 0.002 |
| SC-S | 65 | 95% | 100% | 2.2× | 0.043 / 0.046 / 0.000 |
| KS-S | 78 | 100% | 100% | 1.1× | 0.060 / 0.064 / 0.000 |
| FL-G, FL-S | 33, 26 | 100% | 100% | 1.1× | Kalshi closed before conformal ran |
| OH-S | 20 | 0% | 5% | 1.1× | Kalshi closed |
| ME-S | 35 | 3% | 3% | 1.0× | Kalshi closed |
| **All (pooled updates)** | **570** | **80%** | **88%** | **1.4×** | **0.071 / 0.086 / 0.173** (341 updates with Kalshi) |

**Reading.**
- **Coverage.** The fix moves pooled coverage from 80% to 88%, close to the 90% target. It repairs MI and NE, the two races where the early counties were least like the rest, and it widens the ranges about 2× only where the fit was extrapolating.
- **Cost.** Brier gets slightly worse (0.071 → 0.086), and pooled log loss is unchanged (0.296 → 0.297). That is the expected price of honest uncertainty. Over the 341 updates where Kalshi traded, both versions still beat Kalshi's Brier (0.173), almost entirely because of Mississippi: Kalshi had Colom at 4–37% for most of the night, and he won.
- **What the fix can't reach: bias, not variance.**
  - **OH and ME** miss almost always under both versions, because the *projection* is wrong. In ME, towns report instead of counties (noted in the close-race section). In OH, reporting order skews the early fully counted counties.
  - **PA** still covers only 74%: most of the night the projection sat ~100k too far toward Trump. Rural swing really was bigger than urban swing.
  - Fixing these needs a model of *which* counties finish first: a selection term, or ballot-type data.
- **Over-coverage.** Several easy races now cover 100%, so the fixed sd is somewhat conservative there. A one-parameter calibration of the shared term across races would tune it, but with 12 races that risks overfitting.

**Implication for the core hypothesis: the PA "model beat Kalshi" headline does not survive the fix.** The fixed model's P(Harris) in PA, next to Kalshi:

| ET | Original | Fixed | Kalshi |
|---|---|---|---|
| 10:24–11:00pm | 1–2% | 12–23% | 15–19% |
| 11:08pm–12:26am | ~0% | 0.1–3% | 5–14% |
| 12:35–1:26am | 2–11% | **19–35%** | 3–8% |
| 1:33am on | 0% | 0% | 1.5–3.5% |

- For about 80 minutes (11:08pm to 12:26am) the fixed model was more confident than Kalshi, and right.
- Then, when the set of fully counted counties shrank (AP raised its expected vote), its range widened and it gave Harris up to 35% while Kalshi held at 3–8%.
- Brier in PA: **fixed 0.028 vs Kalshi 0.010**. Kalshi wins once the model's uncertainty is honest.
- The earlier PA result, original conformal 0.001 vs Kalshi 0.010, was overconfidence that pointed the right way.

Across the races where Kalshi traded alongside the model (PA, IA, SC, KS, NE, MI), Kalshi was more confident and right. MS is the one exception, and its pooled Brier advantage comes from that race.

This fits the core hypothesis in its strong form: the market's confidence is at least as good as a calibrated public county model at the same moment. Where they diverge, the market is usually ahead.

**Housekeeping.**
- `pa2024_core.py` is a testbed copy of `../pa2024_trump_graph.py` (same code; cache in `kalshi/pa2024/`, gitignored), so `pa2024_robust.py` and `conformal_fix.py` run from the instinct branch alone.
- Outputs: `plots/conformal_fix.png`, `probe2/conformal_fix_summary.csv`, `probe2/conformal_fix_by_update.csv`.


## Which counties finish first: pooling the partial counts of counties still counting (`partial_pool.py`, historical)

**Problem.** After the shared-error fix, conformal regression is roughly calibrated, but its *projection* is biased in PA, OH and ME. It learns only from fully counted counties and predicts the rest from baseline covariates. It ignores the partial counts of counties still counting, even when, as in PA, the early finishers are unlike the rest.

**Fix: "Conformal regression + shared error + partial-count pooling".** For each county still counting, the prediction becomes

  ŷᵢ ← ŷᵢ + κ·λᵢ·(partial shareᵢ − ŷᵢ), with λᵢ = τ²/(τ² + ω²(1−pᵢ)/pᵢ).

- λᵢ is the usual partial-pooling weight: τ is the sd of the fit's county residuals, and ω = 0.033 is the 2020 partial-count noise.
- κ says how far partial counts can be trusted at all, given non-random counting order.
- **κ is learned from 2020, not tuned on the test races.** I replayed the 2020 presidential count in the 10 states with archived NYT county pages (290 snapshots, 15,263 county-snapshots). At each snapshot I fit the regression on finished counties, then regressed unfinished counties' true final residual on λ × partial residual (weighted by votes, clustered by snapshot).
- The variance adds the pooled readings' partial-count noise and κ's own uncertainty.

**κ estimates.**

| 2020 counties | κ | se | Points |
|---|---|---|---|
| All | 1.07 | 0.01 | 15,263 |
| Leave one state out (10 fits) | 1.04–1.11 | | |
| **< 75% counted** | **0.41** | 0.12 | 98 |
| **≥ 75% counted** | **1.08** | 0.01 | 15,165 |

The 2020 archive starts late in the night, so nearly all its partial readings are already ≥ 75% counted, and there partial ≈ final almost by construction. Below 75%, partial counts are worth only about 0.4 of full pooling. The model uses this two-bin κ. The low bin rests on just 98 points, which is the weakest link.

**Test on the same 12 races.**

| Race | 90% coverage, shared → pooled | Mean projection error, shared → pooled | Brier shared / pooled / Kalshi |
|---|---|---|---|
| PA-P-2024 | 74% → 74% | 66k → **46k** | 0.028 / **0.008** / 0.010 |
| MS-S | 95% → 78% | 5.3k → 5.8k | 0.126 / 0.159 / 0.688 |
| FL-G | 100% → 100% | 4.7k → **1.9k** | (Kalshi closed) |
| FL-S | 100% → 100% | 12.8k → **2.1k** | (Kalshi closed) |
| IA-S | 100% → 100% | 17.0k → **7.8k** | 0.066 / 0.024 / 0.002 |
| SC-S | 100% → 98% | 15.8k → 23.4k | 0.046 / 0.023 / 0.000 |
| OH-S | 5% → 15% | 57.4k → 45.4k | (Kalshi closed) |
| KS-S | 100% → 90% | 15.8k → 13.4k | 0.064 / 0.016 / 0.000 |
| NE-S | 100% → 100% | 30.2k → 21.6k | 0.102 / 0.079 / 0.003 |
| ME-S | 3% → 3% | 18.0k → 18.0k | (Kalshi closed) |
| MI-S | 96% → 96% | 95.0k → 96.0k | 0.098 / 0.097 / 0.000 |
| **All (570 updates; 341 with Kalshi)** | **88% → 85%** | | **0.086 / 0.074 / 0.173**; log loss 0.297 / 0.242 / 0.514 |

**Reading.**
- **Sharper projections.** Pooling cuts projection error in 8 of 11 races, by more than half in FL, IA and PA. Brier and log loss improve (pooled log loss 0.297 → 0.242) at a small cost in coverage (88% → 85%, still near the 90% target).
- **Where it hurts.** SC's error grows (16k → 23k) and MS loses coverage (95% → 78%). In those races the counties still counting were reporting a non-representative batch first. That is exactly the order effect κ < 1 is meant to discount, and one κ for all states can't catch every case.
- **PA.** The pooled model's PA projection drifts toward the truth (Trump +200k → +160–180k, actual +120k). P(Harris) from 12:35 to 1:26am falls from 19–35% to 6–10%, close to Kalshi's 3–8%. PA Brier is model 0.008 vs Kalshi 0.010, about even. The model is now **neither clearly ahead of nor behind the market** in PA. After 1:33am it is still too confident (Trump +180k ± 29k, a 2 sd miss), so PA's rural-vs-urban gap is only partly explained.
- **Unchanged: OH, ME and MI.** ME reports by town, so its counties are "fully counted" with no partial to pool. OH and MI misses come from the late tail and AP's expected-vote anchor, not from unfinished counties.

**Implication.** Across every race with Kalshi trading, Kalshi is still at least as good as the best public county model, except Mississippi. Better use of public data narrows the gap but does not close it. That supports the core hypothesis that market confidence is roughly what the public count implies, with the market usually ahead.

**Outputs.**
- `plots/partial_pool.png`: κ estimates; PA projections; projection bias by race.
- `probe2/partial_pool_kappa2020.csv`, `probe2/partial_pool_summary.csv`, `probe2/partial_pool_by_update.csv`.


## Encompassing test: does Kalshi know the final margin better than the public county model? (`encompass.py`, historical)

**Why this step.** The README planned this test from the start. An *encompassing test* asks whether, given the model's forecast, the market's forecast adds anything (and vice versa): regress the outcome on both and see which keeps weight.

It is run here on the **final margin**: 341 updates in 7 races with Kalshi trading. A margin test is used because win/lose gives only 7 independent outcomes.

At each update: truth z = final margin / model sd; model z = projection / sd; Kalshi z = Φ⁻¹(price). Regress truth = a + b·model + c·Kalshi. Errors are clustered by race, and p-values come from a wild cluster bootstrap over all 128 sign patterns of the 7 races (so the smallest possible p is 2/128 = 0.016).

| Model | b (model) | c (Kalshi) | R² model only / Kalshi only / both |
|---|---|---|---|
| Conformal + shared error | 0.88 (se 0.08, p = 0.016) | 0.18 (se 0.10, p = 0.14) | 0.90 / 0.54 / 0.92 |
| + partial-count pooling | 0.85 (se 0.06, p = 0.016) | 0.14 (se 0.16, p = 0.55) | 0.93 / 0.64 / 0.94 |

- **Leave one race out:** c ranges from −0.01 (without MI) to 0.30 (without MS). b stays at 0.81–0.89.
- **Reading:** on the margin, the public county model carries almost all the information. Kalshi's disagreements point toward the truth only weakly and not significantly. The positive tilt comes mostly from MS, NE and PA.

**Caveat, and why this does not contradict the Brier results.**
- Kalshi prices only *who wins*, not the margin. Once a race is effectively decided, the price sits near 0 or 1 (capped here at z = ±2.6) and carries no margin information. So a margin test structurally favours the model.
- On *who wins* (Brier / log loss, previous sections), Kalshi was more confident and right in IA, SC, KS, NE and MI.
- Together: **the market knows the winner earlier and more confidently, but has no detectable extra information about the size of the margin beyond the public count.** That is what the core hypothesis predicts if traders process public information fast, rather than trading on private information.

**Later status.** The diagnosis at the end of this file judged that a margin test structurally favours the model, so this result is not cited as evidence.

Outputs: `plots/encompass.png`, `probe2/encompass_fits.csv`.


## Two-way lead-lag on 7 races: does Kalshi chase the public model, or does the model catch up to Kalshi? (`leadlag_panel.py`, historical)

**Why.** The core hypothesis allows "a short lag for traders to react". The encompassing test found that Kalshi adds little about the final *margin* beyond the best public model, yet knows the *winner* earlier. This test asks the timing question directly, on the same 341 updates in 7 races (PA 2024; MS, IA, SC, KS, NE, MI 2026). The PA-only lead-lag earlier used older models and one direction only.

**Test.** Work in log-odds of the Democrat (Osborn in NE) winning. The model is conformal + shared error + partial-count pooling. Kalshi is read 5 min after each count update, as before. Probabilities are capped at 1–99%.
- **Kalshi follows the model:** Kalshi's change over the next h minutes, regressed on (model − Kalshi).
- **The model follows Kalshi:** the model's change by the first count update at least h minutes later, regressed on (Kalshi − model).
- A slope of 1 means the gap closes fully within h.
- **Guard against a false lead.** A noisy model reverts toward the middle on its own, which alone would make "the model follows Kalshi" look positive. So each direction is also fit with the two levels entered separately (change in own = a + c·other's level + d·own level). Only c counts as evidence.
- Errors are clustered by race, with wild cluster bootstrap p-values (7 races, so the smallest possible p is 0.016).

**Result: the model catches up to Kalshi; Kalshi does not catch up to the model.**

| h | Kalshi follows model: slope (se) | Model follows Kalshi: slope (se), p | Same, levels controlled: c (se), p |
|---|---|---|---|
| 15 min | −0.04 (0.02) | **0.39** (0.12), 0.03 | 0.39 (0.12), 0.03 |
| 30 min | −0.09 (0.03) | **0.54** (0.14), 0.03 | 0.55 (0.14), 0.03 |
| 60 min | −0.16 (0.05) | **0.76** (0.17), 0.03 | 0.76 (0.18), 0.03 |
| 120 min | +0.13 (0.20), 4 races* | **0.86** (0.24), 0.02 | 0.86 (0.25), 0.02 |

\*By 120 min most markets had closed; only 4 races remain on Kalshi's side.

- **The model closes 40% of its gap to Kalshi within 15 min and 86% within 2 hours,** as new counts arrive. Controlling for the model's own level barely changes c: its own-level coefficient is −0.37 to −0.83, almost exactly −c. So this is genuine gap-closing toward Kalshi, not mean reversion.
- **Kalshi does not move toward the model.** At 15–60 min the slope is slightly *negative*, and ≈ 0 once levels are controlled (−0.01 to −0.08, all p > 0.1). Where the two disagree, Kalshi holds its position or moves further away, and the count then proves it right.
- **Every race points the same way.** Leave-one-race-out, the model-follows-Kalshi slope stays at 0.33–0.59 (15 min) and 0.48–0.81 (30 min). Per-race slopes at 30 min are positive in all 7 (MS 0.27, NE 0.41, MI 0.58, IA, KS, SC and PA ≈ 1.2).
- **It survives restricting to contested prices.** With Kalshi between 5% and 95%, the model still follows Kalshi (0.26 / 0.35 / 0.50 / 0.60 at 15 / 30 / 60 / 120 min), and Kalshi still doesn't follow the model. Only 4 races have such updates, so p cannot go below 0.125 there.
- **Per race at 30 min,** the model moved toward Kalshi in 97% of MI updates, 72% of PA and 63% of IA and NE. KS and SC, where the two were close (median gap 0.3–0.65 logit), are the exceptions.

**Reading.** Kalshi's price at time t predicts where the best public county model will be 15 min to 2 hours later. The model's price at t does not predict where Kalshi will be. That is the strongest evidence so far for the hypothesis's "market usually ahead" side:
- The market is not a lagged copy of a public county model. It **anticipates** the counts.
- Together with the encompassing test, this narrows what Kalshi knows: **which way the remaining counts will break, earlier than a county regression can, but not the final margin.**
- Two explanations remain, and this test can't tell them apart:
  1. **A better public read:** traders use public information the county model lacks, such as ballot-type reporting order (mail vs. Election Day), precinct-level results, or what county officials say about what is left.
  2. **Faster or private feeds:** precinct-level or campaign data seen before it reaches civicAPI or the PA Dept. of State.
- Because civicAPI can trail its source by up to 5 min, a lead of up to ~5 min could be a timing artefact. The lead here runs 15 min to 2 hours, well beyond that.

**Caveats.**
- 7 races, of which MS supplies a quarter of the updates; leaving it out doesn't change the sign.
- "The model's next update ≥ h later" can come well after h when counts are sparse. That favours the model-follows direction at short h, but the 120-min column, where both sides have time to move, shows the same pattern.
- The model converging toward the truth as the count finishes is partly mechanical. The test shows Kalshi was already where the count would take the model, which is what "leading" means, but not *why*.

**Next.** Split the explanations above. A ballot-type-aware model, one that knows mail is counted first in PA and Election Day first elsewhere, is the natural "better public read". If adding it removes most of Kalshi's lead, the market's edge is public information processed better; if not, the private-information question reopens.

Outputs: `plots/leadlag_panel.png`, `probe2/leadlag_panel_fits.csv`, `probe2/leadlag_panel_by_update.csv`, `probe2/leadlag_panel_log.txt`.


## Ballot type: a public model that knows which ballots are left, Pennsylvania 2024 (`ballot_type_pa.py`, `ballot_type_pa_checks.py`, historical)

**Why.** The 7-race lead-lag left two explanations for Kalshi's lead: a better read of public information, or faster/private feeds. Ballot type (mail vs. in person) is the main public input the county models ignore. Pennsylvania 2024 is the one race where it was fully public at the time:
- **Before polls opened:** the PA Dept. of State's mail-ballot file (data.pa.gov `3q5t-ddp8`) gave each county's returned mail ballots by party. Only ballots returned **by Nov 4** are used: 1.87M, against 1.96M finally recorded. Each county's final mail count matched its pre-election returns closely (median ratio 1.00).
- **On the night:** the results site captures we already had split each county's count into Election Day, mail and provisional votes.
- **Mail was counted first.** At 9pm, 49% of mail was in but only 2% of Election Day votes. Mail broke Harris +0.31 to +0.43; Election Day votes broke Trump −0.15 to −0.30.

**Model ("ballot-type model").** For each county, split what's left into remaining mail (returned ballots − mail counted) and remaining in-person votes (expected total − mail − in-person counted).
- **Mail share:** regress counted mail share on the returned ballots' party split, (D − R)/N.
- **In-person share:** regress counted in-person share on a prior: the in-person share that would leave the county at its 2020 share, given its mail.
- **Both regressions** are Bayesian, shrunk toward intercept 0 / slope 1, and fit on counties with ≥ 25% of that ballot type in. Each county's own partial count is partially pooled, as in `partial_pool.py`.
- **Uncertainty:** county noise; shared coefficient error (HC3); statewide mail-total error (sd 4%); AP expected total (sd 2%). Nothing is tuned to Kalshi or the result.
- A first version used an unshrunk regression, which blew up at 9:05–9:36pm when only a few small counties had in-person votes in. The Bayesian prior fixed that before any scoring.

**Result.**

| Window | Updates | Brier: ballot-type | conformal + pooling | Kalshi | 90% coverage (ballot-type / pooling) | Mean projection error |
|---|---|---|---|---|---|---|
| Pooled model's update set (10:24pm → AP call) | 23 | **0.0001** | 0.0076 | 0.0098 | **100%** / 74% | **14k** / 46k |
| All captures from 9:40pm | 31 | **0.016** | (starts 10:24pm) | 0.021 | | |
| All captures before 9:40pm | 17 | 0.493 | (n/a) | **0.156** | | |
| All 48 captures | 48 | 0.185 | | **0.069** | 85% | |

- **Once Election Day votes start to arrive (~9:40pm, ~20% in), the ballot-type model is ahead of Kalshi.** Its projection reaches Trump +73k at 10:00pm and +115k at 10:12pm (actual +120k), and stays within ±30k of the truth for the rest of the night. The conformal + pooling model sat at −160k to −200k for most of it.
  - P(Harris) **fell below 10% at 10:00pm and below 5% at 10:12pm.** Kalshi crossed 10% at 11:52pm and 5% at 1:20am. That is a **~2–3 hour lead for the public model.**
  - From 9:52pm on, the model never moved toward Kalshi; Kalshi slid from 23% to 1.5% toward it.
- **Before ~9:40pm the model is badly behind Kalshi** (62–89% Harris vs. Kalshi's 33–43%). With almost no Election Day votes in, its forecast is just its prior: 2020 county shares, i.e. a Biden-like +80k. It has no 2024 polls or swing. Kalshi carried that pre-election information. This failure is a different one: a missing prior, not a misread count.
- **Sensitivity.** Halving or doubling the regression prior, ≥ 10% or ≥ 50% entry thresholds, mail-total sd 2–8%, AP sd 4%: Brier from 9:40pm–midnight ranges 0.009–0.044, against Kalshi's 0.040. Below-5% crossing times are unchanged. Coverage 79–100%.

**Lead-lag regressions in a single race are unreliable here.** The model sits at the 1% cap from 10:45pm, and both series drift toward the truth all night. A single-intercept regression then reads the shared drift as "the model follows Kalshi" (slopes 0.7–1.3 from 9:40pm, even though the model only moved *away* from Kalshi). So the timing claim above rests on the raw paths and crossing times, not slopes.
- **Re-check of the 7-race panel (`leadlag_panel.py` data) against the same drift problem:** with a separate intercept per race, the model-follows-Kalshi slope is **0.55 / 0.74 / 1.00** at 15 / 30 / 60 min (p = 0.016). When the model moved, it moved toward Kalshi 71–81% of the time. Kalshi-follows-model is +0.03 / −0.03 / −0.17. The panel result stands, and is slightly stronger.

**Reading.**
- **In PA, Kalshi's lead over the county model was the county model's blindness to ballot type.** A model that uses only the public mail file and the vote-type breakdown on the results site would have called PA for Trump ~2 hours before Kalshi priced it. So in PA the market's edge was not private information; if anything, the market was **slow** to price public ballot-type information.
- **Kalshi's real advantage early in the night is its prior.** Before the count is informative, it reflects polls and the national environment, which no count-only model has.
- **For the core hypothesis**, this splits the "market usually ahead" finding into two parts:
  1. **Before counts are informative:** the market's pre-election prior beats a 2020-baseline prior. That says nothing yet about processing the count.
  2. **During the count:** in the one race where ballot type was observable, a public model using it **leads** the market. The 2026 races' lead for Kalshi may likewise be partly ballot-type order that civicAPI's county totals don't show.

**Caveats.**
- One race. PA 2024 is the textbook mail-first state, so the ballot-type signal there is unusually strong.
- Pennsylvania's results site happened to publish vote type. Most 2026 sources (civicAPI) don't, so the same model can't simply be rerun on the 7-race panel.
- Wayback capture times trail the real release times, so the model's lead, if anything, is understated.

**Next.** Give the ballot-type model the pre-election prior Kalshi had: Kalshi's own price at poll close (or a polling average), as a statewide swing on the 2020 baseline. If, with that prior plus public ballot-type counts, the model matches or leads Kalshi all night in PA, then market confidence in PA is fully explained by public information, which is the hypothesis's strong form. For 2026, look for county or state sources that publish vote type (several states' SOS feeds do) to extend this beyond one race.

Outputs: `plots/ballot_type_pa.png`, `probe2/ballot_type_pa_by_update.csv`, `probe2/ballot_type_pa_summary.csv`, `probe2/ballot_type_pa_allcaptures.csv`, `probe2/ballot_type_pa_checks_log.txt`. The mail file cache is `kalshi/pa2024/mail/` (gitignored).


---

## Write-up and diagnosis (2026-12-27)

**Report.** A short paper is in [`../report/report.pdf`](../report/report.pdf), built from `report.tex` with pdfLaTeX (the engine Overleaf uses; earlier drafts used tectonic). Its headline: when only county counts are public the market leads the models; when ballot types are public a simple model leads the market.

**Independent diagnosis: closed pending one check.** The main points:
- **The PA ballot-type result is one race.** The model was the fourth built on that race, after its outcome was known. Over all 48 captures Kalshi beat it (Brier 0.069 vs 0.185).
- **The encompassing test structurally favours the model,** so it shouldn't be cited as evidence.
- **Race-level p-values overstate the evidence,** because races within a year share one national draw.

**The check: was PA's lag specific to Kalshi?** Polymarket PA 2024 (Data API v2 trades, 1,334 election-night trades, 5-minute medians):

| Forecast | P(Harris) below 5% |
|---|---|
| Ballot-type model | 10:12pm |
| Polymarket | first at 11:40pm, for good from ~12:35am |
| NYT live model | last at or above 5% at 1:09am |
| Kalshi | 1:20am |

The lag was market-wide, and professionals shared it, though Kalshi's was the longest. The report presents PA as an illustration, not a measured market failure. We can't separate under-reaction from rational distrust of a new model.

Caveat: the trade pull may be incomplete (8,457 trades over the market's lifetime).

**So what.** remaining_vote stops here. Its conclusion: election-night markets are *fast but timid*. They are quick on the visible count, slow on structural information (ballot type, late ballots), and they move only about halfway toward the national swing. The question of whether that timidity is a general trait of political crowds moved to [`../../crowd_beliefs/`](../../crowd_beliefs/).


---

## A third national draw: 2022 on Polymarket (`third_cycle/`)

**Why this step.** Underpriced favourites and the "halfway" national swing each rested on two election years (2024 and 2026). A third year, on a different venue with a different crowd, tests whether they are regularities or coincidences. The design (`third_cycle/DESIGN.md`) was written before the run.

**Data.** 2020 had only 6 Polymarket state markets, too few. 2022 had 30 Senate and governor markets. They ran on Polymarket's older automated market maker, so their trades were rebuilt from on-chain logs (4,914 trades, 7–10 Nov). Georgia Senate went to a runoff and is dropped, leaving 29 races. Markets were thin: a median of about $2.5k traded before poll close. The price at a checkpoint is the last printed trade within 60 minutes; 6 hours is the robustness check.

**Results.**
- **The halfway swing replicates, more weakly.** In 12 competitive late-closing races, 11 moved toward the overperforming party before their own count. They closed **22%** of the gap to the result (90% interval 12–39%), against 44% in 2026 and 42% in 2024; the 6-hour rule gives 25% over 19 races.
  - Example: Fetterman went from 40% at 5:55pm to 49% at Pennsylvania's 8pm poll close.
- **Underpriced favourites do not replicate.** Favourites lost 4 races where prices implied 4.0 (p = 0.63; 21 races with a fresh price, below the pre-set bar of 30, so not a formal test). All four upsets were Republicans in a year that broke toward Democrats.

**So what.** The pattern that survives a new year, venue and crowd is the partial pass-through of the national swing. Underpriced favourites may be a by-product of it, showing up when favourites sit on the side the swing favours, as in 2024 and 2026. This is an interpretation, not yet tested.

**Caveats.** Thin markets, a non-US crowd, and still only one more national draw. AP call times were unavailable; neither test needs them.


---

## Formal test of the strongest finding, pooled over three years (`passthrough_pooled.py`)

**Why this step.** The partial pass-through of the national swing is the one result that held in 2022, 2024 and 2026, so it needs a proper significance test. Two questions: did late-closing markets learn from earlier states at all, and did they learn fully?

| Sample | Races | Share of the swing absorbed before own count | 95% CI | p (full absorption) | p (no learning) | Moved right / wrong |
|---|---|---|---|---|---|---|
| 2022 (Polymarket) | 12 | 0.21 | 0.10–0.42 | 0.0004 | < 0.0002 | 11 / 1 |
| 2024 (Kalshi) | 35 | 0.28 | 0.09–1.11 | 0.031 | 0.006 | 15 / 7 |
| 2026 (Kalshi) | 27 | 0.46 | 0.26–1.08 | 0.033 | 0.0004 | 22 / 0 |
| **Pooled** | **74** | **0.32** | **0.21–0.50** | **< 0.0002** | **< 0.0002** | **48 / 8 (sign test p = 5×10⁻⁸)** |

**So what.** Markets clearly learn from earlier states: direction is right 48 times out of 56, and "no learning" is rejected. They clearly learn too little: full absorption is rejected at p < 0.05 in every year separately and overwhelmingly pooled. About a third of the swing gets through.
- Caveat: races within a year share one swing, so the per-race p-values overstate independence. The strongest form of the evidence is that each of the three years separately rejects full absorption at p < 0.05.
- This uses a slightly broader race set than Round 12's table, so the per-year shares differ a little (0.28 vs 0.42 for 2024).


---

## Correction (29 December 2026): the "share absorbed" figure is not a test of under-reaction

**What was claimed.** Here and in Rounds 11, 12 and the 2022 section, late-closing markets were said to absorb only part of the national swing (about a third pooled, 0.32, interval 0.21–0.50), and full absorption was "rejected at p < 0.05 in each year". That claim is withdrawn. The numbers above are left as they were computed.

**Why it is wrong.**
1. **Wrong benchmark.** The share divides each race's move from 6pm ET to its own poll close by the move to the final 0/1 result. An efficient market at poll close should not know the final result. Earlier states reveal the national lean, not the late race's own count, so even a perfect forecaster would move only part of the way. A share below 1 is expected under efficiency.
2. **Hindsight in the sign.** The year's "overperforming party" is set from final outcomes, including the late races themselves.
3. **Within-year dependence.** Late races share the part of the national swing that was still unrevealed at their close, so their leftover misses line up with the swing even under efficient pricing. The race bootstrap treats them as independent, so the p-values overstate the evidence. Effectively there are three observations, one per year.

**What survives.** Markets do react to other states' results before their own count starts: they moved toward the year's swing in 48 of 56 races with a clear move (more than 2 points). Vote counts are not the only thing that moves these markets.

**How big the reaction is** (`swing_reaction.py`, output `probe2/swing_reaction.csv`; same 74 races; move in the Democrat's price from 6pm ET to the race's own poll close, in points; "signed" is toward the party that beat the 6pm prices that year, which uses hindsight for the direction only):

| Sample | Races | Median absolute move | Mean absolute move | Median signed move | Mean signed move | Clear moves right / wrong |
|---|---|---|---|---|---|---|
| 2022 (Polymarket) | 12 | 8.0 | 9.4 | +8.0 | +8.9 | 11 / 1 |
| 2024 (Kalshi) | 35 | 3.5 | 4.5 | +1.0 | +2.9 | 15 / 7 |
| 2026 (Kalshi) | 27 | 6.2 | 8.3 | +6.2 | +8.2 | 22 / 0 |
| **Pooled** | **74** | **4.9** | **6.7** | **+4.9** | **+5.8** | **48 / 8** |

**What is open.** In all three years the late states' leftover miss pointed the same way as the year's swing. That fits under-reaction, but it also fits efficient pricing followed by a shared surprise still to come, and three years cannot tell these apart. Round 15 is the nearest existing check (it uses only markets already closed); its out-of-sample gain was small and not significant (p ≈ 0.23).

**The proper test (future work, not run).** For each year, measure the early-state surprise using only results known before a late state closes, then check whether it predicts the late states' leftover misses. Under efficiency it should not. A related question: when early states' polls close, do still-open markets move accordingly, and by how much?

---

## Round 29: when states already counting swing toward a party, how far and how fast do states not yet counting follow? (`xwave.py`, historical)

*Design written 31 December 2026, before the data was touched.*

**The spectator's question.** You're watching election night. States whose polls have closed are counting, and their markets are moving toward one party. What happens to the markets for states whose polls haven't closed yet, where nothing can have been counted? Do they move the same way, by how much, and do they move in the same ten minutes or catch up over the next hour?

**Why this and not the old "share absorbed".** The withdrawn figure compared each late race with its final 0/1 result. This compares two things that were both visible at the time: the price moves in the counting states and the price moves in the waiting states, ten minutes at a time. No hindsight is needed for the direction. It describes how the markets are linked. It does not say how far they *should* have moved.

**Setup.**
- Races: 2024 and 2026 Kalshi Senate, governor and presidential races with two candidates (the Round 12 panel, cached minute prices). Price = the Democrat's price.
- Ten-minute bins from 6pm ET until fewer than three waiting races remain.
- *Counting group* in a bin: races whose own polls had closed by the start of the bin and whose price was between 3% and 97% at the start (still undecided). Their average change in the bin is the **news**.
- *Waiting group* in a bin: races whose own polls close after the end of the bin and that were competitive at 5:55pm (Democrat 5–95%). Their average change in the bin is the **response**.
- Regression, by year and pooled: response(t) on news(t), news(t−1), …, news(t−6) (one hour of lags), plus news(t+1) and news(t+2) as placebo leads, with an intercept.
- Intervals: block bootstrap over bins (blocks of one hour), within year.

**H0.** The waiting markets do not move with the counting markets: the summed coefficients over lags 0–6 equal zero.

**H1.** They move with them: the sum is positive. The *speed* is the share of that sum at lag 0.

**If H1 holds.** Each point the counting states move carries a measurable fraction of a point into the states still waiting, and the speed shows whether that happens within ten minutes or is spread over the hour. A fast, small response means the markets see the news at once but think it says little about the waiting states. A slow response means the news takes time to spread across markets.

**If H0 holds.** Figure 3's drift in the waiting markets is not a reaction to the counting states minute by minute. It would come from something else on a slower clock (the national narrative, exit polls, a few big trades), and the markets would be treating each state's count as its own business. That would also be worth knowing.

**What could fake it, and the check for each.**
1. *Common news hitting both groups at once* (exit polls at a poll closing, a network call, a national story). Check: drop the bins containing a top-of-the-hour or half-hour poll closing; the lags should survive.
2. *Waiting markets moving first* (they lead, not follow). Check: the placebo leads. If their sum is as big as the lag-0 coefficient, read the link as shared news, not a reaction.
3. *A night-long drift in both groups.* Absorbed by the intercept: we regress change on change.
4. *One year driving everything.* Report each year on its own; claim a pattern only if both years agree in sign.
5. *The pipeline itself.* Before running on the real data, feed in fake waiting markets: (a) independent of the news, which must give a sum near zero; (b) built as 0.3 × news lagged 20 minutes plus noise, which must give back about 0.3 with the weight at lag 2.

**Decision rule (set in advance).**
- *Linked:* the pooled lag 0–6 sum is above zero with a 95% interval that excludes zero, and both years are positive. Otherwise, *not shown*.
- *Speed:* lag-0 share of the sum ≥ 2/3 is *fast (within ten minutes)*; ≤ 1/3 is *slow (spread over the hour)*; in between is *partly immediate*.
- *Shared-news warning:* the lead sum is at least half the lag-0 coefficient.

### What happened (31 December 2026)

**Check 5 failed twice, so nothing is read from the real regression.**
1. *First version* (10-minute bins, nine coefficients, 16 usable bins a year). A fake waiting market built as 0.3 × news 20 minutes later came back as 0.53 at the right lag and 1.09 summed. The method could not read back a known answer. Its real-data numbers were printed before this was noticed. All were inside wide intervals (pooled one-hour sum 0.95, interval −0.79 to 2.21), and none is used.
2. *Second version* (5-minute bins; three coefficients: same five minutes, previous hour, next ten minutes as the check; 48 bins a year). The fake waiting markets used the real waiting-market noise, shuffled in hour blocks, plus a known response 20 minutes later. The interval excluded zero:

| Built-in response (points per point of news) | Interval excludes zero | Average estimate (sd) |
|---|---|---|
| 0 | 0% | −0.02 (0.49) |
| 0.3 | 1% | +0.19 (0.50) |
| 1.0 | 0% | +0.68 (0.49) |
| 2.0 | 0% | +1.37 (0.48) |

**Why the method has no power.** From 6pm to 10pm ET, each election night holds about four independent hours of news. Two nights give about eight, and the honest intervals have to be built from those hours. The waiting markets also move a lot on their own: the bin-to-bin noise (sd 0.7–1.0 points per five minutes) is as large as the news itself.

**What the raw numbers do show (descriptive).**
- The minute-by-minute link is not visible. The correlation of same-bin moves is −0.26 in 2024 and +0.11 in 2026. Over 30-minute blocks it is +0.06 and +0.22.
- The overall drift was not just a copy of the counting states. From 6 to 10pm in 2024 the counting group moved −12.4 points toward Republicans (summed over bins) and the waiting group −6.0. In 2026 the counting group moved +6.7 toward Democrats, while the waiting group moved further, +12.3.

**So what.** Figure 3's result stands: waiting markets drift the way the night is going, and the states that waited longer moved further. *How fast* they follow, and whether they follow the counting states' moves or a slower national read, cannot be measured from two nights of race markets. Before more work, a better question would use a single clean national signal (the 2024 presidential winner market, the 2026 chamber-control markets) as the news, in place of an average of noisy state markets. Even then the clock limit of a few hours a night applies. Run a power check before reading any result.

---

## Round 30: the simple version: one dot per stretch between poll closings (`xwaves_simple.py`, historical)

**Question.** When the states already counting move toward a party, do the states still waiting (nothing of theirs counted) move the same way in that window?

**Test.** Cut election night at each poll-closing time (2024 and 2026, Kalshi, two-candidate Senate, governor and presidential races). For each stretch from one closing to the next, compare:
- the average move toward Democrats of the races already counting (polls closed, still undecided at 3–97%);
- the average move of the races still waiting (competitive at 5:55pm, polls close later).

Thirteen stretches, one dot each. The direction comes from prices only, so no hindsight is used. Output: `probe2/xwaves_simple.csv`, `plots/xwaves_simple.png`.

| Year | Stretch (ET) | Races counting | Counting move | Races waiting | Waiting move |
|---|---|---|---|---|---|
| 2024 | 6:00–7:00 | 3 | −2.8 | 34 | +0.4 |
| 2024 | 7:00–7:30 | 11 | −0.6 | 28 | −0.1 |
| 2024 | 7:30–8:00 | 15 | −1.3 | 24 | −1.7 |
| 2024 | 8:00–8:30 | 39 | −0.4 | 13 | −2.9 |
| 2024 | 8:30–9:00 | 39 | −0.5 | 13 | −2.7 |
| 2024 | 9:00–10:00 | 47 | −1.8 | 6 | +0.8 |
| 2024 | 10:00–11:00 | 55 | −2.3 | 2 | +0.2 |
| 2026 | 7:00–7:30 | 8 | −0.1 | 20 | −1.9 |
| 2026 | 7:30–8:00 | 10 | −0.3 | 18 | +2.4 |
| 2026 | 8:00–8:30 | 17 | +7.9 | 10 | +5.2 |
| 2026 | 8:30–9:00 | 17 | +2.3 | 10 | +4.3 |
| 2026 | 9:00–10:00 | 18 | −2.2 | 3 | −2.1 |
| 2026 | 10:00–11:00 | 6 | +0.3 | 2 | +3.4 |

**Result.**
- **Same direction in 9 of 13 stretches**, and in 7 of the 9 stretches with at least ten waiting races. Correlation +0.65; shuffling the waiting moves across stretches within each year gives p = 0.06. The slope is 0.64: about two-thirds of a point per point.
- **The clearest case is 2026 at 8pm.** The counting states jumped 7.9 points toward Democrats in half an hour, and the markets still waiting moved 5.2 the same way, with none of their own votes counted.
- **Inside 2024 the stretches don't line up.** The counting states drifted toward Republicans in every stretch, while the waiting markets moved in one burst, about 3 points between 8 and 9pm.
- **Sometimes the newest wave alone tells the story.** At 7:30 in 2026 the two races that had just closed jumped 9.5 points toward Democrats, the counting group as a whole barely moved, and the waiting markets moved 2.4 toward Democrats.

**So what.** Yes, mostly: when the states already counting make a big move, the states still waiting move the same way within the same half hour, by roughly two-thirds as much. Small moves don't carry over cleanly. Thirteen stretches from two nights is a small sample, and one big stretch (2026, 8pm) carries much of the correlation. Round 29's stop still applies to the finer question of *how many minutes* it takes.
- Note: two definitions of "counting" were looked at: every race counting (reported above) and only the wave that just closed (column `wave_only_move_pp`). The first is the natural one, but p = 0.06 should be read with that choice in mind.

---

## Round 31: just before its own first votes, where does each market sit? (`first_votes.py`, `xfirstvote.py`, historical; 2026 main)

**Why this refines Round 30.** Round 30 cut the night at poll-closing times. But a state's market has nothing of its own to go on until its *first votes* are reported, which can be later than poll close, so the right clock is first votes. And the natural question is about each race on its own: by the moment its own votes arrive, how far has its price already moved, given how the states already reporting had leaned?

**Data.** Here are the first-vote times for each state (`probe2/first_votes.csv`):
- *2026:* from civicAPI history, the earliest snapshot after 6pm ET with statewide votes. The 6pm cutoff skips a stray entry: New Hampshire showed 7 votes at 4:37pm, and its real first votes were at 7:39pm.
- *2024:* from the cached NYT captures (from 7:55pm ET).
- *Feed lag.* civicAPI's statewide time trails the first county reports by about 5–10 minutes. The Texas governor market jumped from 40 to 78 between 8:02 and 8:06pm, while civicAPI's first votes are at 8:13pm. Vermont jumped at 7:14pm, against 7:21pm in civicAPI. So the main cutoff is **10 minutes before the feed's first votes, but never before poll close**. Poll close and the raw feed time are reported as bounds.

**Test.** Take each competitive two-candidate race (Democrat 5–95% at 5:55pm ET). Its **own move** is the change in the Democrat's price from 5:55pm to one minute before the cutoff. The **lean** is the average change, over the same span, of the races whose states had already reported. One dot per race (`plots/xfirstvote.png`).

**Result.**

| Sample | Races | Same direction as the lean | Correlation (permutation p) | Slope | Median size of own move |
|---|---|---|---|---|---|
| **2026, main cutoff** | **22** | **18** | **+0.43 (0.045)** | **0.56** | **7.5 pts** |
| 2026, cutoff at poll close | 18 | 17 | +0.44 (0.06) | 0.72 | 7.5 |
| 2026, raw feed time (includes some own votes) | 23 | 19 | +0.11 (0.63) | 0.19 | 7.9 |
| 2024, main cutoff (secondary) | 24 | 16 | +0.20 (0.37) | 0.68 | 3.7 |

- **In 2026, by the time their own votes arrived, 18 of 22 markets had already moved the way the reporting states leaned.** Typically they had gone about half as far (slope 0.56). The more the reporting states had swung toward Democrats, the more the waiting market had moved. Examples:
  - Maine Senate: Democrat up 20 points before its first vote, with the reporting states up 15.
  - Nebraska governor: up 22, with the reporting states up 17.
  - Alaska Senate: up 25 by 12:44am.
- **The exceptions are races that hardly moved:** Alabama governor (−2), Oklahoma governor (−1), both South Carolina races (0 and +0.6). These are safe-looking races in which the lean barely mattered.
- **The window between poll close and first votes is short.** Most states report within about 5 minutes once the feed lag is corrected, and the market moves only about 1 point in that window. The exceptions waited much longer: Maine 47 minutes, Arizona 54, Oklahoma 60, New Mexico 80, Nevada almost 5 hours. Maine moved 14 more points in its wait.
- **The raw feed time breaks the link** (correlation +0.11), because it lets the first county results leak into the "before" price. This is why the lag correction matters.
- **2024 points the same way but weakly** (16 of 24, correlation +0.20). 2024 moves were smaller and the markets thinner, as in Round 12.

**So what.** A spectator could see it on election night: before a state has counted a single vote, its market has already moved toward the party the reporting states favour, roughly half as far. The cross-state learning shows up race by race, not only on average.
- *Limits.* This is one night with 22 races, which share a single national story, so they are not 22 independent tests. The size of the "right" move is unknown (see the 29 December correction), so this measures how the markets are linked, not whether they were efficient.
