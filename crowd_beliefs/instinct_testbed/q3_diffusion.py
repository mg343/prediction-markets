# Step: Q3 (does national news reach every linked market at once?), the pre-registered test. Status: current. Index: SCRIPTS.md
"""Question 3: when national news arrives on an election night, do the thin linked markets (statewide 2026 Senate and
governor races) move at once with the deep headline market (House or Senate control), or keep drifting for days?

Design (README, committed before this ran): for each event, the headline's move from -6h to +2h around poll close is the
news; a linked market's move afterwards (first printed hour >= +2h to last printed hour <= +7 days) is the drift.
gamma = slope of drift on news, across (event, market) pairs, 95% wild cluster bootstrap over events.
Prices: bid/ask midpoint, only in hours with a printed trade (the simulation showed forward-filled prices fake a delay).
Pairing: Senate races follow Senate control; governor races follow House control. Contracts are the Democrat side.
Primary sample excludes events with structural content (4 Nov 2025: Prop 50 redrew House seats); sensitivity includes it.
Checks: placebo (same measure 10 days before each event), tradeable prices (buy at the ask, sell at the bid).
Outputs: results/q3_pairs.csv, results/q3_decision.csv. Raw hourly candles cached in data/hourly/ (ignored).
"""
import itertools
import json
import os
import time
import urllib.request
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
from scipy.stats import norm

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
API = "https://api.elections.kalshi.com/trade-api/v2"
os.makedirs("data/hourly", exist_ok=True)
os.makedirs("results", exist_ok=True)
ET = ZoneInfo("America/New_York")
PRE_H, POST_H, DRIFT_H, PLACEBO_D = 6, 2, 24 * 7, 10
LO, HI = 0.03, 0.97
DERIVE_DATES = False   # amendment before results: peak-volume dates for CA-01/CA-14/GA-13 could be a day off
_last = [0.0]


def get(url):
    for k in range(6):
        wait = 0.25 - (time.time() - _last[0])
        if wait > 0:
            time.sleep(wait)
        _last[0] = time.time()
        try:
            return json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "research-script"}), timeout=30))
        except Exception as e:  # noqa: BLE001
            if "404" in str(e):
                return {}
            time.sleep(2 * (k + 1))
    return {}


def candles(ticker, t0, t1, period=60):
    f = f"data/hourly/{ticker}_{t0}_{t1}_{period}.json"
    if os.path.exists(f):
        return json.load(open(f))
    d = get(f"{API}/historical/markets/{ticker}/candlesticks?start_ts={t0}&end_ts={t1}&period_interval={period}")
    cs = d.get("candlesticks", [])
    json.dump(cs, open(f, "w"))
    return cs


def val(x):
    if not isinstance(x, dict):
        return np.nan
    v = x.get("close_dollars", x.get("close"))
    try:
        return float(v)
    except (TypeError, ValueError):
        return np.nan


def frame(cs):
    rows = []
    for c in cs:
        b, a = val(c.get("yes_bid")), val(c.get("yes_ask"))
        v = float(c.get("volume_fp") or c.get("volume") or 0)
        rows.append((int(c["end_period_ts"]), b, a, v))
    d = pd.DataFrame(rows, columns=["ts", "bid", "ask", "vol"])
    d["mid"] = np.where((d.bid > 0) & (d.ask < 1), (d.bid + d.ask) / 2, np.nan)
    return d


def event_times():
    E = pd.read_csv("events.csv")
    M = pd.read_pickle("data/markets.pkl")
    out = []
    for r in E.itertuples():
        if isinstance(r.date, str):
            day = pd.Timestamp(r.date)
        elif not DERIVE_DATES:
            continue                                    # amendment (before results): derived dates too imprecise, see README
        else:                                           # derive: peak-volume day of the winner market (outcome-blind)
            tk = M[M.series == r.kalshi_series].ticker.tolist()
            vols = {}
            for t in tk[:4]:
                close = pd.Timestamp(M.loc[M.ticker == t, "close_time"].iloc[0])
                t1 = int(close.timestamp())
                for c in candles(t, t1 - 120 * 86400, t1, 1440):
                    d = pd.Timestamp(int(c["end_period_ts"]), unit="s", tz="UTC").tz_convert(ET).normalize() - pd.Timedelta(days=1)
                    vols[d] = vols.get(d, 0) + float(c.get("volume_fp") or c.get("volume") or 0)
            if not vols:
                continue
            day = max(vols, key=vols.get).tz_localize(None)
        h, m = map(int, r.poll_close_et.split(":"))
        t = pd.Timestamp(day.year, day.month, day.day, h, m, tz=ET)
        out.append({"event": r.event, "when_et": t, "ts": int(t.timestamp()), "structural": r.event == "offyear_2025"})
    return pd.DataFrame(out)


def pr(p):
    return norm.ppf(np.clip(p, 0.005, 0.995))


def measure(ev_ts, linked, headline):
    """Headline news move and each linked market's drift around one anchor time."""
    t0, t1 = ev_ts - (PRE_H + 30) * 3600, ev_ts + (DRIFT_H + 30) * 3600
    H = frame(candles(headline, t0, t1))
    Hp = H.dropna(subset=["mid"])
    a = Hp[Hp.ts <= ev_ts - PRE_H * 3600]
    b = Hp[Hp.ts <= ev_ts + POST_H * 3600]
    if a.empty or b.empty:
        return None, []
    news = pr(b.mid.iloc[-1]) - pr(a.mid.iloc[-1])
    rows = []
    for t in linked:
        L = frame(candles(t, t0, t1))
        P = L[(L.vol > 0) & L.mid.notna()]
        e = P[(P.ts >= ev_ts + POST_H * 3600) & (P.ts <= ev_ts + DRIFT_H * 3600)]
        if len(e) < 2 or not (LO <= e.mid.iloc[0] <= HI):
            continue
        first, last = e.iloc[0], e.iloc[-1]
        drift = pr(last.mid) - pr(first.mid)
        if news >= 0:
            trade = pr(last.bid) - pr(first.ask) if first.ask < 1 and last.bid > 0 else np.nan
        else:
            trade = pr(last.ask) - pr(first.bid) if first.bid > 0 and last.ask < 1 else np.nan
        pre = L[L.mid.notna() & (L.ts <= ev_ts - PRE_H * 3600)]
        win = L[L.mid.notna() & (L.ts <= ev_ts + POST_H * 3600)]
        window = pr(win.mid.iloc[-1]) - pr(pre.mid.iloc[-1]) if len(pre) and len(win) else np.nan
        rows.append({"market": t, "news": news, "drift": drift, "drift_tradeable": trade, "window_move": window,
                     "printed_hours": len(e)})
    return news, rows


def slope(x, y):
    X = np.column_stack([np.ones_like(x), x])
    return np.linalg.lstsq(X, y, rcond=None)[0]


def wild_ci(d, col):
    d = d[np.isfinite(d[col])]
    x, y, g = d.news.to_numpy(), d[col].to_numpy(), d.event.to_numpy()
    a, b = slope(x, y)
    u = y - (a + b * x)
    groups = np.unique(g)
    idx = [g == k for k in groups]
    draws = []
    pats = itertools.product([-1, 1], repeat=len(groups)) if len(groups) <= 14 else \
        (np.random.default_rng(1).choice([-1, 1], len(groups)) for _ in range(9999))
    for w in pats:
        ys = a + b * x + u * np.select(idx, list(w))
        draws.append(slope(x, ys)[1])
    lo, hi = np.percentile(draws, [2.5, 97.5])
    return b, lo, hi, len(d), len(groups)


def main():
    M = pd.read_pickle("data/markets.pkl")
    st = M[M.series.str.match(r"^(SENATE[A-Z]+|GOVPARTY[A-Z]+)$") & M.ticker.str.contains("-26-D$")]
    sen = [t for t in st.ticker if t.startswith("SENATE")]
    gov = [t for t in st.ticker if t.startswith("GOVPARTY")]
    EV = event_times()
    print(EV[["event", "when_et"]].to_string(index=False), flush=True)
    rows = []
    for e in EV.itertuples():
        for label, shift in (("event", 0), ("placebo", -PLACEBO_D * 86400)):
            for head, linked in (("CONTROLS-2026-D", sen), ("CONTROLH-2026-D", gov)):
                news, rs = measure(e.ts + shift, linked, head)
                for r in rs:
                    r.update(event=e.event, kind=label, headline=head, structural=e.structural)
                    rows.append(r)
        print(f"  {e.event}: done", flush=True)
    D = pd.DataFrame(rows)
    D.to_csv("results/q3_pairs.csv", index=False)
    out = []
    for name, sub in (("primary (no structural events)", D[~D.structural]), ("all events (incl. 4 Nov 2025)", D)):
        for kind in ("event", "placebo"):
            for col in ("drift", "drift_tradeable"):
                s = sub[sub.kind == kind]
                if s.empty:
                    continue
                g, lo, hi, n, G = wild_ci(s, col)
                tot = slope(s.news.to_numpy(), (s.drift + s.window_move.fillna(0)).to_numpy())[1]
                out.append({"sample": name, "window": kind, "measure": col, "gamma": g, "lo95": lo, "hi95": hi,
                            "pairs": n, "events": G, "share_late_D": g / tot if tot else np.nan})
    R = pd.DataFrame(out)
    R.to_csv("results/q3_decision.csv", index=False)
    pd.set_option("display.width", 220)
    print(R.to_string(index=False, float_format=lambda v: f"{v:+.3f}"))


if __name__ == "__main__":
    main()
