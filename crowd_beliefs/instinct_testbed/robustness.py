# Step: Original Q1 checks, abandoned; results not reported.  Index: SCRIPTS.md
"""Question 1 decision rules and confound checks, exactly as written in crowd_beliefs/README.md (Experimental design).

Reads the cached markets and daily candles (run calibration.py first). For each horizon:
  main         b on 3-97c prices (bid/ask midpoint)                      decision: 95% CI of b excludes 1
  horizon      b(3 months) - b(1 day), event-cluster bootstrap           decision: 95% CI excludes 0
  volume       b(high-volume tercile) - b(low), event-cluster bootstrap  decision: 95% CI excludes 0
  check 2      b by close year, and for Democratic-side vs Republican-side contracts
  check 3      events where every outcome is in the panel at that horizon: prices rescaled to sum to 100%
  check 4      last trade price instead of the midpoint
  check 5      volume filter 100 contracts instead of 1,000 (needs candles for 100-999 volume markets: --fetch-low)
Outputs: results/robustness.csv, results/decision.csv
Usage:   ../../remaining_vote/instinct_testbed/.venv/bin/python robustness.py [--fetch-low]
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
sys.path.insert(0, HERE)
import calibration as C                                                # noqa: E402

BOOT = 400
rng = np.random.default_rng(7)


def last_trade(cs):
    rows = [(pd.to_datetime(c["end_period_ts"], unit="s", utc=True), C.num(c.get("price"), "close_dollars", "close")) for c in cs]
    return pd.Series(dict(rows)).sort_index().ffill().dropna() if rows else pd.Series(dtype=float)


def party(m):
    t, sub = m.ticker.upper(), str(m.yes_sub_title or "").lower()
    if t.endswith("-D") or t.endswith("-DEM") or "democrat" in sub:
        return "D"
    if t.endswith("-R") or t.endswith("-REP") or "republican" in sub:
        return "R"
    return ""


def build(M):
    """Panel with both price measures, party side, close year and event size; candles must already be cached."""
    import json
    rows = []
    for m in M.itertuples(index=False):
        path = f"data/candles/{m.ticker}.json"
        if not os.path.exists(path):
            continue
        cs = json.load(open(path))
        mid, last = C.daily_price(cs), last_trade(cs)
        for h, d in C.HORIZONS.items():
            target = m.close_time - pd.Timedelta(days=d)
            if target < m.open_time:
                continue
            pm = mid[mid.index <= target]
            pl = last[last.index <= target]
            rows.append({"ticker": m.ticker, "event": m.event_ticker, "horizon": h, "y": m.y, "vol": m.vol,
                         "year": m.close_time.year, "party": party(m), "event_kind": m.event_kind,
                         "p": float(pm.iloc[-1]) if len(pm) else np.nan, "p_last": float(pl.iloc[-1]) if len(pl) else np.nan})
    D = pd.DataFrame(rows)
    n_ev = M.groupby("event_ticker").ticker.size()
    D["event_n"] = D.event.map(n_ev)
    return D


def b_of(d, col="p"):
    d = d[d[col].between(C.LO, C.HI)].rename(columns={col: "p_use"}).assign(p=lambda x: x.p_use)
    if len(d) < 50 or d.event.nunique() < 20:
        return np.nan, np.nan, len(d)
    (a, b), (sa, sb), G = C.logistic_slope(d)
    return b, sb, len(d)


def boot_diff(d1, d2):
    """Event-cluster bootstrap of b(d1) - b(d2); events resampled jointly across both sets."""
    ev = np.union1d(d1.event.unique(), d2.event.unique())
    g1, g2 = dict(tuple(d1.groupby("event"))), dict(tuple(d2.groupby("event")))
    out = []
    for _ in range(BOOT):
        pick = rng.choice(ev, len(ev), replace=True)
        s1 = pd.concat([g1[e] for e in pick if e in g1], ignore_index=True)
        s2 = pd.concat([g2[e] for e in pick if e in g2], ignore_index=True)
        b1, _, _ = b_of(s1)
        b2, _, _ = b_of(s2)
        out.append(b1 - b2)
    out = np.array(out)
    out = out[np.isfinite(out)]
    return np.percentile(out, [2.5, 97.5]) if len(out) > 50 else (np.nan, np.nan)


def rescaled(d):
    """Keep events whose every outcome is in the panel at this horizon (midpoint present); rescale to sum to 1."""
    d = d.dropna(subset=["p"])
    cnt = d.groupby("event").ticker.transform("size")
    full = d[(cnt == d.event_n) & (d.event_n >= 2)].copy()
    tot = full.groupby("event").p.transform("sum")
    full["p_resc"] = full.p / tot
    return full, full.groupby("event").p.sum()


def main():
    M = C.load()
    if "--fetch-low" in sys.argv:
        C.MIN_VOL = 100
        Mlow = C.load()
        C.MIN_VOL = 1000
        C.panel(Mlow[Mlow.vol < 1000])                                 # fetches and caches candles
    C.MIN_VOL = 100
    Mall = C.load()
    C.MIN_VOL = 1000
    D = build(Mall)
    D.to_pickle("data/panel_robust.pkl")
    main_d = D[D.vol >= 1000]
    rows, dec = [], []
    for h in C.HORIZONS:
        d = main_d[main_d.horizon == h]
        b, sb, n = b_of(d)
        rows.append({"horizon": h, "check": "main (midpoint, vol>=1000)", "b": b, "se": sb, "n": n})
        dec.append({"rule": f"b differs from 1 at {h}", "estimate": b, "lo": b - 1.96 * sb, "hi": b + 1.96 * sb,
                    "verdict": "biased (b>1)" if b - 1.96 * sb > 1 else "too extreme (b<1)" if b + 1.96 * sb < 1 else "calibrated (cannot reject b=1)"})
        for y, g in d.groupby("year"):                                  # check 2
            bb, ss, nn = b_of(g)
            rows.append({"horizon": h, "check": f"year {y}", "b": bb, "se": ss, "n": nn})
        for pt in ("D", "R"):
            bb, ss, nn = b_of(d[d.party == pt])
            rows.append({"horizon": h, "check": f"party-side {pt} contracts", "b": bb, "se": ss, "n": nn})
        full, sums = rescaled(d)                                        # check 3
        bb, ss, nn = b_of(full, "p_resc")
        b0, s0, n0 = b_of(full, "p")
        rows.append({"horizon": h, "check": f"complete events, raw (median sum {sums.median():.2f})", "b": b0, "se": s0, "n": n0})
        rows.append({"horizon": h, "check": "complete events, rescaled to 100%", "b": bb, "se": ss, "n": nn})
        bb, ss, nn = b_of(d.dropna(subset=["p_last"]), "p_last")       # check 4
        rows.append({"horizon": h, "check": "last trade price", "b": bb, "se": ss, "n": nn})
        bb, ss, nn = b_of(D[D.horizon == h])                            # check 5
        rows.append({"horizon": h, "check": "volume filter 100", "b": bb, "se": ss, "n": nn})
    lo, hi = boot_diff(main_d[main_d.horizon == "3 months"], main_d[main_d.horizon == "1 day"])
    est = b_of(main_d[main_d.horizon == "3 months"])[0] - b_of(main_d[main_d.horizon == "1 day"])[0]
    dec.append({"rule": "horizon effect: b(3 months) - b(1 day)", "estimate": est, "lo": lo, "hi": hi,
                "verdict": "grows with horizon" if lo > 0 else "shrinks with horizon" if hi < 0 else "no horizon effect detected"})
    for h in ("1 day", "1 week"):
        d = main_d[main_d.horizon == h]
        q = d.vol.rank(pct=True)
        hiv, lov = d[q > 2 / 3], d[q <= 1 / 3]
        lo, hi = boot_diff(hiv, lov)
        est = b_of(hiv)[0] - b_of(lov)[0]
        dec.append({"rule": f"volume effect at {h}: b(high) - b(low)", "estimate": est, "lo": lo, "hi": hi,
                    "verdict": "stronger in big markets" if lo > 0 else "stronger in thin markets" if hi < 0 else "no volume effect detected"})
    R, Dd = pd.DataFrame(rows), pd.DataFrame(dec)
    os.makedirs("results", exist_ok=True)
    R.to_csv("results/robustness.csv", index=False)
    Dd.to_csv("results/decision.csv", index=False)
    pd.set_option("display.width", 200)
    print(Dd.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print(R.to_string(index=False, float_format=lambda x: f"{x:.3f}"))


if __name__ == "__main__":
    main()
