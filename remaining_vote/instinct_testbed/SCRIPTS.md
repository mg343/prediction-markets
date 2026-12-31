# Scripts index (remaining_vote testbed)

Which script belongs to which step of [`FINDINGS.md`](FINDINGS.md) (the arc-map numbers are given in brackets), what it writes, and whether its result still stands.
- **current:** the result stands. **report** means it is also in [`../report/report.pdf`](../report/report.pdf).
- **superseded:** replaced by a later script; kept so old numbers can be regenerated.
- **data / tool:** fetches data or draws plots; no result of its own.

Run from this folder with `.venv/bin/python <script>`. Raw caches (`kalshi/`, `probe2/`, `wayback/`) are mostly gitignored. Several plots listed here were removed from the repo to keep it small (see the housekeeping note in FINDINGS.md); rerun the script to regenerate them.

## Phase 1: data hunting, Mississippi (Rounds 1–9)

| Script | Step | Writes | Status |
|---|---|---|---|
| `kalshi_ping.py` | Round 1 [1]: can we reach Kalshi's API? | prints only | tool |
| `pull_kalshi.py` | Round 1 [1]: first MS trades and candles | `kalshi/trades_*.json`, `kalshi/candles_*.json` | data |
| `elex-live-model/` | Round 1 [1]: WaPo's open-source live model (third-party clone) | — | tool; not used later |
| `pull_civicapi.py` | Rounds 2–3 [2]: county count snapshots for a race | `probe2/civicapi/snap_<id>/`, `series_<id>.csv` | data |
| `pull_kalshi_generic.py` | Rounds 2–3 [2]: trades and candles for any closed market | `kalshi/` | data |
| `pull_kalshi_historical.py` | Rounds 2–3 [2]: adds pre-cutoff trades | `kalshi/trades_*.json` (merged) | data |
| `plot_ms_night.py` | Round 4 [3]: first look at count vs price | `plots/ms_count_vs_kalshi.png`, `plots/ms_event_study.csv` | superseded by `../data.py` figure and `leadlag.py` |
| `build_ms_grid.py` | Round 5 [4]: one 10-minute table for MS | `probe2/ms_grid_10min.csv` | data |
| `pull_kalshi_extended.py` | Round 6 [5]: MS prices to market close | `kalshi/candles_SENATEMS-26-D_ext_1m.json` | data |
| `build_anchors.py` | Round 6 [5]: NYT/AP captures as a cross-check | `probe2/nyt_ap_anchors*.csv` | data |
| `plot_anchors.py` | Round 6 [5]: anchors vs civicAPI vs Kalshi | `probe2/anchor_vs_civicapi_vs_kalshi.csv`, plot | current (check passed) |
| `fetch_baseline.sh` | Round 7 [6]: 2024 county results as the pre-election baseline | `probe2/baseline/` | data |
| `model_tier1.py` | Round 7 [6]: first county model vs Kalshi | `probe2/model_tier1_*.csv`, plot | superseded by `../models.py` |
| `hypothesis_test.py` | README part 7: county model plus a swept late-ballot size | `probe2/hypothesis_test_*.csv`, plot | superseded by `../models.py` (README part 9) |
| `../models.py` | README part 9: three public models, one P(win) per update (main folder) | `../data/ms_models_by_update.csv`, `../plots/ms_models_vs_kalshi.png` | current; its NYT stars are flipped (see `ms_ticker.py`) |
| `../data.py` | README part 1: pulls MS data and draws the raw-data figure (main folder) | `../plots/ms_data_overview_night.png` | data |
| `leadlag.py` | Round 8 [7]: did Kalshi move before or after each MS count? | `probe2/leadlag_*.csv`, `probe2/plots/ms_leadlag.png` | current for MS; the panel version is `leadlag_panel.py` |
| `calib2020.py` | Round 9 [8]: calibrate the county model's errors on 2020 | `probe2/calib2020_*.csv`, `probe2/tier1_calibrated_2026.csv`, plot | current |

## Phase 2: broad questions, 67–143 races (Rounds 10–18; the main findings)

| Script | Step | Writes | Status |
|---|---|---|---|
| `xrace.py` | Round 10 [9]: early resolution, favourite underpricing, depth (2026) | `probe2/xrace_*.csv`, plot | current, report |
| `xnational.py` | Round 11 [10]: do markets learn from other states' counts? | `probe2/xnational_*.csv`, plot | current, report |
| `xreplicate.py` | Round 12 [11]: replicate Rounds 10–11 on 2024 | `probe2/xreplicate_*.csv`, plot | current, report |
| `xbacktest.py` | Round 13 [12]: is favourite underpricing profitable after costs? | `probe2/xbacktest_*.csv`, plot | current |
| `xmomentum.py` | Round 14 [13]: momentum or reversal inside each market | `probe2/xmomentum_*.csv`, plot | current |
| `xswing.py` | Round 15 [14]: a public cross-market swing rule, out of sample | `probe2/xswing_*.csv`, plot | current |
| `xvenue.py` | Round 16 [15]: Kalshi vs Polymarket | `probe2/xvenue_*.csv`, plot | current |
| `xmargin.py` | Round 17 [16]: margin-of-victory markets | `probe2/xmargin_*.csv`, plot | current |
| `xturnout.py` | Round 18 [17]: turnout markets vs AP's expected vote | `probe2/xturnout_*.csv`, plot | current |

## Phase 3: model engineering, 1–12 races (a detour, see POSTMORTEM.md, except the last two rows)

| Script | Step | Writes | Status |
|---|---|---|---|
| `xclose.py` | Close-race comparison [19]: the MS models on the 10 closest 2026 races | `probe2/xclose_*.csv`, `probe2/plots/models_vs_kalshi_all_races.png` | current |
| `ticker.py` | Ticker strip [20]: marks information updates under each plot | (library, imported by plotting scripts) | tool |
| `ms_ticker.py` | Ticker strip [20]: MS figure redrawn with corrected NYT stars | `probe2/plots/ms_models_vs_kalshi_ticker.png` and simple-model version | tool |
| `diffyear.py` | PA 2024, state level [21] | `plots/diffyear_PA-P-2024_models_vs_kalshi.png`, csv | superseded by `pa2024_robust.py` |
| `pa2024_core.py` | PA 2024 loaders and models (testbed copy of `../pa2024_trump_graph.py`) | cache `kalshi/pa2024/` | tool |
| `pa2024_robust.py` | PA 2024, county models [22] | `probe2/pa2024_robust_grid.csv`, `probe2/pa2024_leadlag.csv`, plot | superseded by `conformal_fix.py` |
| `conformal_fix.py` | Conformal overconfidence fix, 12 races [23] | `probe2/conformal_fix_*.csv`, `plots/conformal_fix.png` | current |
| `partial_pool.py` | Partial-count pooling [24] | `probe2/partial_pool_*.csv`, `plots/partial_pool.png` | current; its output feeds the next three |
| `encompass.py` | Encompassing test on the final margin [25] | `probe2/encompass_fits.csv`, `plots/encompass.png` | current, but not cited (favours the model by design) |
| `leadlag_panel.py` | Two-way lead-lag, 7 races [26] | `probe2/leadlag_panel_*`, `plots/leadlag_panel.png` | **current, report** |
| `ballot_type_pa.py` | Ballot-type model, PA 2024 [27] | `probe2/ballot_type_pa_*.csv`, `plots/ballot_type_pa.png` | **current, report** |
| `ballot_type_pa_checks.py` | Sensitivity and crossing times for the ballot-type model [27] | `probe2/ballot_type_pa_allcaptures.csv`, log | **current, report** |
| `../pa2024_trump_graph.py` | Self-contained PA 2024 figure (main folder) | `../plots/pa2024_trump_models_vs_kalshi.png` | tool |


## third_cycle/ (2022 replication on Polymarket)

| Script | What it does | Output | Status |
|---|---|---|---|
| `third_cycle/feas_enum.py`, `feas_search.py` | Find 2020/2022 state-level Polymarket markets | printed | data |
| `third_cycle/rpc.py`, `pull_2022.py` | Rebuild 2022 trades from Polygon on-chain logs | `third_cycle/data/` (ignored) | data |
| `third_cycle/run_2022.py` | Favourites test and halfway-swing test on 2022 | `third_cycle/results/*.csv` | **current** |

## Pooled over 2022, 2024 and 2026

| Script | What it does | Output | Status |
|---|---|---|---|
| `passthrough_pooled.py` | "Share of the swing absorbed" before own count, with bootstrap p-values | `probe2/passthrough_pooled.csv` | **superseded**: wrong benchmark (FINDINGS.md correction, 29 Dec 2026); its moved-right/wrong counts still stand |
| `swing_reaction.py` | Size of the pre-close move toward the year's swing (median/mean, points) | `probe2/swing_reaction.csv` | **current, report** |
| `xwave.py` | Round 29 [29]: do waiting markets follow the counting states, and how fast? | `probe2/xwave_bins.csv` | current; stopped: the power check shows two nights cannot answer it |
| `xwaves_simple.py` | Round 30 [30]: one dot per stretch between poll closings: do waiting markets move with the counting states? | `probe2/xwaves_simple.csv`, `plots/xwaves_simple.png` | current |
| `first_votes.py` | Round 31 [31]: first-vote time per state (2026 civicAPI, 2024 NYT captures) | `probe2/first_votes.csv` | data |
| `xfirstvote.py` | Round 31 [31]: just before its own first votes, has each market moved with the reporting states? | `probe2/xfirstvote_races.csv`, `probe2/xfirstvote_summary.csv`, `plots/xfirstvote.png` | current |
