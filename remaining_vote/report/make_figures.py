"""Figures for report.tex. Reads cached data only (nothing is downloaded if the caches exist).

  fig1_ms.png        Mississippi Senate 2026: Kalshi and three public county models over the night and next day,
                     with the NYT live model's own P(Colom wins) (corrected: the main-folder plot shows Hyde-Smith's).
  fig2_contrast.png  Two panels. Left: Mississippi, only county counts public; the market gets to near-certainty
                     first and the county model catches up later. Right: Pennsylvania 2024, ballot types public; the
                     ballot-type model gets there first and Kalshi follows about three hours later.

Inputs (all cached, gitignored):
  ../data/ms_models_by_update.csv               public MS models at each count update (../models.py)
  ../data/raw/kalshi, ../data/raw/nyt           MS Kalshi candles and NYT results captures (../data.py)
  ../instinct_testbed/probe2/ballot_type_pa_allcaptures.csv   PA ballot-type model (ballot_type_pa_checks.py)
  ../instinct_testbed/kalshi/pa2024/            PA Kalshi candles (pa2024_core.py)
Crossing times for Polymarket and the NYT model in PA are from FINDINGS.md (Polymarket check, 2026-12-27).

Usage (from this folder): ../instinct_testbed/.venv/bin/python make_figures.py
"""
import contextlib
import glob
import io
import json
import os
import sys

import pandas as pd
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TB = os.path.join(ROOT, "instinct_testbed")
sys.path.insert(0, ROOT)
sys.path.insert(0, TB)
import data as D                                                      # noqa: E402
import pa2024_core as PA                                              # noqa: E402

import matplotlib                                                     # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                       # noqa: E402
import matplotlib.dates as mdates                                     # noqa: E402

ET = "America/New_York"
KAL, MOD = "#257de0", "#f47230"          # Kalshi blue, model orange (validated pair); other models grey
INK, INK2, GRID = "#222222", "#666666", "#e6e6e6"
SHADE = "#f2c200"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.titlesize": 11, "axes.titleweight": "bold"})


def et(s):
    return pd.Timestamp(s, tz=ET)


def save(fig, name):
    path = os.path.join(HERE, name)
    fig.savefig(path, dpi=200, facecolor="white")
    plt.close(fig)
    Image.open(path).convert("RGB").quantize(256).save(path, optimize=True)
    print("saved", name, os.path.getsize(path) // 1024, "KB")


# ---------- Mississippi data ----------
def ms_models():
    out = pd.read_csv(os.path.join(ROOT, "data", "ms_models_by_update.csv"))
    out["t"] = pd.to_datetime(out.t_utc, utc=True)
    return out


def ms_kalshi():
    with contextlib.redirect_stdout(io.StringIO()):
        k = D.pull_kalshi()
    return k.set_index("time_utc").kalshi_colom_pct / 100


def ms_nyt():
    """NYT live model's own P(Colom wins), one point per model run (fixes the flipped stars in ../models.py)."""
    rows = []
    for f in sorted(glob.glob(os.path.join(D.RAW, "nyt", "2026*.json"))):
        try:
            race = next(r for r in json.load(open(f))["races"] if r["nyt_id"] == D.NYT_RACE)
        except Exception:                                             # noqa: BLE001
            continue
        if (race.get("model_settings") or {}).get("model_status") != "active":
            continue
        st = next(u for u in race["reporting_units"] if u["level"] == "state")
        p = next(((c.get("nyt_model_estimates") or {}).get("win_probability") for c in st["candidates"]
                  if c["nyt_id"] == "colom-s"), None)
        cap = pd.Timestamp(os.path.basename(f)[:14], tz="UTC")
        end = (race.get("model_settings") or {}).get("end_time")
        rows.append({"t": min(cap, pd.Timestamp(end)) if end else cap, "p": p,
                     "run": (st.get("nyt_model_estimates") or {}).get("source_run_id")})
    d = pd.DataFrame(rows).dropna(subset=["p"])
    return d.drop_duplicates("run")


# ---------- Figure 1 ----------
def fig1():
    out, k, nyt = ms_models(), ms_kalshi(), ms_nyt()
    print("NYT runs:", [(t.tz_convert(ET).strftime("%H:%M"), round(p, 3)) for t, p in zip(nyt.t, nyt.p)])
    zoom = (et("2026-11-03 21:30"), et("2026-11-04 01:30"))
    rest = (zoom[1], et("2026-11-04 18:00"))
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10, 4.4), sharey=True,
                                 gridspec_kw={"width_ratios": [1.6, 1], "wspace": 0.04})
    models = [("p1", "Simple county model", MOD, "-", 1.6),
              ("p2", "County model with statewide swing", "#8a8a8a", "--", 1.1),
              ("p3", "Regression model on past results", "#8a8a8a", ":", 1.3)]
    for a, (x0, x1) in ((a1, zoom), (a2, rest)):
        a.axhline(50, color=INK2, lw=0.6, ls=(0, (1, 2)))
        kk = k[(k.index >= x0) & (k.index <= x1)]
        a.plot(kk.index, 100 * kk.values, color=KAL, lw=2.0, label="Kalshi")
        oo = out[(out.t >= x0 - pd.Timedelta(hours=3)) & (out.t <= x1 + pd.Timedelta(hours=3))]
        for col, name, c, ls, lw in models:
            a.plot(oo.t, 100 * oo[col], color=c, ls=ls, lw=lw, label=name, drawstyle="steps-post")
        nn = nyt[(nyt.t >= x0) & (nyt.t <= x1)]
        a.plot(nn.t, 100 * nn.p, ls="", marker="*", ms=13, mfc=SHADE, mec=INK, mew=0.7, label="NYT live model")
        a.set_xlim(x0, x1)
        a.set_ylim(0, 100)
        a.grid(axis="y", color=GRID, lw=0.6)
    a1.xaxis.set_major_locator(mdates.HourLocator(tz=ET))
    a1.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p", tz=ET))
    a2.xaxis.set_major_locator(mdates.HourLocator(byhour=[3, 6, 9, 12, 15, 18], tz=ET))
    a2.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p", tz=ET))
    a2.spines["left"].set_visible(False)
    a2.tick_params(axis="y", length=0)
    a1.set_ylabel("Chance Colom wins (%)")
    a1.set_title("Election night, Nov 3 (ET)", loc="left", fontsize=9.5, fontweight="normal", color=INK2)
    a2.set_title("Next day, Nov 4", loc="left", fontsize=9.5, fontweight="normal", color=INK2)
    noon = et("2026-11-04 12:42")
    a2.plot([noon, noon], [60, 87.5], color=INK, lw=0.9, ls=(0, (2, 1.5)))
    a2.text(et("2026-11-04 11:00"), 34, "12:42 pm: Colom leads by 65 votes.\nKalshi 89%; county models 59-67%",
            ha="center", fontsize=8.5, color=INK)
    a1.annotate("Count first shows\nColom ahead", xy=(et("2026-11-04 00:56"), 60), xytext=(et("2026-11-03 23:35"), 90),
                fontsize=8.5, color=INK, arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
    h, l = a1.get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, frameon=False, fontsize=8.5, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle("Mississippi Senate 2026: Kalshi and public county models, at each count update",
                 x=0.07, ha="left", fontsize=11.5, fontweight="bold", color=INK)
    fig.subplots_adjust(left=0.07, right=0.965, top=0.86, bottom=0.2)
    save(fig, "fig1_ms.png")


# ---------- Figure 2 ----------
def first_stay(s, thr):
    """First time from which s stays at or above thr."""
    below = s[s < thr]
    after = s[s.index > below.index.max()] if len(below) else s
    return after.index.min()


def fig2():
    out, k = ms_models(), ms_kalshi()
    with contextlib.redirect_stdout(io.StringIO()):
        kp = PA.get_kalshi()                                          # P(Trump wins PA)
    bt = pd.read_csv(os.path.join(TB, "probe2", "ballot_type_pa_allcaptures.csv"), parse_dates=["t"])
    bt["trump"] = 1 - bt.P

    fig, (L, R) = plt.subplots(1, 2, figsize=(10, 4.3), gridspec_kw={"wspace": 0.22})

    # Left: Mississippi, midnight to the evening of Nov 4 (Figure 1 shows the whole night).
    x0, x1 = et("2026-11-04 00:00"), et("2026-11-04 20:00")
    kk = k[(k.index >= x0) & (k.index <= x1)]
    mm = out[(out.t >= x0 - pd.Timedelta(hours=2)) & (out.t <= x1 + pd.Timedelta(hours=24))]
    m = mm.set_index("t").p1
    g0, g1 = et("2026-11-04 00:56"), out.loc[out.p1 >= 0.8, "t"].min()   # count first shows Colom ahead -> model reaches 80%
    print("MS gap:", g0.tz_convert(ET), "->", g1.tz_convert(ET))
    L.axvspan(g0, g1, color=SHADE, alpha=0.22, lw=0)
    L.plot(kk.index, 100 * kk.values, color=KAL, lw=2.0)
    L.plot(m.index, 100 * m.values, color=MOD, lw=1.8, drawstyle="steps-post", marker="o", ms=3)
    L.set_xlim(x0, x1)
    L.xaxis.set_major_locator(mdates.HourLocator(byhour=[0, 4, 8, 12, 16, 20], tz=ET))
    L.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p", tz=ET))
    L.set_ylabel("Chance the eventual winner wins (%)")
    L.set_title(label="Only county counts public: the market leads", loc="left", pad=16)
    L.text(0.0, 1.015, "Mississippi Senate 2026, Nov 4 (ET). Chance Colom wins.", transform=L.transAxes,
           fontsize=8.5, color=INK2, va="bottom")
    L.text(et("2026-11-04 04:00"), 89, "Kalshi", color=INK, fontsize=9, fontweight="bold")
    L.text(et("2026-11-04 04:00"), 52, "County-count model", color=INK, fontsize=9, fontweight="bold")
    L.text(g0 + (g1 - g0) / 2, 22, "Kalshi about 75-92%,\nmodel at 59% (about 13 hours).\nOnly two small count updates\narrived 1 am-noon, so the model\nhad little new to go on.", ha="center",
           fontsize=8.5, color=INK)

    # Right: Pennsylvania 2024.
    x0, x1 = et("2024-11-05 21:00"), et("2024-11-06 02:30")
    kk = kp[(kp.index >= x0) & (kp.index <= x1)]
    b = bt[(bt.t >= x0) & (bt.t <= x1)].set_index("t").trump
    t_model, t_kal = et("2024-11-05 22:12"), et("2024-11-06 01:20")
    R.axvspan(t_model, t_kal, color=SHADE, alpha=0.22, lw=0)
    R.axhline(95, color=INK2, lw=0.6, ls=(0, (2, 2)))
    R.plot(kk.index, 100 * kk.values, color=KAL, lw=2.0)
    R.plot(b.index, 100 * b.values, color=MOD, lw=1.8, marker="o", ms=3)
    for t, lab, y in ((et("2024-11-05 23:40"), "Polymarket\n11:40 pm", 79),
                      (et("2024-11-06 01:09"), "NYT model\n1:09 am", 79)):
        R.plot([t], [95], marker="v", ms=6, color=INK2, ls="")
        R.text(t, y, lab, ha="center", va="top", fontsize=7.5, color=INK2)
    R.annotate("Model\n10:12 pm", xy=(t_model, 95), xytext=(et("2024-11-05 21:28"), 86), fontsize=8, color=INK,
               ha="center", va="center", arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
    R.annotate("Kalshi\n1:20 am", xy=(t_kal, 95), xytext=(et("2024-11-06 02:05"), 79), fontsize=8, color=INK,
               ha="center", va="top", arrowprops=dict(arrowstyle="-", color=INK2, lw=0.7))
    R.text(et("2024-11-05 21:05"), 67.5, "Kalshi", color=INK, fontsize=9, fontweight="bold")
    R.text(et("2024-11-05 21:05"), 6, "Ballot-type model", color=INK, fontsize=9, fontweight="bold")
    R.text(t_model + (t_kal - t_model) / 2, 30, "Model above 95%,\nmarket not yet\n(about 3 hours)", ha="center",
           fontsize=8.5, color=INK)
    R.text(et("2024-11-05 21:46"), 46, "Early: few\nElection Day\nvotes in yet", fontsize=7.5,
           color=INK2, va="top")
    R.set_xlim(x0, x1)
    R.xaxis.set_major_locator(mdates.HourLocator(tz=ET))
    R.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p", tz=ET))
    R.set_title(label="Ballot types public: the model leads", loc="left", pad=16)
    R.text(0.0, 1.015, "Pennsylvania president 2024, Nov 5-6 (ET). Chance Trump wins.", transform=R.transAxes,
           fontsize=8.5, color=INK2, va="bottom")
    for a in (L, R):
        a.set_ylim(0, 103)
        a.set_yticks([0, 25, 50, 75, 95, 100] if a is R else [0, 25, 50, 75, 100])
        a.grid(axis="y", color=GRID, lw=0.6)
    fig.subplots_adjust(left=0.07, right=0.985, top=0.85, bottom=0.1)
    save(fig, "fig2_contrast.png")


if __name__ == "__main__":
    os.chdir(HERE)
    fig1()
    fig2()
