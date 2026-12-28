# Step: All questions: the market universe. Status: data, current.  Index: SCRIPTS.md
"""List every settled Kalshi market in the Politics and Elections categories (one row per market).

Kalshi splits settled markets between /historical/markets (settled before the cutoff, mid-Nov 2026) and /markets
(status=settled, after it). Both are paged per series. Cached per series in data/markets/<series>.json.
Output: data/markets.pkl.  Usage: ../../remaining_vote/instinct_testbed/.venv/bin/python fetch_markets.py
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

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
KEEP = ["ticker", "event_ticker", "title", "yes_sub_title", "result", "open_time", "close_time", "expiration_time",
        "settlement_ts", "volume_fp", "volume", "open_interest_fp", "last_price_dollars", "market_type", "status"]


def get(u):
    for i in range(8):
        _throttle()
        try:
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception as e:                                         # noqa: BLE001
            if "404" in str(e):
                return {}
            if i >= 2:
                print(f"  retry {i}: {e} {u[:90]}", flush=True)
            time.sleep(3 * (i + 1))
    raise RuntimeError(u)


def pages(base):
    out, cur = [], ""
    while True:
        d = get(base + (f"&cursor={urllib.parse.quote(cur)}" if cur else ""))
        out += d.get("markets", [])
        cur = d.get("cursor")
        if not cur or not d.get("markets"):
            return out


def series_markets(row):
    s, cat = row
    path = f"data/markets/{s}.json"
    if os.path.exists(path):
        return json.load(open(path))
    t0 = time.time()
    ms = pages(f"{B}/historical/markets?series_ticker={s}&limit=1000")
    ms += pages(f"{B}/markets?series_ticker={s}&status=settled&limit=1000")
    out = [{**{k: m.get(k) for k in KEEP}, "series": s, "category": cat} for m in ms]
    json.dump(out, open(path, "w"))
    if time.time() - t0 > 20:
        print(f"  slow: {s} {len(out)} markets in {time.time() - t0:.0f}s", flush=True)
    return out


def main():
    os.makedirs("data/markets", exist_ok=True)
    rows = {}
    for cat in ("Politics", "Elections"):
        for x in get(f"{B}/series?category={cat}")["series"]:
            rows.setdefault(x["ticker"], cat)
    todo = sorted(rows.items())
    print(f"{len(todo)} series", flush=True)
    allm = []
    with ThreadPoolExecutor(10) as ex:
        futs = [ex.submit(series_markets, r) for r in todo]
        for i, f in enumerate(as_completed(futs)):
            allm += f.result()
            if i % 250 == 0:
                print(f"  {i}/{len(todo)} series, {len(allm)} markets", flush=True)
    df = pd.DataFrame(allm).drop_duplicates("ticker")
    df.to_pickle("data/markets.pkl")
    print(f"done: {len(df)} settled markets in {df.series.nunique()} series", flush=True)


if __name__ == "__main__":
    sys.exit(main())
