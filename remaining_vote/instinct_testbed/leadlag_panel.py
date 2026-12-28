# Step: Two-way lead-lag on 7 races: the model catches up to Kalshi. Status: current, in report.  Index: SCRIPTS.md
"""Two-way lead-lag on 7 races: does Kalshi chase the best public county model, or does the model catch up to Kalshi?

The README's core hypothesis allows "a short lag for traders to react". The encompassing test (encompass.py) found
that Kalshi adds little about the final margin beyond the model, yet knows the winner earlier. This script asks the
timing question directly, in log-odds of the Democrat winning, at every county-count update t while Kalshi traded:

  Kalshi follows the model:  L_K(t+5+h) - L_K(t+5) = a + b * [L_M(t) - L_K(t+5)]
      b > 0: Kalshi closes a share b of its gap to the model within h minutes (the market reacts to public counts).
  Model follows Kalshi:      L_M(t') - L_M(t)       = a + c * [L_K(t+5) - L_M(t)],  t' = first update >= t+h
      c > 0: the next counts move the model toward where Kalshi already was (the market anticipated the count).

L_M = logit Phi(M/S) from the conformal + shared error + partial-count pooling model (partial_pool.py; read from
probe2/partial_pool_by_update.csv). L_K = logit of Kalshi's minute price (bid/ask midpoint, else last trade).
Kalshi is read 5 min after each update, as in every earlier section (count times trail the source by up to 5 min).
Probabilities are capped at 1%-99% (logit +/-4.6), so a pinned price or model can't dominate.

Inference: clustered by race, p-values from a wild cluster bootstrap over all 2^7 sign patterns (encompass.py).
Robustness: horizons 15/30/60/120 min; only updates where Kalshi is between 5% and 95%; leave one race out.
Historical only. Outputs: probe2/leadlag_panel_fits.csv, probe2/leadlag_panel_by_update.csv, plots/leadlag_panel.png
Usage:   .venv/bin/python leadlag_panel.py
"""
import contextlib
import io
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import xclose as XC                                                    # noqa: E402
import pa2024_core as PA                                               # noqa: E402
import conformal_fix as CF                                             # noqa: E402
import encompass as EN                                                 # noqa: E402

import matplotlib                                                      # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                        # noqa: E402

CAP = 0.01
LAG = pd.Timedelta(minutes=5)
HORIZONS = (15, 30, 60, 120)
logit = lambda p: np.log(np.clip(p, CAP, 1 - CAP) / (1 - np.clip(p, CAP, 1 - CAP)))


def kalshi_series():
    """Minute P(Dem/Indep wins) per race, through the market's close."""
    out = {}
    with contextlib.redirect_stdout(io.StringIO()):
        out["PA-P-2024"] = (1 - PA.get_kalshi(), None)
        for R in [CF.MS] + XC.RACES:
            series, ticker, flip = R[8]
            try:
                out[R[0]] = XC.kalshi(series, ticker, flip)
            except Exception as e:                                     # noqa: BLE001
                print(f"{R[0]}: no Kalshi series ({type(e).__name__})", file=sys.stderr)
    return out


def at(series, close, t):
    if close is not None and t > close:
        return np.nan
    v = series.asof(t)
    return float(v) if pd.notna(v) else np.nan


def build(raw, K, h):
    rows = []
    hz = pd.Timedelta(minutes=h)
    for r, g in raw.dropna(subset=["M_pool", "S_pool", "kalshi"]).groupby("race"):
        s, close = K[r]
        g = g.sort_values("t").reset_index(drop=True)
        LM = np.asarray(logit(norm.cdf(g.M_pool / g.S_pool)))
        allg = raw[(raw.race == r)].dropna(subset=["M_pool", "S_pool"]).sort_values("t")
        for i, row in g.iterrows():
            k0 = at(s, close, row.t + LAG)
            k1 = at(s, close, row.t + LAG + hz)
            nxt = allg[allg.t >= row.t + hz]
            lm1 = logit(norm.cdf(nxt.M_pool.iloc[0] / nxt.S_pool.iloc[0])) if len(nxt) else np.nan
            rows.append({"race": r, "t": row.t, "h": h, "K0": k0, "LK0": logit(k0), "LK1": logit(k1), "LM0": LM[i],
                         "LM1": lm1, "P_model": norm.cdf(row.M_pool / row.S_pool)})
    d = pd.DataFrame(rows)
    d["gapK"] = d.LM0 - d.LK0          # how far Kalshi is from the model
    d["dK"] = d.LK1 - d.LK0
    d["gapM"] = -d.gapK                # how far the model is from Kalshi
    d["dM"] = d.LM1 - d.LM0
    return d


def fit(d, ycol, xcol, label, h, subset):
    dd = d.dropna(subset=[ycol, xcol]).rename(columns={ycol: "y", xcol: "x"}).reset_index(drop=True)
    if dd.race.nunique() < 3:
        return None
    beta, X = EN.ols(dd, ["x"])
    se = EN.cluster_se(dd, ["x"], beta, X)
    row = {"direction": label, "h": h, "subset": subset, "n": len(dd), "races": dd.race.nunique(),
           "a": beta[0], "slope": beta[1], "se": se[1], "p": EN.wild_p(dd, ["x"], 1)}
    loo = []
    for r in sorted(dd.race.unique()):
        b, _ = EN.ols(dd[dd.race != r].reset_index(drop=True), ["x"])
        loo.append(b[1])
    row["loo_min"], row["loo_max"] = min(loo), max(loo)
    per = {}
    for r, g in dd.groupby("race"):
        if len(g) >= 5 and g.x.std() > 0:
            b, _ = EN.ols(g.reset_index(drop=True), ["x"])
            per[r] = b[1]
    row.update({f"race_{k}": v for k, v in per.items()})
    return row


def fit_ctrl(d, ycol, other, own, label, h):
    """Errors-in-variables guard. Noise in a series' own level makes its next change mean-revert, and that alone gives
    the gap regression a positive slope even if the other series carries nothing. So enter the two levels separately:
        change in own = a + c * other's level + d * own level.
    c > 0 is the evidence that the other series leads; d < 0 absorbs own mean reversion."""
    dd = d.dropna(subset=[ycol, other, own]).rename(columns={ycol: "y", other: "xo", own: "xs"}).reset_index(drop=True)
    beta, X = EN.ols(dd, ["xo", "xs"])
    se = EN.cluster_se(dd, ["xo", "xs"], beta, X)
    loo = [EN.ols(dd[dd.race != r].reset_index(drop=True), ["xo", "xs"])[0][1] for r in sorted(dd.race.unique())]
    return {"direction": label, "h": h, "subset": "levels, controlled", "n": len(dd), "races": dd.race.nunique(),
            "a": beta[0], "slope": beta[1], "se": se[1], "p": EN.wild_p(dd, ["xo", "xs"], 1),
            "own_level": beta[2], "se_own": se[2], "loo_min": min(loo), "loo_max": max(loo)}


def main():
    raw = pd.read_csv("probe2/partial_pool_by_update.csv", parse_dates=["t"])
    K = kalshi_series()
    rows, frames = [], []
    for h in HORIZONS:
        d = build(raw, K, h)
        frames.append(d)
        mid = d[(d.K0 > 0.05) & (d.K0 < 0.95)]
        for sub, dd in (("all", d), ("Kalshi 5-95%", mid)):
            for label, y, x in (("Kalshi follows model", "dK", "gapK"), ("Model follows Kalshi", "dM", "gapM")):
                r = fit(dd, y, x, label, h, sub)
                if r:
                    rows.append(r)
        rows.append(fit_ctrl(d, "dK", "LM0", "LK0", "Kalshi follows model", h))
        rows.append(fit_ctrl(d, "dM", "LK0", "LM0", "Model follows Kalshi", h))
    F = pd.DataFrame(rows)
    F.to_csv("probe2/leadlag_panel_fits.csv", index=False)
    pd.concat(frames).to_csv("probe2/leadlag_panel_by_update.csv", index=False)
    pd.set_option("display.width", 250)
    cols = ["direction", "h", "subset", "n", "races", "slope", "se", "p", "own_level", "se_own", "loo_min", "loo_max"] + \
        sorted(c for c in F if c.startswith("race_"))
    print(F[cols].to_string(index=False, float_format=lambda x: f"{x:.3f}"))

    d30 = frames[HORIZONS.index(30)]
    print("\nAt h = 30: median |gap| (logit) by race, and share of updates where the gap closed by moving the market vs the model")
    for r, g in d30.groupby("race"):
        g = g.dropna(subset=["dK", "dM"])
        print(f"  {r:10s} n={len(g):3d}  median|gap|={g.gapK.abs().median():.2f}  "
              f"Kalshi moved toward model {np.mean(np.sign(g.dK) == np.sign(g.gapK)):.0%}  "
              f"model moved toward Kalshi {np.mean(np.sign(g.dM) == np.sign(g.gapM)):.0%}")
    plot(F, d30)


def plot(F, d):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, (a, b) = plt.subplots(1, 2, figsize=(14.5, 6.0), gridspec_kw={"width_ratios": [1, 1.1], "wspace": 0.3})
    blue, green = "#1864ab", "#16a34a"
    for sub, ls, off in (("all", "-", -0.04), ("Kalshi 5-95%", "--", 0.04)):
        for label, col, o2 in (("Kalshi follows model", green, 0), ("Model follows Kalshi", blue, 0.02)):
            f = F[(F.subset == sub) & (F.direction == label)].sort_values("h")
            x = np.log2(f.h) + off + o2
            a.errorbar(x, f.slope, yerr=1.96 * f.se, color=col, ls=ls, marker="o", ms=4, lw=1.3, capsize=0,
                       label=f"{label} ({'all updates' if sub == 'all' else 'Kalshi between 5% and 95%'})")
    a.axhline(0, color="#52514e", lw=0.6)
    a.set_xticks(np.log2(HORIZONS), [f"{h} min" for h in HORIZONS])
    a.set_xlabel("horizon h")
    a.set_ylabel("share of the gap closed within h (slope, logit)")
    a.set_title("Who moves toward whom? (pooled, clustered 95% CI)", loc="left", fontsize=10.5)
    a.legend(fontsize=7.8, frameon=False, loc="upper left")

    cols = dict(zip(sorted(d.race.unique()), ["#1864ab", "#e8590c", "#2b8a3e", "#c2255c", "#7048e8", "#e0b000", "#495057"]))
    # both axes signed so that > 0 means "moved toward the other"
    for r, g in d.dropna(subset=["dK", "dM"]).groupby("race"):
        s = np.sign(g.gapK)
        b.scatter((g.dK * s).clip(-5, 5), (g.dM * -s).clip(-5, 5), s=16, color=cols[r], alpha=0.75, lw=0, label=r)
    b.axhline(0, color="#52514e", lw=0.6)
    b.axvline(0, color="#52514e", lw=0.6)
    b.set_xlabel("Kalshi's move toward the model, next 30 min (logit)")
    b.set_ylabel("Model's move toward Kalshi, by next update >= 30 min (logit)")
    b.set_title("Each update at h = 30 min", loc="left", fontsize=10.5)
    kw = dict(transform=b.transAxes, fontsize=8, color="#52514e")
    b.text(0.98, 0.98, "both converge", ha="right", va="top", **kw)
    b.text(0.02, 0.98, "model catches up to Kalshi;\nKalshi moves away", ha="left", va="top", **kw)
    b.text(0.98, 0.02, "Kalshi catches up to model;\nmodel moves away", ha="right", va="bottom", **kw)
    b.legend(fontsize=8, frameon=False, loc="upper right", bbox_to_anchor=(1.0, 0.93), ncol=2)
    fig.suptitle("Lead-lag, 7 races: does Kalshi chase the public county model, or the other way round?", x=0.01, ha="left", fontsize=13)
    fig.text(0.01, 0.01, "Model: conformal regression + shared error + partial-count pooling. Kalshi read 5 min after each count update. "
             "Probabilities capped at 1-99%. Races: PA 2024, MS, IA, SC, KS, NE, MI 2026.", fontsize=7.8, color="#52514e")
    fig.subplots_adjust(left=0.06, right=0.98, top=0.88, bottom=0.14)
    fig.savefig("plots/leadlag_panel.png", dpi=150)
    print("saved plots/leadlag_panel.png")


if __name__ == "__main__":
    main()
