# Step: Round 30: the simple version of Round 29: one dot per wave of poll closings. Status: current. Index: SCRIPTS.md
"""When a wave of states closes its polls and starts counting, do the states still waiting move the same way?

For each wave of poll closings on election night (2024 and 2026 Kalshi; e.g. 7pm, 7:30pm, 8pm ET), from that wave's
close until the next wave closes:
  counting move = average change in the Democrat's price among all races already counting (polls closed by the start
                  of the window, still undecided at 3-97%). Main measure. The same average over only the wave that just
                  closed is kept as a second column (wave_only_move_pp);
  waiting move  = average change among races whose polls close later (competitive, 5-95%, at 5:55pm ET).
Nothing in the waiting states can have been counted during the window. One dot per wave; no hindsight needed.
Outputs: probe2/xwaves_simple.csv, plots/xwaves_simple.png
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

import xreplicate as XR
from xwave import races

ET = "America/New_York"
rows = []
for year, P in ((2024, XR.panel24()), (2026, XR.panel26())):
    R = races(P, year)
    base = (XR.YEARS[year] + pd.Timedelta(hours=17, minutes=55)).tz_convert("UTC")
    p55 = {r["race"]: XR.at(r["pD"], base) for r in R}
    waves = sorted({r["pc"] for r in R if r["pc"] > base})
    for a, b in zip(waves, waves[1:]):
        cnt, wave, wait = [], [], []
        for r in R:
            pa, pb = XR.at(r["pD"], a - pd.Timedelta(minutes=1)), XR.at(r["pD"], b - pd.Timedelta(minutes=1))
            if not (np.isfinite(pa) and np.isfinite(pb)):
                continue
            if r["pc"] <= a and 0.03 <= pa <= 0.97:
                cnt.append(100 * (pb - pa))
                if r["pc"] == a:
                    wave.append(100 * (pb - pa))
            elif r["pc"] >= b and 0.05 <= p55[r["race"]] <= 0.95:
                wait.append(100 * (pb - pa))
        if cnt and len(wait) >= 2:
            rows.append({"year": year, "wave_et": a.tz_convert(ET).strftime("%-I:%M"), "until_et": b.tz_convert(ET).strftime("%-I:%M"),
                         "counting_races": len(cnt), "counting_move_pp": np.mean(cnt),
                         "wave_only_move_pp": np.mean(wave) if wave else np.nan,
                         "waiting_races": len(wait), "waiting_move_pp": np.mean(wait)})
T = pd.DataFrame(rows)
T.to_csv("probe2/xwaves_simple.csv", index=False)
print(T.to_string(index=False, float_format=lambda v: f"{v:+.1f}"))

same = (np.sign(T.counting_move_pp) == np.sign(T.waiting_move_pp)).sum()
r = T.counting_move_pp.corr(T.waiting_move_pp)
slope = np.polyfit(T.counting_move_pp, T.waiting_move_pp, 1)[0]
# permutation p-value for the correlation (shuffle waiting moves across waves within year)
rng = np.random.default_rng(30)
null = []
for _ in range(20000):
    w = T.groupby("year").waiting_move_pp.transform(lambda s: rng.permutation(s.values))
    null.append(T.counting_move_pp.corr(w))
p = np.mean(np.abs(null) >= abs(r))
print(f"\nwaves {len(T)}; same direction {same}/{len(T)}; correlation {r:+.2f} (permutation p = {p:.3f}); "
      f"slope {slope:+.2f} points per point")
for y, g in T.groupby("year"):
    print(y, f"same direction {(np.sign(g.counting_move_pp) == np.sign(g.waiting_move_pp)).sum()}/{len(g)}, corr {g.counting_move_pp.corr(g.waiting_move_pp):+.2f}")

fig, ax = plt.subplots(figsize=(6.4, 5))
col = {2024: "#c0392b", 2026: "#2471a3"}
for y, g in T.groupby("year"):
    ax.scatter(g.counting_move_pp, g.waiting_move_pp, s=15 + 6 * g.waiting_races, color=col[y], alpha=0.8, label=str(y))
    for _, q in g.iterrows():
        ax.annotate(q.wave_et, (q.counting_move_pp, q.waiting_move_pp), xytext=(4, 3), textcoords="offset points", fontsize=8)
xs = np.linspace(T.counting_move_pp.min(), T.counting_move_pp.max(), 2)
ax.plot(xs, np.polyval(np.polyfit(T.counting_move_pp, T.waiting_move_pp, 1), xs), color="grey", lw=1)
ax.axhline(0, color="k", lw=0.6); ax.axvline(0, color="k", lw=0.6)
ax.set_xlabel("states already counting: average move (points toward Democrats)")
ax.set_ylabel("states still waiting (nothing counted):\naverage move in the same window")
ax.set_title(f"From each poll closing to the next (dot size = number of waiting races)\n"
             f"same direction {same} of {len(T)}, correlation {r:+.2f}", fontsize=10)
ax.legend(frameon=False)
fig.tight_layout()
fig.savefig("plots/xwaves_simple.png", dpi=150)

big = T[T.waiting_races >= 10]
print(f"windows with >= 10 waiting races: same direction {(np.sign(big.counting_move_pp) == np.sign(big.waiting_move_pp)).sum()}/{len(big)}, "
      f"corr {big.counting_move_pp.corr(big.waiting_move_pp):+.2f}")
