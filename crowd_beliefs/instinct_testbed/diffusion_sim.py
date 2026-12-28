"""Question 3, step 0: does our measurement of "news diffusion" return zero on a market that is up to date by construction?

Why: Q1's first timing rule made a perfectly calibrated fake market look timid. Before measuring Q3 on real Kalshi data, we
run the planned measurement on synthetic markets where we know the true answer, to check for bias and power.
What: national swing = hourly random walk with a jump at each event; each linked market's price = Phi(own position + swing),
so in probit units every linked market moves one-for-one with the swing. Headline market (e.g. House control) likewise.
  Scenarios:  A  up to date, perfect data
              B  up to date, but thin markets only print a candle in hours with activity (forward-filled), 1c ticks
              C  like B, but linked markets absorb only half of each jump at once and the rest linearly over 7 days (D = 0.5)
Measures:   naive   uses forward-filled hourly prices at +2h and +7d (what a quick analysis would do)
            clean   uses the first real candle at/after +2h and the last real candle at/before +7d (no forward fill)
Output: results/diffusion_sim.csv (bias, spread, rejection rates for each scenario x measure). Usage: python diffusion_sim.py
"""
import os

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
rng = np.random.default_rng(7)

EVENTS, LINKED = 25, 20            # events per study; linked markets per event (about what the real data supports)
PRE, POST = 24 * 14, 24 * 7       # hours simulated before / after each event
JUMP_SD = 0.15                      # event jump, probit units (4 Nov 2025: House control moved ~0.22)
WALK_SD = 0.004                     # hourly national drift, probit units
LOCAL_SD = 0.002                    # hourly race-specific noise, probit units
P_CANDLE_LINKED, P_CANDLE_HEAD = 0.15, 0.9   # chance an hour has a printed candle (thin linked vs deep headline)
REPS = 300


def tick(p):
    return np.clip(np.round(p * 100) / 100, 0.01, 0.99)


def study(D, sparse):
    """One synthetic study: returns per-(event, market) rows of headline window move and linked post moves."""
    rows = []
    T = PRE + POST + 1
    t0 = PRE                                    # event hour index
    for e in range(EVENTS):
        walk = np.cumsum(rng.normal(0, WALK_SD, T))
        J = rng.normal(0, JUMP_SD)
        swing = walk + J * (np.arange(T) >= t0)
        head = tick(norm.cdf(rng.normal(0.3, 0.3) + swing))
        h_obs = rng.random(T) < (P_CANDLE_HEAD if sparse else 1)
        # headline window move (-6h to +2h) from observed candles (deep market: nearly always observed)
        hp = pd.Series(np.where(h_obs, head, np.nan)).ffill().bfill().to_numpy()
        dh = norm.ppf(hp[t0 + 2]) - norm.ppf(hp[t0 - 6])
        # absorbed share of the jump at each hour, for linked markets
        absorbed = np.where(np.arange(T) < t0, 0.0,
                            np.minimum(1.0, (1 - D) + D * np.clip((np.arange(T) - t0) / POST, 0, 1)))
        for i in range(LINKED):
            side = rng.choice([1, -1])
            pos = rng.normal(0, 0.8)
            perceived = walk + J * absorbed
            p = tick(norm.cdf(pos + side * perceived + np.cumsum(rng.normal(0, LOCAL_SD, T))))
            obs = rng.random(T) < (P_CANDLE_LINKED if sparse else 1)
            ff = pd.Series(np.where(obs, p, np.nan)).ffill().bfill().to_numpy()
            idx = np.flatnonzero(obs)
            a = idx[idx >= t0 + 2]; b = idx[idx <= t0 + POST]
            naive = side * (norm.ppf(ff[t0 + POST]) - norm.ppf(ff[t0 + 2]))
            clean = side * (norm.ppf(p[b[-1]]) - norm.ppf(p[a[0]])) if len(a) and len(b) and b[-1] > a[0] else np.nan
            total = side * (norm.ppf(ff[t0 + POST]) - norm.ppf(ff[t0 - 6]))
            rows.append((e, dh, naive, clean, total))
    return pd.DataFrame(rows, columns=["event", "dh", "naive", "clean", "total"])


def slope_se(x, y, g):
    m = np.isfinite(y)
    x, y, g = x[m], y[m], g[m]
    X = np.column_stack([np.ones_like(x), x])
    beta = np.linalg.lstsq(X, y, rcond=None)[0]
    u = y - X @ beta
    XtX = np.linalg.inv(X.T @ X)
    S = sum(np.outer(X[g == k].T @ u[g == k], X[g == k].T @ u[g == k]) for k in np.unique(g))
    G = len(np.unique(g))
    V = XtX @ S @ XtX * G / (G - 1)
    return beta[1], np.sqrt(V[1, 1])


def main():
    os.makedirs("results", exist_ok=True)
    out = []
    for name, D, sparse in (("A: up to date, perfect data", 0.0, False),
                            ("B: up to date, sparse candles", 0.0, True),
                            ("C: half the jump arrives late (D=0.5), sparse", 0.5, True)):
        res = {"naive": [], "clean": [], "Dhat": []}
        for r in range(REPS):
            S = study(D, sparse)
            for meas in ("naive", "clean"):
                g, se = slope_se(S.dh.to_numpy(), S[meas].to_numpy(), S.event.to_numpy())
                res[meas].append((g, se))
            gt, _ = slope_se(S.dh.to_numpy(), S.total.to_numpy(), S.event.to_numpy())
            res["Dhat"].append(res["clean"][-1][0] / gt if gt else np.nan)
        for meas in ("naive", "clean"):
            a = np.array(res[meas])
            lo = a[:, 0] - 1.96 * a[:, 1]
            hi = a[:, 0] + 1.96 * a[:, 1]
            out.append({"scenario": name, "measure": meas, "true_gamma": D, "mean_gamma": a[:, 0].mean(),
                        "sd_gamma": a[:, 0].std(), "share_H1 (CI>0)": (lo > 0).mean(),
                        "share_H0 (CI covers 0, upper<0.15)": ((lo <= 0) & (hi >= 0) & (hi < 0.15)).mean(),
                        "mean_D_share_late (clean)": np.nanmean(res["Dhat"]) if meas == "clean" else np.nan})
        print(name, "done", flush=True)
    R = pd.DataFrame(out)
    R.to_csv("results/diffusion_sim.csv", index=False)
    pd.set_option("display.width", 220)
    print(R.to_string(index=False, float_format=lambda v: f"{v:.3f}"))


if __name__ == "__main__":
    main()
