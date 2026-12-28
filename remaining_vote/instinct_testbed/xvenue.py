# Step: Round 16: Kalshi vs Polymarket. Status: current.  Index: SCRIPTS.md
"""Two venues, one event: do Kalshi and Polymarket agree on election night, and which one discovers the news first?

Every result so far comes from one exchange. A basic claim about prediction markets is the law of one price: two
venues trading the same event should agree up to trading costs, and arbitrage should close gaps fast. If they
disagree, the venues are different crowds, and "the market's view" is not one number. For Mississippi, the question
is whether the pre-flip pessimism was Kalshi's alone or shared by the deeper Polymarket crowd.

  H1 law of one price: on election night (6pm ET -> AP call), the two venues' prices for the eventual winner sit
     within a few points; gaps larger than ~5 points (above typical round-trip costs) are rare and close within minutes.
  H2 price discovery: one venue leads. Minute changes on venue A predict the next minutes' changes on venue B,
     not the other way round (distributed-lag regression, race bootstrap). Also: which venue reaches lasting 95% first.
  H3 accuracy: at poll close, the two venues forecast equally well; their average is at least as good as either
     (the crowds hold some independent information).

Data (public, no keys; cached in kalshi/xvenue/, gitignored):
  Polymarket: gamma-api events "{state}-senate-election-winner" / "{state}-governor-winner-2026"; CLOB prices-history at
  1-minute fidelity (Polymarket's reported price). Kalshi: the Round 10 panel (bid/ask mid). 2026 races only.
Outputs: probe2/xvenue_races.csv, probe2/xvenue_leadlag.csv, probe2/plots/xvenue.png
Usage: .venv/bin/python xvenue.py
"""
import json
import os
import time
import urllib.request

import numpy as np
import pandas as pd

import xreplicate as XR

CACHE = "kalshi/xvenue"
ET = "America/New_York"
G = "https://gamma-api.polymarket.com"
CLOB = "https://clob.polymarket.com"
rng = np.random.default_rng(23)
EXCLUDE = set()          # filled in main() for races whose two contracts are not the same event
STATES = {"AL": "alabama", "AK": "alaska", "AZ": "arizona", "AR": "arkansas", "CA": "california", "CO": "colorado", "CT": "connecticut",
          "DE": "delaware", "FL": "florida", "GA": "georgia", "HI": "hawaii", "ID": "idaho", "IL": "illinois", "IN": "indiana", "IA": "iowa",
          "KS": "kansas", "KY": "kentucky", "LA": "louisiana", "ME": "maine", "MD": "maryland", "MA": "massachusetts", "MI": "michigan",
          "MN": "minnesota", "MS": "mississippi", "MO": "missouri", "MT": "montana", "NE": "nebraska", "NV": "nevada", "NH": "new-hampshire",
          "NJ": "new-jersey", "NM": "new-mexico", "NY": "new-york", "NC": "north-carolina", "ND": "north-dakota", "OH": "ohio", "OK": "oklahoma",
          "OR": "oregon", "PA": "pennsylvania", "RI": "rhode-island", "SC": "south-carolina", "SD": "south-dakota", "TN": "tennessee",
          "TX": "texas", "UT": "utah", "VT": "vermont", "VA": "virginia", "WA": "washington", "WV": "west-virginia", "WI": "wisconsin", "WY": "wyoming"}


def get(u):
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "remaining-vote-research"}), timeout=60) as r:
                return json.load(r)
        except Exception:
            time.sleep(2 * (i + 1))
    return None


def poly_event(slug):
    path = os.path.join(CACHE, f"event_{slug}.json")
    if os.path.exists(path):
        return json.load(open(path))
    d = get(G + f"/events?slug={slug}") or []
    json.dump(d, open(path, "w"))
    time.sleep(0.15)
    return d


def poly_history(token, a, b):
    path = os.path.join(CACHE, f"hist_{token[:24]}_{int(a.timestamp())}.json")
    if os.path.exists(path):
        return json.load(open(path))
    out, s = [], int(a.timestamp())
    e = int(b.timestamp())
    while s < e:
        t = min(e, s + 12 * 3600)
        d = get(CLOB + f"/prices-history?market={token}&startTs={s}&endTs={t}&fidelity=1") or {}
        out += d.get("history", [])
        s = t
        time.sleep(0.15)
    json.dump(out, open(path, "w"))
    return out


def winner_token(ev, winner_party, winner_name):
    """Pick the Polymarket market for the Kalshi winner: by party word, else by the winner's last name."""
    word = {"D": "Democrat", "R": "Republican"}.get(winner_party, "")
    last = (winner_name or "").split()[-1].lower() if winner_name else ""
    for e in ev:
        for m in e.get("markets", []):
            q = m.get("question", "")
            if (word and word in q) or (last and last in q.lower()):
                toks = json.loads(m.get("clobTokenIds") or "[]")
                if toks:
                    return toks[0], q, float(e.get("volume") or 0)
    return None, None, 0.0


def main():
    os.makedirs(CACHE, exist_ok=True)
    ev26 = {e["event"]: e for e in XR.X.events()}
    P = XR.panel26()
    rows, paired = [], []
    for r in P:
        if not r["two_way"]:
            continue
        e = ev26[r["race"]]
        w = [m for m in e["markets"] if m["result"] == "yes"][0]
        st = STATES.get(r["state"])
        if st is None:
            continue
        slugs = [f"{st}-senate-election-winner"] if r["office"] == "S" else [f"{st}-governor-winner-2026", f"{st}-governor-election-winner"]
        if r["race"] in ("SENATEFLS-26", "SENATEOHS-26"):
            slugs = [f"{st}-senate-special-election-winner", f"{st}-special-senate-election-winner"]
        tok, q, vol = None, None, 0.0
        for sl in slugs:
            tok, q, vol = winner_token(poly_event(sl), r["winner_party"], w["sub"])
            if tok:
                break
        if not tok:
            continue
        day = XR.YEARS[2026]
        a = (day + pd.Timedelta(hours=8)).tz_convert("UTC")
        h = poly_history(tok, a, r["call"])
        if len(h) < 20:
            continue
        ps = pd.Series([x["p"] for x in h], index=pd.to_datetime([x["t"] for x in h], unit="s", utc=True)).sort_index()
        ps = ps[~ps.index.duplicated()]
        grid = pd.date_range(a.ceil("min"), r["call"].floor("min"), freq="1min")
        k = r["_w"].p.reindex(r["_w"].index.union(grid)).sort_index().ffill().reindex(grid)
        cs = XR.X.candles(e["series"], w["t"], r["call"])
        lt = pd.Series({pd.to_datetime(x["end_period_ts"], unit="s", utc=True): float(x["price"]["close_dollars"])
                        for x in cs if x.get("price", {}).get("close_dollars")}).sort_index()
        kl = lt.reindex(lt.index.union(grid)).sort_index().ffill().reindex(grid)
        pm = ps.reindex(ps.index.union(grid)).sort_index().ffill().reindex(grid)
        D = pd.DataFrame({"k": k, "pm": pm, "kl": kl}).dropna()
        six = (day + pd.Timedelta(hours=18)).tz_convert("UTC")
        night = D[D.index >= six]
        if len(night) < 30:
            continue
        gap = night.k - night.pm
        # half-life of the gap (AR(1) on 1-min gap)
        g0, g1 = gap.to_numpy()[:-1], gap.to_numpy()[1:]
        rho = np.polyfit(g0, g1, 1)[0] if np.var(g0) > 0 else np.nan
        def t95(s):
            bad = s[s < 0.95]
            if bad.empty:
                return s.index[0]
            nx = s[s.index > bad.index[-1]]
            return nx.index[0] if len(nx) else r["call"]
        pc = r["poll_close"]
        rows.append({"race": r["race"], "state": r["state"], "office": r["office"], "winner_party": r["winner_party"], "poly_question": q,
                     "poly_volume_usd": vol, "minutes": len(night), "median_abs_gap_pts": 100 * gap.abs().median(),
                     "share_gap_over_5pts": float((gap.abs() > 0.05).mean()), "mean_gap_kalshi_minus_poly_pts": 100 * gap.mean(),
                     "gap_ar1": rho, "gap_half_life_min": np.log(0.5) / np.log(rho) if 0 < rho < 1 else np.nan,
                     "k_at_close": float(D.k[D.index <= pc].iloc[-1]) if (D.index <= pc).any() else np.nan,
                     "pm_at_close": float(D.pm[D.index <= pc].iloc[-1]) if (D.index <= pc).any() else np.nan,
                     "k_t95": t95(D.k), "pm_t95": t95(D.pm), "poll_close": pc, "call": r["call"]})
        paired.append((r["race"], night))
    R = pd.DataFrame(rows)
    R["kalshi_first_to_95_min"] = (R.pm_t95 - R.k_t95).dt.total_seconds() / 60
    R.to_csv("probe2/xvenue_races.csv", index=False)
    print(f"{len(R)} races matched on both venues (of {sum(1 for r in P if r['two_way'])} two-way Kalshi races)")
    pd.set_option("display.width", 220)
    print(R[["race", "poly_volume_usd", "minutes", "median_abs_gap_pts", "share_gap_over_5pts", "mean_gap_kalshi_minus_poly_pts",
             "gap_half_life_min", "k_at_close", "pm_at_close", "kalshi_first_to_95_min"]].round(3).sort_values("share_gap_over_5pts").to_string(index=False))

    # ---- H1 summary (minute-weighted across races, and race medians)
    allg = pd.concat([n.k - n.pm for r_, n in paired if r_ not in EXCLUDE])
    print(f"\nH1 (excluding {sorted(EXCLUDE)}): {len(allg):,} race-minutes. median |gap| {100 * allg.abs().median():.2f} pts; |gap| > 5 pts in {(allg.abs() > 0.05).mean():.1%} "
          f"of minutes; > 10 pts in {(allg.abs() > 0.10).mean():.1%}. Race median half-life of a gap {R.gap_half_life_min.median():.1f} min")

    # ---- H1b level: does Kalshi price the favourite lower than Polymarket? (favourite = side above 50% on the venue average)
    fg = []
    for r_, n in paired:
        if r_ in EXCLUDE:
            continue
        avg = (n.k + n.pm) / 2
        live = avg.between(0.5 - 0.47, 0.5 + 0.47)
        g = np.where(avg >= 0.5, n.k - n.pm, n.pm - n.k)
        fg.append(pd.DataFrame({"race": r_, "fav": np.maximum(avg, 1 - avg), "gap": g})[live.to_numpy()])
    FG = pd.concat(fg)
    FG["band"] = pd.cut(FG.fav, [0.5, 0.8, 0.95, 0.97001], labels=["50-80", "80-95", "95-97"])
    rm = FG.groupby("race").gap.mean()
    bsr = np.quantile([rm.to_numpy()[rng.integers(0, len(rm), len(rm))].mean() for _ in range(4000)], [.05, .95])
    print(f"\nH1b: Kalshi minus Polymarket, favourite's price (favourite at 50-97%): race-average {100 * rm.mean():+.2f} pts "
          f"(90% {100 * bsr[0]:+.2f}..{100 * bsr[1]:+.2f}); Kalshi lower in {(rm < 0).sum()} of {len(rm)} races")
    print("   by band: " + ", ".join(f"{b} {100 * x.gap.mean():+.2f} pts (n={len(x)})" for b, x in FG.groupby("band", observed=True)))
    FG.groupby("band", observed=True).gap.agg(["mean", "count"]).to_csv("probe2/xvenue_favgap.csv")

    # ---- H2 lead-lag: changes on 1-min grid, competitive minutes only (both prices 3-97%)
    L = 5
    out_ll = []
    for kcol, klab, shift in [("k", "Kalshi bid/ask mid", 0), ("kl", "Kalshi last trade", 0),
                              ("k", "Kalshi mid, Polymarket shifted back 1 min", 1)]:
        recs = []
        for race, n0 in paired:
            if race in EXCLUDE:
                continue
            n = n0.copy()
            if shift:
                n["pm"] = n.pm.shift(-shift)                                    # timestamp-convention alignment
                n = n.dropna()
            live = (n[kcol].between(0.03, 0.97)) & (n.pm.between(0.03, 0.97))
            d = n.diff()
            for i in range(L + 1, len(n) - 1):
                if not live.iloc[i]:
                    continue
                row = {"race": race, "dk": d[kcol].iloc[i], "dpm": d.pm.iloc[i]}
                for j in range(1, L + 1):
                    row[f"k_l{j}"], row[f"pm_l{j}"] = d[kcol].iloc[i - j], d.pm.iloc[i - j]
                recs.append(row)
        Z = pd.DataFrame(recs).dropna()
        out_ll.append(leadlag(Z, L, klab))
    LL = pd.concat(out_ll, ignore_index=True)
    LL.to_csv("probe2/xvenue_leadlag.csv", index=False)
    print("\nH2 lead-lag (1-min changes, 5 lags, both prices 3-97%; a venue leads if the other responds to its past):")
    print(LL.round(3).to_string(index=False))
    H2tail(R)
    H3(R, paired, LL)


def leadlag(Z, L, klab):
    lagk = [f"k_l{j}" for j in range(1, L + 1)]  # noqa
    lagp = [f"pm_l{j}" for j in range(1, L + 1)]

    def ols(y, cols, idx=None):
        x = Z if idx is None else Z.iloc[idx]
        A = np.column_stack([np.ones(len(x))] + [x[c] for c in cols])
        return np.linalg.lstsq(A, x[y].to_numpy(), rcond=None)[0][1:]
    races = Z.race.unique()
    ix = {r_: np.flatnonzero(Z.race.to_numpy() == r_) for r_ in races}
    est = {"kalshi responds to polymarket's past": ols("dk", lagp + lagk)[:L].sum(),
           "polymarket responds to kalshi's past": ols("dpm", lagk + lagp)[:L].sum()}
    bs = {k_: [] for k_ in est}
    for _ in range(500):
        ii = np.concatenate([ix[r_] for r_ in rng.choice(races, len(races))])
        bs["kalshi responds to polymarket's past"].append(ols("dk", lagp + lagk, ii)[:L].sum())
        bs["polymarket responds to kalshi's past"].append(ols("dpm", lagk + lagp, ii)[:L].sum())
    LL = pd.DataFrame([{"kalshi_price": klab, "direction": k_, "sum_of_5_lag_coefs": v, "lo90": np.quantile(bs[k_], .05),
                        "hi90": np.quantile(bs[k_], .95), "race_minutes": len(Z), "races": len(races)} for k_, v in est.items()])
    LL["same_minute_corr"] = np.corrcoef(Z.dk, Z.dpm)[0, 1]
    return LL


def H2tail(R):
    R = R[~R.race.isin(EXCLUDE)]
    o = R[R.k_t95 > R.poll_close]
    print(f"  races open at poll close: {len(o)}; reached lasting 95% first: Kalshi in {(o.kalshi_first_to_95_min > 1).sum()}, "
          f"Polymarket in {(o.kalshi_first_to_95_min < -1).sum()}, within 1 min {(o.kalshi_first_to_95_min.abs() <= 1).sum()}; "
          f"median (Polymarket minus Kalshi) {o.kalshi_first_to_95_min.median():+.0f} min")



def H3(R, paired, LL):
    # ---- H3 accuracy at poll close (winner price -> log loss of the outcome)
    c = R[~R.race.isin(EXCLUDE)].dropna(subset=["k_at_close", "pm_at_close"])
    ll = lambda p: -np.log(np.clip(p, 0.01, 0.99))
    lk, lp, la = ll(c.k_at_close), ll(c.pm_at_close), ll((c.k_at_close + c.pm_at_close) / 2)
    d = (lk - lp).to_numpy()
    bsd = np.quantile([d[rng.integers(0, len(d), len(d))].mean() for _ in range(4000)], [.05, .95])
    print(f"\nH3 at poll close ({len(c)} races): log loss Kalshi {lk.mean():.4f}, Polymarket {lp.mean():.4f}, average {la.mean():.4f}; "
          f"Kalshi minus Polymarket {d.mean():+.4f} (90% {bsd[0]:+.4f}..{bsd[1]:+.4f}); venues disagree by > 5 pts at close in "
          f"{((c.k_at_close - c.pm_at_close).abs() > 0.05).sum()} races")
    # favourite underpricing (Round 12) on each venue, same races, at poll close
    up = []
    for col, lab in [("k_at_close", "Kalshi"), ("pm_at_close", "Polymarket")]:
        x = c[col].to_numpy(); fav = np.maximum(x, 1 - x); kk = int((x < 0.5).sum())
        sims = (rng.random((100000, len(fav))) > fav).sum(1)
        up.append({"venue": lab, "races": len(x), "expected_upsets": (1 - fav).sum(), "actual_upsets": kk, "p_at_most_actual": (sims <= kk).mean()})
    U = pd.DataFrame(up)
    U.to_csv("probe2/xvenue_upsets.csv", index=False)
    print("\nfavourite underpricing at poll close, same races:")
    print(U.round(3).to_string(index=False))
    ms = R[R.race == "SENATEMS-26"]
    if len(ms):
        m = ms.iloc[0]
        print(f"\nMississippi: Colom at poll close Kalshi {m.k_at_close:.3f}, Polymarket {m.pm_at_close:.3f}; median |gap| on the night "
              f"{m.median_abs_gap_pts:.1f} pts; Kalshi minus Polymarket on average {m.mean_gap_kalshi_minus_poly_pts:+.1f} pts")
    plot(R, paired, LL, c)


def plot(R, paired, LL, c):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    import matplotlib.dates as mdates
    INK, INK2, GRID, SURF, KAL, POLY, GREY = "#0b0b0b", "#52514e", "#e4e3df", "#fcfcfb", "#16a34a", "#6d28d9", "#b9b8b3"
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9.5, "axes.edgecolor": INK2, "axes.labelcolor": INK2,
                         "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
    fig = plt.figure(figsize=(18, 9.6))
    fig.patch.set_facecolor(SURF)
    gs = fig.add_gridspec(2, 3, height_ratios=[1.1, 1], hspace=0.5, wspace=0.28)
    a1 = fig.add_subplot(gs[0, :2]); a2 = fig.add_subplot(gs[0, 2])
    a3, a4, a5 = fig.add_subplot(gs[1, 0]), fig.add_subplot(gs[1, 1]), fig.add_subplot(gs[1, 2])
    for a in (a1, a2, a3, a4, a5):
        a.set_facecolor(SURF); a.grid(color=GRID, lw=0.8)
    # 1. Mississippi, both venues
    ms = dict(paired).get("SENATEMS-26")
    if ms is not None:
        x = ms[ms.index <= ms.index[0] + pd.Timedelta(hours=30)]
        t = x.index.tz_convert(ET).tz_localize(None)
        a1.plot(t, 100 * x.k, color=KAL, lw=1.3, label="Kalshi (bid/ask mid)")
        a1.plot(t, 100 * x.pm, color=POLY, lw=1.3, label="Polymarket (reported price)")
        a1.set_ylim(0, 100)
        a1.xaxis.set_major_formatter(mdates.DateFormatter("%-I %p\n%b %-d"))
        a1.legend(fontsize=8.5, frameon=False, loc="upper left")
    a1.set_ylabel("P(Colom wins), %")
    a1.set_title("1. Mississippi Senate on both venues, election night to 30 hours after 6pm ET", loc="left", fontsize=10)
    # 2. distribution of gaps
    allg = 100 * pd.concat([n.k - n.pm for r_, n in paired if r_ not in EXCLUDE])
    a2.hist(allg.clip(-20, 20), bins=np.arange(-20, 20.5, 0.5), color=GREY)
    a2.axvline(-5, color=INK2, ls=":", lw=0.8); a2.axvline(5, color=INK2, ls=":", lw=0.8)
    a2.set_yscale("log")
    a2.set_xlabel("Kalshi minus Polymarket, winner's price (points; clipped at +-20)")
    a2.set_ylabel("race-minutes (log)")
    a2.set_title(f"2. Law of one price? {len(R)} races, election night\n|gap| > 5 pts in {(allg.abs() > 5).mean():.1%} of minutes",
                 loc="left", fontsize=10)
    # 3. per-race share of minutes with gap > 5 vs volume
    a3.scatter(R.poly_volume_usd, 100 * R.share_gap_over_5pts, s=22, color=POLY, zorder=3)
    for _, r in R[R.share_gap_over_5pts > 0.1].iterrows():
        a3.annotate(r.state, (r.poly_volume_usd, 100 * r.share_gap_over_5pts), fontsize=7.5, xytext=(3, 2), textcoords="offset points")
    a3.set_xscale("log")
    a3.set_xlabel("Polymarket event volume (USD, lifetime)")
    a3.set_ylabel("% of election-night minutes with |gap| > 5 pts")
    a3.set_title("3. Where the venues disagree", loc="left", fontsize=10)
    # 4. lead-lag
    xs = np.array([0, 1, 2.6, 3.6, 5.2, 6.2])
    cols = [KAL if "kalshi responds" in d else POLY for d in LL.direction]
    for x_, v_, c_, k_ in zip(xs, LL.sum_of_5_lag_coefs, cols, LL.kalshi_price):
        a4.bar(x_, v_, 0.8, color=c_, alpha=0.55 if "last" in k_ else 1)
    a4.errorbar(xs, LL.sum_of_5_lag_coefs, yerr=[LL.sum_of_5_lag_coefs - LL.lo90, LL.hi90 - LL.sum_of_5_lag_coefs],
                fmt="none", color=INK, capsize=3)
    a4.axhline(0, color=INK, lw=0.8)
    a4.set_xticks(xs, ["K follows\nPoly", "Poly follows\nK"] * 3, fontsize=7.5)
    for x0, lab, cc in [(0.5, "Kalshi mid", LL.same_minute_corr.iloc[0]), (3.1, "Kalshi last trade", LL.same_minute_corr.iloc[2]),
                        (5.7, "aligned by 1 min", LL.same_minute_corr.iloc[4])]:
        a4.text(x0, a4.get_ylim()[1] if False else LL.hi90.max() * 1.05, f"{lab}\nsame-minute corr {cc:.2f}", ha="center", fontsize=8, color=INK2)
    a4.set_ylim(min(0, LL.lo90.min()) - 0.1, LL.hi90.max() * 1.3)
    a4.set_ylabel("sum of 5 lag coefficients (1-min changes)")
    a4.set_title("4. Who leads? A venue leads if the other follows its last 5 min.\nThe raw 'lead' is a 1-minute timestamp offset (90% race bootstrap)", loc="left", fontsize=10)
    # 5. at poll close
    a5.scatter(100 * c.pm_at_close, 100 * c.k_at_close, s=22, color=INK2, zorder=3)
    a5.plot([0, 100], [0, 100], color=INK2, ls="--", lw=0.8)
    for _, r in c[(c.k_at_close - c.pm_at_close).abs() > 0.05].iterrows():
        a5.annotate(r.state, (100 * r.pm_at_close, 100 * r.k_at_close), fontsize=7.5, xytext=(3, -8), textcoords="offset points")
    a5.set_xlabel("Polymarket, winner's price at poll close (%)"); a5.set_ylabel("Kalshi (%)")
    a5.set_title("5. The two crowds at poll close (eventual winner)", loc="left", fontsize=10)
    fig.suptitle("Two venues, one event: Kalshi vs Polymarket on 2026 election night (historical)", x=0.01, ha="left", fontsize=13)
    fig.subplots_adjust(left=0.05, right=0.99, top=0.91, bottom=0.08)
    fig.savefig("probe2/plots/xvenue.png", dpi=150, facecolor=SURF)
    print("saved probe2/plots/xvenue.png")


if __name__ == "__main__":
    main()
