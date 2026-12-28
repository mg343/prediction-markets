# Step: PA 2024 with county models. Its conformal edge turned out to be overconfidence. Status: superseded by conformal_fix.py.  Index: SCRIPTS.md
"""PA 2024: is "the conformal county model beat Kalshi" robust, and did Kalshi follow the public county models?

Uses pa2024_core.py (testbed copy of ../pa2024_trump_graph.py: same loaders and models) and its cache kalshi/pa2024/. Everything here is historical.

1. Sensitivity. The PA Dept. of State site gives no % reporting, so the county models need assumptions. Rerun the
   Hierarchical Bayesian swing model and Conformal regression under each choice:
     - FULL_AT: a county counts as fully counted at {95, 97, 98, 99}% of its expected total
     - expected totals: 2020 turnout scaled to AP's expected vote at the time (default), or plain 2020 turnout (no AP)
     - lag: shift every county capture later by {0, 10, 20} min (Wayback first-seen times can lag the release, but if
       anything they are late, so 0 is the conservative case for the models; positive lag penalizes them further)
     - minimum fully counted counties before conformal reports: {10, 15, 20}
   Score: Brier vs the outcome, model and Kalshi (+5 min) at the same times, up to the AP call; and the time each
   first went below 5% for Harris and stayed there.
2. Lead-lag. At each county capture: gap = model - Kalshi(t+5). Does Kalshi move toward the model over the next
   30 min (slope of Kalshi change on gap)? Same for NYT's live model, for comparison.

Outputs: probe2/pa2024_robust_grid.csv, probe2/pa2024_leadlag.csv, plots/pa2024_robust.png
Usage:   .venv/bin/python pa2024_robust.py
"""
import contextlib
import io
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
import pa2024_core as G                                                # noqa: E402  (testbed copy of ../pa2024_trump_graph.py)

import matplotlib                                                      # noqa: E402
matplotlib.use("Agg")
import matplotlib.pyplot as plt                                        # noqa: E402
import matplotlib.dates as mdates                                      # noqa: E402

ET = G.ET


def load():
    with contextlib.redirect_stdout(io.StringIO()):
        state, call = G.get_state_counts()
        counties = G.get_county_counts()
        base, turn20, base16 = G.get_baselines()
        kalshi = 1 - G.get_kalshi()
    return state, call, counties, base, turn20, base16, kalshi


def run_models(state, counties, base, turn20, base16, full_at=0.98, ap_scale=True, min_full=10):
    names = sorted(set(counties.county) & set(base.index))
    T20 = turn20.loc[names].to_numpy(float)
    rows = []
    for t, g in counties.groupby("t"):
        g = g.set_index("county").reindex(names).fillna(0)
        ap = float(state.expected[state.t <= t].iloc[-1]) if (state.t <= t).any() else float(state.expected.iloc[0])
        E = T20 * (ap / T20.sum() if ap_scale else 1.0)
        n = (g.harris + g.trump + g.other).to_numpy(float)
        full = n / E >= full_at
        u = {"n": n, "m": (g.harris - g.trump).to_numpy(float), "p": np.where(full, 100, 100 * np.minimum(n / E, 0.99)),
             "E": np.where(full, n, np.maximum(E, n)), "b24": base.loc[names].to_numpy(),
             "s20": base16.loc[names].to_numpy(), "tot24": T20}
        ctx = {"ap": ap if ap_scale else max(E.sum(), n.sum())}
        conf = G.conformal_regression(u, ctx) if full.sum() >= min_full else np.nan
        rows.append({"t": t, "hier": G.hierarchical_bayesian_swing(u, ctx), "conf": conf, "full": int(full.sum())})
    return pd.DataFrame(rows)


def stays_below(ts, p, thr=0.05):
    """First time p went below thr and never came back above it (NaN rows ignored)."""
    s = pd.Series(np.asarray(p, float), index=pd.DatetimeIndex(ts)).dropna()
    if s.empty or s.iloc[-1] >= thr:
        return pd.NaT
    above = s[s >= thr]
    after = s[s.index > above.index[-1]] if len(above) else s
    return after.index[0]


def score(ts, p, kalshi, call):
    s = pd.Series(np.asarray(p, float), index=pd.DatetimeIndex(ts)).dropna()
    s = s[s.index <= call]
    if s.empty:
        return dict(n=0)
    k = np.array([kalshi.asof(t + pd.Timedelta(minutes=5)) for t in s.index])
    kser = kalshi[(kalshi.index >= s.index[0]) & (kalshi.index <= call)]
    return dict(n=len(s), first=s.index[0], brier=float(np.mean(s ** 2)), brier_kalshi=float(np.mean(k ** 2)),
                max_p=float(s.max()), below5=stays_below(s.index, s.values), kalshi_below5=stays_below(kser.index, kser.values))


def leadlag(ts, p, kalshi, horizon=30):
    out = []
    for t, x in zip(ts, p):
        if np.isnan(x):
            continue
        k0 = kalshi.asof(t + pd.Timedelta(minutes=5))
        k1 = kalshi.asof(t + pd.Timedelta(minutes=5 + horizon))
        out.append((t, x - k0, k1 - k0))
    d = pd.DataFrame(out, columns=["t", "gap", "dk"])
    if len(d) < 5:
        return d, np.nan, np.nan, np.nan
    slope = np.polyfit(d.gap, d.dk, 1)[0]
    # block bootstrap over captures for a rough 90% interval
    rng = np.random.default_rng(0)
    bs = [np.polyfit(*d.sample(len(d), replace=True, random_state=rng.integers(1e9))[["gap", "dk"]].T.values, 1)[0]
          for _ in range(2000)]
    return d, slope, *np.quantile(bs, [0.05, 0.95])


def main():
    state, call, counties, base, turn20, base16, kalshi = load()
    print(f"{counties.t.nunique()} county captures, AP call {call.tz_convert(ET):%-I:%M %p} ET")

    # 1. sensitivity grid
    grid = []
    for full_at in (0.95, 0.97, 0.98, 0.99):
        for ap_scale in (True, False):
            cm = run_models(state, counties, base, turn20, base16, full_at, ap_scale)
            for lag in (0, 10, 20):
                ts = cm.t + pd.Timedelta(minutes=lag)
                for min_full in (10, 15, 20):
                    conf = np.where(cm.full >= min_full, cm.conf, np.nan)
                    for model, p in (("conformal", conf), ("hierarchical", cm.hier.values)):
                        if model == "hierarchical" and min_full != 10:
                            continue
                        grid.append(dict(model=model, full_at=full_at, ap_scale=ap_scale, lag=lag, min_full=min_full,
                                         **score(ts, p, kalshi, call)))
    g = pd.DataFrame(grid)
    g["beats_kalshi"] = g.brier < g.brier_kalshi
    g["lead_min"] = (g.kalshi_below5 - g.below5).dt.total_seconds() / 60
    os.makedirs(os.path.join(HERE, "probe2"), exist_ok=True)
    g.to_csv(os.path.join(HERE, "probe2", "pa2024_robust_grid.csv"), index=False)
    pd.set_option("display.width", 200)
    for model in ("conformal", "hierarchical"):
        x = g[g.model == model]
        print(f"\n{model}: {len(x)} settings, beats Kalshi on Brier in {x.beats_kalshi.sum()}; "
              f"below 5% before Kalshi in {(x.lead_min > 0).sum()} (median lead {x.lead_min.median():.0f} min)")
        cols = ["full_at", "ap_scale", "lag", "min_full", "n", "brier", "brier_kalshi", "max_p", "lead_min"]
        print(x[x.lag == 0][cols].to_string(index=False, float_format=lambda v: f"{v:.3f}"))

    # 2. lead-lag at the default settings
    cm = run_models(state, counties, base, turn20, base16)
    pre = state.t <= call
    ll = []
    for name, ts, p in (("Conformal regression", cm.t, cm.conf.values), ("Hierarchical Bayesian swing", cm.t, cm.hier.values),
                        ("NYT live model", state.t[pre], state.nyt_p[pre].values.astype(float)),
                        ("Statewide counted-share", state.t[pre], [G.statewide_counted_share(r.harris, r.trump, r.counted, r.expected)
                                                                   for r in state[pre].itertuples()])):
        keep = np.asarray([t <= call for t in ts])
        d, b, lo, hi = leadlag(pd.Series(ts)[keep].tolist(), np.asarray(p, float)[keep], kalshi)
        ll.append(dict(model=name, n=len(d), slope=b, lo90=lo, hi90=hi, mean_gap=d.gap.mean() if len(d) else np.nan))
    ll = pd.DataFrame(ll)
    ll.to_csv(os.path.join(HERE, "probe2", "pa2024_leadlag.csv"), index=False)
    print("\nLead-lag: Kalshi change over next 30 min regressed on (model - Kalshi); slope > 0 = Kalshi moves toward the model")
    print(ll.to_string(index=False, float_format=lambda v: f"{v:.3f}"))

    plot(cm, state, kalshi, call, g)


def plot(cm, state, kalshi, call, g):
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, (a, b) = plt.subplots(1, 2, figsize=(15, 6.2), gridspec_kw={"width_ratios": [1.6, 1], "wspace": 0.25})
    x0, x1 = pd.Timestamp("2024-11-06 02:45", tz="UTC"), pd.Timestamp("2024-11-06 07:45", tz="UTC")
    k = kalshi[(kalshi.index >= x0) & (kalshi.index <= x1)]
    a.step(k.index, 100 * k, where="post", color="#16a34a", lw=2.4, label="Kalshi")
    for full_at, ls in ((0.95, ":"), (0.97, "--"), (0.98, "-"), (0.99, "-.")):
        x = run_models(state, G.get_county_counts(), *G.get_baselines(), full_at=full_at)
        a.plot(x.t, 100 * x.conf, ls=ls, color="#ae3ec9", lw=1.5, marker="o", ms=2.5,
               label=f"Conformal regression, full at {full_at:.0%}")
    a.plot(state.t, 100 * state.nyt_p, color="#e0b000", lw=1.4, drawstyle="steps-post", label="NYT live model")
    a.axvline(call, color="black", lw=0.8, ls="--")
    a.text(call, 1, " AP call", rotation=90, ha="right", va="bottom", fontsize=8.5)
    a.set_xlim(x0, x1)
    a.set_ylim(0, 60)
    a.set_ylabel("P(Harris wins), %")
    a.xaxis.set_major_locator(mdates.HourLocator(tz=ET))
    a.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p", tz=ET))
    a.set_title("Conformal regression under each 'fully counted' cutoff, vs Kalshi", loc="left", fontsize=10.5)
    a.legend(fontsize=8, loc="upper center", bbox_to_anchor=(0.62, 1.0), frameon=False)

    c = g[(g.model == "conformal")].copy()
    c["label"] = c.apply(lambda r: f"{r.full_at:.0%}{'' if r.ap_scale else ' noAP'}", axis=1)
    cols = {0: "#ae3ec9", 10: "#c77dda", 20: "#e2bdea"}
    for lag, sub in c[c.min_full == 10].groupby("lag"):
        b.scatter(sub.brier_kalshi, sub.brier, s=36, color=cols[lag], edgecolor="black", lw=0.4, label=f"capture time + {lag} min", zorder=3)
    lim = max(c.brier.max(), c.brier_kalshi.max()) * 1.1
    b.plot([0, lim], [0, lim], color="#52514e", lw=0.8, ls=":")
    b.text(lim * 0.97, lim * 0.9, "model = Kalshi", ha="right", fontsize=8, color="#52514e", rotation=0)
    b.set_xlim(0, lim)
    b.set_ylim(0, lim)
    b.set_xlabel("Kalshi Brier at the same times")
    b.set_ylabel("Conformal regression Brier")
    b.set_title("Every setting (below the line = model beat Kalshi)", loc="left", fontsize=10.5)
    b.legend(fontsize=8, frameon=False, loc="upper left")
    fig.suptitle("Pennsylvania 2024: is the conformal county model's edge over Kalshi robust?", x=0.01, ha="left", fontsize=13)
    fig.text(0.01, 0.01, "Settings: fully-counted cutoff 95-99% of expected; county totals scaled to AP's expected vote or plain 2020 turnout; "
             "county capture times shifted 0/10/20 min later. Brier vs outcome, up to the AP call (2:29am ET).", fontsize=7.8, color="#52514e")
    fig.subplots_adjust(left=0.05, right=0.98, top=0.88, bottom=0.12)
    out = os.path.join(HERE, "plots", "pa2024_robust.png")
    fig.savefig(out, dpi=150)
    print("saved", os.path.relpath(out, HERE))


if __name__ == "__main__":
    main()
