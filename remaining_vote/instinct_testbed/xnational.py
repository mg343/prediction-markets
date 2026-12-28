# Step: Round 11: do markets learn the national swing from other states? Status: current, in report.  Index: SCRIPTS.md
"""Cross-market learning: do election markets resolve on OTHER states' votes before their own count starts?

Polls close in waves (7pm ET to midnight). A market for a late-closing state sees hours of results from other
states before any of its own votes are counted. If outcomes share a national swing, a well-functioning market
should (a) move before its own polls close, (b) move in the right direction, and (c) absorb the other states'
news quickly, not with a lag.

  H1 pre-close resolution: between 6pm ET and its own poll close, the eventual winner's price rises more than in
     a placebo window of the same length earlier in the day (log-loss reduction, race bootstrap).
  H2 correct direction: the pre-close moves share a common partisan direction, and it matches which way the
     outcomes surprised the 6pm prices.
  H3 propagation speed: 5-minute Democratic-price changes in markets whose polls are still open follow the
     contemporaneous move in markets already counting (same bar), with no extra response in later bars.

Data: Kalshi 1-min candles (cached in kalshi/xrace/, gitignored) for every 2026 Senate + governor market;
NYT poll-closing times. Reuses xrace.py's loaders. Two-way races only for the partisan tests (the 8 races with a
third listed candidate are dropped there).

Outputs: probe2/xnational_races.csv, probe2/xnational_propagation.csv, probe2/plots/xnational.png
Usage: .venv/bin/python xnational.py
"""
import numpy as np
import pandas as pd

import xrace as X

BASE = pd.Timestamp("2026-11-03 22:55", tz="UTC")          # 5:55pm ET, before any poll closes
FIRST = pd.Timestamp("2026-11-04 00:00", tz="UTC")         # 7pm ET, first full-state closings
BAR = "5min"
rng = np.random.default_rng(7)
clip = lambda p: np.clip(p, 0.005, 0.995)
logit = lambda p: np.log(clip(p) / (1 - clip(p)))


def at(s, t):
    x = s.p[s.index <= t]
    return float(x.iloc[-1]) if len(x) and np.isfinite(x.iloc[-1]) else np.nan


def load():
    ev = X.events()
    polls, calls = X.nyt_meta()
    R = pd.read_csv("probe2/xrace_races.csv", parse_dates=["poll_close", "call"])
    rows = []
    for e in ev:
        r = R[R.race == e["event"]]
        if r.empty:
            continue
        r = r.iloc[0]
        w = [m for m in e["markets"] if m["result"] == "yes"][0]
        two_way = len(e["markets"]) == 2
        sw = X.price_series(X.candles(e["series"], w["t"], r.call), r.call)
        party = w["t"].split("-")[-1]
        if two_way and party in ("D", "R"):
            d = [m for m in e["markets"] if m["t"].endswith("-D")][0]
            sd = sw if party == "D" else X.price_series(X.candles(e["series"], d["t"], r.call), r.call)
        else:
            sd = None
        rows.append({"race": e["event"], "state": r.state, "kind": r.kind, "poll_close": r.poll_close, "call": r.call,
                     "winner_party": party if party in ("D", "R") else "other", "two_way": two_way, "_w": sw, "_d": sd})
    return pd.DataFrame(rows)


def main():
    D = load()
    out = []
    for _, r in D.iterrows():
        L = r.poll_close - BASE
        p0, p1 = at(r._w, BASE), at(r._w, r.poll_close - pd.Timedelta(minutes=1))
        q0, q1 = at(r._w, BASE - L), at(r._w, BASE - pd.Timedelta(minutes=1))           # placebo: same length, ending 6pm
        rec = {"race": r.race, "state": r.state, "kind": r.kind, "poll_close_et": r.poll_close.tz_convert(X.ET).strftime("%H:%M"),
               "hours_before_own_close": L.total_seconds() / 3600, "p_winner_6pm": p0, "p_winner_at_own_close": p1,
               "ll_gain_pre": -np.log(clip(p0)) + np.log(clip(p1)), "ll_gain_placebo": -np.log(clip(q0)) + np.log(clip(q1)),
               "ll_6pm": -np.log(clip(p0)), "winner_party": r.winner_party}
        if r._d is not None:
            d0, d1 = at(r._d, BASE), at(r._d, r.poll_close - pd.Timedelta(minutes=1))
            rec.update({"pD_6pm": d0, "pD_at_own_close": d1, "dlogitD_pre": logit(d1) - logit(d0),
                        "D_won": float(r.winner_party == "D"), "D_surprise": float(r.winner_party == "D") - d0})
        out.append(rec)
    T = pd.DataFrame(out)
    T.to_csv("probe2/xnational_races.csv", index=False)

    # ---- H1: information before own poll close vs placebo, by closing wave
    late = T[T.hours_before_own_close >= 2]                    # closes 8pm ET or later: >= 1 h of other states' results
    def boot(x, col, n=4000):
        v = x[col].dropna().to_numpy()
        return np.quantile([v[rng.integers(0, len(v), len(v))].sum() for _ in range(n)], [.05, .95])
    print(f"{len(T)} races; {len(late)} close at 8pm ET or later")
    for lab, x in {"all": T, "close 8pm ET or later": late, "close 9pm ET or later": T[T.hours_before_own_close >= 3]}.items():
        a, b = x.ll_gain_pre.sum(), x.ll_gain_placebo.sum()
        lo, hi = boot(x.assign(dd=x.ll_gain_pre - x.ll_gain_placebo), "dd")
        tot = x.ll_6pm.sum()
        print(f"  {lab:24s} n={len(x):2d}  uncertainty at 6pm (sum -log p_winner) {tot:5.2f}; resolved before own close {a:+.2f} "
              f"({a / tot:.0%}); placebo {b:+.2f} ({b / tot:.0%}); difference 90% CI {lo:+.2f}..{hi:+.2f}; "
              f"winner rose in {(x.ll_gain_pre > 0.005).sum()}, fell in {(x.ll_gain_pre < -0.005).sum()}")

    # ---- H2: partisan direction of the pre-close moves vs the direction of the surprise
    P = T.dropna(subset=["dlogitD_pre"])
    Pl = P[P.hours_before_own_close >= 2]
    from scipy.stats import spearmanr, binomtest
    print(f"\nH2 ({len(Pl)} two-way races closing 8pm ET or later):")
    print(f"  mean Democratic move before own close {Pl.dlogitD_pre.mean():+.3f} logit; toward D in {(Pl.dlogitD_pre > 0.02).sum()}, "
          f"toward R in {(Pl.dlogitD_pre < -0.02).sum()}")
    print(f"  all {len(P)} two-way races: Democrats won {P.D_won.sum():.0f}, 6pm prices expected {P.pD_6pm.sum():.1f} "
          f"(surprise {P.D_won.sum() - P.pD_6pm.sum():+.1f} seats toward D)")
    # logit moves exaggerate shifts in near-certain races (1% -> 2% = +0.7 logit): direction tests use competitive
    # races (6pm D price 5-95%) and probability points
    Pc = Pl[(Pl.pD_6pm >= 0.05) & (Pl.pD_6pm <= 0.95)].assign(dpD=lambda x: x.pD_at_own_close - x.pD_6pm)
    rho, pv = spearmanr(Pc.dpD, Pc.D_surprise)
    mv = Pc[Pc.dpD.abs() >= 0.02]
    agree = int((np.sign(mv.dpD) == np.sign(mv.D_surprise)).sum())
    print(f"  competitive at 6pm (D price 5-95%): {len(Pc)} races; mean D move {100 * Pc.dpD.mean():+.1f} pts, toward D in "
          f"{(Pc.dpD >= 0.02).sum()}, toward R in {(Pc.dpD <= -0.02).sum()}")
    print(f"  Spearman(D move, D surprise vs 6pm) = {rho:+.2f} (p={pv:.3f}); of {len(mv)} that moved >= 2 pts, the move pointed at "
          f"the eventual winner in {agree} (binomial p={binomtest(agree, len(mv)).pvalue:.3f})")
    e0, e1, w_ = Pc.pD_6pm.sum(), Pc.pD_at_own_close.sum(), Pc.D_won.sum()
    bs = np.quantile([(lambda i: (Pc.pD_at_own_close.to_numpy()[i].sum() - Pc.pD_6pm.to_numpy()[i].sum())
                                 / max(1e-9, Pc.D_won.to_numpy()[i].sum() - Pc.pD_6pm.to_numpy()[i].sum()))(rng.integers(0, len(Pc), len(Pc)))
                      for _ in range(4000)], [.05, .95])
    print(f"  aggregate: Democratic wins expected at 6pm {e0:.2f}, at each race's own poll close {e1:.2f}, actual {w_:.0f} -> the "
          f"pre-close move closed {(e1 - e0) / (w_ - e0):.0%} of the gap (90% race bootstrap {bs[0]:.0%}..{bs[1]:.0%})")
    print(Pc.sort_values("dpD")[["race", "poll_close_et", "pD_6pm", "pD_at_own_close", "D_won"]].round(2).to_string(index=False))
    Pc.to_csv("probe2/xnational_direction.csv", index=False)

    # ---- H3: propagation. 5-min bars; index = mean D-logit change of markets already counting (closed, uncalled, not settled)
    grid = pd.date_range(FIRST - pd.Timedelta(minutes=30), pd.Timestamp("2026-11-04 06:00", tz="UTC"), freq=BAR)
    L_ = {}
    for _, r in D[D._d.notna()].iterrows():
        s = r._d.p.reindex(r._d.index.union(grid)).sort_index().ffill().reindex(grid)
        L_[r.race] = logit(s.to_numpy())
    M = pd.DataFrame(L_, index=grid)
    dM = M.diff()
    meta = D.set_index("race")
    pc, call = meta.poll_close, meta.call
    live = (M.abs() < logit(0.97))                                                   # not effectively settled
    counting = pd.DataFrame({r: (grid >= pc[r]) & (grid < call[r]) for r in M}, index=grid) & live.shift(1, fill_value=False)
    waiting = pd.DataFrame({r: grid < pc[r] - pd.Timedelta(minutes=5) for r in M}, index=grid) & live.shift(1, fill_value=False)
    idx = (dM.where(counting)).mean(axis=1)
    ncount = counting.sum(axis=1)
    idx[ncount < 3] = np.nan
    rows = []
    for r in M:
        for k, t in enumerate(grid):
            if k < 3 or not waiting.at[t, r] or not np.isfinite(dM.at[t, r]):
                continue
            rows.append({"race": r, "t": t, "y": dM.at[t, r], "i0": idx.iloc[k], "i1": idx.iloc[k - 1], "i2": idx.iloc[k - 2]})
    Y = pd.DataFrame(rows).dropna()
    Xm = np.column_stack([np.ones(len(Y)), Y.i0, Y.i1, Y.i2])
    b = np.linalg.lstsq(Xm, Y.y, rcond=None)[0]
    times = Y.t.unique()
    bt = []
    for _ in range(2000):                                                            # cluster bootstrap by time bar
        pick = rng.choice(times, len(times))
        ii = np.concatenate([np.flatnonzero(Y.t.to_numpy() == t) for t in pick])
        bt.append(np.linalg.lstsq(Xm[ii], Y.y.to_numpy()[ii], rcond=None)[0])
    bt = np.array(bt)
    prop = pd.DataFrame({"term": ["intercept", "same 5-min bar", "1 bar later", "2 bars later"], "coef": b,
                         "lo90": np.quantile(bt, .05, 0), "hi90": np.quantile(bt, .95, 0)})
    prop["obs"], prop["waiting_races"], prop["bars"] = len(Y), Y.race.nunique(), len(times)
    prop.to_csv("probe2/xnational_propagation.csv", index=False)
    print(f"\nH3 propagation ({len(Y)} race-bars, {Y.race.nunique()} waiting markets, {len(times)} bars): "
          "5-min D-logit change of a waiting market on the mean change of markets already counting")
    print(prop.round(4).to_string(index=False))
    plot(T, P, M, idx, ncount, prop, meta)


def plot(T, P, M, idx, ncount, prop, meta):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, INK2, GRID, SURF, BLUE, RED, GREY, ORNG = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb", "#2a78d6", "#d03b3b", "#b9b8b3", "#d9480f"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig = plt.figure(figsize=(16, 9.6))
    fig.patch.set_facecolor(SURF)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.2, 1], hspace=0.5, wspace=0.32)
    a1 = fig.add_subplot(gs[0, :])
    a2, a3, a4 = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1]), fig.add_subplot(gs[1, 2])
    for a in (a1, a2, a3, a4):
        a.set_facecolor(SURF); a.grid(color=GRID, lw=0.8)
    # 1. D-logit path relative to 6pm, each two-way race, solid while waiting for its own close, faint after
    t_et = M.index.tz_convert(X.ET).tz_localize(None)
    b0 = M.iloc[0]
    for r in M:
        pcr = meta.poll_close[r]
        y = M[r] - b0[r]
        pre = M.index < pcr
        col = BLUE if meta.loc[r, "winner_party"] == "D" else RED
        a1.plot(t_et[pre], y[pre], color=col, lw=1.1, alpha=0.85)
        a1.plot(t_et[~pre], y[~pre], color=col, lw=0.6, alpha=0.18)
        if pre.any():
            a1.plot(t_et[pre][-1], y[pre].iloc[-1], "o", ms=3.5, color=col)
    a1.axhline(0, color=INK, lw=0.8)
    for h in sorted(set(meta.poll_close)):
        a1.axvline(h.tz_convert(X.ET).tz_localize(None), color=GREY, lw=0.7, ls=":")
    a1.set_ylim(-2.5, 2.5)
    a1.set_xlim(pd.Timestamp("2026-11-03 17:45"), pd.Timestamp("2026-11-04 01:15"))
    a1.set_ylabel("change in Democratic price since 6pm ET (logit)")
    a1.set_title("1. Each two-way race's Democratic price, relative to 6pm ET. Solid until the state's own polls close (dot), faint after "
                 "(blue: Democrat won, red: Republican won; dotted: poll-closing waves)", loc="left", fontsize=10)
    import matplotlib.dates as mdates
    a1.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p"))
    # 2. uncertainty resolved before own close vs placebo
    late = T[T.hours_before_own_close >= 2]
    labs = ["6pm ET to own\npoll close", "placebo: same length,\nending at 6pm ET"]
    vals = [late.ll_gain_pre.sum() / late.ll_6pm.sum(), late.ll_gain_placebo.sum() / late.ll_6pm.sum()]
    a2.bar([0, 1], [100 * v for v in vals], 0.55, color=[BLUE, GREY])
    for x_, v in zip([0, 1], vals):
        a2.text(x_, max(100 * v, 0) + 0.6, f"{v:+.0%}", ha="center", va="bottom", fontsize=9, color=INK)
    a2.axhline(0, color=INK, lw=0.8)
    a2.set_xticks([0, 1], labs, fontsize=8.5)
    a2.set_ylabel("% of 6pm uncertainty resolved (log loss)")
    a2.set_ylim(-2, 100 * max(vals) + 4)
    a2.set_title(f"2. Resolution before a single local vote\n({len(late)} races closing 8pm ET or later)", loc="left", fontsize=10)
    # 3. direction: pre-close move vs surprise
    Pl = P[(P.hours_before_own_close >= 2) & (P.pD_6pm >= 0.05) & (P.pD_6pm <= 0.95)].copy()
    Pl["dlogitD_pre"] = 100 * (Pl.pD_at_own_close - Pl.pD_6pm)
    a3.scatter(Pl.dlogitD_pre, Pl.D_surprise, s=26, c=np.where(Pl.D_won == 1, BLUE, RED), edgecolor=SURF, lw=0.6, zorder=3)
    a3.axhline(0, color=INK, lw=0.8); a3.axvline(0, color=INK, lw=0.8)
    for _, r in Pl[Pl.dlogitD_pre.abs() > 4].iterrows():
        a3.annotate(r.state, (r.dlogitD_pre, r.D_surprise), fontsize=7.5, color=INK2, xytext=(3, 3), textcoords="offset points")
    a3.set_xlabel("Democratic price move, 6pm -> own poll close (points)")
    a3.set_ylabel("Democrat won (1/0) minus 6pm price")
    a3.set_title(f"3. Did the pre-close move point the right way? ({len(Pl)}\ncompetitive races; top-right / bottom-left = yes)", loc="left", fontsize=10)
    # 4. propagation
    p = prop[prop.term != "intercept"]
    a4.bar(range(len(p)), p.coef, 0.55, color=BLUE)
    a4.errorbar(range(len(p)), p.coef, yerr=[p.coef - p.lo90, p.hi90 - p.coef], fmt="none", color=INK, lw=1, capsize=3)
    a4.axhline(0, color=INK, lw=0.8)
    a4.set_xticks(range(len(p)), ["same 5-min bar", "5 min later", "10 min later"], fontsize=8.5)
    a4.set_ylabel("response per unit move of counting markets")
    a4.set_title("4. How fast do waiting markets absorb\nother states' results? (90% CI, time-bar bootstrap)", loc="left", fontsize=10)
    fig.suptitle("Do election markets resolve on other states' votes before their own count starts? Kalshi 2026, Senate + governor",
                 x=0.01, ha="left", fontsize=13)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.91, bottom=0.08)
    fig.savefig("probe2/plots/xnational.png", dpi=150, facecolor=SURF)
    print("saved probe2/plots/xnational.png")


if __name__ == "__main__":
    main()
