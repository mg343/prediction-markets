# Step: Round 29: how far and how fast do waiting markets follow the counting states? Status: current (stopped: no power). Index: SCRIPTS.md
"""When states already counting swing toward a party, how far and how fast do states not yet counting follow?

Design (written before the run): FINDINGS.md, Round 29. The first version (10-minute bins, nine coefficients) failed
its own synthetic check, so it was replaced by this one (5-minute bins, three coefficients). This version's power check
also fails: with real noise it never detects a known response, even one twice the size of the news. By the decision
rule the regression on the real data is not interpreted; `--run` prints it for the record only.
Five-minute bins from 6pm ET. In each bin:
  news     = average change in the Democrat's price among races whose polls had closed by the start of the bin and
             were still undecided (3-97%) at the start;
  response = average change among races whose own polls close after the end of the bin and were competitive
             (Democrat 5-95%) at 5:55pm ET. Nothing of theirs can have been counted.
Regression: response(t) on news(t), the summed news of the previous hour, and news(t+1..t+2) as a check.
Intervals: moving-block bootstrap over bins (blocks of one hour), within year.
Checks: synthetic waiting markets (null and a known lagged response) through the same code; drop poll-closing bins.
Uses cached Kalshi minute candles via xreplicate.py.
Outputs: probe2/xwave_bins.csv (and probe2/xwave_summary.csv with --run)
"""
import numpy as np
import pandas as pd

import xreplicate as XR

ET = "America/New_York"
BIN = pd.Timedelta(minutes=5)
HOUR = 12                                                   # bins per hour
rng = np.random.default_rng(29)


def races(P, year):
    out = []
    for r in P:
        if not (r["two_way"] and r["winner_party"] in ("D", "R")):
            continue
        s = r["_w"].p
        pD = s if r["winner_party"] == "D" else 1 - s
        out.append({"year": year, "race": r["race"], "pc": r["poll_close"], "call": r["call"],
                    "pD": pd.DataFrame({"p": pD})})
    return out


def bins(R, year):
    day = XR.YEARS[year]
    t0 = (day + pd.Timedelta(hours=18)).tz_convert("UTC")
    base = t0 - pd.Timedelta(minutes=5)
    p55 = {r["race"]: XR.at(r["pD"], base) for r in R}
    closes = sorted({r["pc"] for r in R})
    rows, t = [], t0
    while True:
        a, b = t, t + BIN
        cnt, wait = [], []
        for r in R:
            pa, pb = XR.at(r["pD"], a), XR.at(r["pD"], b)
            if not (np.isfinite(pa) and np.isfinite(pb)):
                continue
            if r["pc"] <= a and 0.03 <= pa <= 0.97 and r["call"] > a:
                cnt.append(pb - pa)
            elif r["pc"] >= b and 0.05 <= p55[r["race"]] <= 0.95:
                wait.append(pb - pa)
        if len(wait) < 3:
            break
        rows.append({"year": year, "bin_start_et": a.tz_convert(ET).strftime("%H:%M"),
                     "news_pp": 100 * np.mean(cnt) if cnt else np.nan, "n_counting": len(cnt),
                     "response_pp": 100 * np.mean(wait), "n_waiting": len(wait),
                     "poll_close_bin": any(a <= c < b for c in closes)})
        t = b
    return pd.DataFrame(rows)


def design(B, resp="response_pp"):
    """Three regressors per bin t: same bin, the previous hour (sum of t-1..t-11), and the next 10 min (t+1, t+2, a check)."""
    out = []
    for _, g in B.groupby("year"):
        g = g.copy()
        n = g.news_pp.fillna(0.0)                          # no undecided counting race = no news
        g["same"] = n
        g["prev_hour"] = sum(n.shift(k) for k in range(1, HOUR))
        g["next10"] = n.shift(-1) + n.shift(-2)
        g["prev_hour_tail"] = sum(n.shift(k) for k in range(4, HOUR))   # used only by the synthetic check
        g["L4"] = n.shift(4)
        out.append(g)
    D = pd.concat(out)
    cols = ["same", "prev_hour", "next10"]
    return D.dropna(subset=cols + ["L4", resp]).reset_index(drop=True), cols


def fit(D, cols, resp="response_pp", keep=None):
    d = D if keep is None else D[keep(D)]
    X = [np.ones(len(d))] + [d[c].values for c in cols]
    if d.year.nunique() > 1:                                # separate intercept per year
        X.append((d.year == d.year.max()).astype(float).values)
    beta = np.linalg.lstsq(np.column_stack(X), d[resp].values, rcond=None)[0]
    b = dict(zip(cols, beta[1:1 + len(cols)]))
    # "prev_hour" is the per-bin coefficient on each of the 11 earlier bins; total over the hour = same + 11 * prev_hour
    b["hour_total"] = b["same"] + (HOUR - 1) * b["prev_hour"]
    b["same_share"] = b["same"] / b["hour_total"] if b["hour_total"] else np.nan
    return b


def boot(D, cols, resp="response_pp", keep=None, n=2000):
    d0 = D if keep is None else D[keep(D)]
    groups = [g.reset_index(drop=True) for _, g in d0.groupby("year")]
    sims = []
    for _ in range(n):
        parts = []
        for g in groups:
            m = len(g)
            starts = rng.integers(0, max(1, m - HOUR + 1), size=int(np.ceil(m / HOUR)))
            idx = np.concatenate([np.arange(s, min(s + HOUR, m)) for s in starts])[:m]
            parts.append(g.iloc[idx])
        f = fit(pd.concat(parts), cols, resp)
        sims.append((f["hour_total"], f["same"], f["next10"]))
    return np.nanpercentile(np.array(sims), [2.5, 97.5], axis=0)


def power(D, cols, true=0.3, reps=300):
    """Real waiting-market noise (shuffled in hour blocks within year) + a known response: `true` points per point of news,
    20 minutes later. Returns how often the method's interval excludes zero, and the average estimate."""
    hits, est = 0, []
    for _ in range(reps):
        E = D.copy()
        for y, g in E.groupby("year"):
            idx = g.index.values
            blocks = [idx[i:i + HOUR] for i in range(0, len(idx), HOUR)]
            perm = np.concatenate([blocks[j] for j in rng.permutation(len(blocks))])
            E.loc[idx, "syn"] = D.loc[perm, "response_pp"].values + true * D.loc[idx, "L4"].values
        f = fit(E, cols, "syn")
        ci = boot(E, cols, "syn", n=200)
        est.append(f["hour_total"])
        hits += ci[0, 0] > 0
    return hits / reps, float(np.mean(est)), float(np.std(est))


def main():
    B = pd.concat([bins(races(XR.panel24(), 2024), 2024), bins(races(XR.panel26(), 2026), 2026)], ignore_index=True)
    B.to_csv("probe2/xwave_bins.csv", index=False)
    print(B.groupby("year").agg(bins=("news_pp", "size"), first=("bin_start_et", "first"), last=("bin_start_et", "last"),
                                waiting_max=("n_waiting", "max"), counting_med=("n_counting", "median")).to_string())
    D, cols = design(B)
    D["syn_null"] = rng.normal(0, D.response_pp.std(), len(D))
    f = fit(D, cols, "syn_null")
    print(f"synthetic null: hour total {f['hour_total']:+.2f}")
    for true in (0.0, 0.3):
        hit, m, sd = power(D, cols, true)
        print(f"power check, true {true}: interval excludes 0 in {hit:.0%}; mean estimate {m:+.2f} (sd {sd:.2f})")
    if "--run" not in __import__("sys").argv:
        return
    rows = []
    specs = [("2024", lambda d: d.year == 2024), ("2026", lambda d: d.year == 2026), ("pooled", None),
             ("pooled, poll-closing bins dropped", lambda d: ~d.poll_close_bin)]
    for name, keep in specs:
        f = fit(D, cols, keep=keep)
        ci = boot(D, cols, keep=keep)
        rows.append({"sample": name, "bins": int(len(D) if keep is None else keep(D).sum()),
                     "hour_total": f["hour_total"], "hour_lo": ci[0, 0], "hour_hi": ci[1, 0],
                     "same": f["same"], "same_lo": ci[0, 1], "same_hi": ci[1, 1], "same_share": f["same_share"],
                     "prev_hour_per_bin": f["prev_hour"], "next10": f["next10"], "next10_lo": ci[0, 2], "next10_hi": ci[1, 2]})
    T = pd.DataFrame(rows)
    T.to_csv("probe2/xwave_summary.csv", index=False)
    print(T.to_string(index=False, float_format=lambda v: f"{v:+.2f}"))


if __name__ == "__main__":
    main()
