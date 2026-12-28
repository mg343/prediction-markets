# Step: Q1 (redesigned, anchor corrected 2026-12-27). Status: current; makes the README figure.  Index: SCRIPTS.md
"""Question 1 (redesigned): is partisanship what makes political crowds timid?  Design: crowd_beliefs/README.md.

Groups (fixed keyword rule on the market title, written before looking at outcomes; vote-share/margin/turnout
ladders excluded):
  general  US general elections, Democrat vs Republican
  primary  US primaries (nominee / primary / advance)
  foreign  elections outside the US
Price: daily bid/ask midpoint, only when both are quoted (bid > 0, ask < 1); at most 3 days stale; no trade fallback.
One contract per race: in two-market events whose results are opposite (mirror pairs), keep the first ticker.
Timing (corrected): horizons count back from each event's peak-volume day; the original price-path anchor was biased.
Slope b: logistic regression of outcome on logit(price), on 3-97c prices, errors clustered by event.
Decision rule (primary, 1 week): b(general) - b(primary) > 0 and b(general) - b(foreign) > 0, each with a 95%
event-cluster bootstrap interval above 0; same sign at 1 month; checks 1 (D- vs R-favoured races) and 2 (within
volume terciles) hold.
Outputs: results/partisan_slopes.csv, results/partisan_decision.csv, results/partisan_groups_sample.csv,
         results/partisan.png.   Usage: ../../remaining_vote/instinct_testbed/.venv/bin/python partisan.py
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
import calibration as C                                                # noqa: E402  (fetch, parse, logistic fit)

HORIZONS = {"1 week": 7, "1 month": 30}
PRIMARY_H = "1 week"
STALE_DAYS = 3
BOOT = 1000
rng = np.random.default_rng(11)

# ---- the pre-registered classification rule
BUCKET = r"margin|%|vote count|between|at least|above|below|turnout|exactly|seats|county|finish|place"
PRIMARY = r"nominee|primary|advance"
GENERAL = (r"will (?:the )?(?:republican|democrat)s? win|who will win the .*(?:house|senate|governor|election)"
           r"|win the (?:senate|house|governor)")
FOREIGN = (r"canada|uk|united kingdom|france|french|germany|german|japan|brazil|mexico|argentin|chile|colombia|peru|"
           r"bolivia|ecuador|poland|polish|romania|portugal|korea|australia|india|philippines|hungary|czech|netherlands|dutch|"
           r"ireland|israel|ital|spain|spanish|norway|sweden|denmark|finland|taiwan|honduras|costa rica|south africa|"
           r"nigeria|kenya|turkey|thai|indonesia|new zealand|austria|belgium|swiss|greece|uruguay|venezuela|"
           r"prime minister|parliament|bundestag")


NOT_AN_ELECTION = r"endorse|combo|leave |out as | before "     # spot check (before outcomes): not "who wins" contracts


def classify(M):
    t = M.title.str.lower()
    bucket = t.str.contains(BUCKET) | t.str.contains(NOT_AN_ELECTION) | M.title.str.contains(" AND ")
    primary = t.str.contains(PRIMARY) & ~bucket
    general = t.str.contains(GENERAL) & ~t.str.contains(PRIMARY) & ~bucket
    foreign = t.str.contains(FOREIGN) & ~bucket & ~primary
    g = np.select([primary, foreign, general], ["primary", "foreign", "general"], default="")
    M = M.assign(group=g)
    M = M[(M.category == "Elections") & (M.group != "")]
    return M


def party_side(title, sub):
    s = f"{title} {sub or ''}".lower()
    d, r = "democrat" in s, "republican" in s
    return "D" if d and not r else "R" if r and not d else ""


def drop_mirrors(M):
    keep = []
    for ev, g in M.groupby("event_ticker"):
        if len(g) == 2 and g.y.sum() == 1:
            keep.append(g.sort_values("ticker").iloc[0])
        else:
            keep.extend(r for _, r in g.iterrows())
    return pd.DataFrame(keep)


def midpoint(cs):
    rows = []
    for c in cs:
        bid, ask = C.num(c.get("yes_bid"), "close_dollars", "close"), C.num(c.get("yes_ask"), "close_dollars", "close")
        if np.isfinite(bid) and np.isfinite(ask) and bid > 0 and ask < 1:
            rows.append((pd.to_datetime(c["end_period_ts"], unit="s", utc=True), (bid + ask) / 2))
    return pd.Series(dict(rows)).sort_index() if rows else pd.Series(dtype=float)


def panel(M):
    """CORRECTED anchor (2026-12-27): horizons count back from each event's peak-volume day (an outcome-blind proxy
    for election day). The original anchor (the day after the price last sat inside 3-97c) depends on the realised
    price path and makes a perfectly calibrated simulated market look timid (b ~ 1.5); see FINDINGS.md."""
    todo = list(M.itertuples(index=False))
    with ThreadPoolExecutor(8) as ex:
        cand = dict(ex.map(C.candles, todo))
    vol = {}
    for m in todo:
        for c in cand.get(m.ticker, []):
            d = pd.to_datetime(c["end_period_ts"], unit="s", utc=True).normalize()
            ev = vol.setdefault(m.event_ticker, {})
            ev[d] = ev.get(d, 0.0) + float(c.get("volume_fp") or c.get("volume") or 0)
    peak = {e: max(v, key=v.get) for e, v in vol.items() if v}
    rows = []
    for m in todo:
        s = midpoint(cand.get(m.ticker, []))
        if s.empty or m.event_ticker not in peak:
            continue
        for h, d in HORIZONS.items():
            target = peak[m.event_ticker] - pd.Timedelta(days=d)
            past = s[(s.index <= target + pd.Timedelta(hours=23)) & (s.index >= target - pd.Timedelta(days=STALE_DAYS))]
            if past.empty:
                continue
            rows.append({"ticker": m.ticker, "event": m.event_ticker, "group": m.group, "horizon": h, "p": float(past.iloc[-1]),
                         "y": m.y, "vol": m.vol, "side": party_side(m.title, m.yes_sub_title), "title": m.title})
    return pd.DataFrame(rows)


def b_of(d):
    d = d[d.p.between(C.LO, C.HI)]
    if len(d) < 40 or d.event.nunique() < 15:
        return np.nan, np.nan, len(d), d.event.nunique()
    (a, b), (sa, sb), G = C.logistic_slope(d)
    return b, sb, len(d), G


def boot_diff(d1, d2):
    e1, e2 = d1.event.unique(), d2.event.unique()
    g1, g2 = dict(tuple(d1.groupby("event"))), dict(tuple(d2.groupby("event")))
    out = []
    for _ in range(BOOT):
        s1 = pd.concat([g1[e] for e in rng.choice(e1, len(e1))], ignore_index=True)
        s2 = pd.concat([g2[e] for e in rng.choice(e2, len(e2))], ignore_index=True)
        out.append(b_of(s1)[0] - b_of(s2)[0])
    out = np.array(out)
    out = out[np.isfinite(out)]
    return (np.percentile(out, [2.5, 97.5]) if len(out) > 100 else (np.nan, np.nan)), len(out)


def favoured_side(d):
    """General-election contracts with a party side: which party the price favoured at that horizon."""
    d = d[d.side.isin(["D", "R"])].copy()
    d["fav"] = np.where((d.side == "D") == (d.p >= 0.5), "D-favoured", "R-favoured")
    return d


def main():
    os.makedirs("results", exist_ok=True)
    C.MIN_VOL = 1000
    M = drop_mirrors(classify(C.load()))
    print(M.groupby("group").agg(markets=("ticker", "size"), events=("event_ticker", "nunique")).to_string(), flush=True)
    pd.concat([g.sample(min(25, len(g)), random_state=1) for _, g in M.groupby("group")])[["group", "title"]].to_csv(
        "results/partisan_groups_sample.csv", index=False)                # for the spot check of the rule
    D = panel(M)
    D.to_pickle("data/partisan_panel.pkl")
    rows, dec = [], []
    for h in HORIZONS:
        for g in ("general", "primary", "foreign"):
            b, sb, n, G = b_of(D[(D.horizon == h) & (D.group == g)])
            rows.append({"horizon": h, "group": g, "check": "main", "b": b, "se": sb, "n": n, "events": G})
        for comp in ("primary", "foreign"):
            d1, d2 = D[(D.horizon == h) & (D.group == "general")], D[(D.horizon == h) & (D.group == comp)]
            est = b_of(d1)[0] - b_of(d2)[0]
            (lo, hi), nb = boot_diff(d1, d2)
            dec.append({"horizon": h, "test": f"b(general) - b({comp})", "estimate": est, "lo": lo, "hi": hi,
                        "boot_ok": nb, "passes": bool(lo > 0)})
        fav = favoured_side(D[(D.horizon == h) & (D.group == "general")])        # check 1
        for f, g in fav.groupby("fav"):
            b, sb, n, G = b_of(g)
            rows.append({"horizon": h, "group": "general", "check": f"check 1: {f} races", "b": b, "se": sb, "n": n, "events": G})
        dh = D[D.horizon == h].copy()                                             # check 2
        dh["vol_t"] = pd.qcut(dh.vol.rank(method="first"), 3, labels=["low", "mid", "high"])
        for t, gt in dh.groupby("vol_t", observed=True):
            for g in ("general", "primary", "foreign"):
                b, sb, n, G = b_of(gt[gt.group == g])
                rows.append({"horizon": h, "group": g, "check": f"check 2: volume {t}", "b": b, "se": sb, "n": n, "events": G})
    S, Dd = pd.DataFrame(rows), pd.DataFrame(dec)
    S.to_csv("results/partisan_slopes.csv", index=False)
    Dd.to_csv("results/partisan_decision.csv", index=False)
    pd.set_option("display.width", 200)
    print(Dd.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print(S.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    plot(D, S, Dd)


def plot(D, S, Dd):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, (a, b) = plt.subplots(1, 2, figsize=(13.5, 5.8), gridspec_kw={"wspace": 0.28})
    cols = {"general": "#c2255c", "primary": "#1864ab", "foreign": "#2b8a3e"}
    lab = {"general": "US general (D vs R)", "primary": "US primaries", "foreign": "Foreign elections"}
    d = D[(D.horizon == PRIMARY_H) & D.p.between(C.LO, C.HI)]
    a.plot([0, 1], [0, 1], color="#52514e", lw=0.8, ls=":")
    edges = np.array([0.03, 0.15, 0.3, 0.5, 0.7, 0.85, 0.97])
    for g in cols:
        x = d[d.group == g]
        k = np.digitize(x.p, edges[1:-1])
        agg = x.groupby(k).agg(p=("p", "mean"), y=("y", "mean"), n=("y", "size"))
        a.plot(agg.p, agg.y, marker="o", color=cols[g], lw=1.4, label=f"{lab[g]} (n={len(x):,})")
    a.set_xlabel("price one week before peak trading (election day)")
    a.set_ylabel("share that resolved YES")
    a.set_title("Calibration by group (above the diagonal at high prices = favourites underpriced)", loc="left", fontsize=10)
    a.legend(frameon=False, fontsize=8.5, loc="upper left")
    m = S[S.check == "main"]
    for i, h in enumerate(HORIZONS):
        for j, g in enumerate(cols):
            r = m[(m.horizon == h) & (m.group == g)].iloc[0]
            x = i + (j - 1) * 0.22
            b.errorbar(x, r.b, yerr=1.96 * r.se, fmt="o", color=cols[g], capsize=0, lw=1.6, label=lab[g] if i == 0 else None)
    b.axhline(1, color="#52514e", lw=0.8, ls=":")
    b.set_xticks(range(len(HORIZONS)), [f"{h} before election day" for h in HORIZONS])
    b.set_ylabel("calibration slope b  (1 = calibrated, >1 = timid)")
    b.set_title("Is timidity larger where partisan identity is at stake?", loc="left", fontsize=10)
    b.legend(frameon=False, fontsize=8.5)
    txt = "\n".join(f"{r.horizon}: {r.test} = {r.estimate:+.2f} [{r.lo:+.2f}, {r.hi:+.2f}]" for r in Dd.itertuples())
    b.text(0.02, 0.02, txt, transform=b.transAxes, fontsize=8, color="#343a40", va="bottom")
    fig.suptitle("Is partisanship what makes political crowds timid? Kalshi election markets", x=0.01, ha="left", fontsize=12.5)
    fig.text(0.01, 0.01, "Bid/ask midpoint only when both are quoted (<= 3 days old); one contract per mirror pair; 3-97c prices; "
             "95% intervals: event-cluster bootstrap. Groups by a fixed title rule (results/partisan_groups_sample.csv).",
             fontsize=7.6, color="#52514e")
    fig.subplots_adjust(left=0.06, right=0.98, top=0.88, bottom=0.13)
    fig.savefig("results/partisan.png", dpi=150)
    print("saved results/partisan.png")


if __name__ == "__main__":
    main()
