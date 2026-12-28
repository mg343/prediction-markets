# Step: Round 8: did Kalshi move before or after each MS count update? Status: current for MS; panel version is leadlag_panel.py.  Index: SCRIPTS.md
"""Lead/lag: does Kalshi move before or after each civicAPI count update?

"News" in a count update = how much it moved the public models' P(Colom wins): the change in the average of the three
models in ../models.py (simple, hierarchical, conformal) since the previous count update, in points. Raw margin change
and each model alone are robustness checks. Every snapshot is its own update: civicAPI polls about every 27.5 s (gaps
between snapshots are multiples of it), and consecutive snapshots carry different batches.

Window: the night's count, 9:45pm-1:30am ET (02:45-06:30 UTC), where 83 of the night's updates fall.

  1. Cross-correlation of Kalshi price changes with count news, lags -20..+20 min (1-min mid) and -10..+10 min (10-s
     bins of trade prices). Positive lag = Kalshi moves AFTER the count. Null: news circularly shifted by >= 1 hour.
  2. Distributed-lag regression (main estimate): Kalshi's change in each minute regressed on the news of the 10 minutes
     after and before it. Updates are 30 s-2 min apart, so their windows overlap; fitting all lags jointly separates
     them. The cumulative response before lag 0 is the share of Kalshi's reaction that came BEFORE civicAPI saw the
     count. 95% bands: moving-block bootstrap (30-min blocks).
  3. Close-ups of the biggest isolated updates (news >= 5 pts, no other update >= 2 pts within 5 min) at trade level
     (15-s bins), with each one's half-move time: when Kalshi first covered half of its signed move from -10 to +10 min.
Timing: civicAPI time = when civicAPI first saw the count, at most ~30 s after its upstream (its poll interval). At the
two night points where NYT's internal update time is known (probe2/nyt_ap_anchors.csv), civicAPI saw the same count
1.0 min before and 0.7 min after NYT's stamp. Neither says when COUNTIES posted: county sites, AP and other feeds can
be minutes ahead of both, so "Kalshi leads civicAPI" by a few minutes does not mean Kalshi knew something unpublished.

Inputs: ../data/ms_models_by_update.csv (made by ../models.py; read only), kalshi/candles_SENATEMS-26-D_{ext,night}_1m.json,
        Kalshi public trades API (cached to kalshi/trades_SENATEMS-26-D_night.json), probe2/nyt_ap_anchors.csv
Outputs: probe2/leadlag_events.csv, probe2/leadlag_xcorr.csv, probe2/leadlag_dl.csv, probe2/plots/ms_leadlag.png
Usage: .venv/bin/python leadlag.py
"""
import json
import os
import time
import urllib.request
import warnings

import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

warnings.filterwarnings("ignore")
ET = "America/New_York"
T0, T1 = pd.Timestamp("2026-11-04 02:45", tz="UTC"), pd.Timestamp("2026-11-04 06:30", tz="UTC")
NL = 10                                                                     # distributed-lag lags each side (min)
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- inputs
src = os.path.join("..", "data", "ms_models_by_update.csv")
if not os.path.exists(src):
    raise SystemExit("missing ../data/ms_models_by_update.csv: run ../models.py first (it only writes that local CSV)")
u = pd.read_csv(src)
u = u[u["update"] == "count"].copy()
u["t"] = pd.to_datetime(u.t_utc, utc=True)
u = u.sort_values("t").reset_index(drop=True)
for c in ("p1", "p2", "p3"):
    u[c] = u[c] * 100
u["ens"] = u[["p1", "p2", "p3"]].mean(axis=1)
for c in ("ens", "p1", "p2", "p3"):
    u[f"news_{c}"] = u[c].diff()
u["news_margin_k"] = u.colom_minus_hs.diff() / 1000
ev = u[(u.t >= T0) & (u.t <= T1)].copy().reset_index(drop=True)

kc = json.load(open("kalshi/candles_SENATEMS-26-D_ext_1m.json")) + json.load(open("kalshi/candles_SENATEMS-26-D_night_1m.json"))
k = pd.DataFrame([{"t": pd.to_datetime(x["end_period_ts"], unit="s", utc=True),
                   "mid": 50 * (float(x["yes_bid"]["close_dollars"]) + float(x["yes_ask"]["close_dollars"]))} for x in kc])
k = k.drop_duplicates("t").set_index("t").sort_index().mid                  # %; candle end time = price as of then


def trades():
    path = "kalshi/trades_SENATEMS-26-D_night.json"
    if os.path.exists(path):
        return json.load(open(path))
    out, cur = [], None
    a, b = pd.Timestamp("2026-11-04 01:45", tz="UTC"), pd.Timestamp("2026-11-05 00:00", tz="UTC")
    base = ("https://api.elections.kalshi.com/trade-api/v2/markets/trades?ticker=SENATEMS-26-D&limit=1000"
            f"&min_ts={int(a.timestamp())}&max_ts={int(b.timestamp())}")
    while True:
        with urllib.request.urlopen(urllib.request.Request(base + (f"&cursor={cur}" if cur else ""),
                                                           headers={"User-Agent": "remaining-vote-research"}), timeout=60) as r:
            d = json.load(r)
        out += d.get("trades", [])
        cur = d.get("cursor")
        if not cur or not d.get("trades"):
            break
        time.sleep(0.3)
    json.dump(out, open(path, "w"))
    return out


tr = pd.DataFrame([{"t": pd.Timestamp(x["created_time"]), "p": 100 * float(x["yes_price_dollars"]), "n": float(x["count_fp"])}
                   for x in trades()]).sort_values("t").set_index("t")
print(f"Kalshi: {len(k)} 1-min candles; {len(tr)} trades. Count updates in window: {len(ev)}")


def kat(ts):
    """Kalshi mid (%) as of each time (last 1-min candle ending at or before it)."""
    ts = pd.DatetimeIndex(ts)
    return k.reindex(k.index.union(ts)).sort_index().ffill().reindex(ts).to_numpy()


def tprice(grid, step):
    """Volume-weighted trade price per bin, carried forward through empty bins."""
    v = (tr.p * tr.n).groupby(tr.index.floor(step)).sum() / tr.n.groupby(tr.index.floor(step)).sum()
    return v.reindex(v.index.union(grid)).sort_index().ffill().reindex(grid).to_numpy()


def news_series(grid, col, step):
    x = np.zeros(len(grid))
    idx = np.searchsorted(grid.to_numpy(), ev.t.dt.floor(step).to_numpy())
    ok = (idx < len(x)) & ev[col].notna().to_numpy()
    np.add.at(x, idx[ok], ev[col].to_numpy()[ok])
    return x


g1 = pd.date_range(T0, T1, freq="1min")
y1 = np.diff(kat(g1), prepend=np.nan); y1[0] = 0
g10 = pd.date_range(T0, T1, freq="10s")
p10 = tprice(g10, "10s")
y10 = np.diff(p10, prepend=p10[0])

# ---------------------------------------------------------------- 1. cross-correlation
def xcorr(y, x, lags):
    out = []
    for L in lags:
        a, b = (y[L:], x[:len(x) - L]) if L >= 0 else (y[:L], x[-L:])
        out.append(np.corrcoef(a, b)[0, 1] if a.std() > 0 and b.std() > 0 else np.nan)
    return np.array(out)


lags1, lags10 = np.arange(-20, 21), np.arange(-60, 61)
rows = []
for col in ("news_ens", "news_p1", "news_p2", "news_p3", "news_margin_k"):
    x1, x10 = news_series(g1, col, "1min"), news_series(g10, col, "10s")
    for L, c in zip(lags1, xcorr(y1, x1, lags1)):
        rows.append({"news": col, "series": "1-min mid", "lag_min": L, "corr": c})
    for L, c in zip(lags10, xcorr(y10, x10, lags10)):
        rows.append({"news": col, "series": "10-s trades", "lag_min": L / 6, "corr": c})
X = pd.DataFrame(rows)
X.round(4).to_csv("probe2/leadlag_xcorr.csv", index=False)
x1 = news_series(g1, "news_ens", "1min")
null1 = np.nanquantile(np.abs([xcorr(y1, np.roll(x1, rng.integers(60, len(x1) - 60)), lags1) for _ in range(500)]), 0.95, axis=0)


# ---------------------------------------------------------------- 2. distributed-lag regression
def design(x, nl):
    """Columns: news at lags -nl..+nl. Lag L>0: news L steps BEFORE the Kalshi change (Kalshi follows)."""
    n = len(x)
    D = np.zeros((n, 2 * nl + 1))
    for j, L in enumerate(range(-nl, nl + 1)):
        if L >= 0:
            D[L:, j] = x[:n - L]
        else:
            D[:L, j] = x[-L:]
    return D


def dl(y, x, nl):
    D = np.column_stack([np.ones(len(y)), design(x, nl)])
    return np.linalg.lstsq(D, y, rcond=None)[0][1:]


def block_boot(y, x, nl, block, reps=1000):
    n, out = len(y), []
    nb = int(np.ceil(n / block))
    for _ in range(reps):
        st = rng.integers(0, n - block, nb)
        idx = np.concatenate([np.arange(a, a + block) for a in st])[:n]
        out.append(dl(y[idx], x[idx], nl))
    return np.array(out)


dl_rows, cum = [], {}
for col in ("news_ens", "news_p2", "news_margin_k"):
    xs = news_series(g1, col, "1min")
    b = dl(y1, xs, NL)
    bb = block_boot(y1, xs, NL, 30)
    lags = np.arange(-NL, NL + 1)
    c, cb = np.cumsum(b), np.cumsum(bb, axis=1)
    cum[col] = (lags, c, np.quantile(cb, .025, 0), np.quantile(cb, .975, 0))
    pre, post = b[lags < 0].sum(), b[lags >= 0].sum()
    preb, postb = bb[:, lags < 0].sum(1), bb[:, lags >= 0].sum(1)
    share = preb / (preb + postb)
    for L, v, lo, hi in zip(lags, b, np.quantile(bb, .025, 0), np.quantile(bb, .975, 0)):
        dl_rows.append({"news": col, "lag_min": L, "coef": v, "lo95": lo, "hi95": hi})
    dl_rows.append({"news": col, "lag_min": "pre_sum(-10..-1)", "coef": pre, "lo95": np.quantile(preb, .025), "hi95": np.quantile(preb, .975)})
    dl_rows.append({"news": col, "lag_min": "post_sum(0..+10)", "coef": post, "lo95": np.quantile(postb, .025), "hi95": np.quantile(postb, .975)})
    dl_rows.append({"news": col, "lag_min": "pre_share", "coef": pre / (pre + post),
                    "lo95": np.nanquantile(share, .025), "hi95": np.nanquantile(share, .975)})
DLT = pd.DataFrame(dl_rows)
DLT.to_csv("probe2/leadlag_dl.csv", index=False)

# ---------------------------------------------------------------- 3. isolated big updates, trade level
big = []
for i, r in ev.iterrows():
    if abs(r.news_ens) < 5:
        continue
    near = ev[(ev.index != i) & ((ev.t - r.t).abs() <= pd.Timedelta(minutes=5)) & (ev.news_ens.abs() >= 2)]
    if len(near) == 0:
        big.append(i)
FLIP = pd.Timestamp("2026-11-04 05:56:37", tz="UTC")
flip_i = int(ev.index[(ev.t - FLIP).abs() < pd.Timedelta(seconds=2)][0])
close = sorted(set(big) | {flip_i})
taus = np.arange(-10, 10.01, 0.25)
half = np.full(len(ev), np.nan)
paths = {}
for i in close:
    r = ev.loc[i]
    pth = tprice(r.t.floor("15s") + pd.to_timedelta(taus, unit="min"), "15s")
    sg = np.sign(r.news_ens) * (pth - pth[0])
    paths[i] = pth
    if sg[-1] >= 1:
        hit = np.flatnonzero(sg >= 0.5 * sg[-1])
        half[i] = taus[hit[0]]
ev["isolated_big"] = ev.index.isin(big)
ev["half_move_min"] = half
ev["k_mid_pre5"] = kat(ev.t) - kat(ev.t - pd.Timedelta(minutes=5))
ev["k_mid_post5"] = kat(ev.t + pd.Timedelta(minutes=5)) - kat(ev.t)
ev[["t_utc", "t_et", "colom_minus_hs", "counted", "ens", "news_ens", "news_p1", "news_p2", "news_p3", "news_margin_k",
    "k_mid_pre5", "k_mid_post5", "isolated_big", "half_move_min"]].round(3).to_csv("probe2/leadlag_events.csv", index=False)

# ---------------------------------------------------------------- 4. Kalshi's biggest jumps vs the count updates around them
g15 = pd.date_range(T0, T1, freq="15s")
p15 = pd.Series(tprice(g15, "15s"), index=g15)
d2 = (p15.shift(-8) - p15).dropna()                                          # 2-min change
cand, taken = d2[d2.abs() >= 8].abs().sort_values(ascending=False), []
for t in cand.index:
    if all(abs((t - x).total_seconds()) > 300 for x in taken):
        taken.append(t)
jrows = []
for t in sorted(taken):
    a0, a1_ = p15[t], p15[t + pd.Timedelta(minutes=2)]
    seg = p15[t:t + pd.Timedelta(minutes=2)]
    mid = seg.index[np.flatnonzero(np.sign(a1_ - a0) * (seg - a0) >= 0.5 * abs(a1_ - a0))[0]]
    prev = ev[ev.t <= mid].tail(1)
    nxt = ev[ev.t > mid].head(1)
    gb = (mid - prev.t.iloc[0]).total_seconds() / 60 if len(prev) else np.nan
    ga = (nxt.t.iloc[0] - mid).total_seconds() / 60 if len(nxt) else np.nan
    if gb <= 2:
        kind = "count update within 2 min before (follows)"
    elif ga <= 5:
        kind = "no update in prior 2 min; one within 5 min after (Kalshi first)"
    else:
        kind = "no count update within 2 min before or 5 min after"
    jrows.append({"jump_mid_et": mid.tz_convert(ET).strftime("%m-%d %H:%M:%S"), "move_pts": round(a1_ - a0, 1),
                  "min_since_last_update": round(gb, 1), "last_update_news": round(prev.news_ens.iloc[0], 1) if len(prev) else np.nan,
                  "min_to_next_update": round(ga, 1), "next_update_news": round(nxt.news_ens.iloc[0], 1) if len(nxt) else np.nan,
                  "kind": kind})
J = pd.DataFrame(jrows)
J["same_direction_as_last_update"] = np.sign(J.move_pts) == np.sign(J.last_update_news)
J.to_csv("probe2/leadlag_kalshi_jumps.csv", index=False)
# chance baseline: how often does a random moment have a count update within the previous 2 min?
rt = T0 + pd.to_timedelta(rng.uniform(0, (T1 - T0).total_seconds(), 20000), unit="s")
last_before = np.searchsorted(ev.t.to_numpy(), rt.to_numpy(), side="right") - 1
gap = np.where(last_before >= 0, (rt.to_numpy() - ev.t.to_numpy()[np.maximum(last_before, 0)]) / np.timedelta64(1, "m"), np.inf)
BASE2 = float(np.mean(gap <= 2))

# ---------------------------------------------------------------- report
pd.set_option("display.width", 220)
print("\n1. cross-correlation, peak lag (positive = Kalshi after the count):")
for col in ("news_ens", "news_p2", "news_margin_k"):
    for se in ("1-min mid", "10-s trades"):
        z = X[(X.news == col) & (X.series == se)].dropna()
        r = z.loc[z["corr"].idxmax()]
        print(f"   {col:14s} {se:12s} peak at {r.lag_min:+5.1f} min, r = {r['corr']:.3f}")
print(f"   null 95% |r| (1-min): {np.median(null1):.3f}")
print("\n2. distributed lag: Kalshi pts per pt of news")
print(DLT[DLT.lag_min.astype(str).str.contains("sum|share")].round(3).to_string(index=False))
print("   lag coefficients (news_ens):")
z = DLT[(DLT.news == "news_ens") & ~DLT.lag_min.astype(str).str.contains("sum|share")]
print("   " + "  ".join(f"{int(L):+d}:{c:+.2f}" for L, c in zip(z.lag_min, z.coef)))
print("\n4. Kalshi's biggest 2-min moves (>= 8 pts) and the count updates around them:")
print(J.to_string(index=False))
print(f"   chance baseline: a random moment in the window has a count update within the previous 2 min {BASE2:.0%} of the time; "
      f"observed for Kalshi's big moves: {(J.min_since_last_update <= 2).mean():.0%} ({(J.min_since_last_update <= 2).sum()}/{len(J)})")
print(f"\n3. isolated big updates (news >= 5 pts, nothing >= 2 pts within 5 min): {len(big)}")
print(ev.loc[close, ["t_et", "colom_minus_hs", "news_ens", "news_margin_k", "k_mid_pre5", "k_mid_post5", "half_move_min"]]
      .round(2).to_string(index=False))

# ---------------------------------------------------------------- plot
INK, INK2, GRID, SURF, BLUE, ORNG = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb", "#2a78d6", "#d9480f"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
nb = len(big)
fig = plt.figure(figsize=(16, 9.6))
fig.patch.set_facecolor(SURF)
gs = fig.add_gridspec(2, 6, height_ratios=[1.15, 1], hspace=0.55, wspace=0.6)
a1, a2 = fig.add_subplot(gs[0, :3]), fig.add_subplot(gs[0, 3:])
for a in (a1, a2):
    a.set_facecolor(SURF); a.grid(color=GRID, lw=0.8); a.axvline(0, color=INK, lw=0.9)
    a.axvspan(-0.5, 0, color=INK2, alpha=0.12, lw=0)
z1 = X[(X.news == "news_ens") & (X.series == "1-min mid")]
z10 = X[(X.news == "news_ens") & (X.series == "10-s trades")]
a1.fill_between(lags1, -null1, null1, color=INK2, alpha=0.12, lw=0)
a1.plot(z10.lag_min, z10["corr"], color=ORNG, lw=1.1, label="Kalshi trades, 10-s bins")
a1.plot(z1.lag_min, z1["corr"], "o-", color=BLUE, ms=3, lw=1.4, label="Kalshi mid, 1-min")
a1.set_xlim(-20, 20); a1.set_xlabel("lag (min): + = Kalshi moves after civicAPI sees the count")
a1.set_ylabel("correlation of Kalshi change with count news")
a1.set_title("1. Cross-correlation (grey: 95% range under random timing)", loc="left", fontsize=10.5)
a1.legend(fontsize=8, frameon=False, loc="upper left")
lags, c, lo, hi = cum["news_ens"]
a2.fill_between(lags, lo, hi, color=BLUE, alpha=0.18, lw=0)
a2.plot(lags, c, "o-", color=BLUE, ms=3.5, lw=1.8, label="news = change in models' average P")
lags_m, c_m, _, _ = cum["news_p2"]
a2.plot(lags_m, c_m, "--", color=ORNG, lw=1.2, label="news = hierarchical model alone")
a2.axhline(0, color=INK2, lw=0.6)
a2.set_xlabel("lag (min): + = Kalshi moves after civicAPI sees the count")
a2.set_ylabel("cumulative Kalshi move per point of news")
a2.set_title("2. Distributed-lag response, cumulative from -10 min (95% block bootstrap)", loc="left", fontsize=10.5)
a2.legend(fontsize=8, frameon=False, loc="upper left")
for j, i in enumerate([b_ for b_ in close if abs(ev.loc[b_, "news_ens"]) >= 10 or b_ == flip_i][:2]):
    a = fig.add_subplot(gs[1, 2 * j:2 * j + 2])
    r = ev.loc[i]
    a.set_facecolor(SURF); a.grid(color=GRID, lw=0.8)
    a.axvspan(-0.5, 0, color=INK2, alpha=0.12, lw=0)
    a.axvline(0, color=INK, lw=0.9)
    a.plot(taus, paths[i], color=BLUE, lw=1.5)
    if np.isfinite(half[i]):
        a.axvline(half[i], color=ORNG, lw=1, ls="--")
    for t_ in ev.t[(ev.t - r.t).abs() <= pd.Timedelta(minutes=10)]:
        if t_ != r.t:
            a.axvline((t_ - r.t).total_seconds() / 60, color=INK2, lw=0.6, ls=":")
    a.set_title(("the flip, " if i == flip_i else "biggest isolated update, ") +
                f"{r.t.tz_convert(ET).strftime('%-I:%M:%S %p')}: margin {int(r.colom_minus_hs):+,}\n"
                f"news {r.news_ens:+.1f} pts" + (f", half-move {half[i]:+.1f} min" if np.isfinite(half[i]) else ""),
                loc="left", fontsize=8.5)
    a.set_xlabel("min from civicAPI first-seen", fontsize=8)
    if j == 0:
        a.set_ylabel("Kalshi trade price (%)")
aj = fig.add_subplot(gs[1, 4:])
aj.set_facecolor(SURF); aj.grid(color=GRID, lw=0.8)
yy = np.arange(len(J))[::-1]
aj.barh(yy, J.min_since_last_update, color=[BLUE if v <= 2 else ORNG for v in J.min_since_last_update], height=0.6)
aj.axvline(2, color=INK, lw=0.8, ls="--")
aj.set_yticks(yy, [f"{r.jump_mid_et[6:]} ({r.move_pts:+.0f})" for r in J.itertuples()], fontsize=7.5)
aj.set_xlabel(f"min since the last count update (chance of <= 2 min: {BASE2:.0%})", fontsize=8)
aj.set_title("4. Kalshi's biggest 2-min moves (>= 8 pts):\nhow long after a count update? (orange: > 2 min)", loc="left", fontsize=8.5)
fig.suptitle("MS Senate 2026, election night count (9:45pm-1:30am ET): does Kalshi move before or after each count update?",
             x=0.01, ha="left", fontsize=13)
fig.text(0.01, 0.005, "Bottom left: Kalshi trade price (volume-weighted, 15-s bins) around two updates; dotted = other count "
         "updates, dashed orange = half-move time. Grey strip: civicAPI's ~30 s poll window (the count can be up to "
         "~30 s older than civicAPI's time).", fontsize=8, color=INK2)
fig.subplots_adjust(left=0.05, right=0.99, top=0.9, bottom=0.08)
fig.savefig("probe2/plots/ms_leadlag.png", dpi=150, facecolor=SURF)
print("saved probe2/plots/ms_leadlag.png")
