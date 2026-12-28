# Step: Round 12: replicate Rounds 10-11 on 2024. Status: current, in report.  Index: SCRIPTS.md
"""Out-of-sample replication: do Rounds 10-11's market patterns hold in 2024, a second national draw?

2026 is one national shock (a Democratic year), so its 67 races are not 67 independent tests. 2024 swung the
other way (a Republican year). If the patterns are general features of election markets, they should reappear
with the partisan sign flipped:

  R1 early resolution: for races still open at poll close, the market holds >= 95% for the winner well before AP calls.
  R2 favourites underpriced: fewer upsets than the prices imply (8am ET, poll close, +1/+2/+3 h; uncalled races).
  R3 pre-close resolution: markets closing at 8pm ET or later resolve part of their 6pm uncertainty before their own
     polls close, versus a placebo window of the same length ending at 6pm.
  R4 under-reaction to the national swing: competitive races move toward the party that is overperforming before
     their own polls close, but close only part of the gap between 6pm prices and the actual result.

Data
  2024: Kalshi historical API (/historical/markets, /historical/markets/{t}/candlesticks), president by state,
        Senate, governor; AP call times and poll closings from NYT 2024 results JSON (Wayback). Cached in kalshi/x2024/.
  2026: the Round 10 panel (kalshi/xrace/ cache, probe2/xrace_races.csv).
Both years use the same code: price = bid/ask mid of the winner's market (last trade if one-sided); D price =
winner price or 1 - winner price (two-way races only for R4).

Outputs: probe2/xreplicate_races.csv, probe2/xreplicate_summary.csv, probe2/plots/xreplicate.png
Usage: .venv/bin/python xreplicate.py
"""
import gzip
import json
import os
import re
import time
import urllib.request

import numpy as np
import pandas as pd

import xrace as X

B = "https://api.elections.kalshi.com/trade-api/v2"
C24 = "kalshi/x2024"
ET = "America/New_York"
rng = np.random.default_rng(3)
clip = lambda p: np.clip(p, 0.005, 0.995)
YEARS = {2024: pd.Timestamp("2024-11-05", tz=ET), 2026: pd.Timestamp("2026-11-03", tz=ET)}


def get(u, raw=False):
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=X.UA), timeout=90) as r:
                b = r.read()
                if b[:2] == b"\x1f\x8b":
                    b = gzip.decompress(b)
                return b if raw else json.loads(b)
        except Exception:
            time.sleep(3 * (i + 1))
    raise RuntimeError(u)


def series(cs, end):
    """Candles -> minute price (bid/ask mid, else last trade). Handles both the live and historical field names."""
    def f(d, k):
        if not d:
            return np.nan
        v = d.get(k + "_dollars", d.get(k))
        return float(v) if v not in (None, "") else np.nan
    rows = []
    for x in cs:
        t = pd.to_datetime(x["end_period_ts"], unit="s", utc=True)
        if t > end:
            continue
        bid, ask, last = f(x.get("yes_bid"), "close"), f(x.get("yes_ask"), "close"), f(x.get("price"), "close")
        mid = (bid + ask) / 2 if (np.isfinite(bid) and np.isfinite(ask) and bid > 0 and ask < 1) else last
        v = x.get("volume_fp", x.get("volume"))
        rows.append({"t": t, "p": mid, "vol": float(v) if v not in (None, "") else 0.0})
    s = pd.DataFrame(rows).drop_duplicates("t").set_index("t").sort_index()
    s["p"] = s.p.ffill()
    return s


# ---------------------------------------------------------------- 2024 panel
def nyt24():
    calls, polls = {}, {}
    for k in ("president", "senate", "governor"):
        path = os.path.join(C24, f"nyt_{k}.json")
        if not os.path.exists(path):
            url = f"static01.nyt.com/elections-assets/pages/data/2024-11-05/results-{k}.json"
            cdx = get(f"https://web.archive.org/cdx/search/cdx?url={url}&output=json&filter=statuscode:200")
            ok = False
            for row in reversed(cdx[1:]):
                try:
                    b = get(f"https://web.archive.org/web/{row[1]}id_/https://{url}", raw=True)
                    json.loads(b)["races"]
                    open(path, "wb").write(b); ok = True
                    break
                except Exception:
                    continue
            if not ok:
                print(f"  no usable NYT 2024 {k} capture"); continue
        d = json.load(open(path))
        for x in d.get("pollClosingTimes", []):
            polls[x["reporting_unit"]["state_postal"]] = pd.Timestamp(x["poll_closing_time"])
        office = {"president": "P", "senate": "S", "governor": "G"}[k]
        for r in d["races"]:
            parts = r["nyt_id"].split("-")
            if parts[2] != office or not re.fullmatch(r"[A-Z]{2}", parts[0]) or r.get("race_type", "General") not in ("General", None):
                continue
            w = (r.get("outcome") or {}).get("winner_accepted_at") or []
            if w:
                calls.setdefault((parts[0], office), []).append(pd.Timestamp(w[0]))
    calls = {k: v[0] for k, v in calls.items() if len(v) == 1}                  # drop states with two races (specials)
    return calls, polls


def panel24():
    os.makedirs(C24, exist_ok=True)
    calls, polls = nyt24()
    path = os.path.join(C24, "events24.json")
    if os.path.exists(path):
        ev = json.load(open(path))
    else:
        names = sorted(x["ticker"] for x in get(B + "/series?category=Elections")["series"]
                       if re.fullmatch(r"(SENATE[A-Z]{2}|GOVPARTY[A-Z]{2}|PRESPARTY[A-Z]{2})", x["ticker"]))
        ev = []
        for s in names:
            ms = get(B + f"/historical/markets?event_ticker={s}-24").get("markets", [])
            if ms:
                ev.append({"series": s, "event": f"{s}-24", "markets": [
                    {"t": m["ticker"], "result": m.get("result"), "party": (m.get("custom_strike") or {}).get("Party", ""),
                     "sub": m.get("yes_sub_title"), "vol": m.get("volume_fp")} for m in ms]})
            time.sleep(0.12)
        json.dump(ev, open(path, "w"))
    out = []
    for e in ev:
        win = [m for m in e["markets"] if m["result"] == "yes"]
        if len(win) != 1:
            continue
        office = {"SENATE": "S", "GOVPARTY": "G", "PRESPARTY": "P"}[re.match(r"(SENATE|GOVPARTY|PRESPARTY)", e["series"]).group(1)]
        st = e["series"][-2:]
        if (st, office) not in calls or st not in polls:
            continue
        call, pc = calls[(st, office)], polls[st]
        w = win[0]
        cp = os.path.join(C24, f"{w['t']}.json")
        if os.path.exists(cp):
            cs = json.load(open(cp))
        else:
            cs, a, end = [], int(pd.Timestamp("2024-11-05 12:00", tz="UTC").timestamp()), int(call.timestamp()) + 120
            while a < end:
                b = min(end, a + 4000 * 60)
                cs += get(B + f"/historical/markets/{w['t']}/candlesticks?start_ts={a}&end_ts={b}&period_interval=1").get("candlesticks", [])
                a = b
                time.sleep(0.12)
            json.dump(cs, open(cp, "w"))
        s = series(cs, call)
        if s.empty:
            continue
        party = {"Democratic": "D", "Republican": "R"}.get(w["party"], "other")
        out.append({"year": 2024, "race": e["event"], "office": office, "state": st, "poll_close": pc, "call": call,
                    "winner_party": party, "two_way": len(e["markets"]) == 2, "_w": s})
    return out


def panel26():
    ev = {e["event"]: e for e in X.events()}
    R = pd.read_csv("probe2/xrace_races.csv", parse_dates=["poll_close", "call"])
    out = []
    for _, r in R.iterrows():
        e = ev[r.race]
        w = [m for m in e["markets"] if m["result"] == "yes"][0]
        s = series(X.candles(e["series"], w["t"], r.call), r.call)
        party = w["t"].split("-")[-1]
        out.append({"year": 2026, "race": r.race, "office": "S" if r.kind == "Senate" else "G", "state": r.state,
                    "poll_close": r.poll_close, "call": r.call, "winner_party": party if party in ("D", "R") else "other",
                    "two_way": len(e["markets"]) == 2, "_w": s})
    return out


# ---------------------------------------------------------------- tests
def at(s, t):
    x = s.p[s.index <= t]
    return float(x.iloc[-1]) if len(x) and np.isfinite(x.iloc[-1]) else np.nan


def metrics(P, year):
    day = YEARS[year]
    base = (day + pd.Timedelta(hours=17, minutes=55)).tz_convert("UTC")                   # 5:55pm ET
    rows = []
    for r in P:
        s, pc, call = r["_w"], r["poll_close"], r["call"]
        x = s.p[s.index <= call]
        bad = x[x < 0.95]
        t95 = x.index[0] if bad.empty else (x[x.index > bad.index[-1]].index[0] if (x.index > bad.index[-1]).any() else call)
        L = pc - base
        p0, p1 = at(s, base), at(s, pc - pd.Timedelta(minutes=1))
        q0, q1 = at(s, base - L), at(s, base - pd.Timedelta(minutes=1))
        dsign = 1 if r["winner_party"] == "D" else -1
        rec = {"year": year, "race": r["race"], "office": r["office"], "state": r["state"], "winner_party": r["winner_party"],
               "poll_close_et": pc.tz_convert(ET).strftime("%H:%M"), "call_after_polls_min": (call - pc).total_seconds() / 60,
               "p_winner_8am": at(s, (day + pd.Timedelta(hours=8)).tz_convert("UTC")), "p_winner_poll_close": at(s, pc),
               "open_at_close": bool(t95 > pc), "volume_day_to_call": float(s.vol.sum()),
               "active_minutes_6pm_to_call": int(((s.index >= base) & (s.vol > 0)).sum()), "lead95_min": (call - t95).total_seconds() / 60,
               "hours_before_own_close": L.total_seconds() / 3600, "ll_6pm": -np.log(clip(p0)),
               "ll_gain_pre": -np.log(clip(p0)) + np.log(clip(p1)), "ll_gain_placebo": -np.log(clip(q0)) + np.log(clip(q1))}
        for h in (1, 2, 3):
            t = pc + pd.Timedelta(hours=h)
            rec[f"p_winner_plus{h}h"] = at(s, t) if t < call else np.nan
        if r["two_way"] and r["winner_party"] in ("D", "R"):
            rec["pD_6pm"] = p0 if dsign == 1 else 1 - p0
            rec["pD_own_close"] = p1 if dsign == 1 else 1 - p1
            rec["D_won"] = float(dsign == 1)
        rows.append(rec)
    return pd.DataFrame(rows)


def upsets(T):
    out = []
    for col, lab in [("p_winner_8am", "8am ET election day"), ("p_winner_poll_close", "poll close"), ("p_winner_plus1h", "+1 h"),
                     ("p_winner_plus2h", "+2 h"), ("p_winner_plus3h", "+3 h")]:
        x = T[col].dropna().to_numpy()
        fav = np.maximum(x, 1 - x)
        k = int((x < 0.5).sum())
        sims = (rng.random((100000, len(fav))) > fav).sum(1)
        out.append({"checkpoint": lab, "races": len(x), "expected_upsets": round(float((1 - fav).sum()), 2), "actual_upsets": k,
                    "p_at_most_actual": round(float((sims <= k).mean()), 4)})
    return pd.DataFrame(out)


def gap(T):
    c = T.dropna(subset=["pD_6pm"])
    c = c[(c.hours_before_own_close >= 2) & (c.pD_6pm.between(0.05, 0.95))]
    e0, e1, w = c.pD_6pm.to_numpy(), c.pD_own_close.to_numpy(), c.D_won.to_numpy()
    f = lambda i: (e1[i].sum() - e0[i].sum()) / (w[i].sum() - e0[i].sum()) if abs(w[i].sum() - e0[i].sum()) > 0.5 else np.nan
    bs = np.array([f(rng.integers(0, len(c), len(c))) for _ in range(4000)])
    move = e1 - e0
    toward = np.sign(w.sum() - e0.sum())
    return {"competitive_races": len(c), "D_expected_6pm": e0.sum(), "D_expected_own_close": e1.sum(), "D_won": w.sum(),
            "moved_toward_overperformer": int((np.sign(move) == toward)[np.abs(move) >= 0.02].sum()),
            "moved_against": int((np.sign(move) == -toward)[np.abs(move) >= 0.02].sum()),
            "gap_closed": f(np.arange(len(c))), "gap_closed_lo90": np.nanquantile(bs, .05), "gap_closed_hi90": np.nanquantile(bs, .95)}


def main():
    P24 = panel24()
    P26 = panel26()
    T = pd.concat([metrics(P24, 2024), metrics(P26, 2026)], ignore_index=True)
    T.to_csv("probe2/xreplicate_races.csv", index=False)
    S, U, G = [], {}, {}
    pd.set_option("display.width", 220)
    for y in (2024, 2026):
        t = T[T.year == y]
        o = t[t.open_at_close]
        late = t[t.hours_before_own_close >= 2]
        dd = (late.ll_gain_pre - late.ll_gain_placebo).dropna().to_numpy()
        bci = np.quantile([dd[rng.integers(0, len(dd), len(dd))].sum() for _ in range(4000)], [.05, .95])
        U[y] = upsets(t)
        G[y] = gap(t)
        S.append({"year": y, "races": len(t), "by_office": dict(t.office.value_counts()),
                  "open_at_poll_close": len(o), "lead95_median_min": o.lead95_min.median(),
                  "share_of_wait_resolved": (o.lead95_min / o.call_after_polls_min).median(),
                  "late_closing_races": len(late), "pre_close_resolved": late.ll_gain_pre.sum() / late.ll_6pm.sum(),
                  "placebo_resolved": late.ll_gain_placebo.sum() / late.ll_6pm.sum(),
                  "pre_minus_placebo_lo90": bci[0], "pre_minus_placebo_hi90": bci[1], **G[y]})
        print(f"\n===== {y}: {len(t)} races {dict(t.office.value_counts())}")
        print(f"R1 early resolution: {len(o)} open at poll close; lasting 95% a median {o.lead95_min.median():.0f} min before the call "
              f"(IQR {o.lead95_min.quantile(.25):.0f}..{o.lead95_min.quantile(.75):.0f}); median share of the wait "
              f"{(o.lead95_min / o.call_after_polls_min).median():.0%}")
        print("R2 upsets implied vs actual:")
        print(U[y].to_string(index=False))
        print(f"R3 pre-close resolution ({len(late)} races closing 8pm ET+): {S[-1]['pre_close_resolved']:+.0%} of 6pm uncertainty, "
              f"placebo {S[-1]['placebo_resolved']:+.0%} (difference in log-loss sum, 90% CI {bci[0]:+.2f}..{bci[1]:+.2f})")
        g = G[y]
        print(f"R4 national swing ({g['competitive_races']} competitive two-way races): D expected at 6pm {g['D_expected_6pm']:.2f}, "
              f"at own close {g['D_expected_own_close']:.2f}, actual {g['D_won']:.0f}; moved toward the overperforming party in "
              f"{g['moved_toward_overperformer']}, against in {g['moved_against']}; gap closed {g['gap_closed']:.0%} "
              f"(90% {g['gap_closed_lo90']:.0%}..{g['gap_closed_hi90']:.0%})")
    # pooled upset test (independent years)
    print("\n===== pooled 2024 + 2026, upsets implied vs actual")
    pooled = []
    for i, cp in enumerate(U[2024].checkpoint):
        x = pd.concat([T[(T.year == y)][c] for y in (2024, 2026) for c in
                       [["p_winner_8am", "p_winner_poll_close", "p_winner_plus1h", "p_winner_plus2h", "p_winner_plus3h"][i]]]).dropna().to_numpy()
        fav = np.maximum(x, 1 - x); k = int((x < 0.5).sum())
        sims = (rng.random((100000, len(fav))) > fav).sum(1)
        pooled.append({"checkpoint": cp, "races": len(x), "expected_upsets": round(float((1 - fav).sum()), 2), "actual_upsets": k,
                       "p_at_most_actual": round(float((sims <= k).mean()), 4)})
    PU = pd.DataFrame(pooled)
    print(PU.to_string(index=False))

    # ---- liquidity: is favourite underpricing a thin-market effect? pooled, terciles of volume (election day to call)
    T["liq"] = pd.qcut(np.log1p(T.volume_day_to_call), 3, labels=["thin", "middle", "deep"])
    L = []
    for lab, x in T.groupby("liq", observed=True):
        for col, cp in [("p_winner_8am", "8am ET"), ("p_winner_poll_close", "poll close")]:
            v = x[col].dropna().to_numpy()
            fav = np.maximum(v, 1 - v); k = int((v < 0.5).sum())
            sims = (rng.random((100000, len(fav))) > fav).sum(1)
            L.append({"liquidity": lab, "checkpoint": cp, "races": len(v), "median_volume": float(x.volume_day_to_call.median()),
                      "share_2024": round(float((x.year == 2024).mean()), 2), "mean_fav_price": round(float(fav.mean()), 3),
                      "expected_upsets": round(float((1 - fav).sum()), 2), "actual_upsets": k,
                      "excess_per_race": round(float(((1 - fav).sum() - k) / len(v)), 3), "p_at_most_actual": round(float((sims <= k).mean()), 4)})
    Lq = pd.DataFrame(L)
    Lq.to_csv("probe2/xreplicate_liquidity.csv", index=False)
    print("\n===== favourite underpricing by liquidity (pooled; excess = implied minus actual upsets per race)")
    print(Lq.to_string(index=False))
    deep24 = T[(T.year == 2024) & (T.liq == "deep")]
    o = deep24[deep24.open_at_close]
    print(f"\n2024 deep-tercile races only ({len(deep24)}): open at close {len(o)}, lasting-95% lead median {o.lead95_min.median():.0f} min, "
          f"share of wait {(o.lead95_min / o.call_after_polls_min).median():.0%}")
    for y in (2024, 2026):
        t = T[T.year == y]
        print(f"  {y}: median active minutes 6pm->call {t.active_minutes_6pm_to_call.median():.0f}, median volume {t.volume_day_to_call.median():,.0f}")
    T.to_csv("probe2/xreplicate_races.csv", index=False)
    Sd = pd.DataFrame(S)
    Sd.to_csv("probe2/xreplicate_summary.csv", index=False)
    pd.concat([U[2024].assign(year=2024), U[2026].assign(year=2026), PU.assign(year="pooled")]).to_csv(
        "probe2/xreplicate_upsets.csv", index=False)
    plot(T, U, PU, Sd, Lq)


def plot(T, U, PU, Sd, Lq):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, INK2, GRID, SURF, C24c, C26c, GREY = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb", "#d9480f", "#2a78d6", "#b9b8b3"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(2, 3, figsize=(19, 9.8))
    fig.patch.set_facecolor(SURF)
    for a in ax.flat:
        a.set_facecolor(SURF); a.grid(color=GRID, lw=0.8)
    col = {2024: C24c, 2026: C26c}
    # 1. early resolution: lead vs wait
    a = ax[0, 0]
    for y in (2024, 2026):
        o = T[(T.year == y) & T.open_at_close]
        a.scatter(o.call_after_polls_min / 60, o.lead95_min.clip(lower=1) / 60, s=20, color=col[y], alpha=0.85,
                  label=f"{y}: {len(o)} races open at poll close, median lead {o.lead95_min.median():.0f} min")
    a.plot([0.1, 400], [0.1, 400], color=INK2, lw=0.8, ls="--")
    a.set_xscale("log"); a.set_yscale("log")
    a.set_xlabel("hours from poll close to the AP call"); a.set_ylabel("hours the market held >= 95% before the call")
    a.set_title("R1. Markets settle before the call\n(dashed: settled the moment polls closed)", loc="left", fontsize=10)
    a.legend(fontsize=8, frameon=False, loc="upper left")
    # 2. upsets
    a = ax[0, 1]
    xs = np.arange(len(PU))
    wdt = 0.13
    for j, (lab, df, c) in enumerate([("2024", U[2024], C24c), ("2026", U[2026], C26c), ("pooled", PU, INK2)]):
        off = (j - 1) * 2.4 * wdt
        a.bar(xs + off - wdt / 2, df.expected_upsets, wdt, color=c, alpha=0.35)
        a.bar(xs + off + wdt / 2, df.actual_upsets, wdt, color=c, label=f"{lab}" + (" (pale: implied by prices, solid: actual)" if j == 0 else ""))
    for x_, r in zip(xs, PU.itertuples()):
        a.text(x_ + 2.4 * wdt, max(r.expected_upsets, r.actual_upsets) + 0.3, f"pooled\np={r.p_at_most_actual:.2f}",
               ha="center", fontsize=7, color=INK2)
    a.set_xticks(xs, [c.replace(" election day", "\nelection day") for c in PU.checkpoint], fontsize=8)
    a.set_ylabel("number of upsets (favourite lost)")
    a.set_title("R2. Upsets implied by prices vs actual, uncalled races\n(p: chance of this few if prices were right)", loc="left", fontsize=10)
    a.legend(fontsize=8, frameon=False, loc="upper right")
    # 3. pre-close resolution vs placebo
    a = ax[0, 2]
    q = Lq[Lq.checkpoint == "poll close"].reset_index(drop=True)
    a.bar(np.arange(len(q)) - 0.18, q.expected_upsets / q.races * 100, 0.36, color=GREY, label="upsets implied by prices")
    a.bar(np.arange(len(q)) + 0.18, q.actual_upsets / q.races * 100, 0.36, color=INK2, label="upsets that happened")
    for j, r in q.iterrows():
        a.text(j, max(r.expected_upsets, r.actual_upsets) / r.races * 100 + 0.4,
               f"{r.races} races ({r.share_2024:.0%} 2024)\nfav. price {r.mean_fav_price:.2f}\np={r.p_at_most_actual:.2f}", ha="center", fontsize=7.5, color=INK2)
    a.set_xticks(range(len(q)), [f"{r.liquidity}\n(median {r.median_volume:,.0f} contracts)" for r in q.itertuples()], fontsize=8)
    a.set_ylabel("upsets per 100 races, at poll close")
    a.set_ylim(0, (q.expected_upsets / q.races * 100).max() + 5)
    a.set_title("R5. Is favourite underpricing a thin-market effect?\n(pooled 2024 + 2026, terciles of election-day volume)", loc="left", fontsize=10)
    a.legend(fontsize=8, frameon=False, loc="upper left")
    ax[1, 2].axis("off")
    a = ax[1, 0]
    for j, r in enumerate(Sd.itertuples()):
        a.bar(j - 0.18, 100 * r.pre_close_resolved, 0.34, color=col[r.year])
        a.bar(j + 0.18, 100 * r.placebo_resolved, 0.34, color=GREY)
        a.text(j - 0.18, max(0, 100 * r.pre_close_resolved) + 0.8, f"{r.pre_close_resolved:+.0%}", ha="center", fontsize=9)
        a.text(j + 0.18, max(0, 100 * r.placebo_resolved) + 0.8, f"{r.placebo_resolved:+.0%}", ha="center", fontsize=9)
    a.axhline(0, color=INK, lw=0.8)
    a.set_xticks(range(len(Sd)), [f"{r.year}\n({r.late_closing_races} races closing 8pm ET+)" for r in Sd.itertuples()])
    a.set_ylabel("% of 6pm uncertainty resolved (log loss)")
    a.set_title("R3. Resolution before a single local vote: 6pm -> own poll close (colour)\nvs placebo window of the same length ending at 6pm (grey)",
                loc="left", fontsize=10)
    # 4. gap closed
    a = ax[1, 1]
    for j, r in enumerate(Sd.itertuples()):
        a.bar(j, 100 * r.gap_closed, 0.5, color=col[r.year])
        a.errorbar(j, 100 * r.gap_closed, yerr=[[100 * (r.gap_closed - r.gap_closed_lo90)], [100 * (r.gap_closed_hi90 - r.gap_closed)]],
                   color=INK, capsize=3, lw=1)
        sw = "D" if r.D_won > r.D_expected_6pm else "R"
        ax[1, 2].text(0.0, 0.92 - 0.42 * j, f"R4, {r.year}: {r.competitive_races} competitive races (D price 5-95% at 6pm ET)\n"
                      f"  {'Democrats' if sw == 'D' else 'Republicans'} overperformed: D won {r.D_won:.0f} vs {r.D_expected_6pm:.1f} expected at 6pm\n"
                      f"  D expected at each race's own poll close: {r.D_expected_own_close:.1f}\n"
                      f"  moved >= 2 pts toward {sw}: {r.moved_toward_overperformer} races, against: {r.moved_against}\n"
                      f"  gap closed before own count: {r.gap_closed:.0%} (90% {r.gap_closed_lo90:.0%}..{r.gap_closed_hi90:.0%})",
                      transform=ax[1, 2].transAxes, va="top", fontsize=9, color=col[r.year], family="DejaVu Sans")
    a.axhline(100, color=INK2, lw=0.8, ls=":")
    a.set_xticks(range(len(Sd)), [str(y) for y in Sd.year])
    a.set_ylim(0, 125)
    a.set_ylabel("% of the 6pm-to-result gap closed before own poll close")
    a.set_title("R4. Under-reaction to the national swing: competitive races, how far\nthey moved before their own count (dotted: full; 90% race bootstrap)",
                loc="left", fontsize=10)
    fig.suptitle("Replication on a second national draw: do the 2026 market patterns hold in 2024 (a Republican year)?", x=0.01, ha="left", fontsize=13)
    fig.subplots_adjust(left=0.06, right=0.99, top=0.9, bottom=0.08, hspace=0.42, wspace=0.22)
    fig.savefig("probe2/plots/xreplicate.png", dpi=150, facecolor=SURF)
    print("saved probe2/plots/xreplicate.png")


if __name__ == "__main__":
    main()
