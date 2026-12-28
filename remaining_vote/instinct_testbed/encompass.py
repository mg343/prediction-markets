# Step: Encompassing test on the final margin. Status: current but not cited (favours the model by design).  Index: SCRIPTS.md
"""Encompassing test: does Kalshi know something about the final margin that the best public county model doesn't?

The project's core claim: if smart money trades on public information, then at each count update Kalshi's price should
carry no information about the outcome beyond a good public model fed the same count. Binary outcomes give only 7
independent data points (one per race), so test on the final MARGIN, which every update predicts:

  For each update (race r, time t) with the model's projection M, sd S and Kalshi's P(Dem wins) K:
      y = final margin / S                      (truth, in units of the model's sd)
      m = M / S                                 (model's projection, same units)
      k = Phi^-1(K)                             (Kalshi's implied z, i.e. the margin/S at which a normal model gives K)
  Regress  y = a + b m + c k.
      c > 0 : Kalshi's disagreement with the model points toward the truth -> information beyond the public model.
      b > 0 : the model carries information beyond Kalshi.
  If the model were sufficient (and calibrated): b = 1, c = 0. If Kalshi were sufficient: b = 0.

Inference: updates within a race are strongly dependent, so standard errors are clustered by race; with only 7
clusters, p-values come from a wild cluster bootstrap (Rademacher weights on the 7 races: all 2^7 = 128 sign patterns,
restricted under the null). Leave-one-race-out fits show whether any race drives the result.

Models: "shared error" (conformal_fix.py) and "shared error + partial-count pooling" (partial_pool.py), read from
probe2/partial_pool_by_update.csv. Updates where Kalshi had closed are excluded. Historical only.
Outputs: probe2/encompass_fits.csv, plots/encompass.png
Usage:   .venv/bin/python encompass.py
"""
import itertools
import os

import numpy as np
import pandas as pd
from scipy.stats import norm

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                        # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
CLIP = 0.005                       # Kalshi prices pinned near 0/1: cap the implied z at about +/-2.6


def build(d, v):
    d = d.dropna(subset=[f"M_{v}", f"S_{v}", "kalshi"]).copy()
    d["y"] = d.final / d[f"S_{v}"]
    d["m"] = d[f"M_{v}"] / d[f"S_{v}"]
    d["k"] = norm.ppf(d.kalshi.clip(CLIP, 1 - CLIP))
    return d.reset_index(drop=True)


def ols(d, cols):
    X = np.column_stack([np.ones(len(d))] + [d[c] for c in cols])
    beta, *_ = np.linalg.lstsq(X, d.y.to_numpy(), rcond=None)
    return beta, X


def cluster_se(d, cols, beta, X):
    e = d.y.to_numpy() - X @ beta
    XtXi = np.linalg.inv(X.T @ X)
    meat = sum(np.outer(X[g].T @ e[g], X[g].T @ e[g]) for g in d.groupby("race").indices.values())
    G = d.race.nunique()
    return np.sqrt(np.diag(XtXi @ meat @ XtXi) * G / (G - 1))


def wild_p(d, cols, j):
    """Wild cluster bootstrap p-value for H0: coefficient j (0 = intercept) = 0, null imposed, all sign patterns."""
    beta, X = ols(d, cols)
    se = cluster_se(d, cols, beta, X)
    t_obs = beta[j] / se[j]
    rest = [c for i, c in enumerate(cols, start=1) if i != j]
    b0, X0 = ols(d, rest)
    fit0, e0 = X0 @ b0, d.y.to_numpy() - X0 @ b0
    races = sorted(d.race.unique())
    idx = d.groupby("race").indices
    ts = []
    for signs in itertools.product((-1, 1), repeat=len(races)):
        w = np.empty(len(d))
        for s, r in zip(signs, races):
            w[idx[r]] = s
        dd = d.assign(y=fit0 + w * e0)
        bb, XX = ols(dd, cols)
        ts.append(bb[j] / cluster_se(dd, cols, bb, XX)[j])
    return float(np.mean(np.abs(ts) >= abs(t_obs) - 1e-12))


def fit_all(d, label):
    rows = []
    for name, cols in (("model only", ["m"]), ("Kalshi only", ["k"]), ("both", ["m", "k"])):
        beta, X = ols(d, cols)
        se = cluster_se(d, cols, beta, X)
        r2 = 1 - np.sum((d.y - X @ beta) ** 2) / np.sum((d.y - d.y.mean()) ** 2)
        row = {"model": label, "fit": name, "n": len(d), "races": d.race.nunique(), "a": beta[0], "r2": r2}
        for i, c in enumerate(cols, start=1):
            row[c], row[f"se_{c}"], row[f"p_{c}"] = beta[i], se[i], wild_p(d, cols, i)
        rows.append(row)
    for r in sorted(d.race.unique()):                                  # leave one race out, both regressors
        sub = d[d.race != r]
        beta, X = ols(sub, ["m", "k"])
        rows.append({"model": label, "fit": f"both, without {r}", "n": len(sub), "races": sub.race.nunique(),
                     "a": beta[0], "m": beta[1], "k": beta[2]})
    return pd.DataFrame(rows)


def main():
    raw = pd.read_csv("probe2/partial_pool_by_update.csv", parse_dates=["t"])
    out = []
    data = {}
    for v, label in (("shared", "Conformal + shared error"), ("pool", "Conformal + shared error + partial-count pooling")):
        d = build(raw, v)
        data[v] = d
        out.append(fit_all(d, label))
    F = pd.concat(out, ignore_index=True)
    F.to_csv("probe2/encompass_fits.csv", index=False)
    pd.set_option("display.width", 220)
    show = ["model", "fit", "n", "a", "m", "se_m", "p_m", "k", "se_k", "p_k", "r2"]
    print(F[[c for c in show if c in F]].to_string(index=False, float_format=lambda x: f"{x:.3f}"))

    # by race: sign agreement of Kalshi's disagreement with the model's error
    print("\nPer race: corr(Kalshi z - model z, truth z - model z); share of updates where Kalshi leaned toward the truth")
    for v in ("shared", "pool"):
        d = data[v]
        g = d.assign(gap=d.k - d.m, err=d.y - d.m).groupby("race").apply(
            lambda x: pd.Series({"n": len(x), "corr": x.gap.corr(x.err), "toward_truth": float(np.mean(np.sign(x.gap) == np.sign(x.err)))}))
        print(v, "\n", g.round(3).to_string())
    plot(data["pool"], F[F.model.str.contains("pooling")])


def plot(d, F):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, (a, b) = plt.subplots(1, 2, figsize=(14.5, 6.2), gridspec_kw={"width_ratios": [1.25, 1], "wspace": 0.28})
    cols = dict(zip(sorted(d.race.unique()), ["#1864ab", "#e8590c", "#2b8a3e", "#c2255c", "#7048e8", "#e0b000", "#495057"]))
    gap, err = d.k - d.m, d.y - d.m
    for r, g in d.groupby("race"):
        a.scatter((g.k - g.m).clip(-8, 8), (g.y - g.m).clip(-8, 8), s=16, color=cols[r], alpha=0.75, label=r, lw=0)
    a.axhline(0, color="#52514e", lw=0.6)
    a.axvline(0, color="#52514e", lw=0.6)
    a.set_xlabel("Kalshi minus model (implied z)   ->  Kalshi more Democratic than the model")
    a.set_ylabel("Truth minus model (z)   ->  final more Democratic than projected")
    a.set_title("Each update: does Kalshi's disagreement point toward the truth?", loc="left", fontsize=10.5)
    a.text(7.8, 7.6, "Kalshi right\nwhere they differ", ha="right", va="top", fontsize=8, color="#52514e")
    a.text(-7.8, -7.6, "Kalshi right\nwhere they differ", ha="left", va="bottom", fontsize=8, color="#52514e")
    a.legend(fontsize=8, frameon=False, loc="lower right", ncol=2, title="race (updates with Kalshi)", title_fontsize=8)
    a.set_xlim(-8.5, 8.5)
    a.set_ylim(-8.5, 8.5)

    rows = F[F.fit.str.startswith("both")].reset_index(drop=True)
    y = np.arange(len(rows))[::-1]
    b.scatter(rows.m, y + 0.12, color="#1864ab", s=30, label="b: model coefficient", zorder=3)
    b.scatter(rows.k, y - 0.12, color="#16a34a", s=30, marker="s", label="c: Kalshi coefficient", zorder=3)
    full = rows.iloc[0]
    b.errorbar([full.m], [y[0] + 0.12], xerr=[[1.96 * full.se_m]], color="#1864ab", lw=1.2, capsize=0)
    b.errorbar([full.k], [y[0] - 0.12], xerr=[[1.96 * full.se_k]], color="#16a34a", lw=1.2, capsize=0)
    b.axvline(0, color="#52514e", lw=0.6)
    b.axvline(1, color="#52514e", lw=0.6, ls=":")
    b.set_yticks(y, ["all races (clustered 95% CI)"] + [f.replace("both, without ", "without ") for f in rows.fit[1:]], fontsize=8.5)
    b.set_xlabel("coefficient in  truth = a + b * model + c * Kalshi  (z units)")
    b.set_title("Who adds information beyond the other?", loc="left", fontsize=10.5)
    b.legend(fontsize=8, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.13), ncol=2)
    fig.suptitle("Encompassing test: Kalshi vs the best public county model, final margin, 7 races", x=0.01, ha="left", fontsize=13)
    fig.text(0.01, 0.01, "Model: conformal regression + shared error + partial-count pooling. z = margin / model sd; Kalshi z = Phi^-1(price), "
             "price capped at 0.5%-99.5%. Updates: county-count updates while Kalshi traded (PA 2024, MS, IA, SC, KS, NE, MI 2026).",
             fontsize=7.8, color="#52514e")
    fig.subplots_adjust(left=0.06, right=0.98, top=0.88, bottom=0.2)
    fig.savefig("plots/encompass.png", dpi=150)
    print("saved plots/encompass.png")


if __name__ == "__main__":
    main()
