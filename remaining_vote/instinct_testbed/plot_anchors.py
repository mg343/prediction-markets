# Step: Round 6: compares anchors, civicAPI and Kalshi. Result: civicAPI can be trusted. Status: current.  Index: SCRIPTS.md
"""Anchors vs civicAPI vs Kalshi, MS Senate 2026, Nov 4 -> Nov 17.
Writes probe2/anchor_vs_civicapi_vs_kalshi.csv (one row per anchor) and probe2/plots/ms_anchors_civicapi_kalshi.png.
'Nearest' civicAPI / Kalshi values are taken AS OF the anchor's capture time (latest value at or before capture),
so every comparison uses only what was public by the capture time.
Usage: .venv/bin/python plot_anchors.py   (after build_anchors.py and build_ms_grid.py)"""
import json, os
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.lines import Line2D

ET = "America/New_York"
KALSHI_CLOSE = pd.Timestamp("2026-11-11 23:04:39", tz="UTC")
AP_CALL = pd.Timestamp("2026-11-11 22:59:11", tz="UTC")
X0, X1 = pd.Timestamp("2026-11-04 01:00", tz="UTC"), pd.Timestamp("2026-11-17 05:00", tz="UTC")
BLUE, ORANGE, INK, INK2, GRID, SURF = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb"

A = pd.read_csv("probe2/nyt_ap_anchors.csv")
A["cap"] = pd.to_datetime(A.anchor_captured_at, utc=True)
A["upd"] = pd.to_datetime(A.anchor_data_updated_at, utc=True)

s = pd.read_csv("probe2/civicapi/series_81004.csv")
st = s[s.region == "__STATE__"].pivot_table(index="snapshot_utc", columns="candidate", values="votes", aggfunc="first")
st.index = pd.to_datetime(st.index, utc=True)
st["margin"] = st["Scott Colom"] - st["Cindy Hyde-Smith"]

c = json.load(open("kalshi/candles_SENATEMS-26-D_ext_1m.json")) + json.load(open("kalshi/candles_SENATEMS-26-D_night_1m.json"))
k = pd.DataFrame([{"t": pd.to_datetime(x["end_period_ts"], unit="s", utc=True), "bid": float(x["yes_bid"]["close_dollars"]),
                   "ask": float(x["yes_ask"]["close_dollars"])} for x in c]).drop_duplicates("t").set_index("t").sort_index()
k["mid"] = (k.bid + k.ask) / 2

# ---- table
fmt = lambda t: t.tz_convert(ET).strftime("%m-%d %H:%M ET") if pd.notna(t) else ""
rows = []
for _, r in A.sort_values("cap").iterrows():
    cv = st.loc[:r.cap].iloc[-1]
    open_ = r.cap <= KALSHI_CLOSE
    kt = k.loc[:r.cap].index[-1] if open_ else None
    rows.append({"anchor_id": r.anchor_id, "capture_time_et": fmt(r.cap), "internal_updated_et": fmt(r.upd),
                 "anchor_margin_colom": int(r.anchor_margin_colom),
                 "civicapi_margin_asof_capture": int(cv.margin), "civicapi_first_seen_et": fmt(cv.name),
                 "anchor_minus_civicapi": int(r.anchor_margin_colom - cv.margin),
                 "kalshi_colom_mid_asof_capture": round(k.mid[kt], 4) if open_ else None,
                 "kalshi_candle_end_et": fmt(kt) if open_ else "market closed 11-11 18:04 ET (settled YES $1.00)",
                 "nyt_model_colom_win_prob": r.anchor_nyt_model_colom_win_prob,
                 "nyt_model_run_et": fmt(pd.Timestamp(r.anchor_nyt_model_updated_at)) if pd.notna(r.anchor_nyt_model_updated_at) else ""})
T = pd.DataFrame(rows)
T.to_csv("probe2/anchor_vs_civicapi_vs_kalshi.csv", index=False)
pd.set_option("display.width", 250)
print(T.to_string(index=False))

# ---- plot: stacked panels on one ET time axis (no twin axis; see methodology note)
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=(12, 9.6), sharex=True, gridspec_kw={"height_ratios": [2.4, 2.4, 2.6]})
fig.patch.set_facecolor(SURF)
MK = {"nyt_statewide_embed": "o", "nyt_national_senate": "s", "nyt_state_page_county": "D"}
cv = st.loc[X0:X1]
for ax, ylim, ttl in [(ax1, (-36, 10), "full range"), (ax2, (-0.4, 9), "zoom: Colom ahead")]:
    ax.set_facecolor(SURF); ax.grid(axis="y", color=GRID, lw=0.8)
    ax.step(cv.index, cv.margin / 1000, where="post", color=BLUE, lw=1.8, zorder=2)
    ax.plot(cv.index, cv.margin / 1000, "o", ms=2.6, color=BLUE, mec=SURF, mew=0.5, zorder=2)
    ax.axhline(0, color=INK2, lw=1)
    for _, r in A.iterrows():
        m = r.anchor_margin_colom / 1000
        ax.plot([r.upd, r.cap], [m, m], color=ORANGE, lw=0.8, alpha=0.6, zorder=3)
        ax.plot(r.upd, m, MK[r.anchor_kind], ms=6, mfc="none", mec=ORANGE, mew=1, alpha=0.6, zorder=3)
        ax.plot(r.cap, m, MK[r.anchor_kind], ms=8, color=ORANGE, mec=SURF, mew=1, zorder=4)
    ax.set_ylim(*ylim); ax.axvline(AP_CALL, color=INK2, lw=0.8, ls="--")
ax1.set_ylabel("Colom lead\n(thousands of votes)")
ax2.set_ylabel("Colom lead, zoomed\n(thousands of votes)")
ax1.set_title("Mississippi Senate: civicAPI count, NYT/AP anchors, and Kalshi (times ET)", loc="left", fontsize=12.5, color=INK, pad=10)
ax2.annotate("NYT embed anchors Nov 5–11 sit 71 votes\nbelow civicAPI (Colom −102, Hyde-Smith −31)",
             (A.cap.iloc[5], A.anchor_margin_colom.iloc[5] / 1000), xytext=(18, -46), textcoords="offset points",
             fontsize=8.5, color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
ax2.annotate("NYT final (Nov 16) +8,031;\ncivicAPI still +7,587 until Nov 17 3:42 UTC",
             (A.cap.iloc[-1], A.anchor_margin_colom.iloc[-1] / 1000), xytext=(-170, -95), textcoords="offset points",
             fontsize=8.5, color=INK2, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
ax1.text(AP_CALL, -6, " AP call (Colom)\n Nov 11 5:59 pm", fontsize=8.5, color=INK2, va="top")

ax3.set_facecolor(SURF); ax3.grid(axis="y", color=GRID, lw=0.8)
km = k.loc[X0:KALSHI_CLOSE]
ax3.fill_between(km.index, km.bid * 100, km.ask * 100, color=BLUE, alpha=0.18, lw=0, step="post")
ax3.step(km.index, km.mid * 100, where="post", color=BLUE, lw=1.2)
ax3.axvline(KALSHI_CLOSE, color=INK2, lw=0.8, ls="--")
ax3.text(KALSHI_CLOSE, 50, "  market closed\n  Nov 11 6:04 pm,\n  settled YES", fontsize=8.5, color=INK2, va="center")
nm = A.dropna(subset=["anchor_nyt_model_colom_win_prob"])
ax3.plot(nm.cap, nm.anchor_nyt_model_colom_win_prob * 100, "x", ms=7, mew=1.6, color=INK, zorder=4)
ax3.annotate("NYT model (in anchor JSON): Colom 38%,\nfrozen since its last run 3:08 am Nov 4",
             (nm.cap.iloc[4], 38.11), xytext=(10, -40), textcoords="offset points", fontsize=8.5, color=INK2,
             arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
ax3.set_ylim(0, 100); ax3.set_yticks([0, 25, 50, 75, 100])
ax3.set_ylabel("P(Colom wins), %\nKalshi mid (band = bid–ask)")
ax3.xaxis.set_major_locator(mdates.DayLocator(tz=ET))
ax3.xaxis.set_major_formatter(mdates.DateFormatter("%b %-d", tz=ET))
ax3.set_xlim(X0, X1)

leg = [Line2D([], [], color=BLUE, lw=1.8, marker="o", ms=3, label="civicAPI statewide (first-seen time)"),
       Line2D([], [], ls="", marker="o", ms=8, color=ORANGE, label="NYT embed anchor, at capture time"),
       Line2D([], [], ls="", marker="s", ms=8, color=ORANGE, label="NYT national Senate feed, at capture"),
       Line2D([], [], ls="", marker="D", ms=8, color=ORANGE, label="NYT state page (county-level), at capture"),
       Line2D([], [], ls="", marker="o", ms=6, mfc="none", mec=ORANGE, label="same anchor at its internal updated time")]
ax1.legend(handles=leg, loc="lower right", fontsize=8.5, frameon=False)
ax3.legend(handles=[Line2D([], [], color=BLUE, lw=1.2, label="Kalshi SENATEMS-26-D mid"),
                    Line2D([], [], ls="", marker="x", ms=7, mew=1.6, color=INK, label="NYT model Colom win prob, at anchor capture")],
           loc="lower right", fontsize=8.5, frameon=False)
fig.text(0.01, 0.005, "Anchors: Wayback captures of NYT/AP JSON; only treated as public from capture time. "
         "Kalshi: public API 1-min candles. Dashed lines: AP call / market close.", fontsize=8, color=INK2)
fig.tight_layout(rect=(0, 0.02, 1, 1))
os.makedirs("probe2/plots", exist_ok=True)
fig.savefig("probe2/plots/ms_anchors_civicapi_kalshi.png", dpi=150, facecolor=SURF)
print("saved probe2/plots/ms_anchors_civicapi_kalshi.png")
