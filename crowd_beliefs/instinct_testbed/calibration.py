# Step: Original Q1, abandoned (already answered, see REVIEW.md). partisan.py imports its fetch/fit functions, so keep it.  Index: SCRIPTS.md
"""Question 1: how do real-money crowds price political probabilities? (measure fixed in README.md)

Universe: settled binary Kalshi markets, Politics + Elections, >= 1,000 contracts traded (data/markets.pkl).
Price at 1 day / 1 week / 1 month / 3 months before close: daily candle close (bid/ask mid if both quoted, else last trade).
Calibration by 5c bin; logit slope b (logistic regression, errors clustered by event); return per $1 by bin; splits.
Outputs: data/candles/<ticker>.json (cache), results/calibration_by_bin.csv, results/slopes.csv, results/calibration.png
Usage: ../../remaining_vote/instinct_testbed/.venv/bin/python calibration.py
"""
import json
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
os.chdir(HERE)
B = "https://api.elections.kalshi.com/trade-api/v2"
UA = {"User-Agent": "research-script"}
import threading                                                       # noqa: E402
_LOCK, _LAST = threading.Lock(), [0.0]
MIN_GAP = 0.13                     # shared throttle: about 7-8 requests/second across all threads (Kalshi returns 429 above)


def _throttle():
    with _LOCK:
        wait = _LAST[0] + MIN_GAP - time.time()
        if wait > 0:
            time.sleep(wait)
        _LAST[0] = time.time()
CUTOFF = pd.Timestamp("2026-11-17", tz="UTC")          # settled before -> /historical endpoints
MIN_VOL = 1000
HORIZONS = {"1 day": 1, "1 week": 7, "1 month": 30, "3 months": 91}
DAY = 86400
LO, HI = 0.03, 0.97                # slopes use only prices where the outcome is still open (see README amendment)


def get(u):
    for i in range(8):
        _throttle()
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception as e:                                         # noqa: BLE001
            if "404" in str(e) or "400" in str(e):
                return {}
            time.sleep(3 * (i + 1))
    return {}


def candles(m):
    path = f"data/candles/{m.ticker}.json"
    if os.path.exists(path):
        return m.ticker, json.load(open(path))
    a = int(m.open_time.timestamp()) - DAY
    e = int(m.close_time.timestamp()) + DAY
    hist = m.close_time < CUTOFF
    url = (f"{B}/historical/markets/{m.ticker}/candlesticks" if hist else f"{B}/series/{m.series}/markets/{m.ticker}/candlesticks")
    out = []
    while a < e:                                                       # <= 5000 periods per call
        b = min(e, a + 4900 * DAY)
        out += get(f"{url}?start_ts={a}&end_ts={b}&period_interval=1440").get("candlesticks", [])
        a = b
    json.dump(out, open(path, "w"))
    return m.ticker, out


def num(d, *keys):
    if not isinstance(d, dict):
        return np.nan
    for k in keys:
        v = d.get(k)
        if v not in (None, ""):
            v = float(v)
            return v / 100 if k == "close" and v > 1 else v               # older payloads give cents
    return np.nan


def daily_price(cs):
    rows = []
    for c in cs:
        bid, ask = num(c.get("yes_bid"), "close_dollars", "close"), num(c.get("yes_ask"), "close_dollars", "close")
        last = num(c.get("price"), "close_dollars", "close")
        p = (bid + ask) / 2 if (bid > 0 and ask < 1 and np.isfinite(bid) and np.isfinite(ask)) else last
        rows.append((pd.to_datetime(c["end_period_ts"], unit="s", utc=True), p))
    if not rows:
        return pd.Series(dtype=float)
    return pd.Series(dict(rows)).sort_index().ffill().dropna()


def load():
    M = pd.read_pickle("data/markets.pkl")
    M = M[M.result.isin(["yes", "no"]) & (M.market_type.fillna("binary") == "binary")].copy()
    M["vol"] = pd.to_numeric(M.volume_fp, errors="coerce").fillna(pd.to_numeric(M.volume, errors="coerce")).fillna(0)
    M = M[M.vol >= MIN_VOL].copy()
    for c in ("open_time", "close_time"):
        M[c] = pd.to_datetime(M[c], utc=True, format="ISO8601")
    M["y"] = (M.result == "yes").astype(int)
    ev_n = M.groupby("event_ticker").ticker.transform("size")
    M["event_kind"] = np.where(ev_n <= 2, "two-outcome", "multi-outcome")
    return M.reset_index(drop=True)


def panel(M):
    os.makedirs("data/candles", exist_ok=True)
    todo = list(M.itertuples(index=False))
    P = {}
    with ThreadPoolExecutor(8) as ex:
        for i, (t, cs) in enumerate(ex.map(candles, todo)):
            P[t] = daily_price(cs)
            if i % 1000 == 0:
                print(f"  candles {i}/{len(todo)}", flush=True)
    rows = []
    for m in M.itertuples(index=False):
        s = P.get(m.ticker)
        if s is None or s.empty:
            continue
        for h, d in HORIZONS.items():
            target = m.close_time - pd.Timedelta(days=d)
            if target < m.open_time:
                continue
            past = s[s.index <= target]
            if past.empty:
                continue
            p = float(past.iloc[-1])
            if not 0 < p < 1:
                continue
            rows.append({"ticker": m.ticker, "event": m.event_ticker, "series": m.series, "category": m.category,
                         "event_kind": m.event_kind, "vol": m.vol, "close": m.close_time, "horizon": h, "p": p, "y": m.y})
    return pd.DataFrame(rows)


# ------------------------------------------------------------------------------------------------ analysis
def logit(p):
    p = np.clip(p, 0.005, 0.995)
    return np.log(p / (1 - p))


def logistic_slope(d):
    """Logistic regression y ~ a + b*logit(p) by IRLS; sandwich errors clustered by event."""
    X = np.column_stack([np.ones(len(d)), logit(d.p.to_numpy())])
    y = d.y.to_numpy(float)
    beta = np.zeros(2)
    for _ in range(50):
        mu = 1 / (1 + np.exp(-X @ beta))
        W = mu * (1 - mu)
        step = np.linalg.solve((X * W[:, None]).T @ X, X.T @ (y - mu))
        beta += step
        if np.max(np.abs(step)) < 1e-9:
            break
    mu = 1 / (1 + np.exp(-X @ beta))
    Hi = np.linalg.inv((X * (mu * (1 - mu))[:, None]).T @ X)
    s = pd.DataFrame(X * (y - mu)[:, None]).groupby(d.event.to_numpy()).sum().to_numpy()
    G = len(s)
    V = Hi @ (s.T @ s) @ Hi * G / max(G - 1, 1)
    return beta, np.sqrt(np.diag(V)), G


def bins(d):
    d = d.assign(bin=np.minimum((d.p * 20).astype(int), 19))
    g = d.groupby("bin").agg(n=("y", "size"), events=("event", "nunique"), price=("p", "mean"), won=("y", "mean"))
    g["ret_yes"] = g.won / g.price - 1                                # return per $1 buying YES at the price
    g["ret_no"] = (1 - g.won) / (1 - g.price) - 1
    return g.reset_index()


def slopes(D):
    rows = []
    D = D.assign(vol_tercile=D.groupby("horizon").vol.transform(lambda v: pd.qcut(v.rank(method="first"), 3, labels=["low", "mid", "high"])))
    for h in HORIZONS:
        d = D[(D.horizon == h) & D.p.between(LO, HI)]
        splits = [("all", d)]
        for col in ("vol_tercile", "category", "event_kind"):
            splits += [(f"{col}={k}", g) for k, g in d.groupby(col, observed=True)]
        for name, g in splits:
            if len(g) < 100:
                continue
            (a, b), (sa, sb), G = logistic_slope(g)
            rows.append({"horizon": h, "split": name, "n": len(g), "events": G, "a": a, "se_a": sa, "b": b, "se_b": sb})
    return pd.DataFrame(rows)


def plot(D, S):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False})
    fig, (a, b) = plt.subplots(1, 2, figsize=(13.5, 6), gridspec_kw={"wspace": 0.25})
    cols = dict(zip(HORIZONS, ["#1864ab", "#2b8a3e", "#e8590c", "#ae3ec9"]))
    a.plot([0, 1], [0, 1], color="#52514e", lw=0.8, ls=":")
    for h in HORIZONS:
        g = bins(D[D.horizon == h])
        g = g[g.n >= 30]
        a.plot(g.price, g.won, marker="o", ms=4, lw=1.3, color=cols[h], label=f"{h} before close (n={int(g.n.sum()):,})")
    a.set_xlabel("market price (implied probability)")
    a.set_ylabel("share that resolved YES")
    a.set_title("Calibration: are prices right on average?", loc="left", fontsize=11)
    a.legend(fontsize=8.5, frameon=False, loc="upper left")
    for h in HORIZONS:
        g = bins(D[D.horizon == h])
        g = g[g.n >= 30]
        b.plot(g.price, 100 * g.ret_yes, marker="o", ms=4, lw=1.3, color=cols[h], label=h)
    b.axhline(0, color="#52514e", lw=0.8)
    b.set_xlabel("price paid for YES")
    b.set_ylabel("average return per $1 buying YES (%, before fees)")
    b.set_ylim(-100, 100)
    b.set_title("What buying at each price earned", loc="left", fontsize=11)
    for ax in (a, b):
        ax.axvspan(0, LO, color="#e9ecef", lw=0)
        ax.axvspan(HI, 1, color="#e9ecef", lw=0)
    s = S[S.split == "all"].set_index("horizon")
    txt = "Calibration slope b (1 = calibrated, >1 = favourites underpriced):\n" + "\n".join(
        f"  {h}: {s.loc[h, 'b']:.2f} ± {1.96 * s.loc[h, 'se_b']:.2f}" for h in HORIZONS if h in s.index)
    b.text(0.02, 0.02, txt, transform=b.transAxes, fontsize=8.5, va="bottom", color="#343a40")
    fig.suptitle("How real-money crowds price political probabilities: every settled Kalshi politics/elections market",
                 x=0.01, ha="left", fontsize=12.5)
    fig.text(0.01, 0.01, f"Settled binary markets with >= {MIN_VOL:,} contracts traded. Price = daily close (bid/ask mid, else last trade). "
             "Bins of 5c with >= 30 markets shown. Grey: prices below 3c / above 97c, often markets already decided but not yet closed; excluded from b.", fontsize=7.8, color="#52514e")
    fig.subplots_adjust(left=0.06, right=0.98, top=0.88, bottom=0.12)
    fig.savefig("results/calibration.png", dpi=150)


def main():
    os.makedirs("results", exist_ok=True)
    M = load()
    print(f"{len(M):,} settled binary markets with >= {MIN_VOL:,} contracts, {M.event_ticker.nunique():,} events", flush=True)
    D = panel(M)
    D.to_pickle("data/panel.pkl")
    B_ = pd.concat([bins(D[D.horizon == h]).assign(horizon=h) for h in HORIZONS])
    B_.to_csv("results/calibration_by_bin.csv", index=False)
    S = slopes(D)
    S.to_csv("results/slopes.csv", index=False)
    pd.set_option("display.width", 200)
    print(S.to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    print(B_[B_.horizon == "1 week"].to_string(index=False, float_format=lambda x: f"{x:.3f}"))
    plot(D, S)
    print("saved results/calibration.png")


if __name__ == "__main__":
    main()
