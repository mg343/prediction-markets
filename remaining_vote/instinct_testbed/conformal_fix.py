# Step: Honest uncertainty for the conformal model, 12 races. Status: current.  Index: SCRIPTS.md
"""Fix the conformal county model's overconfidence, and test the fix on every race we have (historical only).

Problem (PA 2024, pa2024_robust.py): Conformal regression projected Trump +200-224k with sd ~35k for most of the night;
the truth was +120k, a 2.5-3 sd miss. Its uncertainty has two parts:
    1. county-level noise: conformal (leave-one-out) residual quantiles, per uncounted county;
    2. error in the fitted regression itself, as  ((sum of uncounted expected votes) * sd(residuals) / sqrt(k))^2.
Part 2 treats the regression as wrong only by a constant (intercept-only). But the counties that finish first
(small, rural) are not like the ones still out (big, urban): predicting Philadelphia from a fit on rural counties is an
extrapolation, and an error in the fitted slopes moves every uncounted county's prediction the same way at once.

Fix ("Conformal regression + shared coefficient error"): replace part 2 by the full shared term
        Var( sum_i E_i x_i' b_hat ) = g' Cov(b_hat) g,   g = sum over uncounted counties of E_i x_i,
with Cov(b_hat) the HC3 (heteroskedasticity-robust) sandwich, for both the vote-share and the turnout regressions.
Nothing else changes: same point prediction, same conformal county-level term, same late-ballot tail.

Test: every race with county counts and a Kalshi market:
  PA president 2024 (PA Dept. of State county captures; pa2024_core.py), MS Senate 2026, and the 10 close 2026 races
  (civicAPI; xclose.py's loaders, unchanged). For each update where the model runs: z = (actual final margin -
  projected margin) / sd. A calibrated model has |z| < 1.645 about 90% of the time. Also Brier and log loss on
  P(the eventual winner), next to Kalshi's (+5 min) at the same updates.

Outputs: probe2/conformal_fix_by_update.csv, probe2/conformal_fix_summary.csv, plots/conformal_fix.png
Usage:   .venv/bin/python conformal_fix.py
"""
import contextlib
import io
import os
import sys
import warnings

import numpy as np
import pandas as pd
from scipy.stats import norm

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, os.path.dirname(HERE))
import models as MD                                                    # noqa: E402  (read only)
import xclose as XC                                                    # noqa: E402
import pa2024_core as PA                                               # noqa: E402

import matplotlib                                                      # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                        # noqa: E402
import matplotlib.dates as mdates                                      # noqa: E402

Z90 = norm.ppf(0.95)
MS = ("MS-S", "Mississippi Senate", 81004, "MS", "Scott Colom", "Cindy Hyde-Smith", "Colom (D)", "Hyde-Smith (R)",
      ("SENATEMS", "SENATEMS-26-D", False), "MS-G-S-2026-11-03")
PA_FINAL = 3423042 - 3543308          # certified Harris - Trump, Pennsylvania 2024


# ------------------------------------------------------------------------------------------------ the fixed model
def conformal_shared(u, ctx, idx=None):
    """MD.m_conformal with the shared coefficient-error term (HC3) in place of the intercept-only term."""
    n, m, p, b24, s20, tot24 = u["n"], u["m"], u["p"], u["b24"], u["s20"], u["tot24"]
    X = np.column_stack([np.ones_like(b24), b24, s20, np.log(tot24)])
    tr = (p >= 100) & (n >= MD.MIN_N)
    ti = np.flatnonzero(tr) if idx is None else np.asarray([i for i in idx if tr[i]])
    if len(ti) < 10:
        return np.nan, np.nan, np.nan
    y, lt = m / np.maximum(n, 1), np.log(np.maximum(n, 1) / tot24)
    Xt = X[ti]
    A = np.linalg.inv(Xt.T @ Xt + 1e-6 * np.eye(4))
    h = np.einsum("ij,jk,ik->i", Xt, A, Xt)
    bs, bt = A @ Xt.T @ y[ti], A @ Xt.T @ lt[ti]
    es, et = (y[ti] - Xt @ bs) / (1 - h), (lt[ti] - Xt @ bt) / (1 - h)          # leave-one-out residuals
    k = len(ti)
    lev = min(1, np.ceil(0.9 * (k + 1)) / k)
    sd_s, sd_t = np.quantile(np.abs(es), lev) / Z90, np.quantile(np.abs(et), lev) / Z90
    nr = ~tr
    yh = X @ bs + es.mean()
    Ehc, Tv = MD.anchor(u, ctx, np.where(nr, np.maximum(tot24 * np.exp(X @ bt), n), n))
    fm = np.where(nr, np.clip(Ehc * yh, m - (Ehc - n), m + (Ehc - n)), m)
    cov_s = A @ (Xt.T * es ** 2) @ Xt @ A                                        # HC3 = sandwich with LOO residuals
    cov_t = A @ (Xt.T * et ** 2) @ Xt @ A
    g_s, g_t = (Ehc * nr) @ X, (yh * Ehc * nr) @ X
    V = ((Ehc * sd_s) ** 2 * nr).sum() + g_s @ cov_s @ g_s + ((yh * Ehc * sd_t) ** 2 * nr).sum() + g_t @ cov_t @ g_t
    tm, tv = MD.tail(Tv, np.where(nr, yh, y), ctx["delta"], ctx["ap"])
    return fm.sum() + tm, np.sqrt(V + tv), Tv.sum()


# ------------------------------------------------------------------------------------------------ races
def civic_race(R, delta, omega):
    """Run xclose's pipeline (unchanged; no bootstrap) with the original and the fixed conformal model."""
    XC.B = 0
    orig = MD.m_conformal
    with contextlib.redirect_stdout(io.StringIO()):
        out, meta = XC.run_race(R, delta, omega)
        MD.m_conformal = conformal_shared
        try:
            out2, _ = XC.run_race(R, delta, omega)
        finally:
            MD.m_conformal = orig
    cc = meta["cc"]
    last = cc[cc.t == cc.t.max()]
    final = float(last.c.sum() - last.h.sum())
    d = pd.DataFrame({"race": R[0], "t": out.t_utc, "M_orig": out.margin3, "S_orig": out.sd3, "M_fix": out2.margin3,
                      "S_fix": out2.sd3, "kalshi": out.kalshi_5, "final": final})
    return d


def pa_race():
    with contextlib.redirect_stdout(io.StringIO()):
        state, call = PA.get_state_counts()
        counties = PA.get_county_counts()
        base, turn20, base16 = PA.get_baselines()
        kalshi = 1 - PA.get_kalshi()
    names = sorted(set(counties.county) & set(base.index))
    T20 = turn20.loc[names].to_numpy(float)
    rows = []
    for t, g in counties.groupby("t"):
        if t > call:
            continue
        g = g.set_index("county").reindex(names).fillna(0)
        ap = float(state.expected[state.t <= t].iloc[-1]) if (state.t <= t).any() else float(state.expected.iloc[0])
        E = T20 * ap / T20.sum()
        n = (g.harris + g.trump + g.other).to_numpy(float)
        full = n / E >= PA.FULL_AT
        u = {"n": n, "m": (g.harris - g.trump).to_numpy(float), "p": np.where(full, 100, 100 * np.minimum(n / E, 0.99)),
             "E": np.where(full, n, np.maximum(E, n)), "b24": base.loc[names].to_numpy(), "s20": base16.loc[names].to_numpy(),
             "tot24": T20, "Tvec": None}
        ctx = {"ap": ap, "delta": PA.DELTA, "omega": PA.OMEGA}
        a, b = MD.m_conformal(u, ctx), conformal_shared(u, ctx)
        rows.append({"race": "PA-P-2024", "t": t, "M_orig": a[0], "S_orig": a[1], "M_fix": b[0], "S_fix": b[1],
                     "kalshi": float(kalshi.asof(t + pd.Timedelta(minutes=5))), "final": float(PA_FINAL)})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ scoring
def score(d):
    """Calibration on every update where the model runs; Brier/log loss vs Kalshi only where Kalshi was still trading."""
    d = d.dropna(subset=["M_orig", "M_fix"]).copy()
    won = (d.final > 0).to_numpy()                                     # Dem (or listed first candidate) won
    out = {"race": d.race.iloc[0], "updates": len(d)}
    for v in ("orig", "fix"):
        d[f"z_{v}"] = (d.final - d[f"M_{v}"]) / d[f"S_{v}"]
        p = norm.cdf(d[f"M_{v}"] / d[f"S_{v}"])
        d[f"pw_{v}"] = np.clip(np.where(won, p, 1 - p), 1e-6, 1)      # P(eventual winner)
        out[f"cover90_{v}"] = float(np.mean(np.abs(d[f"z_{v}"]) < Z90))
        out[f"med_abs_z_{v}"] = float(np.median(np.abs(d[f"z_{v}"])))
    out["sd_ratio_median"] = float(np.median(d.S_fix / d.S_orig))
    k = d.dropna(subset=["kalshi"])
    out["with_kalshi"] = len(k)
    if len(k):
        d.loc[k.index, "pw_kalshi"] = np.clip(np.where(won[d.index.get_indexer(k.index)], k.kalshi, 1 - k.kalshi), 1e-6, 1)
        for v in ("orig", "fix", "kalshi"):
            pw = d.loc[k.index, f"pw_{v}"]
            out[f"brier_{v}"], out[f"logloss_{v}"] = float(np.mean((1 - pw) ** 2)), float(np.mean(-np.log(pw)))
    return out, d


def main():
    delta, omega = XC.pooled_2020()
    frames = [pa_race()]
    for R in [MS] + XC.RACES:
        try:
            frames.append(civic_race(R, delta, omega))
            print(f"{R[0]}: {len(frames[-1])} count updates")
        except Exception as e:                                         # noqa: BLE001
            print(f"{R[0]}: skipped ({type(e).__name__}: {e})")
    rows, scored = [], []
    for d in frames:
        if d.dropna(subset=["M_orig", "M_fix"]).empty:
            print(f"{d.race.iloc[0]}: conformal never ran (never 10 fully counted counties)")
            continue
        s, dd = score(d)
        rows.append(s)
        scored.append(dd)
    S = pd.DataFrame(rows)
    allz = pd.concat(scored)
    pooled = {"race": "ALL (pooled updates)", "updates": len(allz)}
    for v in ("orig", "fix"):
        pooled[f"cover90_{v}"] = float(np.mean(np.abs(allz[f"z_{v}"]) < Z90))
        pooled[f"med_abs_z_{v}"] = float(np.median(np.abs(allz[f"z_{v}"])))
    pooled["sd_ratio_median"] = float(np.median(allz.S_fix / allz.S_orig))
    pooled["with_kalshi"] = int(S.with_kalshi.sum())
    kk = allz.dropna(subset=["pw_kalshi"])
    for v in ("orig", "fix", "kalshi"):
        pooled[f"brier_{v}"] = float(np.mean((1 - kk[f"pw_{v}"]) ** 2))
        pooled[f"logloss_{v}"] = float(np.mean(-np.log(kk[f"pw_{v}"])))
    S = pd.concat([S, pd.DataFrame([pooled])], ignore_index=True)
    allz.to_csv("probe2/conformal_fix_by_update.csv", index=False)
    S.round(4).to_csv("probe2/conformal_fix_summary.csv", index=False)
    pd.set_option("display.width", 250)
    print(S.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    plot(scored, S)


def plot(scored, S):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, (a, b) = plt.subplots(1, 2, figsize=(15, 6.4), gridspec_kw={"width_ratios": [1.35, 1], "wspace": 0.22})
    pa = next(d for d in scored if d.race.iloc[0] == "PA-P-2024")
    for v, col, lab in (("orig", "#ae3ec9", "Conformal regression (original)"),
                        ("fix", "#1864ab", "Conformal regression + shared coefficient error")):
        a.fill_between(pa.t, (pa[f"M_{v}"] - Z90 * pa[f"S_{v}"]) / 1e3, (pa[f"M_{v}"] + Z90 * pa[f"S_{v}"]) / 1e3,
                       color=col, alpha=0.15 if v == "orig" else 0.12, lw=0, step=None)
        a.plot([], [], color=col, lw=8, alpha=0.3, label=f"90% range: {lab}")
    a.plot(pa.t, pa.M_orig / 1e3, color="#111111", lw=1.6, marker="o", ms=3, label="Projection (identical for both)")
    a.axhline(PA_FINAL / 1e3, color="black", lw=1.2, ls="--")
    a.text(pa.t.iloc[2], PA_FINAL / 1e3 - 6, "actual final: Trump +120k", fontsize=8.5, va="top", ha="left")
    a.axhline(0, color="#52514e", lw=0.6, ls=":")
    a.set_ylabel("Projected final margin, Harris - Trump (thousand votes)")
    a.xaxis.set_major_locator(mdates.HourLocator(tz=PA.ET))
    a.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p", tz=PA.ET))
    a.set_xlabel("Election night, Nov 5-6 2024 (ET), up to the AP call")
    a.set_title("Pennsylvania 2024: projected margin with 90% range", loc="left", fontsize=10.5)
    a.legend(fontsize=8, loc="lower right", frameon=False)

    s = S[S.race != "ALL (pooled updates)"].sort_values("race").reset_index(drop=True)
    pooled = S[S.race == "ALL (pooled updates)"].iloc[0]
    s = pd.concat([s, pooled.to_frame().T], ignore_index=True)
    y = np.arange(len(s))[::-1]
    b.barh(y + 0.2, 100 * s.cover90_orig.astype(float), 0.38, color="#ae3ec9", label="original")
    b.barh(y - 0.2, 100 * s.cover90_fix.astype(float), 0.38, color="#1864ab", label="+ shared coefficient error")
    b.axvline(90, color="black", lw=1, ls="--")
    b.text(90, len(s) - 0.3, " target 90%", fontsize=8.5, va="bottom")
    b.set_yticks(y, [f"{r} ({int(u)})" for r, u in zip(s.race.str.replace(" (pooled updates)", ""), s.updates)], fontsize=8.5)
    b.set_xlim(0, 105)
    b.set_xlabel("% of updates whose 90% range contained the final margin")
    b.set_title("Coverage by race (updates in brackets)", loc="left", fontsize=10.5)
    b.legend(fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, -0.11), ncol=2, frameon=False)
    fig.suptitle("Conformal county model: does a shared coefficient-error term fix its overconfidence?", x=0.01, ha="left", fontsize=13)
    fig.text(0.01, 0.01, "Same projections; only the uncertainty changes. Range = projection +/- 1.645 sd. Final margins: PA certified; "
             "2026 races: civicAPI's last snapshot. Updates: count and AP-expected-vote updates where the model runs (>= 10 fully counted counties).",
             fontsize=7.8, color="#52514e")
    fig.subplots_adjust(left=0.06, right=0.98, top=0.88, bottom=0.19)
    fig.savefig("plots/conformal_fix.png", dpi=150)
    print("saved plots/conformal_fix.png")


if __name__ == "__main__":
    main()
