# Step: synthesis, is the general-election mispricing just one unpriced national swing? Status: current. Index: SCRIPTS.md
"""Fits P(Democrat wins) = Phi(c_year + b * probit(price)) on general-election contracts (Democrat side, corrected panel).
H0 (one habit): b = 1 once each election year gets its own shift. H1 (a second habit): b > 1, prices squeezed toward 50/50.
First runs a simulated null (prices right except a shared yearly shift), which must return b ~ 1.
Output: results/unify.csv. Design: FINDINGS.md, "is the general-election mispricing just one unpriced national swing?"
"""
import os
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
import calibration as C  # noqa: E402

rng = np.random.default_rng(5)
BOOT = 2000


def fit(x, y, year):
    """Probit MLE of y on [year dummies, x] by Newton; returns b (slope on x) and year shifts."""
    yrs = sorted(set(year))
    X = np.column_stack([(year == v).astype(float) for v in yrs] + [x])
    beta = np.zeros(X.shape[1])
    for _ in range(100):
        z = X @ beta
        p = np.clip(norm.cdf(z), 1e-9, 1 - 1e-9)
        f = norm.pdf(z)
        g = X.T @ (f * (y - p) / (p * (1 - p)))
        W = f ** 2 / (p * (1 - p))
        H = (X * W[:, None]).T @ X + 1e-8 * np.eye(len(beta))
        step = np.linalg.solve(H, g)
        beta += step
        if np.abs(step).max() < 1e-9:
            break
    return beta[-1], dict(zip(yrs, beta[:-1]))


def boot(d):
    ev = d.event.unique()
    grp = dict(tuple(d.groupby("event")))
    out = []
    for _ in range(BOOT):
        s = pd.concat([grp[e] for e in rng.choice(ev, len(ev))])
        out.append(fit(s.x.to_numpy(), s.y.to_numpy(), s.year.to_numpy())[0])
    return np.percentile(out, [2.5, 97.5])


def simulate(d):
    """Simulated null on the real price distribution: truth = price shifted by one swing per year (b = 1)."""
    s = d.copy()
    shift = {y: (0.6 if y == "2026" else -0.4) for y in s.year.unique()}
    s["y"] = (rng.random(len(s)) < norm.cdf(s.x + s.year.map(shift))).astype(float)
    return fit(s.x.to_numpy(), s.y.to_numpy(), s.year.to_numpy())[0]


def main():
    M = C.load().set_index("ticker")
    D = pd.read_pickle("data/partisan_panel_fixed.pkl")
    D = D[(D.group == "general") & D.side.isin(["D", "R"]) & D.p.between(C.LO, C.HI)].copy()
    D["year"] = np.where(pd.to_datetime(D.ticker.map(M.close_time), utc=True) < pd.Timestamp("2025-07-01", tz="UTC"), "2024", "2026")
    D["pD"] = np.where(D.side == "D", D.p, 1 - D.p)
    D["y"] = np.where(D.side == "D", D.y, 1 - D.y).astype(float)
    D["x"] = norm.ppf(D.pD)
    rows = []
    sims = [simulate(D[D.horizon == "1 week"]) for _ in range(200)]
    print(f"simulated null (truth b = 1): mean b = {np.mean(sims):.2f}, sd {np.std(sims):.2f}")
    rows.append({"horizon": "simulated null", "model": "with year shifts", "b": np.mean(sims), "lo95": np.percentile(sims, 2.5),
                 "hi95": np.percentile(sims, 97.5), "n": len(D[D.horizon == "1 week"])})
    for h in ("1 week", "1 month"):
        d = D[D.horizon == h]
        for model, yr in (("no year shift", np.array(["all"] * len(d))), ("with year shifts", d.year.to_numpy())):
            dd = d.assign(year=yr)
            b, shifts = fit(dd.x.to_numpy(), dd.y.to_numpy(), dd.year.to_numpy())
            lo, hi = boot(dd)
            rows.append({"horizon": h, "model": model, "b": b, "lo95": lo, "hi95": hi, "n": len(dd),
                         "shifts": {k: round(v, 2) for k, v in shifts.items()}})
            print(f"{h:8s} {model:17s} b = {b:.2f} [{lo:.2f}, {hi:.2f}]  shifts {shifts}  n={len(dd)}", flush=True)
    pd.DataFrame(rows).to_csv("results/unify.csv", index=False)


if __name__ == "__main__":
    main()
