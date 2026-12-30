# Step: report figure 3 (cross-state reaction). Status: current. Index: ../instinct_testbed/SCRIPTS.md
"""Do markets for states that haven't reported yet move on other states' results?

Panel A: for competitive 2024 and 2026 races (Democrat 5-95% at 5:55pm ET), the average change in the Democrat's
price since 5:55pm, using only races whose own polls have not yet closed at each moment. No hindsight: the sign is
simply "toward Democrats" (up) or "toward Republicans" (down).
Panel B: each race's move from 5:55pm to its own poll close, toward the party that early states favoured that year
(2024 Republican, 2026 Democratic), against how long it had to wait. Descriptive; not a test.
Uses cached Kalshi minute candles via instinct_testbed/xreplicate.py (no downloads if caches exist).
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from PIL import Image  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TB = os.path.join(HERE, "..", "instinct_testbed")
os.chdir(TB)
sys.path.insert(0, TB)
import xreplicate as XR  # noqa: E402

ET = "America/New_York"
COL = {2024: "#c0392b", 2026: "#2471a3"}
DIRN = {2024: -1, 2026: 1}          # party early states favoured: 2024 Republican, 2026 Democratic


def races(P, year):
    day = XR.YEARS[year]
    base = (day + pd.Timedelta(hours=17, minutes=55)).tz_convert("UTC")
    out = []
    for r in P:
        if not (r["two_way"] and r["winner_party"] in ("D", "R")):
            continue
        s, pc = r["_w"], r["poll_close"]
        if pc <= base + pd.Timedelta(minutes=30):
            continue
        sign = 1 if r["winner_party"] == "D" else -1           # convert winner price to Democrat price
        pD = s.p if sign == 1 else 1 - s.p
        p0 = XR.at(pd.DataFrame({"p": pD}), base)
        if not (0.05 <= p0 <= 0.95):
            continue
        out.append({"year": year, "race": r["race"], "pc": pc, "base": base, "pD": pD, "p0": p0})
    return out


def main():
    R = races(XR.panel24(), 2024) + races(XR.panel26(), 2026)
    grid = np.arange(0, 5 * 60 + 1, 5)                        # minutes after 5:55pm, to 10:55pm
    fig, (A, Bx) = plt.subplots(1, 2, figsize=(11, 4.3), gridspec_kw={"width_ratios": [1.25, 1]})
    rows = []
    for y in (2024, 2026):
        rs = [r for r in R if r["year"] == y]
        mean, n = [], []
        for m in grid:
            ch = []
            for r in rs:
                t = r["base"] + pd.Timedelta(minutes=int(m))
                if t < r["pc"]:
                    ch.append(XR.at(pd.DataFrame({"p": r["pD"]}), t) - r["p0"])
            ch = [c for c in ch if np.isfinite(c)]
            mean.append(np.mean(ch) * 100 if len(ch) >= 3 else np.nan)
            n.append(len(ch))
        x = [pd.Timestamp("2000-01-01 17:55") + pd.Timedelta(minutes=int(m)) for m in grid]
        A.plot(x, mean, color=COL[y], lw=2.2, label=f"{y} ({'Republican' if y == 2024 else 'Democratic'} year)")
        for r in rs:
            move = (XR.at(pd.DataFrame({"p": r["pD"]}), r["pc"] - pd.Timedelta(minutes=1)) - r["p0"]) * 100 * DIRN[y]
            wait = (r["pc"] - r["base"]).total_seconds() / 3600
            rows.append({"year": y, "race": r["race"], "wait_h": wait, "move_toward_year": move})
    A.axhline(0, color="#999", lw=0.8)
    for hh, mm in ((19, 0), (19, 30), (20, 0), (20, 30), (21, 0), (22, 0)):
        A.axvline(pd.Timestamp(f"2000-01-01 {hh}:{mm:02d}"), color="#ddd", lw=0.8, zorder=0)
    A.set_xticks([pd.Timestamp(f"2000-01-01 {h}:00") for h in range(18, 23)])
    A.set_xticklabels(["6pm", "7pm", "8pm", "9pm", "10pm"])
    A.set_ylabel("Change in Democrat's chance since 6pm\n(percentage points)")
    A.set_title("A. States not yet closed drift with the night's results", loc="left", fontsize=10.5, fontweight="bold")
    A.text(0.01, 0.02, "Average over competitive races whose own polls are still open.\nGrey lines: main poll-closing times.",
           transform=A.transAxes, fontsize=7.5, color="#555")
    A.legend(frameon=False, fontsize=8.5, loc="upper left")
    D = pd.DataFrame(rows)
    D.to_csv(os.path.join(TB, "probe2", "swing_figure_races.csv"), index=False)
    for y in (2024, 2026):
        d = D[D.year == y]
        Bx.scatter(d.wait_h, d.move_toward_year, s=22, color=COL[y], alpha=0.8, label=str(y))
    r = np.corrcoef(D.wait_h, D.move_toward_year)[0, 1]
    b1, b0 = np.polyfit(D.wait_h, D.move_toward_year, 1)
    xs = np.linspace(D.wait_h.min(), D.wait_h.max(), 10)
    Bx.plot(xs, b0 + b1 * xs, color="#333", lw=1.2, ls="--")
    Bx.axhline(0, color="#999", lw=0.8)
    Bx.set_xlabel("Hours from 6pm until the state's own polls closed")
    Bx.set_ylabel("Move toward the year's swing (points)")
    Bx.set_title("B. The longer a state waits, the further it moves", loc="left", fontsize=10.5, fontweight="bold")
    Bx.text(0.98, 0.03, f"correlation {r:.2f}, {len(D)} races", transform=Bx.transAxes, ha="right", fontsize=8, color="#555")
    Bx.legend(frameon=False, fontsize=8.5, loc="upper left")
    for a in (A, Bx):
        a.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    out = os.path.join(HERE, "fig3_swing.png")
    fig.savefig(out, dpi=200)
    Image.open(out).convert("RGB").quantize(256).save(out)
    print(f"saved fig3_swing.png; races {len(D)} (2024 {sum(D.year == 2024)}, 2026 {sum(D.year == 2026)}); "
          f"corr {r:.2f}; slope {b1:.1f} pts/hour; median move {D.move_toward_year.median():.1f}")


if __name__ == "__main__":
    main()
