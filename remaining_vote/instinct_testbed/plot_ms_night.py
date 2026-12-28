# Step: Round 4: first look at the MS count vs the price. Status: superseded by ../data.py and leadlag.py.  Index: SCRIPTS.md
"""MS Senate election night: civicAPI count (margin, % reporting) vs Kalshi Colom price, ET axis.
Also runs a simple event study: Kalshi mid moves around each civicAPI count update.
Usage: .venv/bin/python plot_ms_night.py"""
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

ET = "America/New_York"
T0, T1 = pd.Timestamp("2026-11-04 01:00", tz="UTC"), pd.Timestamp("2026-11-04 09:00", tz="UTC")  # 8pm-4am ET
GAP = (pd.Timestamp("2026-11-04 05:56:37", tz="UTC"), pd.Timestamp("2026-11-04 08:03:50", tz="UTC"))

# palette (validated default instance): blue series, orange accent, neutral inks
BLUE, ORANGE, INK, INK2, GRID, SURF = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"

a = pd.read_csv("probe2/aligned_ms_civicapi_kalshi.csv", parse_dates=["t"])
s = pd.read_csv("probe2/civicapi/series_81004.csv")
pct = s[s.region == "__STATE__"].groupby("snapshot_utc").pct_reporting.first()
pct.index = pd.to_datetime(pct.index, utc=True)
a = a.set_index("t").join(pct.rename("pct")).reset_index()
night = a[(a.t >= T0) & (a.t <= T1)].copy()

c = json.load(open("kalshi/candles_SENATEMS-26-D_night_1m.json"))
k = pd.DataFrame([{"t": pd.to_datetime(x["end_period_ts"], unit="s", utc=True),
                   "bid": float(x["yes_bid"]["close_dollars"]), "ask": float(x["yes_ask"]["close_dollars"])} for x in c])
k = k.sort_values("t").set_index("t")
k["mid"] = (k.bid + k.ask) / 2
km = k.loc[T0:T1]

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(11, 8.6), sharex=True, gridspec_kw={"height_ratios": [3, 1.4, 3]})
fig.patch.set_facecolor(SURF)
for ax in (ax1, ax2, ax3):
    ax.set_facecolor(SURF)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.axvspan(GAP[0], GAP[1], color="#f0efec", zorder=0)
    ax.axvline(night.t.iloc[0], color=INK2, lw=0.8, ls=":")

# --- panel 1: margin
ax1.step(night.t, night.margin_colom / 1000, where="post", color=BLUE, lw=2)
ax1.plot(night.t, night.margin_colom / 1000, "o", ms=3.5, color=BLUE, mec=SURF, mew=0.8)
ax1.axhline(0, color=INK2, lw=1)
ax1.set_ylabel("Colom lead\n(thousands of votes)")
ax1.set_title("Mississippi Senate, election night: civicAPI count vs Kalshi price (times ET)", loc="left",
              fontsize=12.5, color=INK, pad=10)
for t, lab, dy in [("2026-11-04 05:56:37", "12:56 am  Colom +28", 9), ("2026-11-04 08:03:50", "3:03 am  Colom +43", 9)]:
    t = pd.Timestamp(t, tz="UTC"); m = night.loc[(night.t - t).abs().idxmin(), "margin_colom"] / 1000
    ax1.annotate(lab, (t, m), xytext=(0, dy), textcoords="offset points", fontsize=9, color=INK,
                 ha="right" if "12:56" in lab else "center", va="bottom",
                 arrowprops=dict(arrowstyle="-", color=INK2, lw=0.8))
    ax1.plot([t], [m], "o", ms=7, color=ORANGE, mec=SURF, mew=1.2, zorder=5)
ax1.text(GAP[0] + (GAP[1] - GAP[0]) / 2, -27, "no civicAPI update\nfor 127 min", ha="center", va="center",
         fontsize=9, color=INK2)
ax1.text(night.t.iloc[0] - pd.Timedelta(minutes=3), -20, "first civicAPI snapshot\n9:52 pm, 41% reporting\n(no count data before) ", fontsize=8.5, color=INK2, va="center", ha="right")
ax1.set_ylim(-36, 6)

# --- panel 2: % reporting
ax2.step(night.t, night.pct, where="post", color=BLUE, lw=2)
ax2.plot(night.t, night.pct, "o", ms=3, color=BLUE, mec=SURF, mew=0.6)
ax2.set_ylabel("% reporting\n(civicAPI)")
ax2.set_ylim(30, 100); ax2.set_yticks([40, 60, 80, 100])

# --- panel 3: Kalshi
ax3.fill_between(km.index, km.bid * 100, km.ask * 100, color=BLUE, alpha=0.18, lw=0, step="post")
ax3.step(km.index, km.mid * 100, where="post", color=BLUE, lw=1.6)
ax3.set_ylabel("Kalshi: Colom wins\n(mid price, ¢; band = bid–ask)")
ax3.set_ylim(0, 100); ax3.set_yticks([0, 25, 50, 75, 100])
for t in night.t:  # rug of count updates
    ax3.plot([t, t], [0, 4], color=INK2, lw=0.8)
ax3.text(T1, 6, "ticks = civicAPI count updates ", fontsize=8.5, color=INK2, ha="right")
for t, lab in [("2026-11-04 05:56:37", "60¢"), ("2026-11-04 08:03:50", "78¢")]:
    t = pd.Timestamp(t, tz="UTC"); m = k.mid.asof(t) * 100
    ax3.plot([t], [m], "o", ms=7, color=ORANGE, mec=SURF, mew=1.2, zorder=5)
    ax3.annotate(lab, (t, m), xytext=(6, -12), textcoords="offset points", fontsize=9, color=INK)

ax3.xaxis.set_major_locator(mdates.HourLocator(tz=ET))
ax3.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p", tz=ET))
ax3.set_xlim(T0, T1)
ax3.set_xlabel("Nov 3 → Nov 4, 2026 (ET)")
fig.text(0.01, 0.005, "Count: civicAPI race 81004 (timestamps = first seen by civicAPI, ~0–5 min after source). "
         "Price: Kalshi SENATEMS-26-D 1-min candles.", fontsize=8, color=INK2)
fig.tight_layout(rect=(0, 0.02, 1, 1))
fig.savefig("plots/ms_count_vs_kalshi.png", dpi=160, facecolor=SURF)
print("saved plots/ms_count_vs_kalshi.png")

# --- event study: Kalshi mid move around each count update (signed by direction of margin change)
ev = night.copy()
ev["dmargin"] = ev.margin_colom.diff()
ev = ev.dropna(subset=["dmargin"])
ev = ev[ev.dmargin != 0]
mid = k.mid
def mv(t, a_, b_):
    return (mid.asof(t + pd.Timedelta(minutes=b_)) - mid.asof(t + pd.Timedelta(minutes=a_))) * 100
rows = []
for _, r in ev.iterrows():
    sg = np.sign(r.dmargin)
    rows.append({"t": r.t, "dmargin": r.dmargin,
                 **{w: sg * mv(r.t, *rng) for w, rng in
                    {"-10..-5": (-10, -5), "-5..0": (-5, 0), "0..+5": (0, 5), "+5..+10": (5, 10)}.items()}})
E = pd.DataFrame(rows)
E.to_csv("plots/ms_event_study.csv", index=False)
print(f"events={len(E)}  (signed so + = price moved toward the candidate the update favored)")
print(E[["-10..-5", "-5..0", "0..+5", "+5..+10"]].agg(["mean", "median"]).round(2).to_string())
print("share of events with signed move > 0:", (E[["-10..-5", "-5..0", "0..+5", "+5..+10"]] > 0).mean().round(2).to_dict())
big = E.reindex(E.dmargin.abs().sort_values(ascending=False).index).head(8)
big["t_et"] = big.t.dt.tz_convert(ET).dt.strftime("%-I:%M %p")
print(big[["t_et", "dmargin", "-10..-5", "-5..0", "0..+5", "+5..+10"]].round(1).to_string(index=False))
# minute-level cross-correlation: d(mid) vs d(margin) at lags (positive lag = price after count)
g = pd.DataFrame({"m": night.set_index("t").margin_colom.resample("1min").last().ffill()}).join(k.mid.resample("1min").last())
g = g.loc[night.t.iloc[0].floor("min"):GAP[0].ceil("min")].diff().dropna()
xc = {L: round(g.m.corr(g.mid.shift(-L)), 2) for L in range(-6, 7)}
print("xcorr d(margin)_t vs d(mid)_{t+L}:", xc)
