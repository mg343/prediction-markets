# Step: Round 13: is favourite underpricing profitable after costs? Status: current.  Index: SCRIPTS.md
"""Is the election-night favourite-longshot bias free money, or a limit to arbitrage? (historical backtest, no orders)

Round 12: across 141 races (Kalshi 2024 + 2026), favourites lost ~5 times where mid prices implied ~13. If that is a
mistake, buying favourites should earn money after the costs a real trader pays:
  - the spread: buy at the ask (favourite = winner market: its yes ask; favourite = the other side: 1 - winner's yes bid)
  - Kalshi's taker fee: quadratic, 0.07 * P * (1 - P) per contract (series fee_type "quadratic", multiplier 1)
  - capital lock-up: 2024 markets settled at state certification (~2 months); 2026 at the call.

  H1 gross edge: at the mid, buying favourites earns > 0 (Round 12's finding, in money).
  H2 net edge: at the ask and after fees, the edge shrinks toward 0 (limit to arbitrage).
  H3 where it lives: per price band (50-80, 80-95, 95-99 cents) and per year; annualized over the holding period
     (hold to settlement, or sell at the bid 1 h after the AP call).

Each strategy: at a checkpoint (8am ET election day, poll close, +1 h, +2 h), buy one contract of the favourite in every
uncalled race with a fresh, two-sided quote (last quote <= 60 min old, bid > 0, ask < 1). Inference: race bootstrap
within year. Races within a year share a national swing, so per-year results are reported separately.

Inputs (local caches, gitignored): kalshi/x2024/, kalshi/xrace/, probe2/xreplicate_races.csv (Round 12 panel).
Outputs: probe2/xbacktest_trades.csv, probe2/xbacktest_summary.csv, probe2/plots/xbacktest.png
Usage: .venv/bin/python xbacktest.py
"""
import json
import os
import time

import numpy as np
import pandas as pd

import xrace as X
import xreplicate as XR

B = XR.B
ET = "America/New_York"
FEE = 0.07
FRESH = pd.Timedelta(minutes=60)
rng = np.random.default_rng(5)


def quotes(cs):
    def f(d, k):
        if not d:
            return np.nan
        v = d.get(k + "_dollars", d.get(k))
        return float(v) if v not in (None, "") else np.nan
    rows = [{"t": pd.to_datetime(x["end_period_ts"], unit="s", utc=True), "bid": f(x.get("yes_bid"), "close"),
             "ask": f(x.get("yes_ask"), "close")} for x in cs]
    q = pd.DataFrame(rows).drop_duplicates("t").set_index("t").sort_index()
    q = q[(q.bid > 0) & (q.ask < 1) & (q.ask > q.bid)]
    return q


def quote_at(q, t):
    x = q[q.index <= t]
    if x.empty or t - x.index[-1] > FRESH:
        return None
    return x.iloc[-1]


def settle_times(year, tickers):
    path = f"kalshi/{'x2024' if year == 2024 else 'xrace'}/settle{year}.json"
    have = json.load(open(path)) if os.path.exists(path) else {}
    for t in tickers:
        if t in have:
            continue
        if year == 2024:
            m = XR.get(B + f"/historical/markets?event_ticker={t.rsplit('-', 1)[0]}").get("markets", [])
            for x in m:
                have[x["ticker"]] = x.get("settlement_ts") or x.get("close_time")
        else:
            have[t] = XR.get(B + f"/markets/{t}")["market"].get("settlement_ts")
        time.sleep(0.12)
    json.dump(have, open(path, "w"))
    return {k: pd.Timestamp(v) for k, v in have.items() if v}


def winner_tickers():
    out = {}
    for e in json.load(open("kalshi/x2024/events24.json")):
        w = [m for m in e["markets"] if m["result"] == "yes"]
        if len(w) == 1:
            out[e["event"]] = (2024, w[0]["t"], len(e["markets"]), os.path.join("kalshi/x2024", f"{w[0]['t']}.json"))
    for e in X.events():
        w = [m for m in e["markets"] if m["result"] == "yes"]
        if len(w) == 1:
            out[e["event"]] = (2026, w[0]["t"], len(e["markets"]), os.path.join("kalshi/xrace", f"{w[0]['t']}.json"))
    return out


def main():
    R = pd.read_csv("probe2/xreplicate_races.csv")
    meta24 = {}
    calls24, polls24 = XR.nyt24()
    R26 = pd.read_csv("probe2/xrace_races.csv", parse_dates=["poll_close", "call"]).set_index("race")
    W = winner_tickers()
    S = {}
    for y in (2024, 2026):
        S.update(settle_times(y, [W[r][1] for r in R[R.year == y].race if r in W]))
    trades = []
    for _, r in R.iterrows():
        if r.race not in W:
            continue
        y, tk, nmk, path = W[r.race]
        if nmk != 2:                                         # buying "the other side" needs a two-way market
            continue
        if y == 2024:
            st, off = r.state, r.office
            pc, call = polls24[st], calls24[(st, off)]
        else:
            pc, call = R26.loc[r.race, "poll_close"], R26.loc[r.race, "call"]
        q = quotes(json.load(open(path)))
        settle = S.get(tk)
        day = XR.YEARS[y]
        cps = {"8am ET": (day + pd.Timedelta(hours=8)).tz_convert("UTC"), "poll close": pc,
               "+1 h": pc + pd.Timedelta(hours=1), "+2 h": pc + pd.Timedelta(hours=2)}
        exit_q = quote_at(q, call + pd.Timedelta(hours=1)) if True else None
        if exit_q is None:                                   # 2024 books go quiet after the call: take the last quote within 6 h
            x = q[(q.index <= call + pd.Timedelta(hours=6)) & (q.index >= call)]
            exit_q = x.iloc[-1] if len(x) else None
        for cp, t in cps.items():
            if t >= call:
                continue
            z = quote_at(q, t)
            if z is None:
                continue
            mid = (z.bid + z.ask) / 2
            fav_is_winner = mid >= 0.5
            cost = z.ask if fav_is_winner else 1 - z.bid
            fav_mid = mid if fav_is_winner else 1 - mid
            payoff = 1.0 if fav_is_winner else 0.0
            fee = FEE * cost * (1 - cost)
            rec = {"year": y, "race": r.race, "checkpoint": cp, "t": t, "fav_mid": fav_mid, "cost_ask": cost,
                   "spread": z.ask - z.bid, "quote_age_min": (t - q.index[q.index <= t][-1]).total_seconds() / 60,
                   "fav_won": payoff, "pnl_mid": payoff - fav_mid, "pnl_ask": payoff - cost, "fee": fee,
                   "pnl_net": payoff - cost - fee, "days_to_settle": (settle - t).total_seconds() / 86400 if settle is not None else np.nan,
                   "days_to_exit": (call + pd.Timedelta(hours=1) - t).total_seconds() / 86400}
            if exit_q is not None and y == 2024:                         # 2026 markets close at the call: no book to sell into
                val = exit_q.bid if fav_is_winner else 1 - exit_q.ask          # sell the position at the bid
                rec["pnl_exit_net"] = val - cost - fee - FEE * val * (1 - val)
            trades.append(rec)
    T = pd.DataFrame(trades)
    T["band"] = pd.cut(T.fav_mid, [0.5, 0.8, 0.95, 1.0], right=False, labels=["50-80c", "80-95c", "95-100c"])
    T.to_csv("probe2/xbacktest_trades.csv", index=False)

    def summarize(x, label):
        races = x.race.unique()
        idx = {r_: np.flatnonzero(x.race.to_numpy() == r_) for r_ in races}
        cols = ["pnl_mid", "pnl_ask", "pnl_net"]
        V = x[cols].to_numpy()
        cost = (x.cost_ask + x.fee).to_numpy()
        bs = []
        for _ in range(3000):
            ii = np.concatenate([idx[r_] for r_ in rng.choice(races, len(races))])
            bs.append(list(V[ii].mean(0)) + [V[ii, 2].sum() / cost[ii].sum()])
        bs = np.array(bs)
        ret = V[:, 2].sum() / cost.sum()
        # exact-ish test that also sees unobserved losses: if the ask + fee were the fair price, each favourite wins with
        # probability (cost + fee); how often would buying all of them earn at least what it did?
        be = np.clip(cost, 0, 1)
        sim = ((rng.random((50000, len(be))) < be) - be).sum(1)
        p_fair = float((sim >= V[:, 2].sum() - 1e-9).mean())
        d_settle = np.nanmean(x.days_to_settle)
        ex = x.pnl_exit_net.dropna()
        return {"group": label, "trades": len(x), "races": len(races), "mean_fav_price": x.fav_mid.mean(), "win_rate": x.fav_won.mean(),
                "mean_spread": x.spread.mean(), "mean_fee": x.fee.mean(),
                "edge_mid_c": 100 * V[:, 0].mean(), "edge_ask_c": 100 * V[:, 1].mean(), "edge_net_c": 100 * V[:, 2].mean(),
                "edge_net_lo90_c": 100 * np.quantile(bs[:, 2], .05), "edge_net_hi90_c": 100 * np.quantile(bs[:, 2], .95),
                "p_net_le_0": float((bs[:, 2] <= 0).mean()), "edge_mid_lo90_c": 100 * np.quantile(bs[:, 0], .05),
                "return_per_dollar": ret, "days_held_to_settle": d_settle,
                "p_if_ask_fair": p_fair,
                "annualized_to_settle": (1 + ret) ** (365 / d_settle) - 1 if np.isfinite(d_settle) and d_settle >= 7 else np.nan,
                "edge_exit_net_c": 100 * ex.mean() if len(ex) else np.nan, "days_held_to_exit": x.days_to_exit.mean()}

    rows = []
    for y in (2024, 2026, "both"):
        Ty = T if y == "both" else T[T.year == y]
        for cp in ["8am ET", "poll close", "+1 h", "+2 h"]:
            x = Ty[Ty.checkpoint == cp]
            if len(x) >= 5:
                rows.append({"year": y, "checkpoint": cp, **summarize(x, "all")})
        x = Ty[Ty.checkpoint == "poll close"]
        for b, xb in x.groupby("band", observed=True):
            if len(xb) >= 5:
                rows.append({"year": y, "checkpoint": "poll close", **summarize(xb, str(b))})
    Sm = pd.DataFrame(rows)
    Sm.to_csv("probe2/xbacktest_summary.csv", index=False)
    pd.set_option("display.width", 250)
    show = ["year", "checkpoint", "group", "trades", "mean_fav_price", "win_rate", "mean_spread", "mean_fee", "edge_mid_c", "edge_ask_c",
            "edge_net_c", "edge_net_lo90_c", "edge_net_hi90_c", "p_if_ask_fair", "return_per_dollar", "days_held_to_settle",
            "annualized_to_settle", "edge_exit_net_c"]
    print("Buy-the-favourite backtest (edges in cents per contract; net = at the ask, after the taker fee):")
    print(Sm[show].round(3).to_string(index=False))
    plot(Sm)


def plot(Sm):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, INK2, GRID, SURF, C24c, C26c, BOTH, GREY = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb", "#d9480f", "#2a78d6", "#3a3a38", "#b9b8b3"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(1, 3, figsize=(18, 6.4))
    fig.patch.set_facecolor(SURF)
    for a in ax:
        a.set_facecolor(SURF); a.grid(color=GRID, lw=0.8); a.axhline(0, color=INK, lw=0.8)
    # 1. waterfall: mid -> ask -> net, poll close, per year
    a = ax[0]
    pcs = Sm[(Sm.checkpoint == "poll close") & (Sm.group == "all")].reset_index(drop=True)
    col = {2024: C24c, 2026: C26c, "both": BOTH}
    w = 0.25
    for j, r in pcs.iterrows():
        for k, (c, lab) in enumerate([("edge_mid_c", "at the mid"), ("edge_ask_c", "at the ask"), ("edge_net_c", "at the ask, after fee")]):
            a.bar(j + (k - 1) * w, r[c], w * 0.92, color=col[r.year], alpha=[0.35, 0.65, 1][k], label=lab if j == 0 else None)
        a.errorbar(j + w, r.edge_net_c, yerr=[[r.edge_net_c - r.edge_net_lo90_c], [r.edge_net_hi90_c - r.edge_net_c]], color=INK, capsize=3, lw=1)
        a.text(j, max(r.edge_mid_c, r.edge_net_hi90_c) + 0.4, f"{r.trades} races\nspread {100 * r.mean_spread:.1f}c, fee {100 * r.mean_fee:.1f}c",
               ha="center", fontsize=7.5, color=INK2)
    a.set_xticks(range(len(pcs)), [str(y) for y in pcs.year])
    a.set_ylabel("profit per favourite contract bought (cents)")
    a.set_ylim(top=max(pcs.edge_mid_c.max(), pcs.edge_net_hi90_c.max()) + 2.2)
    a.set_title("1. Buy every favourite at poll close: the edge at the mid, at the ask,\nand after Kalshi's fee (bars light -> dark; 90% race bootstrap on net)",
                loc="left", fontsize=10)
    a.legend(fontsize=8, frameon=False, loc="upper right")
    # 2. net edge by checkpoint
    a = ax[1]
    cps = ["8am ET", "poll close", "+1 h", "+2 h"]
    for k, y in enumerate([2024, 2026, "both"]):
        x = Sm[(Sm.year == y) & (Sm.group == "all")].set_index("checkpoint").reindex(cps)
        xs = np.arange(len(cps)) + (k - 1) * w
        a.bar(xs, x.edge_net_c, w * 0.92, color=col[y], label=str(y))
        a.errorbar(xs, x.edge_net_c, yerr=[x.edge_net_c - x.edge_net_lo90_c, x.edge_net_hi90_c - x.edge_net_c], fmt="none", color=INK, capsize=2, lw=0.9)
    a.set_xticks(range(len(cps)), cps)
    a.set_ylabel("net profit per contract (cents)")
    a.set_title("2. Net edge by entry time (uncalled races with a fresh two-sided quote)", loc="left", fontsize=10)
    a.legend(fontsize=8, frameon=False)
    # 3. by price band, pooled, poll close: return per dollar and annualized
    a = ax[2]
    b = Sm[(Sm.year == "both") & (Sm.checkpoint == "poll close") & (Sm.group != "all")].reset_index(drop=True)
    a.bar(np.arange(len(b)), 100 * b.return_per_dollar, 0.5, color=BOTH)
    for j, r in b.iterrows():
        a.text(j, max(0, 100 * r.return_per_dollar) + 0.3, f"{r.trades} trades, won {r.win_rate:.0%}\nnet {r.edge_net_c:+.1f}c per contract\n"
               f"p = {r.p_if_ask_fair:.2f} if the ask were fair", ha="center", fontsize=7.5, color=INK2)
    a.set_xticks(range(len(b)), [f"favourite at {g}" for g in b.group])
    a.set_ylabel("net return per dollar staked (%)")
    a.set_ylim(0, 100 * b.return_per_dollar.max() + 3.5)
    a.set_title("3. Where the edge lives: pooled 2024 + 2026, entry at poll close,\nby the favourite's price", loc="left", fontsize=10)
    fig.suptitle("Is election-night favourite underpricing free money? A historical buy-the-favourite backtest on Kalshi (no orders placed)",
                 x=0.01, ha="left", fontsize=13)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.84, bottom=0.1, wspace=0.25)
    fig.savefig("probe2/plots/xbacktest.png", dpi=150, facecolor=SURF)
    print("saved probe2/plots/xbacktest.png")


if __name__ == "__main__":
    main()
