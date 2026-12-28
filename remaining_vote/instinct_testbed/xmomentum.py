# Step: Round 14: momentum vs reversal within each market. Status: current.  Index: SCRIPTS.md
"""Do election-night prices under-react (momentum) or over-react (reversal) to news? (historical, no orders)

Rounds 11 and 13 point to under-reaction: markets moved only ~45% of the way on the national swing, and favourites
stay underpriced. If under-reaction is how these markets absorb news, it should show inside each market's own path:
after a price move, the price keeps drifting the same way (momentum). If prices were the best forecast
(a martingale), past moves would not predict future moves. Noise trading would predict reversals.

  H1 momentum: the change over the next h_f minutes is positively related to the change over the past h_p minutes,
     on election night (6pm ET -> the AP call), pooled across races. Control: the same regression on election day
     before 6pm ET (little news).
  H2 big moves: after a >= 10-point move in 30 minutes, the price continues in the same direction over the next
     30/60/120 minutes, and big moves point at the eventual winner more often than chance.
  H3 where: momentum is stronger in thin markets (fewer active minutes) and in 2024 (thinner) than 2026.

Prices: bid/ask mid on a 5-minute grid (forward-filled; 2024 candles exist only for active minutes, so 2024 has stale
stretches). Changes are in probability points (a correct price is a martingale in probability, not in logit).
Orientation: the favourite at time t (no look-ahead); the slope does not depend on the orientation.
Inference: race-cluster bootstrap. Windows end before the call; future windows never cross the call.

Inputs (local caches via xreplicate.py). Outputs: probe2/xmomentum_slopes.csv, probe2/xmomentum_events.csv,
probe2/plots/xmomentum.png
Usage: .venv/bin/python xmomentum.py
"""
import numpy as np
import pandas as pd

import xreplicate as XR

ET = "America/New_York"
GRID = "5min"
rng = np.random.default_rng(13)


def panel():
    P = XR.panel24() + XR.panel26()
    out = []
    for r in P:
        day = XR.YEARS[r["year"]]
        s = r["_w"]
        start = (day + pd.Timedelta(hours=8)).tz_convert("UTC")
        g = pd.date_range(start, r["call"], freq=GRID)
        if len(g) < 10:
            continue
        p = s.p.reindex(s.index.union(g)).sort_index().ffill().reindex(g)
        act = s.vol.reindex(s.index.union(g)).fillna(0).groupby(pd.Index(s.index.union(g)).ceil(GRID)).sum().reindex(g).fillna(0) \
            if "vol" in s else pd.Series(0, index=g)
        out.append({"year": r["year"], "race": r["race"], "call": r["call"], "pc": r["poll_close"],
                    "six": (day + pd.Timedelta(hours=18)).tz_convert("UTC"), "p": p, "active": (act > 0)})
    return out


def pairs(P, hp, hf, window):
    """Non-overlapping (past change, future change) pairs, oriented on the favourite at t."""
    kp, kf = hp // 5, hf // 5
    rows = []
    for r in P:
        p = r["p"]
        t = p.index
        lo, hi = (t[0], r["six"]) if window == "day (8am-6pm ET)" else (r["six"], r["call"])
        v = p.to_numpy()
        for i in range(kp, len(v) - kf, kf):
            if t[i] < lo or t[i + kf] > hi:
                continue
            a, b, c = v[i - kp], v[i], v[i + kf]
            if not (np.isfinite(a) and np.isfinite(b) and np.isfinite(c)):
                continue
            sgn = 1 if b >= 0.5 else -1
            rows.append({"year": r["year"], "race": r["race"], "past": sgn * (b - a), "fut": sgn * (c - b), "p_fav": max(b, 1 - b),
                         "active_share": float(r["active"].iloc[max(0, i - kp):i + 1].mean())})
    return pd.DataFrame(rows)


def slope(x, B=1000):
    if len(x) < 30 or x.past.var() == 0:
        return dict(n=len(x), races=x.race.nunique() if len(x) else 0, beta=np.nan, lo90=np.nan, hi90=np.nan, p_le0=np.nan)
    X_, Y_ = x.past.to_numpy(), x.fut.to_numpy()
    b = np.polyfit(X_, Y_, 1)[0]
    races = x.race.unique()
    idx = {r: np.flatnonzero(x.race.to_numpy() == r) for r in races}
    bs = []
    for _ in range(B):
        ii = np.concatenate([idx[r] for r in rng.choice(races, len(races))])
        if X_[ii].var() > 0:
            bs.append(np.polyfit(X_[ii], Y_[ii], 1)[0])
    bs = np.array(bs)
    return dict(n=len(x), races=len(races), beta=b, lo90=np.quantile(bs, .05), hi90=np.quantile(bs, .95), p_le0=float((bs <= 0).mean()))


def main():
    P = panel()
    print(f"{len(P)} races ({sum(r['year'] == 2024 for r in P)} in 2024, {sum(r['year'] == 2026 for r in P)} in 2026)")
    rows = []
    for window in ["night (6pm ET-call)", "day (8am-6pm ET)"]:
        for hp, hf in [(10, 30), (30, 30), (30, 60), (60, 120)]:
            D = pairs(P, hp, hf, window)
            for y in (2024, 2026, "both"):
                x = D if y == "both" else D[D.year == y]
                x = x[x.p_fav < 0.97]                                    # settled markets carry no news
                rows.append({"window": window, "past_min": hp, "future_min": hf, "year": y, **slope(x)})
    S = pd.DataFrame(rows)
    # liquidity split (night, 30 -> 60)
    D = pairs(P, 30, 60, "night (6pm ET-call)")
    D = D[D.p_fav < 0.97]
    for y in (2024, 2026):
        x = D[D.year == y]
        med = x.active_share.median()
        for lab, xx in [("thin (active share below median)", x[x.active_share < med]), ("active (at/above median)", x[x.active_share >= med])]:
            rows.append({"window": "night (6pm ET-call)", "past_min": 30, "future_min": 60, "year": y, "split": lab, **slope(xx)})
    S = pd.DataFrame(rows)
    S.to_csv("probe2/xmomentum_slopes.csv", index=False)
    pd.set_option("display.width", 200)
    print("\nH1/H3 slope of future change on past change (favourite-oriented, probability points; > 0 = momentum):")
    print(S.round(3).to_string(index=False))

    # ---- H2 event study: 30-min moves >= 10 points on election night
    ev = []
    for r in P:
        p = r["p"]; v = p.to_numpy(); t = p.index
        last = -999
        for i in range(6, len(v)):
            if t[i] < r["six"] or i - last < 6:
                continue
            d = v[i] - v[i - 6]
            if not np.isfinite(d) or abs(d) < 0.10:
                continue
            last = i
            rec = {"year": r["year"], "race": r["race"], "t": t[i], "move": d, "p_after": v[i]}
            for h in (30, 60, 120):
                k = i + h // 5
                rec[f"cont_{h}"] = np.sign(d) * (v[k] - v[i]) if k < len(v) and t[k] <= r["call"] and np.isfinite(v[k]) else np.nan
            # toward the eventual winner? (p is the winner's price, so a rise = toward the winner)
            rec["toward_winner"] = float(d > 0)
            ev.append(rec)
    E = pd.DataFrame(ev)
    E.to_csv("probe2/xmomentum_events.csv", index=False)
    print(f"\nH2 big moves (>= 10 pts in 30 min, election night): {len(E)} events in {E.race.nunique()} races")
    for y in (2024, 2026, "both"):
        x = E if y == "both" else E[E.year == y]
        s = "  ".join(f"+{h}m {100 * x[f'cont_{h}'].mean():+.1f} pts (n={x[f'cont_{h}'].notna().sum()}, "
                      f"same way {(x[f'cont_{h}'] > 0).mean():.0%} / back {(x[f'cont_{h}'] < 0).mean():.0%})" for h in (30, 60, 120))
        print(f"  {y}: {len(x)} events; continuation {s}; toward eventual winner {x.toward_winner.mean():.0%}")
    plot(S, E)


def plot(S, E):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, INK2, GRID_, SURF, C24c, C26c, BOTH, GREY = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb", "#d9480f", "#2a78d6", "#3a3a38", "#b9b8b3"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(1, 3, figsize=(18, 6.2))
    fig.patch.set_facecolor(SURF)
    for a in ax:
        a.set_facecolor(SURF); a.grid(color=GRID_, lw=0.8); a.axhline(0, color=INK, lw=0.8)
    col = {2024: C24c, 2026: C26c, "both": BOTH}
    base = S[S.get("split").isna()] if "split" in S else S
    # 1. slopes by horizon, night vs day
    a = ax[0]
    hz = [(10, 30), (30, 30), (30, 60), (60, 120)]
    w = 0.13
    for k, (y, win) in enumerate([(2024, "night (6pm ET-call)"), (2026, "night (6pm ET-call)"), ("both", "night (6pm ET-call)"),
                                  ("both", "day (8am-6pm ET)")]):
        x = base[(base.year.astype(str) == str(y)) & (base.window == win)].set_index(["past_min", "future_min"]).reindex(hz)
        xs = np.arange(len(hz)) + (k - 1.5) * w * 1.15
        c = GREY if "day" in win else col[y]
        a.bar(xs, x.beta, w, color=c, label=f"{y}, {'night' if 'night' in win else 'day (control)'}")
        a.errorbar(xs, x.beta, yerr=[x.beta - x.lo90, x.hi90 - x.beta], fmt="none", color=INK, lw=0.9, capsize=2)
    a.set_xticks(range(len(hz)), [f"past {p} min\n-> next {f} min" for p, f in hz], fontsize=8.5)
    a.set_ylabel("slope: future change per unit past change")
    a.set_title("1. Do price moves continue? (> 0 momentum = under-reaction,\n< 0 reversal = over-reaction; 90% race bootstrap)", loc="left", fontsize=10)
    a.legend(fontsize=8, frameon=False)
    # 2. event study
    a = ax[1]
    hs = [30, 60, 120]
    for k, y in enumerate([2024, 2026, "both"]):
        x = E if y == "both" else E[E.year == y]
        m = [100 * x[f"cont_{h}"].mean() for h in hs]
        se = [100 * x[f"cont_{h}"].std() / np.sqrt(max(1, x[f"cont_{h}"].notna().sum())) for h in hs]
        xs = np.arange(len(hs)) + (k - 1) * 0.26
        a.bar(xs, m, 0.24, color=col[y], label=f"{y} ({len(x)} moves)")
        a.errorbar(xs, m, yerr=[1.645 * s for s in se], fmt="none", color=INK, lw=0.9, capsize=2)
    a.set_xticks(range(len(hs)), [f"next {h} min" for h in hs])
    a.set_ylabel("points moved further in the same direction")
    a.set_title("2. After a >= 10-point move in 30 min on election night:\ndoes it keep going or come back? (90% CI)", loc="left", fontsize=10)
    a.legend(fontsize=8, frameon=False)
    # 3. liquidity split
    a = ax[2]
    L = S[S.get("split").notna()] if "split" in S else S.iloc[:0]
    labs = []
    for j, r in enumerate(L.itertuples()):
        a.bar(j, r.beta, 0.6, color=col[r.year], alpha=0.55 if r.split.startswith("thin") else 1)
        a.errorbar(j, r.beta, yerr=[[r.beta - r.lo90], [r.hi90 - r.beta]], color=INK, capsize=3, lw=0.9)
        labs.append(f"{r.year}\n{r.split.split(' (')[0]}\n(n={r.n})")
    a.set_xticks(range(len(L)), labs, fontsize=8.5)
    a.set_ylabel("slope, past 30 min -> next 60 min")
    a.set_title("3. Is it a thin-market effect? (election night; split by\nshare of minutes with trading in the past window)", loc="left", fontsize=10)
    fig.suptitle("Under-reaction inside each market: do election-night Kalshi prices keep moving after news? (2024 + 2026, historical)",
                 x=0.01, ha="left", fontsize=13)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.84, bottom=0.14, wspace=0.25)
    fig.savefig("probe2/plots/xmomentum.png", dpi=150, facecolor=SURF)
    print("saved probe2/plots/xmomentum.png")


if __name__ == "__main__":
    main()
