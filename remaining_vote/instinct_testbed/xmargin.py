# Step: Round 17: margin-of-victory markets. Status: current.  Index: SCRIPTS.md
"""Beyond who wins: are election markets coherent across contract types, and do they price the whole margin
distribution well? (Polymarket 2026, historical)

Rounds 12-16: winner prices are underconfident (favourites underpriced) on both venues. Polymarket also lists a
margin-of-victory market for most 2026 races ("{state}-{senate|governor}-margin-of-victory-2026": buckets such as
"Republican by 3%-6%"), which prices the full distribution of the D-minus-R margin. Two general questions:

  H1 coherence: the margin market's implied P(Democrat wins) (sum of D buckets / sum of all buckets) equals the
     winner market's price at the same moment (8am ET election day, poll close, +1 h). Bucket prices sum to ~1.
  H2 distributional calibration: the realised margin falls in the market's implied distribution like a uniform draw
     (randomised PIT). If the margin market is under-confident (too wide) like the winner markets, PITs crowd the
     middle: more than 50% inside the central 50% of the distribution, more than 80% inside the central 80%.
     If over-confident (too narrow), they crowd the tails.

Data (public; cached in kalshi/xmargin/, gitignored): gamma-api events + CLOB prices-history (1-min) for each bucket.
Resolved bucket: the one that settled at 1 (closed events) or trades >= 0.95 at the last price (unresolved events).
Placeholder contracts ("Person A", "Other") are dropped. Races with Independent buckets keep them in the denominator
(as not-D) but are left out of the D-vs-R PIT.
Outputs: probe2/xmargin_races.csv, probe2/xmargin_summary.csv, probe2/plots/xmargin.png
Usage: .venv/bin/python xmargin.py
"""
import json
import os
import re

import numpy as np
import pandas as pd

import xreplicate as XR
import xvenue as V

CACHE = "kalshi/xmargin"
ET = "America/New_York"
rng = np.random.default_rng(29)
INF = 200.0


def parse(q):
    """Question -> (party, lo, hi) on the D-minus-R margin axis in points, or None."""
    if re.search(r"Person [A-Z]|not listed", q):
        return None
    party = "D" if "Democratic Party candidate" in q else "R" if "Republican Party candidate" in q else "I" if "Independent" in q else None
    if party is None:
        return None
    m = re.search(r"by (\d+(?:\.\d+)?)%-(\d+(?:\.\d+)?)%", q)
    m2 = re.search(r"by (\d+(?:\.\d+)?)% or more", q)
    if m:
        a, b = float(m.group(1)), float(m.group(2))
    elif m2:
        a, b = float(m2.group(1)), INF
    elif party == "D" and re.search(r"Democratic Party candidate win the 2026 .* election\?$", q):
        a, b = 0.0, INF                                                          # "Democrat wins" catch-all
    else:
        return None
    if party == "D":
        return party, a, b
    if party == "R":
        return party, -b, -a
    return party, np.nan, np.nan                                                 # independent: off the D-R axis


def at(s, t, fresh=pd.Timedelta(hours=3)):
    x = s[s.index <= t]
    return float(x.iloc[-1]) if len(x) and t - x.index[-1] <= fresh else np.nan


def main():
    os.makedirs(CACHE, exist_ok=True)
    V.CACHE = CACHE
    R = pd.read_csv("probe2/xvenue_races.csv", parse_dates=["poll_close", "call"])
    ev26 = {e["event"]: e for e in XR.X.events()}
    day = XR.YEARS[2026]
    eight = (day + pd.Timedelta(hours=8)).tz_convert("UTC")
    rows, buckets_all = [], []
    for _, r in R.iterrows():
        st = V.STATES[r.state]
        off = "senate" if r.office == "S" else "governor"
        ev = V.poly_event(f"{st}-{off}-margin-of-victory-2026")
        if not ev:
            continue
        e = ev[0]
        B = []
        for m in e["markets"]:
            pr = parse(m["question"])
            if pr is None:
                continue
            toks = json.loads(m.get("clobTokenIds") or "[]")
            final = json.loads(m.get("outcomePrices") or "[]")
            B.append({"q": m["question"], "party": pr[0], "lo": pr[1], "hi": pr[2], "tok": toks[0] if toks else None,
                      "final": float(final[0]) if final else np.nan})
        B = pd.DataFrame(B)
        if len(B) < 3 or B.tok.isna().any():
            continue
        res = B[B.final >= 0.95]
        if len(res) != 1:
            continue
        end = min(r.call, r.poll_close + pd.Timedelta(hours=2))
        cps = {"8am ET": eight, "poll close": r.poll_close, "+1 h": r.poll_close + pd.Timedelta(hours=1)}
        H = {}
        for i, b in B.iterrows():
            h = V.poly_history(b.tok, eight - pd.Timedelta(hours=6), end)
            H[i] = pd.Series([x["p"] for x in h], index=pd.to_datetime([x["t"] for x in h], unit="s", utc=True)).sort_index() if h else pd.Series(dtype=float)
        # winner market (Polymarket, D side) for coherence
        w = [m for m in ev26[r.race]["markets"] if m["result"] == "yes"][0]
        wt, _, _ = V.winner_token(V.poly_event(f"{st}-senate-election-winner" if r.office == "S" else f"{st}-governor-winner-2026"),
                                  r.winner_party, w["sub"])
        wh = V.poly_history(wt, eight - pd.Timedelta(hours=6), end) if wt else []
        ws = pd.Series([x["p"] for x in wh], index=pd.to_datetime([x["t"] for x in wh], unit="s", utc=True)).sort_index() if wh else pd.Series(dtype=float)
        has_ind = (B.party == "I").any()
        ri = res.index[0]
        for cp, t in cps.items():
            if t >= r.call:
                continue
            p = np.array([at(H[i], t) for i in B.index])
            if np.isnan(p).any():
                continue
            tot = p.sum()
            q = p / tot
            pD = q[(B.party == "D").to_numpy()].sum()
            pw = at(ws, t)
            pDw = (pw if r.winner_party == "D" else 1 - pw) if np.isfinite(pw) else np.nan
            rec = {"race": r.race, "state": r.state, "office": r.office, "checkpoint": cp, "buckets": len(B), "overround": tot,
                   "pD_margin_mkt": pD, "pD_winner_mkt": pDw, "D_won": float(r.winner_party == "D"), "has_independent": has_ind,
                   "resolved_bucket": B.q[ri].split(" election ")[-1] if " election " in B.q[ri] else B.q[ri]}
            if not has_ind:
                order = B.sort_values("lo").index
                qo = pd.Series(q, index=B.index)[order]
                cum = qo.cumsum() - qo
                pit = float(cum[ri] + rng.random() * qo[ri])
                mids = np.clip((B.lo + B.hi) / 2, -60, 60)[order]
                rec.update({"pit": pit, "mass_in_resolved_bucket": float(qo[ri]),
                            "implied_median_margin": float(mids[(qo.cumsum() >= 0.5).to_numpy()].iloc[0]),
                            "resolved_lo": B.lo[ri], "resolved_hi": B.hi[ri]})
            rows.append(rec)
    T = pd.DataFrame(rows)
    T.to_csv("probe2/xmargin_races.csv", index=False)
    pd.set_option("display.width", 220)
    print(f"{T.race.nunique()} races with a resolved margin market; rows by checkpoint: {dict(T.checkpoint.value_counts())}")

    S = []
    for (cp, sub) in [(c_, s_) for s_ in ("all", "overround <= 1.25") for c_ in ["8am ET", "poll close", "+1 h"]]:
        x = T[T.checkpoint == cp]
        if sub != "all":
            x = x[x.overround <= 1.25]
        c = x.dropna(subset=["pD_winner_mkt"])
        d = c.pD_margin_mkt - c.pD_winner_mkt
        fav_m = np.maximum(c.pD_margin_mkt, 1 - c.pD_margin_mkt)
        fav_w = np.where(c.pD_winner_mkt >= 0.5, c.pD_margin_mkt, 1 - c.pD_margin_mkt)   # margin-market P(winner-market favourite)
        pits = x.pit.dropna().to_numpy()
        from scipy.stats import binomtest, kstest
        k50 = int((np.abs(pits - 0.5) < 0.25).sum()); k80 = int((np.abs(pits - 0.5) < 0.40).sum())
        from scipy.stats import ttest_1samp
        S.append({"checkpoint": cp, "sample": sub, "races": len(x), "mean_pit": float(pits.mean()),
                  "mean_pit_p": ttest_1samp(pits, 0.5).pvalue, "pit_above_half": int((pits > 0.5).sum()), "median_overround": x.overround.median(),
                  "coherence_races": len(c), "median_abs_diff_pD_pts": 100 * d.abs().median(), "mean_diff_pD_pts": 100 * d.mean(),
                  "margin_mkt_P_fav_minus_winner_mkt_pts": 100 * np.mean(fav_w - np.maximum(c.pD_winner_mkt, 1 - c.pD_winner_mkt)),
                  "pit_races": len(pits), "central50_share": k50 / len(pits), "central50_p": binomtest(k50, len(pits), 0.5).pvalue,
                  "central80_share": k80 / len(pits), "central80_p": binomtest(k80, len(pits), 0.8).pvalue,
                  "mean_abs_pit_minus_half": float(np.mean(np.abs(pits - 0.5))), "ks_p": kstest(pits, "uniform").pvalue})
    Sm = pd.DataFrame(S)
    Sm.to_csv("probe2/xmargin_summary.csv", index=False)
    print("\nH1 coherence (margin market vs winner market, Polymarket) and H2 PIT calibration of the margin distribution:")
    print(Sm.round(3).to_string(index=False))
    print("\n(uniform PIT: central50 share 0.50, central80 share 0.80, mean |PIT - 0.5| 0.25; higher shares / lower mean = market too wide)")
    x = T[T.checkpoint == "poll close"].sort_values("pit")
    print(x[["race", "overround", "pD_margin_mkt", "pD_winner_mkt", "D_won", "implied_median_margin", "resolved_bucket", "mass_in_resolved_bucket", "pit"]]
          .round(3).to_string(index=False))
    plot(T, Sm)


def plot(T, Sm):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    INK, INK2, GRID, SURF, POLY, GREY, ORNG = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb", "#6d28d9", "#b9b8b3", "#d9480f"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig, ax = plt.subplots(1, 3, figsize=(18, 6.2))
    fig.patch.set_facecolor(SURF)
    for a in ax:
        a.set_facecolor(SURF); a.grid(color=GRID, lw=0.8)
    # 1. coherence
    a = ax[0]
    for cp, mk in [("8am ET", "o"), ("poll close", "s"), ("+1 h", "^")]:
        x = T[(T.checkpoint == cp)].dropna(subset=["pD_winner_mkt"])
        a.scatter(100 * x.pD_winner_mkt, 100 * x.pD_margin_mkt, s=22, marker=mk, color=POLY, alpha=0.75, label=cp)
    a.plot([0, 100], [0, 100], color=INK2, ls="--", lw=0.8)
    ms = T[(T.race == "SENATEMS-26")]
    for _, r in ms.iterrows():
        a.annotate(f"MS {r.checkpoint}", (100 * r.pD_winner_mkt, 100 * r.pD_margin_mkt), fontsize=7.5, color=ORNG, xytext=(4, -10), textcoords="offset points")
    a.set_xlabel("P(Democrat wins), winner market (%)"); a.set_ylabel("P(Democrat wins) implied by margin buckets (%)")
    a.set_title("1. Coherence across contract types (Polymarket)", loc="left", fontsize=10)
    a.legend(fontsize=8, frameon=False, loc="upper left")
    # 2. PIT histogram at poll close and 8am
    a = ax[1]
    bins = np.linspace(0, 1, 11)
    for cp, c, off in [("8am ET", GREY, -0.012), ("poll close", POLY, 0.012)]:
        v = T[(T.checkpoint == cp)].pit.dropna()
        h, _ = np.histogram(v, bins)
        a.bar(bins[:-1] + 0.05 + off, h / len(v) * 10, 0.024, color=c, label=f"{cp} ({len(v)} races)")
    a.axhline(1, color=INK2, ls="--", lw=0.8)
    a.set_xlabel("where the actual margin fell in the market's distribution (randomised PIT)")
    a.set_ylabel("density (flat at 1 = well calibrated)")
    a.set_title("2. Where results fell in the margin distribution (flat = calibrated;\nhump = too wide, U = too narrow, tilt right = results more Democratic)", loc="left", fontsize=10)
    a.legend(fontsize=8, frameon=False)
    # 3. central coverage
    a = ax[2]
    Sm = Sm[Sm["sample"] == "all"].reset_index(drop=True)
    xs = np.arange(len(Sm))
    a.bar(xs - 0.18, 100 * Sm.central50_share, 0.34, color=GREY, label="inside central 50% (target 50)")
    a.bar(xs + 0.18, 100 * Sm.central80_share, 0.34, color=POLY, label="inside central 80% (target 80)")
    a.axhline(50, color=GREY, ls=":", lw=0.9); a.axhline(80, color=POLY, ls=":", lw=0.9)
    for x_, r in zip(xs, Sm.itertuples()):
        a.text(x_, 100 * max(r.central50_share, r.central80_share) + 2, f"{r.pit_races} races; mean PIT {r.mean_pit:.2f}\n"
               f"width p={r.central50_p:.2f} / {r.central80_p:.2f}\nlocation p={r.mean_pit_p:.3f}",
               ha="center", fontsize=7.5, color=INK2)
    a.set_xticks(xs, Sm.checkpoint)
    a.set_ylim(0, 110); a.set_ylabel("% of races")
    a.set_title("3. Width right, location off: central-interval coverage\n(binomial p) and mean PIT (t-test vs 0.5)", loc="left", fontsize=10)
    a.set_ylim(0, 135)
    a.legend(fontsize=8, frameon=False, loc="upper left", ncol=2)
    fig.suptitle("Beyond who wins: Polymarket 2026 margin-of-victory markets, coherence and distributional calibration (historical)",
                 x=0.01, ha="left", fontsize=13)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.84, bottom=0.11, wspace=0.27)
    fig.savefig("probe2/plots/xmargin.png", dpi=150, facecolor=SURF)
    print("saved probe2/plots/xmargin.png")


if __name__ == "__main__":
    main()
