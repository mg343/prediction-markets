# Step: PA 2024 at state level. Status: superseded by pa2024_robust.py and conformal_fix.py.  Index: SCRIPTS.md
"""A different year: Pennsylvania president 2024 (Trump +1.7), public models vs Kalshi, STATE-LEVEL ONLY (historical).

Why this race: the tipping-point state; the most-traded Kalshi 2024 state market on the night (PRESPARTYPA-24, ~$1.7M
6pm-noon ET); and a timestamped state count feed exists. No public 2024 COUNTY time series exists (see FINDINGS.md),
so the three county models of the 2026 plots cannot run. What is used instead:

Count feed: NYT 2024 results-president.json, state reporting unit for PA, from
  - Wayback captures (229, Nov 5 7:55pm ET - Nov 6 7:50am ET; dense until ~11pm ET, sparse after), and
  - alex/nyt-2024-election-scraper git history (70 snapshots of the same file, 11:24pm ET - 11:40am ET).
  Each snapshot carries AP's own update time (provider_updated_at), used as the time of each count update.
Models (state-level analogues of the MS simple model; nothing tuned to Kalshi or the result):
  1. State remaining-vote model: remaining votes R = AP expected total vote - counted (both in the feed); remaining votes
     lean like the votes counted so far (Harris-minus-Trump share); statewide error sd 0.10 x R (the MS simple model's
     statewide term; there is no county term). P = Phi(M / S).
  2. Same, plus the 2020 late-ballot lean: remaining votes lean +0.121 toward the Democrat (pooled 2020 late tail used
     in the 2026 close-race runs), with extra sd 0.08 x R.
  3. NYT's live model, as published: NYT's own win_probability for Harris at each snapshot (a public model, shown as a
     line; it is not ours).
Market: Kalshi PRESPARTYPA-24-R 1-min (bid/ask mid, else last trade), shown as P(Harris) = 1 - P(Trump).
Ticker strip: AP count updates, AP expected-vote changes, NYT model runs, AP call. No late/mail row: the state-level
feed cannot tell which votes in a batch were mail or late.
Inputs: kalshi/x2024/PRESPARTYPA-24-R.json, kalshi/diffyear/{nyt,scraper}/*.json (local, gitignored).
Outputs: probe2/diffyear_PA-P-2024_by_update.csv, plots/diffyear_PA-P-2024_models_vs_kalshi.png
Usage: .venv/bin/python diffyear.py
"""
import glob
import json
import os

import numpy as np
import pandas as pd
from scipy.stats import norm

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import matplotlib.patheffects as pe
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

import ticker as TK
import xreplicate as XR

ET = "America/New_York"
RACE = "PA-G-P-2024-11-05"
SIG_S, DELTA, DELTA_SD = 0.10, 0.121, 0.08
INK, INK2, SURF, KAL, DCOL, RCOL, OCOL, NYTC = "#0b0b0b", "#52514e", "#fcfcfb", "#16a34a", "#2a78d6", "#d64545", "#8e5cc7", "#f2c200"
MCOL = {1: "#111111", 2: "#d9480f"}
OUT_PLOT = "plots/diffyear_PA-P-2024_models_vs_kalshi.png"


def snapshots():
    rows = []
    for src, pat in (("wayback", "kalshi/diffyear/nyt/2*.json"), ("scraper", "kalshi/diffyear/scraper/2*.json")):
        for f in sorted(glob.glob(pat)):
            try:
                r = next(x for x in json.load(open(f))["races"] if x["nyt_id"] == RACE)
            except Exception:
                continue
            u = next(x for x in r["reporting_units"] if x["level"] == "state")
            c = {x["nyt_id"]: x for x in u["candidates"]}
            v = {k: x["votes"]["total"] for k, x in c.items()}
            est = c["harris-k"].get("nyt_model_estimates") or {}
            cap = pd.Timestamp(os.path.basename(f)[:14], tz="UTC")
            t = pd.Timestamp(u["provider_updated_at"]) if u.get("provider_updated_at") else cap
            t = t.tz_convert("UTC") if t.tzinfo else t.tz_localize("UTC")
            calls = (r.get("outcome") or {}).get("winner_accepted_at") or []
            rows.append({"src": src, "captured": cap, "t": min(t, cap), "harris": v.get("harris-k", 0), "trump": v.get("trump-d", 0),
                         "total": u.get("total_votes") or sum(v.values()), "expected": u.get("total_expected_vote"),
                         "eevp": u.get("eevp"), "nyt_p": est.get("win_probability"), "nyt_id": est.get("id"),
                         "call": pd.Timestamp(calls[0]) if calls else pd.NaT})
    s = pd.DataFrame(rows).sort_values(["t", "captured"])
    return s


def model(h, t_, n, exp, lean_shift, extra_sd):
    m = h - t_
    R = max((exp or n) - n, 0)
    d = m / max(n, 1) + lean_shift
    M = m + R * d
    S = np.sqrt((SIG_S * R) ** 2 + (extra_sd * R) ** 2)
    return (float(norm.cdf(M / S)) if S > 0 else float(M > 0)), M, S, R


def build():
    s = snapshots()
    s = s[s.total > 0]
    # one row per distinct published state (votes, expected vote, NYT estimate), timed at AP's update time
    key = ["harris", "trump", "total", "expected", "nyt_id"]
    u = s.drop_duplicates(key, keep="first").sort_values("t").reset_index(drop=True)
    out = []
    for r in u.itertuples():
        p1, M1, S1, R = model(r.harris, r.trump, r.total, r.expected, 0.0, 0.0)
        p2, M2, S2, _ = model(r.harris, r.trump, r.total, r.expected, DELTA, DELTA_SD)
        out.append({"t_utc": r.t, "t_et": r.t.tz_convert(ET).strftime("%Y-%m-%d %H:%M:%S"), "first_seen_utc": r.captured, "src": r.src,
                    "harris": r.harris, "trump": r.trump, "other": r.total - r.harris - r.trump, "counted": r.total,
                    "ap_expected": r.expected, "eevp": r.eevp, "remaining": R, "p1": p1, "margin1": M1, "sd1": S1,
                    "p2": p2, "margin2": M2, "sd2": S2, "nyt_p": r.nyt_p, "nyt_id": r.nyt_id})
    O = pd.DataFrame(out)
    cs = json.load(open("kalshi/x2024/PRESPARTYPA-24-R.json"))
    k = XR.series(cs, pd.Timestamp("2024-11-07", tz="UTC"))
    k = 1 - k.p                                                           # P(Harris)
    O["kalshi_0"] = [float(k.asof(t)) for t in O.t_utc]
    O["kalshi_5"] = [float(k.asof(t + pd.Timedelta(minutes=5))) for t in O.t_utc]
    ev = []
    prev = None
    for r in O.itertuples():
        if prev is None or (r.harris, r.trump, r.counted) != prev[0]:
            ev.append((r.t_utc, "count"))
        if prev is not None and r.ap_expected != prev[1]:
            ev.append((r.t_utc, "ap"))
        if prev is not None and r.nyt_id != prev[2] and pd.notna(r.nyt_p):
            ev.append((r.t_utc, "nyt"))
        prev = ((r.harris, r.trump, r.counted), r.ap_expected, r.nyt_id)
    call = s.call.dropna()
    if len(call):
        ev.append((call.iloc[0], "call"))
    return O, k, sorted(ev), (call.iloc[0] if len(call) else None), s


def panel(ax, O, k, ev, x0, x1, call):
    ax.set_facecolor(SURF)
    st = O[O.t_utc <= x1]
    start, end = st.t_utc.clip(lower=x0), st.t_utc.shift(-1).fillna(x1).clip(upper=x1)
    keep = end > x0
    st, start, end = st[keep], start[keep], end[keep]
    tot = st.counted.replace(0, np.nan)
    xs, w = mdates.date2num(start), mdates.date2num(end) - mdates.date2num(start)
    ph, pt, po = 100 * st.harris / tot, 100 * st.trump / tot, 100 * st.other / tot
    kw = dict(align="edge", linewidth=0, alpha=0.26)
    ax.bar(xs, ph, w, color=DCOL, **kw)
    ax.bar(xs, pt, w, bottom=ph, color=RCOL, **kw)
    ax.bar(xs, po, w, bottom=ph + pt, color=OCOL, **kw)
    ax.axhline(50, color=INK2, lw=0.6, ls=":", zorder=1)
    if call is not None and x0 <= call <= x1:
        ax.axvline(call, color=INK, lw=0.8, ls=(0, (4, 3)), zorder=2)
        ax.text(call, 99, "AP calls PA for Trump ", rotation=90, ha="right", va="top", fontsize=8, color=INK, zorder=9,
                bbox=dict(boxstyle="square,pad=0.15", fc=SURF, ec="none", alpha=0.85))
    kk = k[(k.index >= x0 - pd.Timedelta(minutes=1)) & (k.index <= x1)]
    ax.step(kk.index, kk * 100, where="post", color=KAL, lw=2.2, zorder=5, path_effects=[pe.Stroke(linewidth=4.4, foreground=SURF), pe.Normal()])
    for j in (1, 2):
        before, inside = O[O.t_utc < x0].tail(1), O[(O.t_utc >= x0) & (O.t_utc <= x1)]
        lx = ([x0] if len(before) else []) + list(inside.t_utc) + [x1]
        last = inside[f"p{j}"].iloc[-1] if len(inside) else (before[f"p{j}"].iloc[-1] if len(before) else np.nan)
        ly = ([before[f"p{j}"].iloc[-1]] if len(before) else []) + list(inside[f"p{j}"]) + [last]
        ax.plot(lx, 100 * np.array(ly), color=MCOL[j], lw=1.4, zorder=5, path_effects=[pe.Stroke(linewidth=3, foreground=SURF, alpha=0.7), pe.Normal()])
        ax.plot(inside.t_utc, 100 * inside[f"p{j}"], "o", ms=2.4, color=MCOL[j], zorder=5)
    n_ = O[O.nyt_p.notna() & (O.t_utc >= x0) & (O.t_utc <= x1)]
    ax.step(n_.t_utc, 100 * n_.nyt_p, where="post", color=NYTC, lw=1.3, zorder=6)
    ax.set_ylim(0, 100); ax.set_yticks(range(0, 101, 25))
    ax.set_xlim(x0, x1)


def draw(O, k, ev, call):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 8.6), gridspec_kw={"width_ratios": [1.7, 1], "wspace": 0.03})
    fig.patch.set_facecolor(SURF)
    Z = (pd.Timestamp("2024-11-06 00:45", tz="UTC"), pd.Timestamp("2024-11-06 08:00", tz="UTC"))   # 7:45pm - 3am ET
    Rr = (Z[1], pd.Timestamp("2024-11-06 17:00", tz="UTC"))                                        # 3am - noon ET
    panel(a1, O, k, ev, *Z, call)
    panel(a2, O, k, ev, *Rr, call)
    a1.set_ylabel("percent")
    a2.tick_params(labelleft=False)
    rows = TK.rows_in(ev, Z[0], Rr[1])
    fmt = mdates.DateFormatter("%-I:%M %p\n%b %-d", tz=ET)
    s1 = TK.strip(a1, ev, *Z, mdates.HourLocator(tz=ET), fmt, rows=rows)
    TK.strip(a2, ev, *Rr, mdates.HourLocator(byhour=range(0, 24, 3), tz=ET), fmt, label_rows=False, rows=rows)
    s1.set_xticks([v for v in s1.get_xticks() if v < mdates.date2num(Z[1]) - 1e-6])
    nz = int(((O.t_utc >= Z[0]) & (O.t_utc <= Z[1])).sum())
    a1.set_title(f"7:45pm - 3am ET: {nz} state count updates (AP time)", loc="left", fontsize=10, color=INK2)
    a2.set_title("3am - noon ET Nov 6", loc="left", fontsize=10, color=INK2)
    fig.suptitle("DIFFERENT YEAR, STATE-LEVEL ONLY: Pennsylvania president 2024, public models vs Kalshi at each count update "
                 "(winner: Trump, by 1.7 pts)", x=0.01, ha="left", fontsize=12.5, color=INK)
    handles = [Line2D([], [], color=KAL, lw=2.2, label="Kalshi: chance Harris wins (1 - PRESPARTYPA-24-R, 1-min)"),
               Line2D([], [], color=MCOL[1], lw=1.4, marker="o", ms=3, label="State remaining-vote model: P(Harris wins)"),
               Line2D([], [], color=MCOL[2], lw=1.4, marker="o", ms=3, label="Same + 2020 late-ballot lean: P(Harris wins)"),
               Line2D([], [], color=NYTC, lw=1.6, label="NYT live model, as published: P(Harris wins) (run times in the ticker)"),
               Patch(color=DCOL, alpha=0.26, label="Harris % of votes counted"), Patch(color=RCOL, alpha=0.26, label="Trump %"),
               Patch(color=OCOL, alpha=0.26, label="others %")]
    handles += TK.legend_handles(rows, {"count": "state count update (AP update time, NYT JSON)",
                                        "ap": "AP expected total vote changes (AP update time)"})
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.07), ncol=3, fontsize=8.2, frameon=False)
    fig.text(0.01, 0.046, "Differences from the 2026 plots: no county data exists for 2024, so the three county models are replaced by two "
             "state-level remaining-vote models (no uncertainty band:", fontsize=7.5, color=INK2)
    fig.text(0.01, 0.027, "there are no counties to resample) and NYT's published model. No late/mail ticker row: the state feed cannot "
             "identify mail or late batches.", fontsize=7.5, color=INK2)
    fig.text(0.01, 0.008, "Count feed: NYT 2024 results-president.json (Wayback captures + alex/nyt-2024-election-scraper history), timed at "
             "AP's provider_updated_at. Models use only the counted votes and AP's expected total at each update. Times ET.",
             fontsize=7.5, color=INK2)
    fig.subplots_adjust(left=0.055, right=0.975, top=0.9, bottom=0.29)
    os.makedirs("plots", exist_ok=True)
    fig.savefig(OUT_PLOT, dpi=150, facecolor=SURF)
    plt.close(fig)
    print("saved", OUT_PLOT)


def main():
    O, k, ev, call, s = build()
    O.round(4).to_csv("probe2/diffyear_PA-P-2024_by_update.csv", index=False)
    print(f"snapshots: {len(s)} ({s.src.value_counts().to_dict()}), distinct updates: {len(O)}, "
          f"{O.t_utc.min().tz_convert(ET):%-I:%M %p} - {O.t_utc.max().tz_convert(ET):%-I:%M %p %b %-d} ET; AP call {call.tz_convert(ET) if call is not None else None}")
    print("ticker:", pd.Series([e[1] for e in ev]).value_counts().to_dict())
    lag = (s.captured - s.t).dt.total_seconds() / 60
    print(f"first-seen minus AP update time: median {lag.median():.0f} min, 90th pct {lag.quantile(.9):.0f} min")
    won = 0.0                                                             # Harris lost
    for c in ("p1", "p2", "nyt_p"):
        z = O[O[c].notna() & O.kalshi_5.notna() & (O.t_utc <= call)]
        print(f"{c}: updates {len(z)}, mean |Kalshi_5 - model| {100 * (z.kalshi_5 - z[c]).abs().mean():.1f} pts, "
              f"Brier {((z[c] - won) ** 2).mean():.3f} (Kalshi {((z.kalshi_5 - won) ** 2).mean():.3f}), max P(Harris) {z[c].max():.2f}")
    kk = k[(k.index >= O.t_utc.min()) & (k.index <= call)]
    tk = kk[kk > 0.05]
    print(f"Kalshi P(Harris) last above 5% before the call: {tk.index.max().tz_convert(ET) if len(tk) else None}; max {kk.max():.2f}")
    for c in ("p1", "p2", "nyt_p"):
        z = O[O[c].notna()]
        above = z[z[c] > 0.05]
        print(f"{c} last above 5%: {above.t_utc.max().tz_convert(ET) if len(above) else None}")
    draw(O, k, ev, call)


if __name__ == "__main__":
    main()
