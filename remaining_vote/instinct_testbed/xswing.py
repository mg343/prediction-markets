# Step: Round 15: out-of-sample cross-market swing rule. Status: current.  Index: SCRIPTS.md
"""Can a public cross-market rule beat the market at a state's poll close? (historical, out of sample across years)

The one market inefficiency that replicated in both 2024 and 2026 (Rounds 11-12): before their own count starts,
competitive markets move toward the party that is overperforming nationally, but only ~40-45% of the way. Round 14
showed single markets are otherwise efficient in time. If under-reaction to the cross-market swing is real, a rule
that pushes each late-closing market further along the swing already visible in markets that are counting should
forecast the outcome better than the market's own price at its poll close.

Pre-specified rule (one parameter k):
  S(t) = mean change since 6pm ET in logit Democratic price over "signal" markets: two-way races, competitive at 6pm
         (D price 5-95%), whose polls closed at least 15 min before t (their own count is running).
  At a target race's poll close t0 (target: two-way, competitive at 6pm, last polls close 8pm ET or later):
      market:   m = D price at t0 - 1 min
      rule:     logit f = logit m + k * S(t0)
  k > 0 means the market under-reacted to the swing. k is fit by log loss on one year and scored on the other.

Scores: log loss and Brier of P(Democrat wins) vs the outcome, per year, race-bootstrap 90% CI on the improvement.
Also reported: the in-sample k for each year and pooled, and how the market itself scored 1 h after its own poll close
(a benchmark for how much a state's own count adds).

Inputs: local caches via xreplicate.py. Outputs: probe2/xswing_targets.csv, probe2/xswing_scores.csv,
probe2/plots/xswing.png
Usage: .venv/bin/python xswing.py
"""
import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

import xreplicate as XR

ET = "America/New_York"
rng = np.random.default_rng(17)
EPS = 0.01
logit = lambda p: np.log(np.clip(p, EPS, 1 - EPS) / (1 - np.clip(p, EPS, 1 - EPS)))
expit = lambda x: 1 / (1 + np.exp(-x))


def at(s, t):
    x = s.p[s.index <= t]
    return float(x.iloc[-1]) if len(x) and np.isfinite(x.iloc[-1]) else np.nan


def build():
    P = [r for r in XR.panel24() + XR.panel26() if r["two_way"] and r["winner_party"] in ("D", "R")]
    rows = []
    for r in P:
        day = XR.YEARS[r["year"]]
        six = (day + pd.Timedelta(hours=17, minutes=55)).tz_convert("UTC")
        s = r["_w"].copy()
        if r["winner_party"] == "R":
            s["p"] = 1 - s.p                                                    # D price
        rows.append({**r, "_d": s, "six": six, "pD6": at(s, six)})
    return rows


def signal(rows, year, t, exclude):
    ch = []
    for r in rows:
        if r["year"] != year or r["race"] == exclude or not (0.05 <= r["pD6"] <= 0.95):
            continue
        if r["poll_close"] > t - pd.Timedelta(minutes=15):
            continue
        p = at(r["_d"], t)
        if np.isfinite(p):
            ch.append(logit(p) - logit(r["pD6"]))
    return (float(np.mean(ch)) if ch else np.nan), len(ch)


def main():
    rows = build()
    tg = []
    for r in rows:
        late = (r["poll_close"] - r["six"]).total_seconds() / 3600 >= 2
        if not late or not (0.05 <= r["pD6"] <= 0.95):
            continue
        t0 = r["poll_close"]
        S, n = signal(rows, r["year"], t0, r["race"])
        m = at(r["_d"], t0 - pd.Timedelta(minutes=1))
        m1 = at(r["_d"], t0 + pd.Timedelta(hours=1)) if t0 + pd.Timedelta(hours=1) < r["call"] else (1.0 if r["winner_party"] == "D" else 0.0)
        tg.append({"year": r["year"], "race": r["race"], "poll_close_et": t0.tz_convert(ET).strftime("%H:%M"), "pD_6pm": r["pD6"],
                   "pD_market_at_close": m, "own_move_logit": logit(m) - logit(r["pD6"]), "swing_signal_S": S, "signal_markets": n,
                   "pD_market_plus1h": m1, "D_won": float(r["winner_party"] == "D")})
    T = pd.DataFrame(tg).dropna(subset=["swing_signal_S", "pD_market_at_close"])
    print(f"targets: {dict(T.year.value_counts())}  (signal markets per target: median {T.signal_markets.median():.0f})")

    def ll(p, y):
        p = np.clip(p, EPS, 1 - EPS)
        return -(y * np.log(p) + (1 - y) * np.log(1 - p))

    def fit_k(x):
        f = lambda k: ll(expit(logit(x.pD_market_at_close.to_numpy()) + k * x.swing_signal_S.to_numpy()), x.D_won.to_numpy()).mean()
        return minimize_scalar(f, bounds=(-3, 6), method="bounded").x

    K = {y: fit_k(T[T.year == y]) for y in (2024, 2026)}
    K["both"] = fit_k(T)
    print("in-sample k: " + ", ".join(f"{y}: {k:+.2f}" for y, k in K.items()))
    out = []
    for test, train in [(2026, 2024), (2024, 2026)]:
        x = T[T.year == test].copy()
        k = K[train]
        x["pD_rule"] = expit(logit(x.pD_market_at_close) + k * x.swing_signal_S)
        x["k_used"] = k
        out.append(x)
    O = pd.concat(out)
    O["ll_market"], O["ll_rule"], O["ll_plus1h"] = ll(O.pD_market_at_close, O.D_won), ll(O.pD_rule, O.D_won), ll(O.pD_market_plus1h, O.D_won)
    O["br_market"], O["br_rule"] = (O.pD_market_at_close - O.D_won) ** 2, (O.pD_rule - O.D_won) ** 2
    O.to_csv("probe2/xswing_targets.csv", index=False)
    sc = []
    for y in (2024, 2026, "both"):
        x = O if y == "both" else O[O.year == y]
        d = (x.ll_market - x.ll_rule).to_numpy()
        bs = np.array([d[rng.integers(0, len(d), len(d))].mean() for _ in range(4000)])
        db = (x.br_market - x.br_rule).to_numpy()
        sc.append({"test_year": y, "races": len(x), "k_used": ", ".join(f"{v:+.2f}" for v in sorted(x.k_used.unique())),
                   "logloss_market": x.ll_market.mean(), "logloss_rule": x.ll_rule.mean(), "logloss_improvement": d.mean(),
                   "improvement_lo90": np.quantile(bs, .05), "improvement_hi90": np.quantile(bs, .95), "p_improvement_le0": float((bs <= 0).mean()),
                   "brier_market": x.br_market.mean(), "brier_rule": x.br_rule.mean(),
                   "races_rule_closer": int((x.ll_rule < x.ll_market - 1e-9).sum()), "logloss_market_plus1h": x.ll_plus1h.mean()})
    Sc = pd.DataFrame(sc)
    Sc.to_csv("probe2/xswing_scores.csv", index=False)
    pd.set_option("display.width", 220)
    print("\nOut of sample (k fit on the other year):")
    print(Sc.round(4).to_string(index=False))
    print("\nper race:")
    print(O[["year", "race", "poll_close_et", "pD_6pm", "pD_market_at_close", "swing_signal_S", "pD_rule", "D_won"]].round(3).to_string(index=False))
    plot(T, O, Sc, K)


def plot(T, O, Sc, K):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, INK2, GRID, SURF, C24c, C26c, BOTH, GREY = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb", "#d9480f", "#2a78d6", "#3a3a38", "#b9b8b3"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(1, 3, figsize=(18, 6.3))
    fig.patch.set_facecolor(SURF)
    for a in ax:
        a.set_facecolor(SURF); a.grid(color=GRID, lw=0.8)
    col = {2024: C24c, 2026: C26c}
    # 1. own move vs swing signal: under-reaction = own move smaller than the signal
    a = ax[0]
    for y in (2024, 2026):
        x = T[T.year == y]
        a.scatter(x.swing_signal_S, x.own_move_logit, s=26, color=col[y], label=f"{y} ({len(x)} races)", zorder=3)
    lim = max(T.swing_signal_S.abs().max(), T.own_move_logit.abs().max()) * 1.1
    a.plot([-lim, lim], [-lim, lim], color=INK2, lw=0.8, ls="--")
    a.axhline(0, color=INK, lw=0.8); a.axvline(0, color=INK, lw=0.8)
    a.set_xlabel("swing in counting markets since 6pm ET (mean logit D move)")
    a.set_ylabel("this market's own move since 6pm ET (logit D)")
    a.set_title("1. Late-closing competitive markets vs the swing already visible\nelsewhere, at their own poll close (dashed: moved as much as the swing)",
                loc="left", fontsize=10)
    a.legend(fontsize=8, frameon=False)
    # 2. out-of-sample log loss
    a = ax[1]
    sc = Sc.reset_index(drop=True)
    for j, r in sc.iterrows():
        c = col.get(r.test_year, BOTH)
        a.bar(j - 0.2, r.logloss_market, 0.38, color=GREY)
        a.bar(j + 0.2, r.logloss_rule, 0.38, color=c)
        a.text(j, max(r.logloss_market, r.logloss_rule) + 0.01,
               f"{r.races} races, k = {r.k_used}\nimprovement {r.logloss_improvement:+.3f}\n(90% {r.improvement_lo90:+.3f}..{r.improvement_hi90:+.3f})",
               ha="center", fontsize=7.5, color=INK2)
    a.set_xticks(range(len(sc)), [f"test {y}" for y in sc.test_year])
    a.set_ylabel("mean log loss (lower is better)")
    a.set_ylim(0, sc[["logloss_market", "logloss_rule"]].max().max() * 1.45)
    a.set_title("2. Out of sample: market price at poll close (grey) vs\nmarket + k x swing (colour), k fit on the other year", loc="left", fontsize=10)
    # 3. per race
    a = ax[2]
    O2 = O.sort_values(["year", "pD_market_at_close"]).reset_index(drop=True)
    for i, r in O2.iterrows():
        c = col[r.year]
        a.annotate("", xy=(100 * r.pD_rule, i), xytext=(100 * r.pD_market_at_close, i),
                   arrowprops=dict(arrowstyle="->", color=c, lw=1.2))
        a.plot(100 * r.D_won, i, "o", ms=4, color=INK if r.D_won else GREY)
    a.set_yticks(range(len(O2)), [f"{r.race.split('-')[0]} {r.year}" for r in O2.itertuples()], fontsize=6.5)
    a.set_xlabel("P(Democrat wins), %: arrow = market -> rule; dot = outcome")
    a.set_xlim(-3, 103)
    a.set_title("3. Each target race: where the rule moved the market price", loc="left", fontsize=10)
    fig.suptitle("Can a public cross-market rule beat the market at a state's poll close? (Kalshi 2024 <-> 2026, out of sample, historical)",
                 x=0.01, ha="left", fontsize=13)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.84, bottom=0.1, wspace=0.3)
    fig.savefig("probe2/plots/xswing.png", dpi=150, facecolor=SURF)
    print("saved probe2/plots/xswing.png")


if __name__ == "__main__":
    main()
