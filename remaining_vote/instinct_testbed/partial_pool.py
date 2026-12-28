# Step: Partial-count pooling for counties still counting. Status: current; output feeds encompass, leadlag_panel, ballot_type_pa.  Index: SCRIPTS.md
"""Which counties finish first: correcting the conformal model's projection with the partial counts of the rest.

Problem (conformal_fix.py): after the shared-error fix the conformal county model is roughly calibrated, but in PA 2024,
OH and ME its *projection* is biased. It learns only from fully counted counties and predicts the others from
baseline covariates, ignoring their partial counts. When the early finishers are unlike the rest (rural vs urban
swing in PA), the projection is off and wider ranges can't fix it.

Fix ("Conformal regression + shared error + partial-count pooling"). For each county still counting, with partial share
y_i, fraction counted p_i and regression prediction yhat_i:
        yhat_i  <-  yhat_i + kappa * lambda_i * (y_i - yhat_i),     lambda_i = tau^2 / (tau^2 + omega^2 (1 - p_i) / p_i)
lambda_i is the usual partial-pooling weight (more counted -> trust the partial more; tau = sd of the county residuals
in the fit, omega = 0.033 the 2020 partial-count noise). kappa in [0, 1] says how far partial counts can be trusted
at all, given that ballots are counted in a non-random order (mail first, etc.). It is LEARNED FROM 2020: replay the
2020 presidential count in the 10 states with archived NYT county pages (probe2/wayback/calib2020), at every snapshot
fit the conformal regression on finished counties, and regress the unfinished counties' true final residual on
lambda_i * (partial residual). Leave-one-state-out kappas show how stable it is. The uncertainty of kappa is added to
the projection's variance (shared across counties).

Test: the same 12 races as conformal_fix.py, comparing "shared error" (last step) with "shared error + pooling".
Outputs: probe2/partial_pool_kappa2020.csv, probe2/partial_pool_summary.csv, probe2/partial_pool_by_update.csv,
         plots/partial_pool.png
Usage:   .venv/bin/python partial_pool.py
"""
import contextlib
import glob
import io
import json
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
import conformal_fix as CF                                             # noqa: E402

import matplotlib                                                      # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                        # noqa: E402
import matplotlib.dates as mdates                                      # noqa: E402

OMEGA = 0.033
KAPPA = None          # set by learn_kappa(): (kappa below CUT counted, kappa at/above CUT)
KAPPA_SE = None
CUT = 0.75            # 2020 snapshots start late: most partial readings are >= 75% counted, so kappa is learned per bin


# ------------------------------------------------------------------------------------------------ 1. learn kappa, 2020
def replay_2020():
    rows = []
    for d_ in sorted(glob.glob("probe2/wayback/calib2020/*")):
        st = os.path.basename(d_)
        for f in sorted(glob.glob(os.path.join(d_, "2020*.json"))):
            try:
                race = next(r for r in json.load(open(f))["data"]["races"] if r["race_id"].split("-")[2] == "P")
            except Exception:                                          # noqa: BLE001
                continue
            for c in race["counties"]:
                res = c["results"]
                rows.append((st, os.path.basename(f)[:14], int(c["fips"]), sum(res.values()),
                             res.get("bidenj", 0) - res.get("trumpd", 0), c["reporting"] >= c["precincts"] > 0,
                             c["reporting"] / c["precincts"] if c["precincts"] else np.nan))
    x = pd.DataFrame(rows, columns=["st", "ts", "fips", "tot", "m", "full", "frac"]).sort_values("ts")
    b = pd.read_csv("probe2/baseline/pres2016_county.csv").set_index("combined_fips")
    b16 = ((b.votes_dem - b.votes_gop) / b.total_votes).rename("b16")
    t16 = b.total_votes.rename("t16")
    fin = x.groupby("fips").last()
    final_share = (fin.m / fin.tot).rename("final")
    final_tot = fin.tot.rename("W")
    x = x.join(b16, on="fips").join(t16, on="fips").join(final_share, on="fips").join(final_tot, on="fips").dropna(subset=["b16", "final"])
    pts = []
    for (st, ts), g in x.groupby(["st", "ts"]):
        F = g[g.full & (g.tot >= MD.MIN_N)]
        U = g[~g.full & (g.frac > 0) & (g.tot >= MD.MIN_N)]
        if len(F) < 10 or len(U) == 0:
            continue
        XF = np.column_stack([np.ones(len(F)), F.b16, np.log(F.t16)])
        beta, *_ = np.linalg.lstsq(XF, (F.m / F.tot).to_numpy(), rcond=None)
        tau = float(np.std(F.m / F.tot - XF @ beta, ddof=3))
        XU = np.column_stack([np.ones(len(U)), U.b16, np.log(U.t16)])
        yh = XU @ beta
        lam = tau ** 2 / (tau ** 2 + OMEGA ** 2 * (1 - U.frac) / U.frac)
        pts.append(pd.DataFrame({"st": st, "ts": ts, "fips": U.fips, "W": U.W, "e": U.final - yh,
                                 "x": lam * (U.m / U.tot - yh), "lam": lam, "frac": U.frac}))
    return pd.concat(pts, ignore_index=True)


def wls_kappa(d):
    """Weighted (by final county votes) slope through the origin of the final residual on lambda * partial residual."""
    w = d.W.to_numpy(float)
    k = float((w * d.x * d.e).sum() / (w * d.x ** 2).sum())
    # cluster-robust se by state-snapshot (errors within a snapshot share the same fit)
    g = d.assign(s=w * d.x * (d.e - k * d.x)).groupby(["st", "ts"]).s.sum()
    se = float(np.sqrt((g ** 2).sum()) / (w * d.x ** 2).sum())
    return k, se


def learn_kappa():
    global KAPPA, KAPPA_SE
    d = replay_2020()
    lo, hi = wls_kappa(d[d.frac < CUT]), wls_kappa(d[d.frac >= CUT])
    KAPPA, KAPPA_SE = (lo[0], hi[0]), (lo[1], hi[1])
    k_all, se_all = wls_kappa(d)
    rows = [{"fit": "all 10 states", "kappa": k_all, "se": se_all, "points": len(d), "snapshots": d.groupby(["st", "ts"]).ngroups},
            {"fit": f"counted < {CUT:.0%}", "kappa": lo[0], "se": lo[1], "points": int((d.frac < CUT).sum()),
             "snapshots": d[d.frac < CUT].groupby(["st", "ts"]).ngroups},
            {"fit": f"counted >= {CUT:.0%}", "kappa": hi[0], "se": hi[1], "points": int((d.frac >= CUT).sum()),
             "snapshots": d[d.frac >= CUT].groupby(["st", "ts"]).ngroups}]
    for st in sorted(d.st.unique()):
        k, se = wls_kappa(d[d.st != st])
        rows.append({"fit": f"leave out {st}", "kappa": k, "se": se, "points": int((d.st != st).sum()),
                     "snapshots": d[d.st != st].groupby(["st", "ts"]).ngroups})
    # out-of-sample check: does pooling cut the unfinished-county error in the held-out state?
    oos = []
    for st in sorted(d.st.unique()):
        k, _ = wls_kappa(d[d.st != st])
        h = d[d.st == st]
        oos.append({"state": st, "kappa_loso": k, "rmse_no_pool": float(np.sqrt(np.average(h.e ** 2, weights=h.W))),
                    "rmse_pool": float(np.sqrt(np.average((h.e - k * h.x) ** 2, weights=h.W)))})
    K = pd.DataFrame(rows)
    O = pd.DataFrame(oos)
    K.to_csv("probe2/partial_pool_kappa2020.csv", index=False)
    print(f"kappa (2020, 10 states): {KAPPA[0]:.3f} (se {KAPPA_SE[0]:.3f}) below {CUT:.0%} counted, {KAPPA[1]:.3f} "
          f"(se {KAPPA_SE[1]:.3f}) at/above; {len(d)} county-snapshots in {K.snapshots[0]} snapshots")
    print(K.to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    print("Held-out-state county error (share points), without and with pooling:")
    print(O.to_string(index=False, float_format=lambda v: f"{v:.4f}"))
    return K, O


# ------------------------------------------------------------------------------------------------ 2. the model
def conformal_pool(u, ctx, idx=None):
    """CF.conformal_shared plus partial-count pooling of the counties still counting."""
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
    es, et = (y[ti] - Xt @ bs) / (1 - h), (lt[ti] - Xt @ bt) / (1 - h)
    k = len(ti)
    lev = min(1, np.ceil(0.9 * (k + 1)) / k)
    sd_s, sd_t = np.quantile(np.abs(es), lev) / CF.Z90, np.quantile(np.abs(et), lev) / CF.Z90
    nr = ~tr
    yh = X @ bs + es.mean()
    # --- partial-count pooling (the only change from conformal_shared)
    pf = np.clip(p / 100, 1e-6, 1)
    has = nr & (n >= MD.MIN_N) & (p > 0)
    tau = float(np.std(y[ti] - Xt @ bs))
    lam = np.where(has, tau ** 2 / (tau ** 2 + OMEGA ** 2 * (1 - pf) / pf), 0.0)
    pr = np.where(has, y - yh, 0.0)
    kap = np.where(pf < CUT, KAPPA[0], KAPPA[1])
    kse = np.where(pf < CUT, KAPPA_SE[0], KAPPA_SE[1])
    yh = yh + kap * lam * pr
    # ---
    Ehc, Tv = MD.anchor(u, ctx, np.where(nr, np.maximum(tot24 * np.exp(X @ bt), n), n))
    fm = np.where(nr, np.clip(Ehc * yh, m - (Ehc - n), m + (Ehc - n)), m)
    cov_s = A @ (Xt.T * es ** 2) @ Xt @ A
    cov_t = A @ (Xt.T * et ** 2) @ Xt @ A
    g_s, g_t = (Ehc * nr * np.clip(1 - kap * lam, 0, 1)) @ X, (yh * Ehc * nr) @ X           # pooled counties lean less on the fit
    shrink = np.where(has, np.clip(1 - kap * lam, 0, 1), 1.0)
    w = np.minimum(kap * lam, 1.0)
    noise = np.where(has, OMEGA ** 2 * (1 - pf) / pf, 0.0)                     # partial-count noise of the pooled reading
    V = ((Ehc * sd_s * shrink) ** 2 * nr).sum() + ((Ehc * w) ** 2 * noise * nr).sum() + g_s @ cov_s @ g_s + ((yh * Ehc * sd_t) ** 2 * nr).sum() + g_t @ cov_t @ g_t
    V += ((Ehc * kse * lam * pr * nr * (pf < CUT)).sum()) ** 2 + ((Ehc * kse * lam * pr * nr * (pf >= CUT)).sum()) ** 2                           # uncertainty in kappa itself
    tm, tv = MD.tail(Tv, np.where(nr, yh, y), ctx["delta"], ctx["ap"])
    return fm.sum() + tm, np.sqrt(V + tv), Tv.sum()


# ------------------------------------------------------------------------------------------------ 3. test on 12 races
def run_all():
    """Reuse conformal_fix's race runners with (orig, fix) := (shared error, shared error + pooling)."""
    orig_md, orig_cf = MD.m_conformal, CF.conformal_shared
    MD.m_conformal, CF.conformal_shared = orig_cf, conformal_pool
    try:
        delta, omega = XC.pooled_2020()
        frames = [CF.pa_race()]
        for R in [CF.MS] + XC.RACES:
            try:
                frames.append(CF.civic_race(R, delta, omega))
            except Exception as e:                                     # noqa: BLE001
                print(f"{R[0]}: skipped ({e})")
    finally:
        MD.m_conformal, CF.conformal_shared = orig_md, orig_cf
    rows, scored = [], []
    for d in frames:
        if d.dropna(subset=["M_orig", "M_fix"]).empty:
            continue
        s, dd = CF.score(d)
        for v in ("orig", "fix"):
            s[f"mean_z_{v}"] = float(dd[f"z_{v}"].mean())             # signed bias, in sds (+ = projection too Republican)
            s[f"mae_k_{v}"] = float(np.mean(np.abs(dd.final - dd[f"M_{v}"])) / 1e3)
        rows.append(s)
        scored.append(dd)
    S = pd.DataFrame(rows)
    allz = pd.concat(scored)
    pooled = {"race": "ALL (pooled updates)", "updates": len(allz), "with_kalshi": int(S.with_kalshi.sum())}
    for v in ("orig", "fix"):
        pooled[f"cover90_{v}"] = float(np.mean(np.abs(allz[f"z_{v}"]) < CF.Z90))
        pooled[f"med_abs_z_{v}"] = float(np.median(np.abs(allz[f"z_{v}"])))
    kk = allz.dropna(subset=["pw_kalshi"])
    for v in ("orig", "fix", "kalshi"):
        pooled[f"brier_{v}"] = float(np.mean((1 - kk[f"pw_{v}"]) ** 2))
        pooled[f"logloss_{v}"] = float(np.mean(-np.log(kk[f"pw_{v}"])))
    S = pd.concat([S, pd.DataFrame([pooled])], ignore_index=True)
    S = S.rename(columns=lambda c: c.replace("_orig", "_shared").replace("_fix", "_pool"))
    allz = allz.rename(columns=lambda c: c.replace("_orig", "_shared").replace("_fix", "_pool"))
    S.round(4).to_csv("probe2/partial_pool_summary.csv", index=False)
    allz.to_csv("probe2/partial_pool_by_update.csv", index=False)
    cols = ["race", "updates", "cover90_shared", "cover90_pool", "mean_z_shared", "mean_z_pool", "mae_k_shared", "mae_k_pool",
            "with_kalshi", "brier_shared", "brier_pool", "brier_kalshi", "logloss_shared", "logloss_pool", "logloss_kalshi"]
    pd.set_option("display.width", 260)
    print(S[cols].to_string(index=False, float_format=lambda v: f"{v:.3f}"))
    return S, scored


def plot(K, O, S, scored):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, (a, b, c) = plt.subplots(1, 3, figsize=(17, 6.2), gridspec_kw={"width_ratios": [0.8, 1.35, 1], "wspace": 0.32})
    # a: kappa by fit
    y = np.arange(len(K))[::-1]
    a.errorbar(K.kappa, y, xerr=1.645 * K.se, fmt="o", color="#1864ab", ecolor="#a5c8ec", capsize=0, ms=5)
    a.axvline(0, color="#52514e", lw=0.6, ls=":")
    a.axvline(1, color="#52514e", lw=0.6, ls=":")
    a.set_yticks(y, [f.replace("leave out ", "w/o ") for f in K.fit], fontsize=8)
    a.set_xlabel("kappa (0 = ignore partial counts, 1 = full pooling)")
    a.set_title("kappa learned from 2020 counts (90% CI)", loc="left", fontsize=10.5)
    # b: PA projections
    pa = next(d for d in scored if d.race.iloc[0] == "PA-P-2024")
    for v, col, lab in (("orig", "#1864ab", "shared error (last step)"), ("fix", "#e8590c", "shared error + partial-count pooling")):
        b.fill_between(pa.t, (pa[f"M_{v}"] - CF.Z90 * pa[f"S_{v}"]) / 1e3, (pa[f"M_{v}"] + CF.Z90 * pa[f"S_{v}"]) / 1e3,
                       color=col, alpha=0.13, lw=0)
        b.plot(pa.t, pa[f"M_{v}"] / 1e3, color=col, lw=1.6, marker="o", ms=3, label=f"{lab}: projection, 90% range")
    b.axhline(CF.PA_FINAL / 1e3, color="black", lw=1.2, ls="--")
    b.text(pa.t.iloc[2], CF.PA_FINAL / 1e3 - 6, "actual final: Trump +120k", fontsize=8.5, va="top")
    b.axhline(0, color="#52514e", lw=0.6, ls=":")
    b.xaxis.set_major_locator(mdates.HourLocator(tz=XC.ET))
    b.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p", tz=XC.ET))
    b.set_ylabel("Projected Harris - Trump (thousand votes)")
    b.set_xlabel("Election night, Nov 5-6 2024 (ET)")
    b.set_title("Pennsylvania 2024: projection with 90% range", loc="left", fontsize=10.5)
    b.legend(fontsize=8, loc="lower right", frameon=False)
    # c: mean signed z by race
    s = S[S.race != "ALL (pooled updates)"].sort_values("race").reset_index(drop=True)
    yy = np.arange(len(s))[::-1]
    c.barh(yy + 0.2, s.mean_z_shared.clip(-6, 6), 0.38, color="#1864ab", label="shared error")
    c.barh(yy - 0.2, s.mean_z_pool.clip(-6, 6), 0.38, color="#e8590c", label="+ partial-count pooling")
    c.axvspan(-1, 1, color="#e9ecef", zorder=0)
    c.axvline(0, color="black", lw=0.8)
    c.set_yticks(yy, [f"{r} ({int(u)})" for r, u in zip(s.race, s.updates)], fontsize=8.5)
    c.set_xlabel("Mean (final - projection) / sd   (shaded: within 1 sd)")
    c.set_title("Projection bias by race (updates)", loc="left", fontsize=10.5)
    c.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.5, -0.12), ncol=2, frameon=False)
    fig.suptitle("Conformal county model: trusting the partial counts of counties still counting, by an amount learned from 2020",
                 x=0.01, ha="left", fontsize=13)
    fig.text(0.01, 0.01, "kappa: weighted regression of unfinished counties' final residual on lambda x partial residual, 2020 presidential "
             "count, 10 states (NYT county pages). Bias: + means the projection was too far toward the Republican (or listed second) candidate.",
             fontsize=7.8, color="#52514e")
    fig.subplots_adjust(left=0.07, right=0.98, top=0.87, bottom=0.2)
    fig.savefig("plots/partial_pool.png", dpi=150)
    print("saved plots/partial_pool.png")


def main():
    K, O = learn_kappa()
    S, scored = run_all()
    plot(K, O, S, scored)


if __name__ == "__main__":
    main()
