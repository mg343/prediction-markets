# Step: Round 5: one as-of table on a 10-minute grid, the input for the MS models. Status: data.  Index: SCRIPTS.md
"""Aligned per-timestamp table for MS Senate 2026 on a 10-minute grid (model-ensemble input layer).

One row per grid time t (UTC), 2026-11-04 01:00 UTC (8pm ET, polls close) .. 2026-11-17 05:00 UTC (Nov 17 00:00 ET).
Each row carries (all as-of joins: latest value at or before t, never later):
  - civicAPI count: latest snapshot FIRST SEEN by civicAPI at or before t (~0-5 min after source publish),
    statewide + per-county votes per candidate and % reporting. count_stale = no new snapshot in (t-10min, t].
  - Kalshi SENATEMS-26-D: 1-min candle ending at or before t (bid/ask/mid/last close) + volume in (t-10min, t].
    After market close (2026-11-11 23:04:39 UTC) price columns are blank and kalshi_market_closed = True.
  - NYT/AP cross-check ANCHOR (separate layer, never overwrites civicAPI): latest Wayback capture with
    CAPTURE time <= t. Internal provider time is carried as a column but never used to place the anchor earlier.
Inputs: probe2/civicapi/series_81004.csv; kalshi/candles_SENATEMS-26-D_ext_1m.json (public API, Nov 4 05:00 UTC
  -> close) + kalshi/candles_SENATEMS-26-D_night_1m.json (only for 01:00-05:00 UTC Nov 4); probe2/nyt_ap_anchors.csv
Outputs: probe2/ms_grid_10min.csv, probe2/kalshi_10min_extended.csv
Usage: .venv/bin/python build_anchors.py && .venv/bin/python build_ms_grid.py"""
import json
import pandas as pd

GRID_START = pd.Timestamp("2026-11-04 01:00", tz="UTC")
GRID_END = pd.Timestamp("2026-11-17 05:00", tz="UTC")
OLD_GRID_END = pd.Timestamp("2026-11-06 17:00", tz="UTC")  # end of the first build (local 1-min Kalshi data)
KALSHI_CLOSE = pd.Timestamp("2026-11-11 23:04:39", tz="UTC")  # from public /markets/SENATEMS-26-D
STEP = "10min"
CAND = {"Scott Colom": "colom", "Cindy Hyde-Smith": "hydesmith", "Ty Pinkins": "pinkins"}
ET = "America/New_York"

# ---- counts: one wide row per civicAPI snapshot
s = pd.read_csv("probe2/civicapi/series_81004.csv")
s["snapshot_utc"] = pd.to_datetime(s.snapshot_utc, utc=True)
s["c"] = s.candidate.map(CAND)
assert s.c.notna().all(), "unexpected candidate name"

state = s[s.region == "__STATE__"]
st = state.pivot_table(index="snapshot_utc", columns="c", values="votes", aggfunc="first")
st.columns = [f"state_{c}" for c in st.columns]
st["state_pct_reporting"] = state.groupby("snapshot_utc").pct_reporting.first()

cty = s[s.region != "__STATE__"].copy()
cty["key"] = "c" + cty.fips.astype(int).astype(str) + "_" + cty.region.str.replace(r"[^A-Za-z]", "", regex=True)
votes = cty.pivot_table(index="snapshot_utc", columns=["key", "c"], values="votes", aggfunc="first")
votes.columns = [f"{k}_{c}" for k, c in votes.columns]
pct = cty.groupby(["snapshot_utc", "key"]).pct_reporting.first().unstack()
pct.columns = [f"{k}_pct" for k in pct.columns]
county_cols = sorted(list(votes.columns) + list(pct.columns))
snaps = st.join(votes).join(pct)[list(st.columns) + county_cols].sort_index()
for c in CAND.values():
    cs = snaps[[x for x in votes.columns if x.endswith("_" + c)]].sum(axis=1)
    print(f"county-sum vs state mismatch for {c}: {(cs != snaps[f'state_{c}']).sum()} of {len(snaps)} snapshots")

# ---- Kalshi: public-API extended pull preferred; night file only fills 01:00-05:00 UTC Nov 4
def load(f):
    c = json.load(open(f))
    c = c["candlesticks"] if isinstance(c, dict) else c
    return pd.DataFrame([{"t": pd.to_datetime(x["end_period_ts"], unit="s", utc=True),
                          "bid": float(x["yes_bid"]["close_dollars"]), "ask": float(x["yes_ask"]["close_dollars"]),
                          "last": float(x["price"]["close_dollars"]) if (x.get("price") or {}).get("close_dollars") else None,
                          "vol": float(x.get("volume_fp") or 0)} for x in c]).set_index("t")
k = pd.concat([load("kalshi/candles_SENATEMS-26-D_ext_1m.json"), load("kalshi/candles_SENATEMS-26-D_night_1m.json")])
k = k[~k.index.duplicated(keep="first")].sort_index()
k["mid"] = (k.bid + k.ask) / 2

grid = pd.DataFrame(index=pd.date_range(GRID_START, GRID_END, freq=STEP, name="t_utc")).reset_index()
kk = k[["bid", "ask", "mid", "last"]].rename(columns=lambda c: f"kalshi_{c}").rename_axis("kalshi_candle_end_utc").reset_index()
K = pd.merge_asof(grid, kk, left_on="t_utc", right_on="kalshi_candle_end_utc", direction="backward")
K["kalshi_vol_10min"] = [k.vol[(k.index > t - pd.Timedelta(STEP)) & (k.index <= t)].sum() for t in K.t_utc]
K["kalshi_age_min"] = (K.t_utc - K.kalshi_candle_end_utc).dt.total_seconds() / 60
K["kalshi_market_closed"] = K.t_utc > KALSHI_CLOSE
K.loc[K.kalshi_market_closed, ["kalshi_bid", "kalshi_ask", "kalshi_mid", "kalshi_last", "kalshi_age_min"]] = None
K.loc[K.kalshi_market_closed, "kalshi_candle_end_utc"] = pd.NaT
kcols = ["kalshi_candle_end_utc", "kalshi_age_min", "kalshi_market_closed", "kalshi_bid", "kalshi_ask",
         "kalshi_mid", "kalshi_last", "kalshi_vol_10min"]
KX = K[["t_utc"] + kcols].copy()
KX.insert(1, "t_et", KX.t_utc.dt.tz_convert(ET).dt.strftime("%Y-%m-%d %H:%M"))
KX.to_csv("probe2/kalshi_10min_extended.csv", index=False)

# ---- counts as-of
g = pd.merge_asof(grid, snaps.rename_axis("count_snapshot_utc").reset_index(),
                  left_on="t_utc", right_on="count_snapshot_utc", direction="backward")
g.insert(1, "t_et", g.t_utc.dt.tz_convert(ET).dt.strftime("%Y-%m-%d %H:%M"))
g["count_age_min"] = (g.t_utc - g.count_snapshot_utc).dt.total_seconds() / 60
g["count_updates_in_bin"] = [((snaps.index > t - pd.Timedelta(STEP)) & (snaps.index <= t)).sum() for t in g.t_utc]
g["count_stale"] = g.count_snapshot_utc.notna() & (g.count_updates_in_bin == 0)   # carried forward from an earlier bin
g["row_after_first_build"] = g.t_utc > OLD_GRID_END                               # rows added in the extension
g["state_margin_colom"] = g.state_colom - g.state_hydesmith
g["state_total"] = g[[f"state_{c}" for c in CAND.values()]].sum(axis=1, min_count=1)
g = g.merge(K[["t_utc"] + kcols], on="t_utc")

# ---- anchors as-of CAPTURE time (conservative availability bound)
A = pd.read_csv("probe2/nyt_ap_anchors.csv")
A["anchor_captured_at"] = pd.to_datetime(A.anchor_captured_at, utc=True)
acols = ["anchor_id", "anchor_captured_at", "anchor_data_updated_at", "anchor_source_url", "anchor_colom_votes",
         "anchor_hydesmith_votes", "anchor_pinkins_votes", "anchor_margin_colom", "anchor_pct_reporting",
         "anchor_nyt_model_colom_win_prob", "anchor_nyt_model_updated_at"]
g = pd.merge_asof(g.sort_values("t_utc"), A[acols].sort_values("anchor_captured_at"),
                  left_on="t_utc", right_on="anchor_captured_at", direction="backward")
g["anchor_age_min"] = (g.t_utc - g.anchor_captured_at).dt.total_seconds() / 60
assert (g.anchor_captured_at.isna() | (g.anchor_captured_at <= g.t_utc)).all()  # never backfilled

front = ["t_utc", "t_et", "row_after_first_build", "count_snapshot_utc", "count_age_min", "count_updates_in_bin", "count_stale",
         "state_colom", "state_hydesmith", "state_pinkins", "state_total", "state_margin_colom", "state_pct_reporting"] + kcols
anchor_out = acols + ["anchor_age_min"]
g = g[front + anchor_out + county_cols]
g.to_csv("probe2/ms_grid_10min.csv", index=False)

print(f"grid rows={len(g)} cols={len(g.columns)} ({len(county_cols)//4} counties x 4 county cols, {len(anchor_out)} anchor cols)")
print("rows added past Nov 6 noon ET:", g.row_after_first_build.sum(), " count_stale rows:", g.count_stale.sum(),
      " kalshi closed rows:", g.kalshi_market_closed.sum(), " rows with an anchor in force:", g.anchor_id.notna().sum())
print("max kalshi_age_min while open:", g.kalshi_age_min.max(), " | kalshi_10min_extended rows:", len(KX))
