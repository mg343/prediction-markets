# Step: Ticker strip: MS figure redrawn with corrected NYT stars. Status: tool.  Index: SCRIPTS.md
"""Mississippi models-vs-Kalshi plot with the information-update ticker strip and corrected NYT stars (testbed copy).

The main-folder plot (../plots/ms_models_vs_kalshi.png) is left as is. This redraws the same figure from the saved model
output (../data/ms_models_by_update.csv, read only; nothing is rerun or rewritten in the main folder) using
models.panel unchanged, then:
  - replaces the in-panel update ticks with the ticker strip (ticker.py);
  - NYT stars: NYT's own per-candidate win_probability for Colom. ../models.py (nyt2026) reads margin_quantile[2] as
    Colom's margin, but margin_quantile is the margin of NYT's ranking-1 candidate (Hyde-Smith at both model runs),
    so the main-folder stars show Hyde-Smith's chance (about 75% and 62%) instead of Colom's (24.6% and 38.1%).
Outputs: probe2/plots/ms_models_vs_kalshi_ticker.png, probe2/plots/ms_model_simple_vs_kalshi_ticker.png
Usage: .venv/bin/python ms_ticker.py
"""
import glob
import json
import os
import sys

import pandas as pd

sys.path.insert(0, os.path.abspath(".."))
import models as MD                                                   # noqa: E402
import data as D                                                      # noqa: E402
import ticker as TK                                                   # noqa: E402

import matplotlib.pyplot as plt                                       # noqa: E402
import matplotlib.dates as mdates                                     # noqa: E402
from matplotlib.lines import Line2D                                   # noqa: E402
from matplotlib.patches import Patch                                  # noqa: E402

ET = D.ET


def nyt2026_fixed():
    rows = []
    for f in sorted(glob.glob(os.path.join(D.RAW, "nyt", "2026*.json"))):
        try:
            race = next(r for r in json.load(open(f))["races"] if r["nyt_id"] == D.NYT_RACE)
        except Exception:
            continue
        st = next(u for u in race["reporting_units"] if u["level"] == "state")
        p = None
        if (race.get("model_settings") or {}).get("model_status") == "active":
            p = next(((c.get("nyt_model_estimates") or {}).get("win_probability") for c in st["candidates"]
                      if c["nyt_id"] == "colom-s"), None)
        cap = pd.Timestamp(os.path.basename(f)[:14], tz="UTC")
        end = (race.get("model_settings") or {}).get("end_time")
        rows.append({"t": cap, "ap_expected": st.get("total_expected_vote"), "nyt_p": p,
                     "t_model": min(cap, pd.Timestamp(end)) if end else cap,
                     "run": (st.get("nyt_model_estimates") or {}).get("source_run_id")})
    return pd.DataFrame(rows).sort_values("t").reset_index(drop=True)


def events(nyt=None, end=D.KALSHI_CLOSE):
    nyt = nyt2026_fixed() if nyt is None else nyt
    cc = MD.counts()
    cc = cc[cc.t <= end].assign(n=cc.c + cc.h + cc.p)
    ev = TK.count_events(cc)
    ap = nyt.dropna(subset=["ap_expected"])
    ev += [(t, "ap") for t in ap[ap.ap_expected.diff().fillna(1) != 0].t if t <= end]
    ev += [(t, "nyt") for t in nyt[nyt.nyt_p.notna()].drop_duplicates("run").t_model]
    for f in sorted(glob.glob("../data/raw/nyt/2026*_results-senate.json"))[-1:]:
        r = next(r for r in json.load(open(f))["races"] if r["nyt_id"] == D.NYT_RACE)
        for w in (r.get("outcome") or {}).get("winner_accepted_at") or []:
            ev.append((pd.Timestamp(w), "call"))
    return sorted(ev)


def draw(out, nyt, k, which, path, title, ev):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": D.INK2, "axes.labelcolor": D.INK2,
                         "xtick.color": D.INK2, "ytick.color": D.INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(15, 8.6), gridspec_kw={"width_ratios": [1.7, 1], "wspace": 0.03})
    fig.patch.set_facecolor(D.SURF)
    t1, t2 = mdates.MinuteLocator(byminute=[0, 30], tz=ET), mdates.HourLocator(byhour=range(0, 24, 3), tz=ET)
    MD.panel(a1, out, nyt, k, which, *MD.ZOOM, t1, True)
    MD.panel(a2, out, nyt, k, which, *MD.REST, t2, False)
    fmt = mdates.DateFormatter("%-I:%M %p\n%b %-d", tz=ET)
    for a in (a1, a2):
        TK.drop_bottom_ticks(a)
    rows = TK.rows_in(ev, MD.ZOOM[0], MD.REST[1])
    s1 = TK.strip(a1, ev, *MD.ZOOM, t1, fmt, rows=rows)
    TK.strip(a2, ev, *MD.REST, t2, fmt, label_rows=False, rows=rows)
    s1.set_xticks([v for v in s1.get_xticks() if v < mdates.date2num(MD.ZOOM[1]) - 1e-6])
    a1.set_title("9:30pm - 1:30am ET: where ~80 count updates land", loc="left", fontsize=10, color=D.INK2)
    a2.set_title("1:30am - 6pm ET Nov 4", loc="left", fontsize=10, color=D.INK2)
    fig.suptitle(title, x=0.01, ha="left", fontsize=13, color=D.INK)
    handles = [Line2D([], [], color=D.KAL, lw=2.2, label="Kalshi: chance Colom wins")]
    handles += [Line2D([], [], color=MD.MCOL[j], lw=1.4, marker="o", ms=3, label=MD.NAMES[j] + ("*" if j == 3 else "") + ": P(Colom wins)")
                for j in which]
    if len(which) > 1:
        handles.append(Line2D([], [], ls="", marker="*", ms=13, mfc=MD.NYTC, mec=D.INK,
                              label="NYT live model: its own P(Colom wins), at run time (last run 3am)"))
    handles += [Patch(color=D.INK2, alpha=0.22, label="band: 90% range when counties are resampled")]
    if 3 in which:
        handles.append(Patch(color=MD.MCOL[3], alpha=0.22, label="*conformal band: 50% range, not 90% (see note)"))
    handles += [Patch(color=D.COLOM, alpha=0.26, label="Colom % of votes counted"),
                Patch(color=D.HYDE, alpha=0.26, label="Hyde-Smith %"), Patch(color=D.PINK, alpha=0.26, label="Pinkins %")]
    handles += TK.legend_handles(rows)
    fig.legend(handles=handles, loc="lower center", bbox_to_anchor=(0.5, 0.045), ncol=3, fontsize=8.2, frameon=False)
    fig.text(0.01, 0.008, "Models use only what was public at each update: civicAPI county counts, 2024 and 2020 results, "
             "AP's expected vote. Lines join the updates linearly. Kalshi: SENATEMS-26-D mid, 1-min. Times ET. "
             "Ticker strip: when each kind of public information arrived.", fontsize=7.5, color=D.INK2)
    if 3 in which:
        fig.text(0.01, 0.026, "*The conformal model learns only from counties that are fully counted. Before about 1am only a "
                 "handful were, so its band shows the 50% range (the 90% range is in data/ms_models_by_update.csv).",
                 fontsize=7.5, color=D.INK2)
    fig.subplots_adjust(left=0.055, right=0.975, top=0.9, bottom=0.27)
    fig.savefig(path, dpi=150, facecolor=D.SURF)
    plt.close(fig)
    print("saved", path)


def main():
    out = pd.read_csv("../data/ms_models_by_update.csv")
    out["t_utc"] = pd.to_datetime(out.t_utc, utc=True)
    nyt = nyt2026_fixed()
    k = D.pull_kalshi().set_index("time_utc").kalshi_colom_pct / 100
    ev = events(nyt)
    print("NYT runs (fixed):", nyt.dropna(subset=["nyt_p"]).drop_duplicates("run")[["t_model", "nyt_p"]].to_string(index=False))
    print("ticker events:", pd.Series([e[1] for e in ev]).value_counts().to_dict())
    draw(out, nyt, k, [1, 2, 3], "probe2/plots/ms_models_vs_kalshi_ticker.png",
         "Mississippi Senate 2026, election night: public models vs Kalshi, at each count update", ev)
    draw(out, nyt, k, [1], "probe2/plots/ms_model_simple_vs_kalshi_ticker.png",
         "Mississippi Senate 2026, election night: simple county model vs Kalshi, at each count update", ev)


if __name__ == "__main__":
    main()
