# Step: Close-race comparison (Phase 3): the MS models on the 10 closest 2026 races. Status: current.  Index: SCRIPTS.md
"""The Mississippi methodology on the 10 closest contested 2026 Senate/governor races with Kalshi markets (historical).

For each race, the three public models from ../models.py (simple county model, hierarchical Bayesian swing model,
conformal regression), unchanged, are run at every civicAPI count update. Each gives P(Democratic-side candidate wins)
using only what was public at that moment. They are compared with the Kalshi price, as in plots/ms_models_vs_kalshi.png.

Same as Mississippi:
  - county counts: civicAPI race history (time = civicAPI first-seen), "% reporting" read as precinct share, switching
    to the expected-vote reading when civicAPI does (every county < 100%, all > 50%);
  - baseline: 2024 presidential county results (tonmcg); the second regressor is the 2020 county result;
  - turnout anchored to AP's expected total vote from NYT's results JSON captures (Wayback/local);
  - late ballots lean delta ~ N(d, 0.08); omega fixed from 2020 partial counts; MIN_N, error sizes, bootstrap B=100.
Differences, all fixed before looking at any result:
  - the "2020" regressor is the 2020 PRESIDENTIAL county share (MS used the 2020 Senate race, the same seat);
  - delta and omega are pooled over the 10 Southern states cached for calib2020.py (2020 presidential race, NYT
    state pages), with the same formulas as models.ms2020 (MS alone: delta +0.174, omega 0.12);
  - AP's expected vote is used only from the first NYT capture we have (Nov 4 03:50 UTC) onward; before that the model
    uses its own precinct-based turnout (no anchoring). Governor races use the same state's Senate race AP total (same
    ballot). MS used AP's pre-poll-close figure from the start.
  - Third candidates are counted in the total and in "other"; the margin is Democratic side minus Republican. For
    Nebraska the "Democratic side" is Dan Osborn (independent); Kalshi = 1 - P(Ricketts).
Market: Kalshi 1-minute mid (kalshi/xrace caches, from xrace.py), up to each market's close; trades pulled from the
public API for volume. Kalshi closed some markets on the night (e.g. Florida by 9:12pm ET), so comparisons stop there.

Outputs: probe2/xclose_by_update.csv (all races, one row per update), probe2/xclose_summary.csv,
         probe2/plots/xclose_<race>_models_vs_kalshi.png (one per race), probe2/plots/models_vs_kalshi_all_races.png
Usage: .venv/bin/python xclose.py [race keys...]
"""
import glob
import json
import os
import sys
import time
import urllib.request

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.abspath(".."))
import models as MD                                                   # noqa: E402  (the MS models, unchanged)
import data as D                                                      # noqa: E402
import xrace as XRc                                                   # noqa: E402
import ticker as TK                                                   # noqa: E402

import matplotlib                                                     # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                       # noqa: E402
import matplotlib.dates as mdates                                     # noqa: E402
import matplotlib.patheffects as pe                                   # noqa: E402
from matplotlib.lines import Line2D                                   # noqa: E402
from matplotlib.patches import Patch                                  # noqa: E402

ET = "America/New_York"
NIGHT1 = pd.Timestamp("2026-11-04 23:00", tz="UTC")                   # 6pm ET Nov 4
B = 100
rng = np.random.default_rng(20261103)

# key, title, civicAPI id, state, Dem-side name, Rep name, short labels, Kalshi (series, ticker, ticker is the R side),
# NYT race id used for AP's expected vote
RACES = [
    ("FL-G", "Florida Governor", 87069, "FL", "David Jolly", "Byron Donalds", "Jolly (D)", "Donalds (R)", ("GOVPARTYFL", "GOVPARTYFL-26-D", False), "FL-S_W-S-2026-11-03"),
    ("FL-S", "Florida Senate (special)", 87068, "FL", "Angie Nixon", "Ashley Moody", "Nixon (D)", "Moody (R)", ("SENATEFLS", "SENATEFLS-26-D", False), "FL-S_W-S-2026-11-03"),
    ("IA-S", "Iowa Senate", 87151, "IA", "Josh Turek", "Ashley Hinson", "Turek (D)", "Hinson (R)", ("SENATEIA", "SENATEIA-26-D", False), "IA-G-S-2026-11-03"),
    ("SC-S", "South Carolina Senate", 87409, "SC", "Annie Andrews", "Darline Graham", "Andrews (D)", "Graham (R)", ("SENATESC", "SENATESC-26-D", False), "SC-G-S-2026-11-03"),
    ("OH-S", "Ohio Senate (special)", 87527, "OH", "Sherrod Brown", "Jon Husted", "Brown (D)", "Husted (R)", ("SENATEOHS", "SENATEOHS-26-D", False), "OH-S_W-S-2026-11-03"),
    ("KS-S", "Kansas Senate", 87162, "KS", "Adam Hamilton", "Roger Marshall", "Hamilton (D)", "Marshall (R)", ("SENATEKS", "SENATEKS-26-D", False), "KS-G-S-2026-11-03"),
    ("NE-S", "Nebraska Senate", 87254, "NE", "Dan Osborn", "Pete Ricketts", "Osborn (I)", "Ricketts (R)", ("SENATENE", "SENATENE-26-R", True), "NE-G-S-2026-11-03"),
    ("ME-S", "Maine Senate", 87188, "ME", "Troy Jackson", "Susan Collins", "Jackson (D)", "Collins (R)", ("SENATEME", "SENATEME-26-D", False), "ME-G-S-2026-11-03"),
    ("MI-S", "Michigan Senate", 87214, "MI", "Abdul El-Sayed", "Mike Rogers", "El-Sayed (D)", "Rogers (R)", ("SENATEMI", "SENATEMI-26-D", False), "MI-G-S-2026-11-03"),
    ("TX-G", "Texas Governor", 55857, "TX", "Gina Hinojosa", "Greg Abbott", "Hinojosa (D)", "Abbott (R)", ("GOVPARTYTX", "GOVPARTYTX-26-D", False), "TX-G-S-2026-11-03"),
]
STNAME = {"FL": "Florida", "IA": "Iowa", "SC": "South Carolina", "OH": "Ohio", "KS": "Kansas", "NE": "Nebraska",
          "ME": "Maine", "MI": "Michigan", "TX": "Texas", "MS": "Mississippi"}
norm = lambda s: " ".join(str(s).split())


# ---------------------------------------------------------------- data
def counts(civic, dem, rep):
    rows = []
    for f in sorted(glob.glob(f"probe2/civicapi/snap_{civic}/*.json")):
        t = os.path.basename(f)[:-5]
        t = pd.Timestamp(t[:10] + "T" + t[11:].replace("-", ":"))
        t = t.tz_convert("UTC") if t.tzinfo else t.tz_localize("UTC")
        d = json.load(open(f))
        d = d.get("data", d)
        rr = d.get("region_results") or {}
        for r in (rr.values() if isinstance(rr, dict) else rr):
            if not r.get("fips"):
                continue
            v = {norm(c["name"]): c["votes"] or 0 for c in r["candidates"]}
            dv, rv = v.get(dem, 0), v.get(rep, 0)
            rows.append((t, int(r["fips"]), r["name"], float(r.get("percent_reporting") or 0), dv, rv, sum(v.values()) - dv - rv))
    return pd.DataFrame(rows, columns=["t", "fips", "county", "pct", "c", "h", "p"])


def baselines(state):
    out = {}
    for y in (2024, 2020):
        b = pd.read_csv(f"probe2/baseline/pres{y}_county.csv")
        b = b[b.state_name == STNAME[state]].copy()
        b["fips"] = b.county_fips.astype(int)
        b["share"] = (b.votes_dem - b.votes_gop) / b.total_votes
        out[y] = b.set_index("fips")
    return out[2024].share.rename("b24"), out[2024].total_votes.rename("tot24"), out[2020].share.rename("s20")


def pooled_2020():
    """delta (late-ballot lean vs the county's count when it first showed all precincts) and omega (partial-count noise),
    2020 presidential race, NYT state pages for the 10 states cached by calib2020.py; formulas as models.ms2020."""
    rows = []
    for d_ in sorted(glob.glob("probe2/wayback/calib2020/*")):
        st = os.path.basename(d_)
        for f in sorted(glob.glob(os.path.join(d_, "2020*.json"))):
            try:
                race = next(r for r in json.load(open(f))["data"]["races"] if r["race_id"].split("-")[2] == "P")
            except Exception:
                continue
            for c in race["counties"]:
                res = c["results"]
                rows.append((st, os.path.basename(f)[:14], c["fips"], sum(res.values()), res.get("bidenj", 0) - res.get("trumpd", 0),
                             c["reporting"] >= c["precincts"] > 0, c["reporting"] / c["precincts"] if c["precincts"] else np.nan))
    x = pd.DataFrame(rows, columns=["st", "ts", "fips", "tot", "m", "full", "frac"]).sort_values("ts")
    fin = x.groupby("fips").last()
    first = x[x.full & (x.tot > 0)].groupby("fips").first()
    late = pd.DataFrame({"late": fin.tot - first.tot, "late_m": fin.m - first.m, "ms_at_full": first.m / first.tot}).dropna()
    late = late[late.late > 0]
    delta = float((late.late_m - late.late * late.ms_at_full).sum() / late.late.sum())
    part = x[(x.frac > 0) & (x.frac < 1) & (x.tot >= MD.MIN_N)].join((first.m / first.tot).rename("s_full"), on="fips").dropna()
    f = (1 - part.frac) / part.frac
    omega = float(np.sqrt(np.mean((part.m / part.tot - part.s_full) ** 2 / f)))
    print(f"2020 pooled ({x.st.nunique()} states): late tail {late.late.sum():,.0f} ballots, lean {delta:+.3f}; "
          f"omega {omega:.3f} from {len(part)} partial readings")
    return delta, omega


def ap_and_nyt(nyt_id, dem_id):
    rows = []
    for f in sorted(glob.glob("../data/raw/nyt/2026*_results-senate.json")):
        try:
            race = next(r for r in json.load(open(f))["races"] if r["nyt_id"] == nyt_id)
        except Exception:
            continue
        st = next(u for u in race["reporting_units"] if u["level"] == "state")
        # NYT's own per-candidate win probability for the Democratic-side candidate. (margin_quantile is the margin
        # of NYT's ranking-1 candidate, not the Democrat's, so it is not used.)
        p = None
        if (race.get("model_settings") or {}).get("model_status") == "active":
            for c in st["candidates"]:
                if c["nyt_id"].split("-")[0] == dem_id:
                    p = (c.get("nyt_model_estimates") or {}).get("win_probability")
        cap = pd.Timestamp(os.path.basename(f)[:14], tz="UTC")
        end = (race.get("model_settings") or {}).get("end_time")
        rows.append({"t": cap, "ap_expected": st.get("total_expected_vote"), "nyt_p": p,
                     "t_model": min(cap, pd.Timestamp(end)) if end else cap,
                     "run": (st.get("nyt_model_estimates") or {}).get("source_run_id"),
                     "dem_first": None})
    return pd.DataFrame(rows).sort_values("t").reset_index(drop=True)


def kalshi(series, ticker, flip):
    ev = {m["t"]: m for e in XRc.events() for m in e["markets"]}
    close = pd.Timestamp(ev[ticker]["close"])
    s = XRc.price_series(XRc.candles(series, ticker, close), close)
    p = 1 - s.p if flip else s.p
    return p, close


def trades(ticker, a, b):
    path = f"kalshi/xclose/trades_{ticker}.json"
    if os.path.exists(path):
        return json.load(open(path))
    os.makedirs("kalshi/xclose", exist_ok=True)
    out, cur = [], ""
    while True:
        u = (f"https://api.elections.kalshi.com/trade-api/v2/markets/trades?ticker={ticker}&min_ts={int(a.timestamp())}"
             f"&max_ts={int(b.timestamp())}&limit=1000" + (f"&cursor={cur}" if cur else ""))
        d = XRc.get(u)
        out += d.get("trades", [])
        cur = d.get("cursor")
        if not cur:
            break
        time.sleep(0.15)
    json.dump(out, open(path, "w"))
    return out


# ---------------------------------------------------------------- run (models.run, generalised)
def run_race(R, delta, omega):
    key, title, civic, st, dem, rep, dl, rl, (series, ticker, flip), nyt_id = R
    cc = counts(civic, dem, rep)
    if cc.empty:
        raise SystemExit(f"{key}: no civicAPI snapshots cached (run pull_civicapi.py {civic})")
    b24, tot24, s20 = baselines(st)
    nyt = ap_and_nyt(nyt_id, dem.split()[-1].lower().replace("-", ""))
    if "Governor" in title:                    # AP total from the Senate race on the same ballot; NYT's model is for that race
        nyt["nyt_p"] = None
    k, close = kalshi(series, ticker, flip)
    ap = nyt.dropna(subset=["ap_expected"])
    fips = np.sort(cc.fips.unique())
    miss = [f for f in fips if f not in b24.index]
    if miss:
        print(f"  {key}: {len(miss)} civicAPI regions without a 2024 county baseline, dropped: {miss[:5]}")
        fips = np.array([f for f in fips if f in b24.index])
        cc = cc[cc.fips.isin(fips)]
    b24, tot24, s20 = b24.loc[fips], tot24.loc[fips], s20.reindex(fips).fillna(b24.loc[fips])
    end = NIGHT1
    snaps = {t: g.set_index("fips").reindex(fips).fillna({"pct": 0, "c": 0, "h": 0, "p": 0}) for t, g in cc[cc.t <= end].groupby("t")}
    st_ = sorted(snaps)
    # keep a snapshot only when some county's numbers changed
    keep, prev = [], None
    for t in st_:
        sig = snaps[t][["pct", "c", "h", "p"]].to_numpy()
        if prev is None or not np.array_equal(sig, prev):
            keep.append(t)
        prev = sig
    st_ = [t for t in keep if (snaps[t].c + snaps[t].h).sum() > 0]
    apchg = ap[ap.ap_expected.diff().fillna(1) != 0]
    events = [(t, "count") for t in st_] + [(t, "AP expected vote") for t in apchg.t if st_[0] < t <= end]
    rows = []
    for t, kind in sorted(events):
        g = snaps[max(x for x in st_ if x <= t)]
        n = (g.c + g.h + g.p).to_numpy(float)
        u = {"n": n, "m": (g.c - g.h).to_numpy(float), "p": g.pct.to_numpy(float) / 100, "b24": b24.to_numpy(),
             "s20": s20.to_numpy(), "tot24": tot24.to_numpy(float), "Tvec": None}
        if (u["p"] >= 1).sum() == 0 and u["p"].max() <= 0.99 and u["p"].min() > 0.5:
            u["Tvec"] = n / u["p"] - n
            u["p"] = np.ones_like(n)
        u["p"] = np.where(u["p"] >= 1, 1.0, u["p"])
        u["p"] = np.where(n > 0, u["p"], 0.0)          # guard: civicAPI shows some counties at 100% with no votes yet
        full = u["p"] >= 1
        r = (n * full).sum() / max((u["tot24"] * full).sum(), 1) if full.any() else 0.75
        u["E"] = np.where(full, n, np.where((u["p"] > 0) & (n > 0), n + (1 - u["p"]) * np.maximum(u["tot24"] * r, n), u["tot24"] * r))
        u["p"] = u["p"] * 100
        prior = ap[ap.t <= t]
        # no AP figure yet: anchor to the model's own expected total (no adjustment)
        apv = float(prior.ap_expected.iloc[-1]) if len(prior) else float(u["E"].sum())
        ctx = {"ap": apv, "delta": delta, "omega": omega}
        row = {"race": key, "t_utc": t, "t_et": t.tz_convert(ET).strftime("%Y-%m-%d %H:%M:%S"), "update": kind,
               "dem_minus_rep": int(u["m"].sum()), "counted": int(n.sum()), "ap_expected": apv if len(prior) else np.nan,
               "c": int(g.c.sum()), "h": int(g.h.sum()), "o": int(g.p.sum())}
        for lag in (0, 5, 10):
            tt = t + pd.Timedelta(minutes=lag)
            row[f"kalshi_{lag}"] = float(k.asof(tt)) if tt <= close and tt >= k.index[0] else np.nan
        idx_all = np.arange(len(n))
        res = {1: MD.m_simple(u, ctx), 2: MD.m_hier(u, ctx), 3: MD.m_conformal(u, ctx)}
        hyp = res[2][3]
        boots = {1: [], 2: [], 3: []}
        for _ in range(B):
            idx = rng.choice(idx_all, len(idx_all))
            boots[1].append(MD.P(*MD.m_simple(u, ctx, idx)[:2]))
            boots[2].append(MD.P(*MD.m_hier(u, ctx, idx, hyp)[:2]))
            b3 = MD.m_conformal(u, ctx, idx)
            boots[3].append(MD.P(*b3[:2]) if np.isfinite(b3[0]) else np.nan)
        for j in (1, 2, 3):
            M, S = res[j][0], res[j][1]
            row[f"p{j}"] = MD.P(M, S) if np.isfinite(M) else np.nan
            bb = np.array(boots[j], float)
            bb = bb[np.isfinite(bb)]
            ok = len(bb) > B / 2
            row[f"p{j}_lo"], row[f"p{j}_hi"] = (np.quantile(bb, .05), np.quantile(bb, .95)) if ok else (np.nan, np.nan)
            row[f"p{j}_q25"], row[f"p{j}_q75"] = (np.quantile(bb, .25), np.quantile(bb, .75)) if ok else (np.nan, np.nan)
            row[f"margin{j}"], row[f"sd{j}"] = M, S
        rows.append(row)
    out = pd.DataFrame(rows)
    final = cc[cc.t == cc.t.max()]
    fm = (final.c.sum() - final.h.sum()) / (final.c + final.h + final.p).sum()
    tr = trades(ticker, pd.Timestamp("2026-11-03 22:00", tz="UTC"), close)
    vol = sum(float(x.get("count_fp") or x.get("count") or 0) for x in tr)
    cn = cc[cc.t <= end].assign(n=cc.c + cc.h + cc.p)
    events = TK.count_events(cn) + [(t, "ap") for t in apchg.t if t <= end]
    runs = nyt[nyt.nyt_p.notna()].drop_duplicates("run")
    events += [(t, "nyt") for t in runs.t_model]
    if "Senate" in title:
        call = XRc.nyt_meta()[1].get((st, "S"))
        if call is not None:
            events.append((call, "call"))
    meta = {"events": sorted(events),
            "race": key, "title": title, "state": st, "dem": dl, "rep": rl, "dem_won": fm > 0, "final_margin_pct": 100 * fm,
            "kalshi_close": close, "kalshi": k, "nyt": nyt, "cc": cc, "night_trades": len(tr), "night_contracts": vol,
            "counties": len(fips), "civic": civic, "ticker": ticker}
    return out, meta


# ---------------------------------------------------------------- summary
def t_sure(t, p, won, until, thr=0.95):
    """First time P(winner) reaches thr and stays there through `until` (NaT if never)."""
    pw = p if won else 1 - p
    ok = pd.Series(pw.to_numpy() >= thr, index=t)
    ok = ok[ok.index <= until]
    if not len(ok) or not ok.iloc[-1]:
        return pd.NaT
    bad = ok[~ok]
    later = ok[ok.index > bad.index[-1]] if len(bad) else ok
    return later.index[0]


def summarize(out, meta):
    won, close = meta["dem_won"], meta["kalshi_close"]
    x = out[out.t_utc <= close]
    y = float(won)
    lg = lambda v: np.log(np.clip(v, .01, .99) / (1 - np.clip(v, .01, .99)))
    rec = {"race": meta["race"], "title": meta["title"], "winner": meta["dem"] if won else meta["rep"],
           "final_margin_dem_pct": round(meta["final_margin_pct"], 2), "counties": meta["counties"],
           "count_updates_before_close": int((x["update"] == "count").sum()), "kalshi_close_et": close.tz_convert(ET).strftime("%-I:%M %p %b %-d"),
           "night_trades": meta["night_trades"], "night_contracts": round(meta["night_contracts"]),
           "kalshi_p_winner_first_update": (x.kalshi_0.iloc[0] if won else 1 - x.kalshi_0.iloc[0]) if len(x) else np.nan}
    k = meta["kalshi"]
    kt = t_sure(k.index, k, won, close)
    rec["kalshi_t95_et"] = kt.tz_convert(ET).strftime("%-I:%M %p") if pd.notna(kt) else ""
    for j in (1, 2, 3):
        z = x[x[f"p{j}"].notna() & x.kalshi_5.notna()]
        rec[f"m{j}_mean_abs_gap_pts"] = round(100 * (z.kalshi_5 - z[f"p{j}"]).abs().mean(), 1) if len(z) else np.nan
        rec[f"m{j}_logit_slope"] = round(np.polyfit(lg(z[f"p{j}"]), lg(z.kalshi_5), 1)[0], 2) if len(z) > 2 and z[f"p{j}"].std() > 0 else np.nan
        rec[f"m{j}_brier"] = round(((z[f"p{j}"] - y) ** 2).mean(), 3) if len(z) else np.nan
        mt = t_sure(out.t_utc, out[f"p{j}"].fillna(0.5), won, NIGHT1)
        rec[f"m{j}_t95_minus_kalshi_min"] = round((mt - kt).total_seconds() / 60) if pd.notna(mt) and pd.notna(kt) else np.nan
        zz = x[x[f"p{j}"].notna()]
        rec[f"m{j}_max_p_loser"] = round(float((zz[f"p{j}"] if not won else 1 - zz[f"p{j}"]).max()), 3) if len(zz) else np.nan
        rec[f"m{j}_wrong_side_when_kalshi_ge80"] = int((((z.kalshi_5 >= .8) & (z[f"p{j}"] < .5)) | ((z.kalshi_5 <= .2) & (z[f"p{j}"] > .5))).sum())
    z = x[x.kalshi_5.notna()]
    rec["kalshi_max_p_loser"] = round(float((1 - k if won else k)[(k.index >= x.t_utc.iloc[0]) & (k.index <= close)].max()), 3) if len(x) else np.nan
    rec["kalshi_brier"] = round(((z.kalshi_5 - y) ** 2).mean(), 3) if len(z) else np.nan
    return rec


# ---------------------------------------------------------------- per-race plot (models.panel / models.draw style)
MCOL, NYTC = MD.MCOL, MD.NYTC
NAMES = MD.NAMES
DCOL, RCOL, OCOL = D.COLOM, D.HYDE, D.PINK


def panel(ax, out, meta, x0, x1, tick, show_y):
    ax.set_facecolor(D.SURF)
    st = out[out["update"] == "count"].drop_duplicates("t_utc")[["t_utc", "c", "h", "o"]].rename(columns={"t_utc": "t"})
    st = st[st.t <= x1]
    start, end = st.t.clip(lower=x0), st.t.shift(-1).fillna(x1).clip(upper=x1)
    keep = end > x0
    st, start, end = st[keep], start[keep], end[keep]
    tot = (st.c + st.h + st.o).replace(0, np.nan)
    xs, w = mdates.date2num(start), mdates.date2num(end) - mdates.date2num(start)
    pc, ph, po = 100 * st.c / tot, 100 * st.h / tot, 100 * st.o / tot
    kw = dict(align="edge", linewidth=0, alpha=0.26)
    ax.bar(xs, pc, w, color=DCOL, **kw)
    ax.bar(xs, ph, w, bottom=pc, color=RCOL, **kw)
    ax.bar(xs, po, w, bottom=pc + ph, color=OCOL, **kw)
    ax.axhline(50, color=D.INK2, lw=0.6, ls=":", zorder=1)
    close = meta["kalshi_close"]
    if x0 <= close <= x1:
        ax.axvline(close, color=D.INK, lw=0.8, ls=(0, (4, 3)), zorder=2)
        ax.text(close, 99, "Kalshi market closes ", rotation=90, ha="right", va="top", fontsize=8, color=D.INK, zorder=9,
                bbox=dict(boxstyle="square,pad=0.15", fc=D.SURF, ec="none", alpha=0.85))
    o = out[(out.t_utc >= x0) & (out.t_utc <= x1)]
    k = meta["kalshi"]
    kk = k[(k.index >= x0 - pd.Timedelta(minutes=1)) & (k.index <= min(x1, close))]
    ax.step(kk.index, kk * 100, where="post", color=D.KAL, lw=2.2, zorder=5,
            path_effects=[pe.Stroke(linewidth=4.4, foreground=D.SURF), pe.Normal()])
    span = (x1 - x0).total_seconds()
    for j in (1, 2, 3):
        x = out[out[f"p{j}"].notna()]
        before, inside = x[x.t_utc < x0].tail(1), x[(x.t_utc >= x0) & (x.t_utc <= x1)]
        if not len(before) and not len(inside):
            continue
        tt = inside.t_utc + pd.Timedelta(seconds=(j - 2) * span / 1400)
        lx = ([x0] if len(before) else []) + list(tt) + [x1]

        def ext(col):
            last = inside[col].iloc[-1] if len(inside) else before[col].iloc[-1]
            return np.array(([before[col].iloc[-1]] if len(before) else []) + list(inside[col]) + [last], float) * 100
        ly = ext(f"p{j}")
        lo, hi = (ext(f"p{j}_q25"), ext(f"p{j}_q75")) if j == 3 else (ext(f"p{j}_lo"), ext(f"p{j}_hi"))
        ok = np.isfinite(lo) & np.isfinite(hi)
        ax.fill_between(mdates.date2num(pd.DatetimeIndex(lx)), lo, hi, where=ok, color=MCOL[j], alpha=0.18, lw=0, zorder=3)
        ax.plot(lx, ly, color=MCOL[j], lw=1.4, zorder=5, path_effects=[pe.Stroke(linewidth=3, foreground=D.SURF, alpha=0.7), pe.Normal()])
        ax.plot(tt, 100 * inside[f"p{j}"], "o", ms=2.4, color=MCOL[j], zorder=5)
    n_ = meta["nyt"]
    n_ = n_[n_.nyt_p.notna()].drop_duplicates("run")
    n_ = n_[(n_.t_model >= x0) & (n_.t_model <= x1)]
    ax.scatter(n_.t_model, 100 * n_.nyt_p, marker="*", s=190, color=NYTC, edgecolor=D.INK, lw=0.8, zorder=8)
    ax.set_ylim(0, 100); ax.set_yticks(range(0, 101, 25))
    if show_y:
        ax.set_ylabel("percent")
    else:
        ax.tick_params(labelleft=False)
    ax.set_xlim(x0, x1)
    ax.xaxis.set_major_locator(tick)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%-I:%M %p\n%b %-d", tz=ET))


def windows(out, meta):
    first = out[out["update"] == "count"].t_utc.iloc[0]
    x0 = first.floor("15min") - pd.Timedelta(minutes=15)
    x1 = max(meta["kalshi_close"] + pd.Timedelta(minutes=30), x0 + pd.Timedelta(hours=2.5))
    x1 = min(x1.ceil("30min"), x0 + pd.Timedelta(hours=10))
    return (x0, x1), (x1, NIGHT1)


def draw_race(out, meta, path):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": D.INK2, "axes.labelcolor": D.INK2,
                         "xtick.color": D.INK2, "ytick.color": D.INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 8.6), gridspec_kw={"width_ratios": [1.7, 1], "wspace": 0.03})
    fig.patch.set_facecolor(D.SURF)
    Z, Rr = windows(out, meta)
    hrs = (Z[1] - Z[0]).total_seconds() / 3600
    panel(a1, out, meta, *Z, mdates.MinuteLocator(byminute=[0, 30], tz=ET) if hrs <= 4.5 else mdates.HourLocator(tz=ET), True)
    panel(a2, out, meta, *Rr, mdates.HourLocator(byhour=range(0, 24, 3), tz=ET), False)
    fmt = mdates.DateFormatter("%-I:%M %p\n%b %-d", tz=ET)
    rows = TK.rows_in(meta["events"], Z[0], Rr[1])
    s1 = TK.strip(a1, meta["events"], *Z, mdates.MinuteLocator(byminute=[0, 30], tz=ET) if hrs <= 4.5 else mdates.HourLocator(tz=ET), fmt, rows=rows)
    TK.strip(a2, meta["events"], *Rr, mdates.HourLocator(byhour=range(0, 24, 3), tz=ET), fmt, label_rows=False, rows=rows)
    s1.set_xticks([v for v in s1.get_xticks() if v < mdates.date2num(Z[1]) - 1e-6])   # the right panel labels the seam
    f = lambda t: t.tz_convert(ET).strftime("%-I:%M%p").lower()
    nz = int(((out.t_utc >= Z[0]) & (out.t_utc <= Z[1]) & (out["update"] == "count")).sum())
    a1.set_title(f"{f(Z[0])} - {f(Z[1])} ET: {nz} count updates, Kalshi trading", loc="left", fontsize=10, color=D.INK2)
    a2.set_title(f"{f(Rr[0])} - 6pm ET Nov 4", loc="left", fontsize=10, color=D.INK2)
    won = meta["dem"] if meta["dem_won"] else meta["rep"]
    fig.suptitle(f"{meta['title']} 2026, election night: public models vs Kalshi, at each count update "
                 f"(winner: {won}, by {abs(meta['final_margin_pct']):.1f} pts)", x=0.01, ha="left", fontsize=13, color=D.INK)
    dname = meta["dem"].split(" (")[0]
    handles = [Line2D([], [], color=D.KAL, lw=2.2, label=f"Kalshi: chance {dname} wins ({meta['ticker']}" + (", 1 - P(R)" if meta["race"] == "NE-S" else "") + ")")]
    handles += [Line2D([], [], color=MCOL[j], lw=1.4, marker="o", ms=3, label=NAMES[j] + ("*" if j == 3 else "") + f": P({dname} wins)") for j in (1, 2, 3)]
    handles.append(Line2D([], [], ls="", marker="*", ms=13, mfc=NYTC, mec=D.INK, label="NYT live model, as published (only where a capture exists)"))
    handles += [Patch(color=D.INK2, alpha=0.22, label="band: 90% range when counties are resampled"),
                Patch(color=MCOL[3], alpha=0.22, label="*conformal band: 50% range, not 90%"),
                Patch(color=DCOL, alpha=0.26, label=f"{meta['dem']} % of votes counted"),
                Patch(color=RCOL, alpha=0.26, label=f"{meta['rep']} %"), Patch(color=OCOL, alpha=0.26, label="others %")]
    handles += TK.legend_handles(rows)
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.045), ncol=3, fontsize=8.2, frameon=False)
    fig.text(0.01, 0.028, "Same three models and settings as plots/ms_models_vs_kalshi.png. Differences: 2020 regressor = 2020 presidential "
             "county result; late-ballot lean and partial-count noise pooled from 10 states' 2020 counts; AP expected vote used only "
             "from the first NYT capture (10:50pm ET) on.", fontsize=7.5, color=D.INK2)
    fig.text(0.01, 0.008, f"Models use only what was public at each update: civicAPI county counts (race {meta['civic']}), 2024 and 2020 "
             "presidential county results, AP's expected vote. Lines join the updates linearly. Kalshi: 1-min mid, to market close. Times ET.",
             fontsize=7.5, color=D.INK2)
    fig.subplots_adjust(left=0.055, right=0.975, top=0.9, bottom=0.27)
    fig.savefig(path, dpi=150, facecolor=D.SURF)
    plt.close(fig)
    print("saved", path)


# ---------------------------------------------------------------- overview
def ms_reference():
    import ms_ticker as MT
    o = pd.read_csv("../data/ms_models_by_update.csv", parse_dates=["t_utc"])
    o = o[o.t_utc <= D.NIGHT1]
    return o, {"events": MT.events(),"race": "MS-S", "title": "Mississippi Senate (reference)", "dem": "Colom (D)", "rep": "Hyde-Smith (R)", "dem_won": True,
               "final_margin_pct": 0.78, "kalshi_close": D.KALSHI_CLOSE}


def draw_overview(results, S, path):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.edgecolor": D.INK2, "axes.labelcolor": D.INK2,
                         "xtick.color": D.INK2, "ytick.color": D.INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig, axs = plt.subplots(3, 4, figsize=(19, 15))
    fig.patch.set_facecolor(D.SURF)
    items = [ms_reference()] + results
    for a, (out, meta) in zip(axs.flat, items):
        a.set_facecolor(D.SURF)
        a.grid(color="#e4e3df", lw=0.7)
        won = meta["dem_won"]
        w = lambda p: 100 * (p if won else 1 - p)
        x0 = out.t_utc.iloc[0] - pd.Timedelta(minutes=10)
        x1 = min(NIGHT1, max(meta["kalshi_close"] + pd.Timedelta(minutes=45), x0 + pd.Timedelta(hours=3)))
        o = out[(out.t_utc <= x1)]
        if "kalshi" in meta:
            k = meta["kalshi"]
            k = k[(k.index >= x0) & (k.index <= min(x1, meta["kalshi_close"]))]
            a.step(k.index, w(k), where="post", color=D.KAL, lw=2.2, zorder=5)
        else:
            a.step(o.t_utc, w(o.kalshi_0), where="post", color=D.KAL, lw=2.2, zorder=5)
        for j in (1, 2, 3):
            z = o[o[f"p{j}"].notna()]
            a.plot(z.t_utc, w(z[f"p{j}"]), color=MCOL[j], lw=1.1, zorder=4, marker="o", ms=1.6)
        a.axhline(50, color=D.INK2, lw=0.6, ls=":")
        a.axhline(95, color=D.INK2, lw=0.5, ls="--")
        if meta["kalshi_close"] <= x1:
            a.axvline(meta["kalshi_close"], color=D.INK, lw=0.7, ls=(0, (4, 3)))
        a.set_ylim(0, 100)
        a.set_xlim(x0, x1)
        hrs = (x1 - x0).total_seconds() / 3600
        TK.strip(a, meta["events"], x0, x1, mdates.HourLocator(interval=1 if hrs <= 6 else 3, tz=ET),
                 mdates.DateFormatter("%-I%p", tz=ET), size="27%", label_rows=a in axs[:, 0], fontsize=6.3, rows=TK.ROWS, scale=0.7)
        wn = meta["dem"] if won else meta["rep"]
        a.set_title(f"{meta['title']}\nwinner {wn}, margin {abs(meta['final_margin_pct']):.1f} pts", loc="left", fontsize=9.5, color=D.INK)
        a.set_ylabel("P(eventual winner), %", fontsize=8)
    # summary panel: time each model reached 95% for the winner (to stay) vs Kalshi
    a = axs.flat[-1]
    a.set_facecolor(D.SURF)
    a.grid(color="#e4e3df", lw=0.7)
    y = np.arange(len(S))
    for j, off in zip((1, 2, 3), (-0.25, 0, 0.25)):
        v = S[f"m{j}_t95_minus_kalshi_min"].clip(-240, 600)
        a.barh(y + off, v, 0.24, color=MCOL[j], label=NAMES[j])
    a.axvline(0, color=D.INK, lw=0.8)
    a.set_yticks(y, S.race, fontsize=8)
    a.invert_yaxis()
    a.set_xlabel("minutes from Kalshi's 95% (to stay) to the model's\n(> 0: model later; clipped at -240/+600)", fontsize=8)
    a.set_title("Who was sure first? Model 95% time minus Kalshi's", loc="left", fontsize=9.5)
    a.legend(fontsize=7, frameon=False, loc="lower right")
    handles = [Line2D([], [], color=D.KAL, lw=2.2, label="Kalshi")] + [Line2D([], [], color=MCOL[j], lw=1.2, label=NAMES[j]) for j in (1, 2, 3)]
    handles += [Line2D([], [], color=D.INK, lw=0.7, ls=(0, (4, 3)), label="Kalshi market closes")]
    handles += TK.legend_handles()
    fig.legend(handles=handles, loc="lower center", ncol=5, fontsize=8.5, frameon=False, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle("Public models vs Kalshi on the 10 closest contested 2026 Senate/governor races with Kalshi markets "
                 "(+ Mississippi reference): P(eventual winner) at each count update, times ET", x=0.01, ha="left", fontsize=13)
    fig.subplots_adjust(left=0.045, right=0.99, top=0.92, bottom=0.085, hspace=0.6, wspace=0.24)
    fig.savefig(path, dpi=130, facecolor=D.SURF)
    plt.close(fig)
    print("saved", path)


def main():
    want = sys.argv[1:] or [r[0] for r in RACES]
    delta, omega = pooled_2020()
    results, summ = [], []
    allout = []
    for R in RACES:
        if R[0] not in want:
            continue
        t0 = time.time()
        out, meta = run_race(R, delta, omega)
        print(f"{R[0]}: {len(out)} updates, {meta['counties']} counties, {time.time() - t0:.0f}s")
        draw_race(out, meta, f"probe2/plots/xclose_{R[0]}_models_vs_kalshi.png")
        results.append((out, meta))
        summ.append(summarize(out, meta))
        allout.append(out)
    S = pd.DataFrame(summ)
    pd.set_option("display.width", 250)
    print(S.to_string(index=False))
    if set(want) == {r[0] for r in RACES}:
        pd.concat(allout).round(4).to_csv("probe2/xclose_by_update.csv", index=False)
        S.to_csv("probe2/xclose_summary.csv", index=False)
        draw_overview(results, S, "probe2/plots/models_vs_kalshi_all_races.png")


if __name__ == "__main__":
    main()
