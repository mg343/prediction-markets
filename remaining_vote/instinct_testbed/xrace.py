# Step: Round 10 (Phase 2): early resolution and favourite underpricing across 67 races. Status: current, in report.  Index: SCRIPTS.md
"""Across all 68 Kalshi 2026 Senate + governor markets: do election markets resolve before the official call, and is
their election-night certainty reliable?

Hypotheses (about prediction markets in general, not Mississippi):
  H1 early resolution: the market reaches near-certainty on the eventual winner well before AP calls the race.
  H2 reliable certainty: when the market says >= 95% on election night, the favourite wins >= 95% of the time
     (no favourite-longshot bias / overconfidence at the top end).
  H3 depth: deeper markets (more election-night volume) reach certainty earlier, for races equally close beforehand.

Data (public, no keys):
  - Kalshi: every 2026 event in the SENATE{ST}, GOVPARTY{ST} series (68 races, all settled), 1-min candles for each
    winning market from Nov 3 12:00 UTC to close. Price = mid of best bid/ask (last trade if the book is one-sided).
  - Call time: AP's call (NYT results JSON, outcome.winner_accepted_at) for Senate races; for governor races Kalshi's
    close time, which tracks AP's call (checked on the Senate races: see output).
  - Poll closing: NYT's pollClosingTimes (last poll close in the state).
Raw pulls are cached in kalshi/xrace/ (gitignored). NYT JSON is read from ../data/raw/nyt/ (read only, local).

Outputs: probe2/xrace_races.csv (one row per race), probe2/xrace_calibration.csv, probe2/plots/xrace.png
Usage: .venv/bin/python xrace.py
"""
import glob
import json
import os
import re
import time
import urllib.request

import numpy as np
import pandas as pd

B = "https://api.elections.kalshi.com/trade-api/v2"
UA = {"User-Agent": "remaining-vote-research"}
CACHE = "kalshi/xrace"
START = pd.Timestamp("2026-11-03 12:00", tz="UTC")
ET = "America/New_York"
rng = np.random.default_rng(11)
STATE_FIX = {"SENATELA-26": "KY"}      # Kalshi's SENATELA-26 event is the Kentucky race ("Kentucky Senate winner?", Barr v Booker)


def get(u):
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception:
            time.sleep(2 * (i + 1))
    raise RuntimeError(u)


def events():
    path = os.path.join(CACHE, "events26.json")
    if os.path.exists(path):
        return json.load(open(path))
    os.makedirs(CACHE, exist_ok=True)
    names = [x["ticker"] for x in get(B + "/series?category=Elections")["series"]
             if re.fullmatch(r"(SENATE[A-Z]{2,3}|GOVPARTY[A-Z]{2})", x["ticker"])]
    out = []
    for s in sorted(names):
        for ev in get(B + f"/events?series_ticker={s}&with_nested_markets=true").get("events", []):
            if ev["event_ticker"].endswith("26"):
                out.append({"series": s, "event": ev["event_ticker"], "title": ev.get("title"),
                            "markets": [{"t": m["ticker"], "sub": m.get("yes_sub_title"), "result": m.get("result"),
                                         "close": m.get("close_time")} for m in ev.get("markets", [])]})
        time.sleep(0.15)
    json.dump(out, open(path, "w"))
    return out


def candles(series, ticker, end):
    path = os.path.join(CACHE, f"{ticker}.json")
    if os.path.exists(path):
        return json.load(open(path))
    out, a = [], int(START.timestamp())
    e = int(end.timestamp()) + 120
    while a < e:
        b = min(e, a + 4000 * 60)
        out += get(B + f"/series/{series}/markets/{ticker}/candlesticks?start_ts={a}&end_ts={b}&period_interval=1"
                   ).get("candlesticks", [])
        a = b
        time.sleep(0.15)
    json.dump(out, open(path, "w"))
    return out


def price_series(cs, close):
    rows = []
    for x in cs:
        t = pd.to_datetime(x["end_period_ts"], unit="s", utc=True)
        if t > close:
            continue
        bid, ask = x["yes_bid"].get("close_dollars"), x["yes_ask"].get("close_dollars")
        bid, ask = (float(bid) if bid else np.nan), (float(ask) if ask else np.nan)
        last = x["price"].get("close_dollars")
        mid = (bid + ask) / 2 if (bid > 0 and ask < 1 and np.isfinite(bid) and np.isfinite(ask)) else (float(last) if last else np.nan)
        rows.append({"t": t, "p": mid, "vol": float(x.get("volume_fp") or 0)})
    s = pd.DataFrame(rows).drop_duplicates("t").set_index("t").sort_index()
    s["p"] = s.p.ffill()
    return s


def nyt_meta():
    f = sorted(glob.glob("../data/raw/nyt/2026*results-senate.json"))
    if not f:
        raise SystemExit("needs a cached NYT results-senate.json in ../data/raw/nyt/ (run ../data.py)")
    d = json.load(open(f[-1]))
    polls = {x["reporting_unit"]["state_postal"]: pd.Timestamp(x["poll_closing_time"]) for x in d["pollClosingTimes"]}
    for st, t in polls.items():                      # NYT lists AK as Nov 3 05:00 UTC: a day early (should be Nov 4)
        if t < START:
            print(f"  NYT poll close for {st} ({t}) is before election day; moved forward 24 h")
            polls[st] = t + pd.Timedelta(days=1)
    calls = {}
    for r in d["races"]:
        st = r["nyt_id"].split("-")[0]
        w = (r.get("outcome") or {}).get("winner_accepted_at") or []
        if w:
            calls[(st, r["nyt_id"].split("-")[2])] = pd.Timestamp(w[0])     # ("MS","S") ; special elections share "S"
    return polls, calls


def main():
    ev = events()
    polls, calls = nyt_meta()
    races = []
    for e in ev:
        win = [m for m in e["markets"] if m["result"] == "yes"]
        if len(win) != 1:
            continue
        w = win[0]
        st = re.sub(r"^(SENATE|GOVPARTY)", "", e["series"])[:2]
        st = STATE_FIX.get(e["event"], st)
        kind = "Senate" if e["series"].startswith("SENATE") else "Governor"
        close = pd.Timestamp(w["close"])
        s = price_series(candles(e["series"], w["t"], close), close)
        if s.empty or st not in polls:
            continue
        pc = polls[st]
        ap = calls.get((st, "S")) if kind == "Senate" and e["series"] != "SENATEFLS" and e["series"] != "SENATEOHS" else None
        call = ap if ap is not None else close
        night = s[(s.index >= pc) & (s.index <= call)]
        pre = s[s.index <= pc]
        p_pc = float(pre.p.iloc[-1]) if len(pre) else np.nan

        def t_hold(th):
            """First time after which the winner's price stays >= th until the call."""
            x = s[s.index <= call].p
            bad = x[x < th]
            if bad.empty:
                return x.index[0]
            nxt = x[x.index > bad.index[-1]]
            return nxt.index[0] if len(nxt) else call
        t95, t99 = t_hold(0.95), t_hold(0.99)
        races.append({"race": e["event"], "kind": kind, "state": st, "winner": w["sub"], "poll_close": pc,
                      "call": call, "call_source": "AP (NYT)" if ap is not None else "Kalshi close",
                      "kalshi_close": close, "close_minus_ap_min": (close - ap).total_seconds() / 60 if ap is not None else np.nan,
                      "p_winner_pre": float(s[s.index <= START + pd.Timedelta(hours=1)].p.iloc[-1]) if len(s) else np.nan,
                      "p_winner_poll_close": p_pc, "t95": t95, "t99": t99,
                      "lead95_min": (call - t95).total_seconds() / 60, "lead99_min": (call - t99).total_seconds() / 60,
                      "call_after_polls_min": (call - pc).total_seconds() / 60,
                      "certain95_at_poll_close": bool(t95 <= pc),
                      "min_winner_p_after_polls": float(night.p.min()) if len(night) else np.nan,
                      "vol_night": float(s[(s.index >= pc - pd.Timedelta(hours=1)) & (s.index <= call)].vol.sum()),
                      "vol_day": float(s.vol.sum())})
        races[-1]["_series"] = s
    R = pd.DataFrame(races)
    print(f"{len(R)} races ({(R.kind == 'Senate').sum()} Senate, {(R.kind == 'Governor').sum()} governor)")
    chk = R.close_minus_ap_min.dropna()
    print(f"Kalshi close vs AP call (Senate, n={len(chk)}): median {chk.median():+.1f} min, IQR {chk.quantile(.25):+.1f}..{chk.quantile(.75):+.1f}")

    # ---- H2: calibration of the favourite's price, pooled every 5 min from 1 h before polls close to the call
    obs = []
    for _, r in R.iterrows():
        s = r["_series"]
        g = pd.date_range(r.poll_close - pd.Timedelta(hours=1), r.call - pd.Timedelta(minutes=1), freq="5min")
        if len(g) == 0:
            continue
        p = s.p.reindex(s.index.union(g)).sort_index().ffill().reindex(g).to_numpy()
        fav = np.maximum(p, 1 - p)
        won = (p >= 0.5).astype(float)                                    # the favourite is the winner iff p >= 0.5
        for f, y in zip(fav, won):
            if np.isfinite(f):
                obs.append({"race": r.race, "fav": f, "won": y, "w": 1 / len(g)})
    O = pd.DataFrame(obs)
    bins = [0.5, 0.7, 0.8, 0.9, 0.95, 0.99, 1.0001]
    O["bin"] = pd.cut(O.fav, bins, right=False)
    cal = []
    for b, x in O.groupby("bin", observed=True):
        races_in = x.race.unique()
        wsum = x.w.sum()
        cal.append({"bin": str(b), "observations": len(x), "races": len(races_in),
                    "implied": round(float((x.fav * x.w).sum() / wsum), 4), "realized": round(float((x.won * x.w).sum() / wsum), 4),
                    "races_with_upset_in_bin": int(x[x.won == 0].race.nunique())})
    # race-cluster bootstrap of realized frequency per bin
    by_race = {r_: x for r_, x in O.groupby("race")}
    rr = list(by_race)
    bres = {c["bin"]: [] for c in cal}
    for _ in range(1000):
        pick = rng.choice(rr, len(rr))
        X = pd.concat([by_race[r_] for r_ in pick])
        for b, x in X.groupby("bin", observed=True):
            bres[str(b)].append((x.won * x.w).sum() / x.w.sum())
    for c in cal:
        v = np.array(bres[c["bin"]])
        c["realized_lo90"], c["realized_hi90"] = round(float(np.quantile(v, .05)), 3), round(float(np.quantile(v, .95)), 3)
    C = pd.DataFrame(cal)
    C.to_csv("probe2/xrace_calibration.csv", index=False)

    # ---- H2, race level (one observation per race per checkpoint; robust to within-race correlation):
    # expected number of upsets implied by the prices (sum of 1 - favourite price) vs the upsets that happened.
    cps = {"8am ET election day": None, "poll close": 0, "+1 h": 1, "+2 h": 2, "+3 h": 3}
    up = []
    for name, h in cps.items():
        fav, lost, races_ = [], [], []
        for _, r in R.iterrows():
            t = pd.Timestamp("2026-11-03 13:00", tz="UTC") if h is None else r.poll_close + pd.Timedelta(hours=h)
            if t >= r.call:
                continue                                                  # already called: no uncertainty left to price
            x = r["_series"].p
            x = x[x.index <= t]
            if x.empty or not np.isfinite(x.iloc[-1]):
                continue
            p = float(x.iloc[-1])
            fav.append(max(p, 1 - p)); lost.append(p < 0.5); races_.append(r.race)
        fav = np.array(fav)
        sims = (rng.random((100000, len(fav))) > fav).sum(1)            # upsets if prices were exactly right
        k = int(np.sum(lost))
        up.append({"checkpoint": name, "races_uncalled": len(fav), "expected_upsets": round(float((1 - fav).sum()), 2),
                   "actual_upsets": k, "upset_races": ", ".join(np.array(races_)[np.array(lost, bool)]),
                   "p_at_most_actual": round(float((sims <= k).mean()), 4),
                   "races_fav_below_90": int((fav < 0.9).sum())})
    U = pd.DataFrame(up)
    U.to_csv("probe2/xrace_upsets.csv", index=False)

    # ---- H3: depth vs speed. Hours from poll close to lasting >= 95%, vs night volume, for races not settled at close
    open_ = R[~R.certain95_at_poll_close].copy()
    open_["hrs_to_95"] = (open_.t95 - open_.poll_close).dt.total_seconds() / 3600
    open_["closeness"] = 1 - 2 * (open_.p_winner_poll_close - 0.5).abs()           # 1 = coin flip at poll close
    miss = open_[open_[["vol_night", "hrs_to_95", "closeness"]].isna().any(axis=1)]
    if len(miss):
        print("  depth test: dropped (missing price at poll close or volume):", ", ".join(miss.race))
    open_ = open_.dropna(subset=["vol_night", "hrs_to_95", "closeness"])
    from scipy.stats import spearmanr
    rho, pv = spearmanr(np.log1p(open_.vol_night), open_.hrs_to_95)
    Xd = np.column_stack([np.ones(len(open_)), np.log1p(open_.vol_night), open_.closeness])
    yd = np.log1p(open_.hrs_to_95.clip(lower=0))
    coef = np.linalg.lstsq(Xd, yd, rcond=None)[0]
    bc = []
    for _ in range(2000):
        i = rng.integers(0, len(open_), len(open_))
        bc.append(np.linalg.lstsq(Xd[i], yd.to_numpy()[i], rcond=None)[0][1])
    out = R.drop(columns=["_series"])
    out.to_csv("probe2/xrace_races.csv", index=False)

    # ---- report
    pd.set_option("display.width", 230)
    print("\nH1 early resolution (lead = call time - time the winner's price last rose to stay >= 95%):")
    print(f"  races already >= 95% at poll close: {R.certain95_at_poll_close.sum()}/{len(R)}")
    l = R[~R.certain95_at_poll_close]
    print(f"  of the {len(l)} still open at poll close: market reached lasting 95% a median {l.lead95_min.median():.0f} min before the call "
          f"(IQR {l.lead95_min.quantile(.25):.0f}..{l.lead95_min.quantile(.75):.0f}); lasting 99%: median {l.lead99_min.median():.0f} min before")
    print(f"  calls came a median {l.call_after_polls_min.median():.0f} min after poll close for these races")
    print("  share of the poll-close-to-call wait that the market had already resolved (95%): "
          f"median {(l.lead95_min / l.call_after_polls_min).median():.0%}")
    print(out[~out.certain95_at_poll_close].sort_values("lead95_min")[[
        "race", "p_winner_poll_close", "call_after_polls_min", "lead95_min", "lead99_min", "min_winner_p_after_polls", "vol_night", "call_source"]]
          .round(2).to_string(index=False))
    print("\nH2 calibration of the favourite's price (every 5 min, 1 h before polls close -> call; each race weighted equally):")
    print(C.to_string(index=False))
    print("\nH2 race level: upsets the prices implied vs upsets that happened (p = chance of so few if prices were right):")
    print(U.to_string(index=False))
    print(f"  races where the eventual winner traded below 20% after polls closed: "
          f"{(R.min_winner_p_after_polls < 0.2).sum()} ({', '.join(R[R.min_winner_p_after_polls < 0.2].race)})")
    print(f"\nH3 depth: {len(open_)} races open at poll close. Spearman(log night volume, hours to lasting 95%) = {rho:+.2f} (p={pv:.2f}); "
          f"OLS log(1+hrs) on log volume {coef[1]:+.3f} (90% {np.quantile(bc, .05):+.3f}..{np.quantile(bc, .95):+.3f}), closeness {coef[2]:+.3f}")
    plot(R, C, open_, U)


def plot(R, C, open_, U):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, INK2, GRID, SURF, BLUE, ORNG, KAL = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb", "#2a78d6", "#d9480f", "#16a34a"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig = plt.figure(figsize=(16, 9.4))
    fig.patch.set_facecolor(SURF)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.25, 1], hspace=0.45, wspace=0.3)
    a1 = fig.add_subplot(gs[0, :])
    a2, a3, a4 = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1]), fig.add_subplot(gs[1, 2])
    for a in (a1, a2, a3, a4):
        a.set_facecolor(SURF); a.grid(color=GRID, lw=0.8)
    # 1. every race's winner price, hours from poll close; dot at the call
    for _, r in R.iterrows():
        s = r["_series"]
        x = s[(s.index >= r.poll_close - pd.Timedelta(hours=2)) & (s.index <= r.call)]
        h = (x.index - r.poll_close).total_seconds() / 3600
        col = ORNG if r.race == "SENATEMS-26" else (BLUE if not r.certain95_at_poll_close else "#b9b8b3")
        a1.plot(h, 100 * x.p, color=col, lw=1.6 if r.race == "SENATEMS-26" else 0.9, alpha=1 if col != "#b9b8b3" else 0.6,
                zorder=3 if col != "#b9b8b3" else 2)
        ch = (r.call - r.poll_close).total_seconds() / 3600
        a1.plot(ch, 100 * x.p.iloc[-1] if len(x) else np.nan, "o", ms=3.5, color=col, zorder=4)
    a1.set_xscale("symlog", linthresh=1)
    a1.set_xlim(-2, 200)
    a1.set_xticks([-2, -1, 0, 1, 2, 5, 10, 24, 48, 100, 200], ["-2", "-1", "polls\nclose", "+1", "+2", "+5", "+10", "+24", "+48", "+100", "+200"])
    a1.axvline(0, color=INK, lw=0.8)
    a1.axhline(95, color=INK2, lw=0.7, ls=":")
    a1.set_ylim(0, 100)
    a1.set_ylabel("Kalshi price of the eventual winner (%)")
    a1.set_xlabel("hours from the state's last poll close (log scale after 1 h); dot = the AP call")
    a1.set_title(f"1. All {len(R)} Kalshi 2026 Senate + governor markets: the eventual winner's price on election night "
                 f"(grey: already >= 95% at poll close; blue: still open; orange: Mississippi)", loc="left", fontsize=10.5)
    # 2. lead before the call
    l = R[~R.certain95_at_poll_close]
    a2.scatter(l.call_after_polls_min / 60, l.lead95_min / 60, s=22, color=BLUE, zorder=3)
    mx = max(1, (l.call_after_polls_min / 60).max())
    a2.plot([0, mx], [0, mx], color=INK2, lw=0.8, ls="--")
    a2.set_xscale("symlog", linthresh=1); a2.set_yscale("symlog", linthresh=1)
    a2.set_xlabel("hours from poll close to the call"); a2.set_ylabel("hours the market was >= 95% before the call")
    a2.set_title("2. Early resolution: lasting 95% before the call\n(dashed: certain the moment polls closed)", loc="left", fontsize=10)
    # 3. calibration
    xs = np.arange(len(U))
    a3.bar(xs - 0.18, U.expected_upsets, 0.36, color="#b9b8b3", label="upsets the prices implied")
    a3.bar(xs + 0.18, U.actual_upsets, 0.36, color=BLUE, label="upsets that happened")
    for x_, r in zip(xs, U.itertuples()):
        a3.text(x_, max(r.expected_upsets, r.actual_upsets) + 0.15, f"{r.races_uncalled} races\np={r.p_at_most_actual:.2f}",
                ha="center", va="bottom", fontsize=7, color=INK2)
    a3.set_xticks(xs, [c.replace(" election day", "\nelection day") for c in U.checkpoint], fontsize=7.5)
    a3.set_ylim(0, U.expected_upsets.max() + 1.6); a3.set_ylabel("number of races")
    a3.set_title("3. Were favourites underpriced? Upsets implied by prices vs\nactual, among races not yet called (p: so few if prices right)",
                 loc="left", fontsize=10)
    a3.legend(fontsize=8, frameon=False, loc="upper right")
    # 4. depth
    a4.scatter(open_.vol_night, open_.hrs_to_95.clip(lower=0.02), s=22, c=open_.closeness, cmap="Blues", edgecolor=INK2, lw=0.4, zorder=3)
    a4.set_xscale("log"); a4.set_yscale("log")
    a4.set_xlabel("contracts traded, 1 h before poll close -> call"); a4.set_ylabel("hours from poll close to lasting 95%")
    a4.set_title("4. Do deeper markets resolve faster?\n(darker = closer at poll close)", loc="left", fontsize=10)
    fig.suptitle(f"Do election markets resolve before the call, and can their early certainty be trusted? {len(R)} Kalshi markets, 2026",
                 x=0.01, ha="left", fontsize=13)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.91, bottom=0.07)
    fig.savefig("probe2/plots/xrace.png", dpi=150, facecolor=SURF)
    print("saved probe2/plots/xrace.png")


if __name__ == "__main__":
    main()
