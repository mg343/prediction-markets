# Step: Round 6: NYT/AP captures as an independent check on civicAPI. Status: data.  Index: SCRIPTS.md
"""Parse the 12 archived NYT/AP Wayback captures of the MS Senate race into a cross-check ANCHOR layer.

Three clocks kept separate for every anchor:
  anchor_data_updated_at  provider's internal time (race.updated_at in the JSON)
  anchor_captured_at      Wayback capture time = conservative public-availability bound (use THIS for joins)
  civicapi_*_first_seen   civicAPI first-seen time of the matching / as-of snapshot
Raw captures: probe2/wayback/anchors/{embed,senate,state}_<ts>.json (fetched via web.archive.org/web/<ts>id_/<url>)
Outputs: probe2/nyt_ap_anchors.csv (statewide, 12 rows), probe2/nyt_ap_anchors_county.csv (2 captures x 82 counties)
Usage: .venv/bin/python build_anchors.py"""
import json, os
import pandas as pd

RAW = "probe2/wayback/anchors"
URL = {"embed": "https://static01.nyt.com/elections-assets/pages/data/2026-11-03/generated-res-c914906e-ms-g-s-2026-11-03.json",
       "senate": "https://static01.nyt.com/elections-assets/pages/data/2026-11-03/results-senate.json",
       "state": "https://static01.nyt.com/elections-assets/pages/data/2026-11-03/results-mississippi.json"}
CAPS = [("embed", t) for t in ["20261104032838", "20261105203721", "20261106112017", "20261107024715",
                               "20261108013418", "20261108145322", "20261109170530", "20261111021147"]] + \
       [("senate", t) for t in ["20261104035005", "20261104191655"]] + \
       [("state", t) for t in ["20261114035930", "20261116234411"]]
NYT_ID = {"colom-s": "colom", "hydesmith-c": "hydesmith", "pinkins-t": "pinkins"}

def cand_votes(ru):
    out = {}
    for c in ru["candidates"]:
        key = NYT_ID.get(c["nyt_id"]) or next((v for k, v in NYT_ID.items() if k.split("-")[0] in c["nyt_id"]), None)
        if key: out[key] = c["votes"]["total"]
        if key == "colom" and c.get("nyt_model_estimates"):
            out["nyt_model_colom_win_prob"] = c["nyt_model_estimates"].get("win_probability")
    return out

rows, crows, failures = [], [], []
for kind, ts in CAPS:
    f = f"{RAW}/{kind}_{ts}.json"
    src = f"https://web.archive.org/web/{ts}id_/{URL[kind]}"
    try:
        d = json.load(open(f))
        race = next(r for r in d["races"] if r["nyt_id"] == "MS-G-S-2026-11-03")
    except Exception as e:
        failures.append((kind, ts, f"{type(e).__name__}: {e}")); continue
    st = next(u for u in race["reporting_units"] if u["level"] == "state")
    m = st.get("nyt_model_estimates") or {}
    q = m.get("margin_quantile") or [None] * 5
    base = {"anchor_id": f"{kind}_{ts}", "anchor_kind": {"embed": "nyt_statewide_embed", "senate": "nyt_national_senate",
                                                         "state": "nyt_state_page_county"}[kind],
            "anchor_captured_at": pd.Timestamp(ts, tz="UTC").isoformat(),
            "anchor_data_updated_at": race["updated_at"],
            "anchor_file_results_updated_at": d.get("resultsMeta", {}).get("resultsUpdatedAt"),
            "anchor_source_url": src}
    v = cand_votes(st)
    rows.append({**base, "anchor_colom_votes": v.get("colom"), "anchor_hydesmith_votes": v.get("hydesmith"),
                 "anchor_pinkins_votes": v.get("pinkins"), "anchor_total_votes": st.get("total_votes"),
                 "anchor_pct_reporting": st.get("eevp"),  # NYT "expected vote %" (eevp), NOT precinct share
                 "anchor_precincts_reporting": st.get("precincts_reporting"), "anchor_precincts_total": st.get("precincts_total"),
                 "anchor_race_call_status": race.get("race_call_status"),
                 "anchor_nyt_model_colom_win_prob": v.get("nyt_model_colom_win_prob"),
                 "anchor_nyt_model_margin_q50_raw": q[2],  # sign unverified; consistent with Hyde-Smith minus Colom share
                 "anchor_nyt_model_updated_at": m.get("nyt_updated_at"),  # 4th clock: NYT model run time
                 "anchor_ap_call_winner": ",".join(race["outcome"].get("won") or []) or None,
                 "anchor_ap_call_at": ",".join(race["outcome"].get("winner_accepted_at") or []) or None})
    for u in race["reporting_units"]:
        if u["level"] != "county": continue
        cv = cand_votes(u)
        crows.append({**base, "fips": int(u["fips_state"] + u["fips_county"]), "county": u["name"],
                      "anchor_colom_votes": cv.get("colom"), "anchor_hydesmith_votes": cv.get("hydesmith"),
                      "anchor_pinkins_votes": cv.get("pinkins"), "anchor_pct_reporting": u.get("eevp"),
                      "anchor_precincts_reporting": u.get("precincts_reporting"), "anchor_precincts_total": u.get("precincts_total")})

A = pd.DataFrame(rows).sort_values("anchor_captured_at").reset_index(drop=True)
A["anchor_margin_colom"] = A.anchor_colom_votes - A.anchor_hydesmith_votes
C = pd.DataFrame(crows)

# ---- civicAPI side (clock c)
s = pd.read_csv("probe2/civicapi/series_81004.csv")
s["snapshot_utc"] = pd.to_datetime(s.snapshot_utc, utc=True)
key = {"Scott Colom": "colom", "Cindy Hyde-Smith": "hydesmith", "Ty Pinkins": "pinkins"}
st = s[s.region == "__STATE__"].assign(c=lambda x: x.candidate.map(key)).pivot_table(
    index="snapshot_utc", columns="c", values="votes", aggfunc="first").sort_index()
cap = pd.to_datetime(A.anchor_captured_at, utc=True)
upd = pd.to_datetime(A.anchor_data_updated_at, utc=True)
out = []
for i, r in A.iterrows():
    exact = st[(st.colom == r.anchor_colom_votes) & (st.hydesmith == r.anchor_hydesmith_votes) & (st.pinkins == r.anchor_pinkins_votes)]
    asof = st.loc[:cap[i]].iloc[-1] if (st.index <= cap[i]).any() else None
    out.append({"civicapi_exact_match_first_seen": exact.index.min().isoformat() if len(exact) else None,
                "civicapi_asof_capture_first_seen": asof.name.isoformat() if asof is not None else None,
                "civicapi_asof_capture_colom": asof.colom if asof is not None else None,
                "civicapi_asof_capture_hydesmith": asof.hydesmith if asof is not None else None,
                "civicapi_asof_capture_pinkins": asof.pinkins if asof is not None else None})
A = pd.concat([A, pd.DataFrame(out)], axis=1)
A["civicapi_asof_capture_margin_colom"] = A.civicapi_asof_capture_colom - A.civicapi_asof_capture_hydesmith
A["anchor_minus_civicapi_margin"] = A.anchor_margin_colom - A.civicapi_asof_capture_margin_colom
A["capture_lag_min"] = ((cap - upd).dt.total_seconds() / 60).round(1)          # (b) - (a)
A["civicapi_vs_updated_min"] = ((pd.to_datetime(A.civicapi_exact_match_first_seen, utc=True) - upd).dt.total_seconds() / 60).round(1)  # (c) - (a)
A.to_csv("probe2/nyt_ap_anchors.csv", index=False)

# county file: add civicAPI as-of-capture county values for direct comparison
cty = s[s.region != "__STATE__"].assign(c=lambda x: x.candidate.map(key))
cc = []
for aid, g in C.groupby("anchor_id"):
    t = pd.Timestamp(g.anchor_captured_at.iloc[0])
    snap = cty[cty.snapshot_utc <= t].snapshot_utc.max()
    w = cty[cty.snapshot_utc == snap].pivot_table(index="fips", columns="c", values="votes", aggfunc="first").add_prefix("civicapi_")
    w["civicapi_asof_capture_first_seen"] = snap.isoformat()
    cc.append(g.merge(w, left_on="fips", right_index=True, how="left"))
C = pd.concat(cc)
for c in ["colom", "hydesmith", "pinkins"]:
    C[f"diff_{c}"] = C[f"anchor_{c}_votes"] - C[f"civicapi_{c}"]
C.to_csv("probe2/nyt_ap_anchors_county.csv", index=False)

print("failures:", failures or "none")
pd.set_option("display.width", 250)
print(A[["anchor_id", "anchor_data_updated_at", "anchor_colom_votes", "anchor_hydesmith_votes", "anchor_pinkins_votes",
         "anchor_pct_reporting", "anchor_precincts_reporting", "anchor_margin_colom", "civicapi_asof_capture_margin_colom",
         "civicapi_exact_match_first_seen", "capture_lag_min", "civicapi_vs_updated_min", "anchor_nyt_model_colom_win_prob"]].to_string(index=False))
print("\ncounty rows:", len(C), " counties per capture:", C.groupby("anchor_id").fips.nunique().to_dict())
print("county diffs (anchor - civicAPI as-of capture), nonzero rows:")
nz = C[(C[["diff_colom", "diff_hydesmith", "diff_pinkins"]] != 0).any(axis=1)]
print(nz[["anchor_id", "county", "diff_colom", "diff_hydesmith", "diff_pinkins", "civicapi_asof_capture_first_seen"]].to_string(index=False) if len(nz) else "  none")
